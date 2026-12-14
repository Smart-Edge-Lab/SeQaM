import asyncio
import math
import os
import time
from datetime import datetime
from enum import Enum
from types import UnionType
from typing import Any, get_args, get_origin

import aiohttp
from fabric import Connection  # type: ignore
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from pydantic.fields import FieldInfo

from ModuleManagement.Constants import CommonEventConstants
from ModuleManagement.otlp_utils import instrument_with_otlp, EXPERIMENT_DISPATCHER_SERVICE_NAME
from ModuleManagement.unit_utils import get_time_in_seconds
from edpapi_fh_dortmund_project_emulate.communication.chat_listener import publish_text_on_chat
from ModuleManagement.DataModels.event import EventFactory, Event, GenerateNetworkLoadEvent, WatchDeviceEvent, \
    DeviceType, SshEvent, StartModuleEvent, DeviceEvent, StopModuleEvent, Source, HelloEvent, \
    HelpEvent, StartCea, is_hidden_field, CpuLoadEvent, MemoryLoadEvent, NopEvent, StopWatchEvent, GpuLoadEvent, Module, \
    EdpEvent, StopCpuLoadEvent, StopNetworkLoadEvent

from edpapi_fh_dortmund_project_emulate.communication.watch_listener import WatchListener
from edpapi_fh_dortmund_project_emulate.communication.experiment_listener import ExperimentListener, stop_experiment
from edpapi_fh_dortmund_project_emulate.communication.local_resource_fetcher_listener import call_resource
from edpapi_fh_dortmund_project_emulate.experiment.experiment_service import ExperimentService
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import process_command, BackgroundAsyncWorker
from seqam_data_fh_dortmund_project_emulate.config import EventConfig, ExperimentConfig
from seqam_data_fh_dortmund_project_emulate.config_util import resolve_component_urls
from seqam_data_fh_dortmund_project_emulate.constants import TERM_SEPERATOR
from edpapi_fh_dortmund_project_emulate.span.SpanService import SpanService
from seqam_data_fh_dortmund_project_emulate.span import Span

tracer = instrument_with_otlp()
PASSIVE_DEVICE_TYPES = (
    DeviceType.router, DeviceType.five_g_ue, DeviceType.wifi_ue,
    DeviceType.energy_meter, DeviceType.benchmark_client,
    DeviceType.mqtt_broker,
)


BENCHMARK_REQUIRED_METRICS = {'cpu_state.cpu', 'cpu_state.core_times', 'pods'}


def _type_str(f: FieldInfo) -> str:
    annotation = get_args(f.annotation)[0] if get_origin(f.annotation) is UnionType else f.annotation
    if annotation is str:
        return 'str'
    elif annotation is int:
        return 'int'
    elif issubclass(annotation, Enum):
        return "|".join([e.value for e in annotation])
    return str(annotation)


def get_help_text(event: HelpEvent) -> str:
    event_class_to_get_help_for = EventFactory.ACTION_TO_EVENT_CLASS.get(event.command or '')
    if event_class_to_get_help_for:
        help_str = [
            f'{field_name}:{_type_str(field_info)}' if field_info.is_required() else
            f'[{field_name}:{_type_str(field_info)}]'
            for field_name, field_info in event_class_to_get_help_for.model_fields.items()
            if not is_hidden_field(field_name)
        ]
        help_text = f'{event.command} {" ".join(help_str)}'
    else:
        help_text = f'''
        There are the following commands available:

        {', '.join(EventFactory.ACTION_TO_EVENT_CLASS.keys())}.

        You can find detailed info about them typing

        help <command>
        '''
    return help_text


def is_distributed_event(event: Event) -> bool:
    return (
        (
            (isinstance(event, WatchDeviceEvent) or isinstance(event, StopWatchEvent))
                and event.src_device_type not in PASSIVE_DEVICE_TYPES
        ) or isinstance(event, GenerateNetworkLoadEvent)
        or isinstance(event, CpuLoadEvent)
        or isinstance(event, MemoryLoadEvent)
        or isinstance(event, StopCpuLoadEvent)
        or isinstance(event, StopNetworkLoadEvent)
    )


async def send_event_to_endpoint(
        event: NopEvent | HelpEvent | HelloEvent | StartCea | StartModuleEvent | StopModuleEvent | GenerateNetworkLoadEvent | Event | WatchDeviceEvent | StopWatchEvent,
        endpoint: str, proxy_url: str | None) -> None:
        res = await call_resource(
            method='post',
            url=endpoint,
            payload=event.model_dump(),
            proxy_url=proxy_url
        )
        await publish_text_on_chat(sender=endpoint, text=str(res))


class EventService(BackgroundAsyncWorker):
    def __init__(
            self,
            distributed_endpoint_generator: DistributedEndpointGenerator,
            watch_listener: WatchListener,
            experiment_service: ExperimentService,
            experiment_listener: ExperimentListener,
            span_service: SpanService,
    ):
        self.distributed_endpoint_generator = distributed_endpoint_generator
        self.watch_listener = watch_listener
        self.experiment_service = experiment_service
        self.experiment_listener = experiment_listener
        self.span_service = span_service
        self.experiment_central_task: asyncio.Task[None] | None = None


    async def _identify_experiment_components(self, event_list: list[EventConfig]) -> tuple[dict[tuple[str, str, str], tuple[str, str | None]], list[tuple[EventConfig, dict[str, Any]]]]:
        components: dict[tuple[str, str, str], tuple[str, str | None]] = {}
        centralized_events: list[tuple[EventConfig, dict[str, Any]]] = []
        for event_config in event_list:
            try:
                json_command = process_command(event_config.command)
                event_obj = EventFactory.create(**json_command)
                if is_distributed_event(event_obj):
                    if isinstance(event_obj, GenerateNetworkLoadEvent):
                        event_config.command = (
                            await self.enrich_network_load_event(event_obj)
                        ).get_console_command()
                    if isinstance(event_obj, DeviceEvent):
                        base_url_res = await self.distributed_endpoint_generator.get_base_component_url(
                            event_obj.src_device_type,
                            event_obj.src_device_name,
                            event_obj.action,
                            raise_exceptions=False
                        )
                        if base_url_res:
                            endpoint, component_info, index = base_url_res
                            component_type = component_info.component_type[index]
                            component_key = (event_obj.src_device_name, str(event_obj.src_device_type), component_type)
                            if component_key not in components:
                                components[component_key] = (endpoint, component_info.proxy_url)
                else:
                    centralized_events.append((event_config, json_command))
            except Exception as e:
                await publish_text_on_chat(sender="dispatcher", text=e)
        return components, centralized_events

    async def _perform_health_checks(self, components: dict[tuple[str, str, str], tuple[str, str | None]]) -> bool:
        all_healthy = True
        for (dev_name, dev_type, component_type), (endpoint, proxy_url) in components.items():
            try:
                response = await call_resource(
                    method='get',
                    url=f"{endpoint}{CommonEventConstants.HEALTH_ROUTE}",
                    payload=None,
                    proxy_url=proxy_url
                )
                if response:
                    await publish_text_on_chat(sender="dispatcher", text=f"Component {component_type}.{dev_name}.{dev_type} is HEALTHY.")
                else:
                    all_healthy = False
                    await publish_text_on_chat(sender="dispatcher", error=404, text=f"Component {component_type}.{dev_name}.{dev_type} is UNHEALTHY (status: {response}).")
            except Exception as e:
                all_healthy = False
                await publish_text_on_chat(sender="dispatcher", error=500, text=f"Error checking health for {component_type}.{dev_name}.{dev_type}: {e}")
        return all_healthy

    async def _dispatch_to_healthy_components(self, components: dict[tuple[str, str, str], tuple[str, str | None]], centralized_events: list[tuple[EventConfig, dict[str, Any]]], experiment_config: ExperimentConfig) -> None:
        await publish_text_on_chat(sender="dispatcher", text="All components healthy. Dispatching experiment...")
        start_timestamp = float(math.ceil(time.time()) + 5)
        request_payload = experiment_config.model_copy(update=dict(start_timestamp=start_timestamp))
        experiment_name = f'{experiment_config.experiment_name}-{datetime.now().strftime("%d.%m.%YT%H:%M:%S")}'

        start_time_ns = time.time_ns()
        with tracer.start_as_current_span(experiment_name) as otel_span:
            if request_payload.experiment_context is None:
                request_payload.experiment_context = {}
            TraceContextTextMapPropagator().inject(request_payload.experiment_context)
            for (dev_name, dev_type, component_type), (endpoint, proxy_url) in components.items():
                try:
                    response = await call_resource(
                        method='post',
                        url=f"{endpoint}{CommonEventConstants.EXPERIMENT_ROUTE}",
                        payload=request_payload.model_dump(by_alias=True),
                        proxy_url=proxy_url
                    )
                    if response:
                        await publish_text_on_chat(sender="dispatcher", text=f"Successfully dispatched experiment to {component_type}.{dev_name}.{dev_type} {endpoint}")
                    else:
                        await publish_text_on_chat(sender="dispatcher", error=501, text=f"Failed to dispatch experiment to {component_type}.{dev_name}.{dev_type} {endpoint} (status: {response})")
                except Exception as e:
                    await publish_text_on_chat(sender="dispatcher", error=500, text=f"Error dispatching to {component_type}.{dev_name}.{dev_type} {endpoint}: {e}")
            self.experiment_central_task = asyncio.create_task(
                self.run_central_events(request_payload, centralized_events)
            )
            await self.experiment_central_task
        
        if os.getenv("SPAN_SERVICE_TYPE") == "kafka":
            span_ctx = otel_span.get_span_context()
            parent_span_id = None
            if hasattr(otel_span, 'parent') and otel_span.parent:
                parent_span_id = format(otel_span.parent.span_id, '016x')
            await asyncio.to_thread(
                self.span_service.save_span,
                Span(
                    app_name=EXPERIMENT_DISPATCHER_SERVICE_NAME,
                    trace_id=format(span_ctx.trace_id, '032x'),
                    parent_span_id=parent_span_id,
                    span_id=format(span_ctx.span_id, '016x'),
                    name=experiment_name,
                    timestamp=start_time_ns // 1000000,
                    duration=(time.time_ns() - start_time_ns) // 1000000,
                    tags={}
                )
            )
        await publish_text_on_chat(sender="dispatcher", text=f"Experiment {experiment_name} finished successfully.")

    async def cancel_central_task(self) -> None:
        if self.experiment_central_task and not self.experiment_central_task.done():
            await publish_text_on_chat(sender="dispatcher", text="Cancelling experiment_central_task")
            self.experiment_central_task.cancel()
            try:
                await self.experiment_central_task
            except asyncio.CancelledError:
                await publish_text_on_chat(sender="dispatcher", text="experiment_central_task cancelled successfully")

    async def run_central_events(self, request_payload: ExperimentConfig,
                                 centralized_events: list[tuple[EventConfig, dict[str, Any]]]) -> None:
        for (event_config, json_command) in centralized_events:
            time_execution = (request_payload.start_timestamp or 0.0) + event_config.executionTime / 1000.0
            time_to_wait = time_execution - time.time()
            if time_to_wait > 0.0:
                await asyncio.sleep(time_to_wait)
            await publish_text_on_chat(sender="dispatcher", text=event_config.command)
            start_time_ns = time.time_ns()
            with tracer.start_as_current_span(event_config.command) as otel_span:
                await self.post_event(json_command)
            
            if os.getenv("SPAN_SERVICE_TYPE") == "kafka":
                span_ctx = otel_span.get_span_context()
                parent_span_id = None
                if hasattr(otel_span, 'parent') and otel_span.parent:
                    parent_span_id = format(otel_span.parent.span_id, '016x')
                await asyncio.to_thread(
                    self.span_service.save_span,
                    Span(
                        app_name=EXPERIMENT_DISPATCHER_SERVICE_NAME,
                        trace_id=format(span_ctx.trace_id, '032x'),
                        parent_span_id=parent_span_id,
                        span_id=format(span_ctx.span_id, '016x'),
                        name=event_config.command,
                        timestamp=start_time_ns // 1000000,
                        duration=(time.time_ns() - start_time_ns) // 1000000,
                        tags={}
                    )
                )

    async def dispatch_experiment(self, event: StartModuleEvent) -> None:
        try:
            await publish_text_on_chat(sender="dispatcher", text="Starting experiment dispatch...")
            experiment_config = await self.experiment_service.get_experiment_config(source=event.source)
            experiment_config.eventList = sorted(experiment_config.eventList, key=lambda e: e.executionTime)

            components, centralized_events = await self._identify_experiment_components(experiment_config.eventList)

            all_healthy = await self._perform_health_checks(components)

            if all_healthy:
                await self._dispatch_to_healthy_components(components, centralized_events, experiment_config)
            else:
                await publish_text_on_chat(
                    sender="dispatcher",
                    error=500,
                    text=f"Experiment {experiment_config.experiment_name} dispatch aborted due to unhealthy components."
                )
        except Exception as e:
            await publish_text_on_chat(
                sender="dispatcher", text=e
            )

    async def _stop_experiment(self, event: StopModuleEvent) -> None:
        await publish_text_on_chat(sender="dispatcher", text="Stopping experiment...")
        await stop_experiment(event)
        experiment_config = await self.experiment_service.get_experiment_config(Source.cache)
        components, _ = await self._identify_experiment_components(experiment_config.eventList)

        for (dev_name, dev_type, component_type), (endpoint, proxy_url) in components.items():
            try:
                response = await call_resource(
                    method='delete',
                    url=f"{endpoint}{CommonEventConstants.EXPERIMENT_ROUTE}",
                    payload=None,
                    proxy_url=proxy_url,
                )
                if response:
                    await publish_text_on_chat(sender="dispatcher", text=f"Successfully stopped experiment on {component_type}.{dev_name}.{dev_type} {endpoint}")
                else:
                    await publish_text_on_chat(sender="dispatcher", error=501, text=f"Failed to stop experiment on {component_type}.{dev_name}.{dev_type} {endpoint} (status: {response})")
            except Exception as e:
                await publish_text_on_chat(sender="dispatcher", error=500, text=f"Error stopping experiment {experiment_config.experiment_name} on {component_type}.{dev_name}.{dev_type} {endpoint}: {e}")

    async def show_help(self, event: HelpEvent) -> None:
        help_text = get_help_text(event)
        await publish_text_on_chat('help', help_text)

    async def start_cea(self, event: StartCea) -> None:
        CEA_MANAGER_URL = os.getenv('CEA_MANAGER_URL')
        res = call_resource(
            method='post',
            url=f'http://{CEA_MANAGER_URL}/api/Main/StartAction',
            payload=event.to_service_payload(),
            proxy_url=None,
        )
        await publish_text_on_chat(__name__, str(res))

    async def post_event(self, event_json: dict[str, Any]) -> Event:
        event = EventFactory.create(**event_json)
        if isinstance(event, NopEvent):
            await asyncio.sleep(get_time_in_seconds(event.time))
        elif isinstance(event, HelpEvent):
            await self.show_help(event)
        elif isinstance(event, HelloEvent):
            await publish_text_on_chat(self.__class__.__name__, 'Guten Tag!')
        elif isinstance(event, StartCea):
            await self.start_cea(event)
        elif isinstance(event, StartModuleEvent):
            if event.module == Module.experiment_dispatcher:
                self._run_in_background(self.dispatch_experiment(event))
            elif event.module == Module.sap:
                await self.handle_sap_module_event(event)
        elif isinstance(event, StopModuleEvent):
            if event.module == Module.experiment_dispatcher:
                self._run_in_background(self._stop_experiment(event))
            elif event.module == Module.sap:
                await self.handle_sap_module_event(event)
        elif isinstance(event, GenerateNetworkLoadEvent):
            await self.enrich_network_load_event(event)
        elif isinstance(event, WatchDeviceEvent) and event.src_device_type in PASSIVE_DEVICE_TYPES:
            if event.src_device_type == DeviceType.benchmark_client:
                await self.ensure_required_metrics(event)
            await self.watch_listener.watch_device(event)
            return event
        elif isinstance(event, StopWatchEvent) and event.src_device_type in PASSIVE_DEVICE_TYPES:
            await self.watch_listener.cancel_watch(event.src_device_type, event.src_device_name)
            return event
        elif isinstance(event, SshEvent):
            ssh = await self.distributed_endpoint_generator.generate_ssh(event)
            r = Connection(
                host=ssh.ssh_host,
                user=ssh.ssh_user,
                port=ssh.ssh_port,
                connect_kwargs=dict(
                    key_filename=[
                        os.path.join(self.distributed_endpoint_generator.home_path, 'ecdsa')
                    ]
                ),
            ).run(ssh.command, hide=True)
            await publish_text_on_chat(sender=str(ssh), text=f'{r.command} outputs {r.stdout} {r.stderr}')
            return event
        elif isinstance(event, GpuLoadEvent):
            await self.handle_gpu_load(event)
            return event
        if (
                hasattr(event, 'src_device_type')
                and hasattr(event, 'src_device_name')
                and hasattr(event, 'action')
        ):
            try:
                device_config = await self.distributed_endpoint_generator.get_dist_component_info(
                    event.src_device_type, event.src_device_name
                )
                proxy_url = device_config.proxy_url
                endpoint = await self.distributed_endpoint_generator.generate_endpoint(
                    device_type=event.src_device_type,
                    device_name=event.src_device_name,
                    component_action=event.action,
                )
                await send_event_to_endpoint(event, endpoint, proxy_url)
            except Exception as e:
                await publish_text_on_chat(sender=str(event), text=e)
        return event

    async def handle_gpu_load(self, event: GpuLoadEvent) -> None:
        gpu_service = os.getenv("SEQAM_GPU_STRESSOR_SERVICE")
        if not gpu_service:
            await publish_text_on_chat(
                sender="gpu_load",
                error=500,
                text="SEQAM_GPU_STRESSOR_SERVICE not configured"
            )
            return

        payload = {
            "node_id": event.src_device_name,
            "rps": event.rps,
            "duration": event.duration,
            "warmup": event.warmup,
            "max_concurrent": event.max_concurrent,
        }

        try:
            res = await call_resource(
                method='post',
                url=f"{gpu_service}/load",
                payload=payload,
                proxy_url=None,
            )
            if res:
                await publish_text_on_chat(
                    sender="gpu_load",
                    text=f"GPU load started: {res}"
                )
            else:
                await publish_text_on_chat(
                    sender="gpu_load",
                    error=500,
                    text=str(res)
                )
        except Exception as e:
            await publish_text_on_chat(
                sender="gpu_load",
                error=500,
                text=str(e)
            )

    async def handle_sap_module_event(self, event: EdpEvent) -> None:
        sap_module_url = os.getenv("SEQAM_SAP_MODULE_URL")
        if not sap_module_url:
            await publish_text_on_chat(
                sender="sap module",
                error=500,
                text="SEQAM_SAP_MODULE_URL not configured"
            )
            return

        is_stop = isinstance(event, StopModuleEvent)

        payload = {
            "command": "disable" if is_stop else "enable"
        }

        try:
            res = await call_resource(
                method='post',
                url=f"{sap_module_url}/toggle",
                payload=payload,
                proxy_url=None,
            )
            if res:
                await publish_text_on_chat(
                    sender="sap module",
                    text=f"SAP module {'stop' if is_stop else 'started'}: {res}"
                )
            else:
                await publish_text_on_chat(
                    sender="SAP status",
                    error=500,
                    text=str(res)
                )
        except Exception as e:
            await publish_text_on_chat(
                sender="SAP module error",
                error=500,
                text=str(e)
            )

    async def ensure_required_metrics(self, event: WatchDeviceEvent) -> None:
        config = await self.distributed_endpoint_generator.get_config()
        distributed_event_managers = resolve_component_urls(config, event.action, event.metrics)
        messages: list[str] = []
        for name, (endpoint, proxy_url) in distributed_event_managers.items():
            response_json = await call_resource(
                method='get',
                url=endpoint,
                payload=None,
                proxy_url=proxy_url,
            )
            if response_json:
                existing_watch_dem = WatchDeviceEvent(**response_json)
                existing_metrics = set(
                    existing_watch_dem.metrics.split(TERM_SEPERATOR)
                ) if existing_watch_dem.metrics else set()
                if BENCHMARK_REQUIRED_METRICS.issubset(existing_metrics):
                    messages.append(
                        f'{name} is already watching {existing_metrics} every {existing_watch_dem.interval} milliseconds')
                else:
                    existing_metrics.update(BENCHMARK_REQUIRED_METRICS)
                    existing_watch_dem.metrics = TERM_SEPERATOR.join(existing_metrics)
                    await send_event_to_endpoint(existing_watch_dem, endpoint, proxy_url)
                    messages.append(
                        f'Watcher for {name} is updated to watch {existing_metrics} every {existing_watch_dem.interval} milliseconds'
                    )
            else:
                device_name, device_type = name.split('.')
                new_watch_dem = WatchDeviceEvent(
                    action=event.action,
                    src_device_type=DeviceType(device_type),
                    src_device_name=device_name,
                    interval=event.interval,
                    metrics=TERM_SEPERATOR.join(BENCHMARK_REQUIRED_METRICS),
                )
                await send_event_to_endpoint(new_watch_dem, endpoint, proxy_url)
                messages.append(
                    f'Start new watcher for {name} to watch {new_watch_dem.metrics} every {new_watch_dem.interval} milliseconds'
                )
        await publish_text_on_chat('event_service', ';\n'.join(messages))

    async def enrich_network_load_event(self, event: GenerateNetworkLoadEvent) -> GenerateNetworkLoadEvent:
        if event.dst_device_type:
            event.hidden_destination_host = await self.distributed_endpoint_generator.get_endpoint_host(
                event.dst_device_type, event.dst_device_name or ''
            )
        return event
