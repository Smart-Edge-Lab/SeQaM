import logging
import multiprocessing
import os
import sys
import time
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, List

import fastapi
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.openapi.docs import get_swagger_ui_html
from gunicorn.app.base import BaseApplication  # type: ignore
from pydantic import BaseModel
from starlette.responses import HTMLResponse, JSONResponse
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates
from starlette.websockets import WebSocket


ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, ROOT_PATH)

from edpapi_fh_dortmund_project_emulate.experiment.csv_export_service import export_experiment_to_csv
from seqam_data_fh_dortmund_project_emulate.health import HealthStatus
from ModuleManagement.Constants import CommonEventConstants
from edpapi_fh_dortmund_project_emulate.benchmark.latency_benchmarker import get_scores
from edpapi_fh_dortmund_project_emulate.communication.benchmark_listener import BenchmarkListener
from edpapi_fh_dortmund_project_emulate.communication.chat_listener import ChatListener, publish_on_chat
from edpapi_fh_dortmund_project_emulate.communication.experiment_listener import ExperimentListener
from edpapi_fh_dortmund_project_emulate.communication.watch_listener import WatchListener
from edpapi_fh_dortmund_project_emulate.benchmark.models import Score, BenchmarkScores, OverallSystemMetricsBenchmark, \
    PlacementMethod, RankedPlatform, PlacementMetadata
from seqam_data_fh_dortmund_project_emulate.config import DeviceConfig, ScenarioConfig, ExperimentConfig
from edpapi_fh_dortmund_project_emulate.event.endpoint_generator import DbDistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator, \
    FileDistributedEndpointGenerator
from edpapi_fh_dortmund_project_emulate.energy.mock_energy_service import MockEnergyService
from edpapi_fh_dortmund_project_emulate.benchmark.benchmark_service import BenchmarkService
from seqam_data_fh_dortmund_project_emulate.benchmark import Benchmark
from seqam_data_fh_dortmund_project_emulate import sec_to_ms
from edpapi_fh_dortmund_project_emulate.five_g_modem.teltonika import TeltonikaModemResponse
from edpapi_fh_dortmund_project_emulate.five_g_modem.teltonika.modem_service import TeltonikaModemService
from edpapi_fh_dortmund_project_emulate.energy.energy_service import EnergyService
from edpapi_fh_dortmund_project_emulate.energy.energy_spy import EnergySpy
from seqam_data_fh_dortmund_project_emulate.energy import EnergyData, KeyEnergyConsumptionValues
from edpapi_fh_dortmund_project_emulate.five_g_modem import ModemStatus
from edpapi_fh_dortmund_project_emulate.five_g_modem.five_g_modem_service import FiveGModemService
from edpapi_fh_dortmund_project_emulate.experiment import NetDirection
from edpapi_fh_dortmund_project_emulate.experiment.plot_service import plot_experiment, plot_energy_experiment
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeRtt, ParsedUeStatus
from seqam_5g_spy_fh_dortmund_project_emulate.ue_rtt_service import UeRttService
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_spy import FiveGSpy
from seqam_5g_spy_fh_dortmund_project_emulate.ue_status_service import UeStatusService
from seqam_mqtt_spy_fh_dortmund_project_emulate.mqtt_spy import MqttSpy
from seqam_mqtt_spy_fh_dortmund_project_emulate.mqtt_service import MqttService
from seqam_wifi_spy_fh_dortmund_project_emulate.wifi_service import WiFiService
from seqam_wifi_spy_fh_dortmund_project_emulate.wifi_spy import WiFiSpy
from ModuleManagement.DataModels.event import WatchDeviceEvent, DeviceType, Event, Source, StartModuleEvent
from edpapi_fh_dortmund_project_emulate.application.ApplicationService import ApplicationService
from edpapi_fh_dortmund_project_emulate.application.ApplicationServiceSignoz import ApplicationServiceSignoz
from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from edpapi_fh_dortmund_project_emulate.communication.intercomponent_communication_service import (
    IntercomponentCommunicationService
)
from edpapi_fh_dortmund_project_emulate.communication.message import Message
from edpapi_fh_dortmund_project_emulate.event.event_service import EventService
from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics
from edpapi_fh_dortmund_project_emulate.experiment.experiment_service import ExperimentService
from edpapi_fh_dortmund_project_emulate.experiment.experiment_service_signoz import ExperimentServiceSignoz
from edpapi_fh_dortmund_project_emulate.metric.net_spy_service import NetSpyService
from edpapi_fh_dortmund_project_emulate.metric.router_emulator import EmulatedInterfaceConfig
from edpapi_fh_dortmund_project_emulate.watch.watch_service import WatchService
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello
from seqam_data_fh_dortmund_project_emulate.cpu import Cpu
from edpapi_fh_dortmund_project_emulate.metric.MetricService import MetricService
from edpapi_fh_dortmund_project_emulate.metric.metric_service_own import MetricServiceOwn
from edpapi_fh_dortmund_project_emulate.metric.Ram import Ram
from edpapi_fh_dortmund_project_emulate.migration import migrator
from edpapi_fh_dortmund_project_emulate.metric.router_service import RouterService
from edpapi_fh_dortmund_project_emulate.metric.router import RouterMetrics
from seqam_data_fh_dortmund_project_emulate.metric.router import RouterLoad
from edpapi_fh_dortmund_project_emulate.metric.router_service_snmp import RouterServiceSnmp
from edpapi_fh_dortmund_project_emulate.server.ServerService import DeviceService
from edpapi_fh_dortmund_project_emulate.server.server_service_own import DeviceServiceOwn
from edpapi_fh_dortmund_project_emulate.span.Span import StatisticsMeasure
from seqam_data_fh_dortmund_project_emulate.span import SpanStatistics, Span
from edpapi_fh_dortmund_project_emulate.span.SpanService import SpanService
from edpapi_fh_dortmund_project_emulate.span.KafkaSpanService import KafkaSpanService
from edpapi_fh_dortmund_project_emulate.span.SpanServiceSignoz import SpanServiceSignoz
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState
from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyMetrics
from seqam_data_fh_dortmund_project_emulate import constants
from edpapi_fh_dortmund_project_emulate.benchmark.models import (
    PlacementRequest,
    PlacementResponse, WifiValue, FiveGValue, WifiNicMetric, FiveGNicMetric, NetworkLatency, NetworkMetricMetadata,
    NetworkMetricPayload, NetworkMetricsResponse, NicMetric
)


logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

db_service = DbService()

static_root_absolute = os.getenv('SEQAM_HTTP_STATIC_ROOT')

if not static_root_absolute:
    current_file = Path(__file__)
    current_file_dir = current_file.parent
    static_root_absolute = str(current_file_dir / "static")


app = FastAPI(
    title='EDPAPI',
    version=os.environ['VERSION'],
    docs_url=None,
    redoc_url=None,
    default_response_class=fastapi.responses.ORJSONResponse,
)

if __name__ == "__main__":
    if not migrator.migrate(db_service):
        sys.exit(1)
    print(f'Current working directory: {os.getcwd()}')
    print(f'Static directory: {static_root_absolute}')
    print(f'Environment vars: {os.environ}')

    app.mount("/static", StaticFiles(directory=static_root_absolute), name="static")
    templates = Jinja2Templates(directory=static_root_absolute)

    cache_service = CacheServiceFactory.get('general', BaseModel)
    application_service: ApplicationService = ApplicationServiceSignoz(db_service)

    span_service: SpanService = (
        KafkaSpanService(db_service)
        if os.getenv("SPAN_SERVICE_TYPE", "signoz") == "kafka"
        else SpanServiceSignoz(db_service)
    )
        
    metric_service: MetricService = MetricServiceOwn(db_service)
    device_service: DeviceService = DeviceServiceOwn(db_service)
    distributed_endpoint_generator: DistributedEndpointGenerator = DbDistributedEndpointGenerator()
    router_service: RouterService = RouterServiceSnmp(metric_service, distributed_endpoint_generator, db_service)
    ue_status_service = UeStatusService(db_service)
    ue_rtt_service = UeRttService(db_service)
    wifi_service = WiFiService(db_service)
    five_g_spy = FiveGSpy(ue_status_service, ue_rtt_service, distributed_endpoint_generator)
    wifi_spy = WiFiSpy(wifi_service)
    mqtt_spy = MqttSpy(db_service)
    mqtt_service = MqttService(db_service)
    net_spy_service: NetSpyService = NetSpyService(db_service)
    energy_spy = EnergySpy()
    experiment_service: ExperimentService = ExperimentServiceSignoz(
        span_service, db_service, metric_service, router_service, net_spy_service,
        ue_status_service, ue_rtt_service, wifi_service, mqtt_service,
    )
    benchmark_service = BenchmarkService(metric_service, distributed_endpoint_generator)
    benchmark_listener = BenchmarkListener(benchmark_service, distributed_endpoint_generator, db_service)
    experiment_listener = ExperimentListener()
    watch_service: WatchService = WatchService(router_service, distributed_endpoint_generator, five_g_spy, wifi_spy, benchmark_listener, mqtt_spy)
    watch_listener = WatchListener(watch_service)
    event_service: EventService = EventService(
        distributed_endpoint_generator, watch_listener, experiment_service,
        experiment_listener, span_service
    )
    experiment_listener.set_event_service(event_service)
    chat_listener = ChatListener(event_service)
    intercomponent_service = IntercomponentCommunicationService(
        net_spy_service, chat_listener, benchmark_listener, experiment_listener, distributed_endpoint_generator
    )


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html() -> HTMLResponse:
    return get_swagger_ui_html(
        openapi_url=app.openapi_url or '',
        title=app.title + " - Open API",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/docs/js/swagger-ui-bundle.js",
        swagger_css_url="/static/docs/css/swagger-ui.css",
    )


@app.get(CommonEventConstants.HEALTH_ROUTE)
def get_health() -> HealthStatus:
    return HealthStatus(version=os.environ['VERSION'])


@app.get("/apps")
def get_apps() -> list[str]:
    return application_service.get_apps()


@app.get('/devices')
def get_all_devices() -> list[str]:
    return device_service.get_devices()


@app.get('/servers', deprecated=True)
def get_all_servers() -> list[str]:
    return device_service.get_devices()


@app.get('/apps/{app_name}/servers', deprecated=True)
def get_servers(app_name: str) -> list[str]:
    return device_service.get_devices(app_name)


@app.get('/apps/{app_name}/spans')
def get_span_names(
    app_name: str,
    length: int | None = None,
    start_time: int | None = None,
    duration: int | None = None,
) -> list[str]:
    return span_service.get_span_names(
        app_name=app_name,
        limit=length,
        start_time=start_time,
        duration=duration,
    )


@app.post('/spans')
def save_span(span: Span) -> Span:
    start_time = time.time()
    span_service.save_span(span)
    logger.info(f"POST /spans processed in {time.time() - start_time:.4f}s")
    return span


@app.get('/apps/{app_name}/spans/{span_name}')
def get_spans(
    app_name: str,
    span_name: str,
    length: int | None = None,
    start_time: int | None = None,
    duration: int | None = None,
) -> list[Span]:
    return span_service.get_spans(
        app_name=app_name,
        span_name=span_name,
        limit=length,
        start_time=start_time,
        duration=duration,
    )


@app.get('/apps/{app_name}/spans/{trace_id}/{span_id}/children')
def get_child_spans(
    app_name: str,
    trace_id: str,
    span_id: str,
) -> list[Span]:
    return span_service.get_child_spans(app_name, trace_id, span_id)


@app.get('/experiments')
def get_experiments() -> list[str]:
    return experiment_service.get_experiments()


@app.get('/experiments/{name}')
def get_experiment_by_name(name: str) -> list[Span]:
    return experiment_service.get_experiment_by_name(name)


PLOT_CONTENT_TYPE = "image/png"


@app.get(
    '/experiment-plots/{exp_name}/apps/{app_name}',
    response_class=Response,
    responses={
        200: {
            "content": {PLOT_CONTENT_TYPE: {}},
            "description": "PNG experiment plot"
        }
    }
)
async def plot_experiment_statistics_for_app(
    exp_name: str,
    app_name: str = "demo-dnn-partitioning",
    cpu_device: str = "app-server.server",
    net_device: str = "app-server.server",
    nic: str = 'ens18',
    net_direction: NetDirection = NetDirection.sent,
    span_name: str = 'e2e-latency',
    latency_log: bool = False,
    jitter_window: int = 5,
    statistics_measure: StatisticsMeasure = StatisticsMeasure.mean,
) -> Response:
    data = experiment_service.get_experiment_statistics_for_app(
        exp_name=exp_name,
        app_name=app_name,
        extra_statistics=True,
        raw_data=True,
        include=['metrics'],
    )
    buf = plot_experiment(
        data=data,
        caption=exp_name,
        cpu_device=cpu_device,
        net_device=net_device,
        nic=nic,
        net_direction=net_direction,
        span_name=span_name,
        latency_log=latency_log,
        jitter_window=jitter_window,
        statistics_measure=statistics_measure,
    )
    return Response(content=buf, media_type=PLOT_CONTENT_TYPE)


@app.get(
    '/observation-plots/apps/{app_name}',
    response_class=Response,
    responses={
        200: {
            "content": {PLOT_CONTENT_TYPE: {}},
            "description": "PNG experiment plot"
        }
    }
)
async def plot_observations_for_app(
    app_name: str = "demo-dnn-partitioning",
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    cpu_device: str = "app-server.server",
    net_device: str = "app-server.server",
    nic: str = 'ens18',
    net_direction: NetDirection = NetDirection.sent,
    span_name: str = 'e2e-latency',
    latency_log: bool = False,
    jitter_window: int = 5,
    statistics_measure: StatisticsMeasure = StatisticsMeasure.mean,
) -> Response:
    data = get_observations_for_app(
        app_name=app_name,
        from_time=from_time,
        to_time=to_time,
        extra_statistics=True,
        raw_data=True,
        include='metrics',
    )
    head_experiment_segment = data[0]
    buf = plot_experiment(
        data=data,
        caption=f'{app_name}\nfrom {head_experiment_segment.start_time_human_readable} to {head_experiment_segment.end_time_human_readable}',
        cpu_device=cpu_device,
        net_device=net_device,
        nic=nic,
        net_direction=net_direction,
        span_name=span_name,
        latency_log=latency_log,
        jitter_window=jitter_window,
        statistics_measure=statistics_measure,
    )
    return Response(content=buf, media_type=PLOT_CONTENT_TYPE)


@app.get('/experiments/{exp_name}/apps/{app_name}', response_model_exclude_none=True)
async def get_experiment_statistics_for_app(
    exp_name: str,
    app_name: str,
    extra_statistics: bool = False,
    raw_data: bool = False,
    all: bool = False,
    nanos: bool = False,
    include: str = '',
    minimal_segment_duration: float = 1000.0,
) -> list[ExperimentStatistics] | list[SpanStatistics]:
    if all:
        exp_details = experiment_service.get_experiment_by_name(exp_name)
        start_time = min([e.timestamp for e in exp_details])
        end_time = max([e.timestamp + e.duration for e in exp_details])
        duration = end_time - start_time
        return span_service.get_span_statistics(
            app_name=app_name,
            start_time=start_time,
            duration=duration,
            extra_statistics=extra_statistics,
            raw_data=raw_data,
            nanos=nanos,
        )
    return experiment_service.get_experiment_statistics_for_app(
        exp_name=exp_name,
        app_name=app_name,
        extra_statistics=extra_statistics,
        raw_data=raw_data,
        nanos=nanos,
        include=include.split(constants.TERM_SEPERATOR),
        minimal_segment_duration=minimal_segment_duration,
    )


@app.get('/experiments/{exp_name}/apps/{app_name}/csv')
async def get_experiment_csv(
    exp_name: str,
    app_name: str,
    span_name: str = 'e2e-latency',
    minimal_segment_duration: float = 1000.0,
) -> Response:
    data: list[ExperimentStatistics] = experiment_service.get_experiment_statistics_for_app(
        exp_name=exp_name,
        app_name=app_name,
        extra_statistics=False,
        raw_data=True,
        nanos=False,
        include=['metrics', 'five_g_ue_status', 'span_statistics'],
        minimal_segment_duration=minimal_segment_duration,
    )

    csv_content = export_experiment_to_csv(
        data=data,
        span_name=span_name,
        minimal_segment_duration=minimal_segment_duration,
    )

    return Response(content=csv_content, media_type="text/csv")


@app.get('/observations/apps/{app_name}', response_model_exclude_none=True)
def get_observations_for_app(
    app_name: str,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
    extra_statistics: bool = False,
    raw_data: bool = False,
    nanos: bool = False,
    include: str = '',
) -> list[ExperimentStatistics]:
    if to_time:
        end_time = sec_to_ms(to_time.timestamp())
    else:
        end_time = sec_to_ms(time.time())
    if from_time:
        start_time = sec_to_ms(from_time.timestamp())
    else:
        start_time = end_time - sec_to_ms(60 * 15)
    return experiment_service.get_experiment_statistics_for_app(
        exp_name='',
        app_name=app_name,
        extra_statistics=extra_statistics,
        raw_data=raw_data,
        nanos=nanos,
        experiment_segments=[
          ExperimentStatistics(
              commands=[],
              indexes=[],
              start_time=start_time,
              end_time=end_time,
          )
        ],
        include=include.split(constants.TERM_SEPERATOR),
    )


@app.post('/metrics')
async def submit_host_state(system_state: SystemState, request: Request) -> SystemState:
    if system_state.host is None:
        host = request.client.host if request and request.client else 'unknown'
        system_state.host = await distributed_endpoint_generator.get_device_name_by_host(host)
    return await metric_service.submit_host_metrics(system_state)


@app.get('/metrics', response_model_exclude_none=True)
async def get_host_metrics(host: str | None = None, limit: int = 1) -> list[SystemState]:
    return await metric_service.get_host_metrics(host, limit)


@app.get('/overall-system-metrics-benchmark')
async def get_overall_system_metrics_benchmark() -> OverallSystemMetricsBenchmark:
    system_states = await get_host_metrics()
    return get_scores(system_states)


@app.get('/servers/{server_name}/metrics/cpu')
def get_cpu(server_name: str, duration: int = 500) -> Cpu:
    return metric_service.get_cpu(server_name, duration)


@app.get('/servers/{server_name}/metrics/cpu/series')
def get_cpu_time_series(server_name: str, start_time: int, end_time: int) -> list[Cpu]:
    return metric_service.get_cpu_series(server_name, start_time, end_time)


@app.get('/servers/{server_name}/metrics/ram')
def get_ram(server_name: str, duration: int = 500) -> Ram:
    return metric_service.get_ram(server_name, duration)


@app.get('/servers/{server_name}/metrics/ram/series')
def get_ram_time_series(server_name: str, start_time: int, end_time: int) -> list[Ram]:
    return metric_service.get_ram_series(server_name, start_time, end_time)


@app.get('/routers/{host}/metrics', response_model_exclude_none=True)
async def get_router_metrics(host: str, save_to_db: bool = False, from_cache: bool = False) -> RouterMetrics | None:
    return await router_service.get_router_metrics(host, save_to_db=save_to_db, from_cache=from_cache)


@app.get('/routers/{router_name}/load')
def get_router_load(
    router_name: str | None,
    nic: str | None = None,
    limit: int | None = 10,
    start_time: int | None = None,
    end_time: int | None = None,
) -> list[RouterLoad]:
    return router_service.get_router_load(
        router_name=router_name,
        nic=nic,
        limit=limit,
        start_time=start_time,
        end_time=end_time,
    )


@app.get('/routers/{router_name}/emulator-config')
def get_router_emulator_config(router_name: str) -> dict[str, EmulatedInterfaceConfig] | None:
    return router_service.get_router_emulator_config(router_name)


@app.put('/routers/{router_name}/emulator-config')
def update_router_emulator_config(
    router_name: str, emulator_config: dict[str, EmulatedInterfaceConfig]
) -> dict[str, EmulatedInterfaceConfig] | None:
    return router_service.update_router_emulator_config(router_name, emulator_config)


@app.get('/{device_type}s/watch/{name}')
async def get_watcher(device_type: DeviceType, name: str) -> WatchDeviceEvent | None:
    return await watch_listener.get_watcher(device_type, name)


@app.post('/watch')
async def watch_metrics(request: WatchDeviceEvent) -> WatchDeviceEvent:
    await watch_listener.watch_device(request)
    return request


@app.delete('/{device_type}s/watch/{name}')
async def stop_watching_metrics(device_type: DeviceType, name: str) -> WatchDeviceEvent | None:
    return await watch_listener.cancel_watch(device_type, name)


@app.get('/net-spy')
def get_net_spy_names() -> list[str]:
    return net_spy_service.get_spy_names()


@app.get('/net-spy/{name}')
async def get_net_spy_metrics(
    name: str | None = None,
    start_time: int | None = None,
    end_time: int | None = None,
    limit: int | None = 10,
    cached: bool = False,
) -> list[NetSpyMetrics]:
    if cached and name:
        metrics = await net_spy_service.get_cached(name)
        return [metrics] if metrics else []
    return net_spy_service.get(
        name=name,
        start_time=start_time,
        end_time=end_time,
        limit=limit
    )


@app.get("/energy/records")
def get_energy_records(
    device_name: str | None = None,
    start_time: int | None = None,
    end_time: int | None = None,
    limit: int = 100,
) -> list[KeyEnergyConsumptionValues]:
    return energy_spy.get(
        device_name=device_name,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )


@app.get("/", response_class=HTMLResponse)
async def get_frontend_page(request: Request):  # type: ignore
    return templates.TemplateResponse(
        request=request, name="index.html", context=dict(os.environ)
    )


@app.get("/specifications", response_class=HTMLResponse)
async def get_specificaions(request: Request):  # type: ignore
    return templates.TemplateResponse(
        request=request, name="specifications.html", context=dict(os.environ)
    )

@app.post("/console")
async def output_to_console(message: Message) -> None:
    await publish_on_chat(message)


@app.websocket("/console/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await intercomponent_service.accept(websocket)


@app.get("/config/ScenarioConfig.json")
async def get_config() -> ScenarioConfig:
    return await distributed_endpoint_generator.get_config()


@app.delete("/config/ScenarioConfig.json")
async def delete_config() -> bool:
    return await distributed_endpoint_generator.delete_config()


@app.get('/config/{source}/ExperimentConfig.json')
async def get_experiment_config(source: Source) -> ExperimentConfig:
    return await experiment_service.get_experiment_config(source)


@app.post('/config/ExperimentConfig.json')
async def update_experiment_config(config: ExperimentConfig) -> ExperimentConfig:
    config_ = await experiment_service.update_experiment_config(config)
    if config_.execute_immediately:
        await event_service.dispatch_experiment(StartModuleEvent(action='start_module', source=Source.cache))
    return config_


@app.post("/config/ScenarioConfig.json")
async def register_component(component_hello: Hello, request: Request) -> DeviceConfig:
    if not component_hello.component_host:
        component_hello.component_host = request.client.host if request.client else None
    return await distributed_endpoint_generator.register_component(component_hello)


@app.put("/cache/{key}")
async def put_value(key: str, value: dict[str, Any]) -> dict[str, Any]:
    await cache_service.set_json(key, value)
    return value


@app.get("/cache/{key}")
async def get_value(key: str) -> dict[str, Any] | None:
    return await cache_service.get_json(key)  # type: ignore


@app.delete("/cache/{key}")
async def delete_value(key: str) -> bool:
    return await cache_service.delete(key)


@app.post("/event")
async def post_event(event_json: dict[str, Any]) -> Event:
    return await event_service.post_event(event_json)


@app.get("/ue_status/{ue_name}")
def get_ue_status(
    ue_name: str,
    start_time: int | None = None,
    end_time: int | None = None,
    limit: int | None = None,
) -> list[ParsedUeStatus]:
    return ue_status_service.get_ue_status(
        ue_name=ue_name,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )


@app.get("/ue_rtt/{ue_name}")
def get_ue_rtt(
    ue_name: str,
    start_time: int | None = None,
    end_time: int | None = None,
    limit: int | None = None,
) -> list[ParsedUeRtt]:
    return ue_rtt_service.get_ue_rtt(
        ue_name=ue_name,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )


@app.get('/key-energy-consumption-values', response_model_exclude_none=True)
async def get_key_energy_consumption_values(mock: bool = False) -> KeyEnergyConsumptionValues:
    energy_data = await get_energy(mock)
    values = KeyEnergyConsumptionValues.from_sensor_values(energy_data.sensor_values)
    if not values:
        raise HTTPException(status_code=500, detail="Could not extract key energy values")
    return values


@app.get('/energy', response_model_exclude_none=True)
async def get_energy(mock: bool = False) -> EnergyData:
    energy_data = await (
        MockEnergyService.get_energy_data()
        if mock else
        EnergyService.get_energy_data()
    )
    if not energy_data:
        raise HTTPException(status_code=503, detail="Energy data service is unavailable or failed to fetch data.")
    return energy_data

@app.get(
    '/experiment-energy-plots/{exp_name}/apps/{app_name}',
    response_class=Response,
    responses={
        200: {
            "content": {PLOT_CONTENT_TYPE: {}},
            "description": "PNG CPU & Energy plot"
        }
    }
)
def plot_experiment_energy_for_app(
    exp_name: str,
    app_name: str = "experiment_dispatcher_fh_dortmund_project_emulate", # default app name
    cpu_device: str = "energy_consumer.server",  # default energy consumer host
) -> Response:
    # fetch the ExperimentStatistics objects
    data = experiment_service.get_experiment_statistics_for_app(
        exp_name=exp_name,
        app_name=app_name,
        extra_statistics=True,
        raw_data=True,
        include= [ "metrics", "energy_consumption" ]
    )
    # call a new plotter
    buf = plot_energy_experiment(data=data, caption=f"{exp_name} Energy Consumption Metrics vs. CPU Usage", cpu_device=cpu_device)
    return Response(content=buf, media_type=PLOT_CONTENT_TYPE)


@app.get('/5g-modems')
async def get_5g_modems(event: WatchDeviceEvent) -> ParsedUeStatus:
    fetcher = five_g_spy.get_fetcher(event)
    return await fetcher.fetch_status(event)


@app.get('/5g-modems/teltonika')
async def get_5g_modems_teltonia() -> TeltonikaModemResponse:
    return await TeltonikaModemService.get_modem_status()


@app.post('/benchmarks')
async def save_benchmarks(benchmarks: list[Benchmark], request: Request) -> list[Benchmark]:
    await benchmark_service.save_benchmarks(benchmarks, request.client.host if request.client else None)
    return benchmarks


@app.get('/benchmarks')
async def get_benchmarks() -> list[Benchmark]:
    return await benchmark_service.get_benchmarks_for_all_client_hosts()


@app.get('/benchmark-clients')
async def get_clients() -> list[str]:
    return await benchmark_service.get_client_hosts()


@app.get('/benchmarks/{client_host}')
async def get_benchmarks_for_client(client_host: str) -> list[Benchmark]:
    return await benchmark_service.get_benchmarks_for_client_host(client_host)


@app.get('/optimal-worker-node/{client_host}')
async def get_optimal_worker_node(
    client_host: str,
    network_weight: float = 1.0,
    compute_weight: float = 1.0,
    energy_weight: float = 0.0,
    co2_weight: float = 1.0,
    cpu_load_weight: float = 1.0,
    cpu_pressure_weight: float = 1.0,
) -> str:
    return await benchmark_service.get_optimal_worker_node(
        client_host=client_host,
        network_weight=network_weight,
        compute_weight=compute_weight,
        energy_weight=energy_weight,
        co2_weight=co2_weight,
        cpu_load_weight=cpu_load_weight,
        cpu_pressure_weight=cpu_pressure_weight,
    )


@app.get('/benchmark-client-names')
async def get_benchmark_client_names() -> list[str]:
    return await benchmark_listener.get_benchmark_client_names()


@app.get('/service-probabilities')
async def get_service_probabilities(
    service_name: str,
    network_weight: float = 1.0,
    compute_weight: float = 1.0,
    energy_weight: float = 0.0,
    co2_weight: float = 1.0,
    cpu_load_weight: float = 1.0,
    cpu_pressure_weight: float = 1.0,
    benchmarking_cpu_ops: int = 100,
    benchmarking_data_size: int = 1000,
) -> BenchmarkScores:
    return await benchmark_listener.request_benchmarks(
        service_name=service_name,
        network_weight=network_weight,
        compute_weight=compute_weight,
        energy_weight=energy_weight,
        co2_weight=co2_weight,
        cpu_load_weight=cpu_load_weight,
        cpu_pressure_weight=cpu_pressure_weight,
        benchmarking_cpu_ops=benchmarking_cpu_ops,
        benchmarking_data_size=benchmarking_data_size,
    )

@app.post("/api/v1/placement")
async def placement(request: PlacementRequest) -> PlacementResponse:
    timestamp = datetime.now()
    requested_platform_ids = {
        p.platform_id for p in request.platform_data.available_platforms
    }

    if request.method == PlacementMethod.WEIGHTED:
        return await benchmark_listener.request_cluster_placement(
            workload_id=request.workload_id,
            requested_platform_ids=requested_platform_ids,
            optimization_criteria=request.optimization_criteria,
            service_name="x",
            network_weight=1.0,
            compute_weight=1.0,
            energy_weight=0.0,
            co2_weight=1.0,
            cpu_load_weight=1.0,
            cpu_pressure_weight=1.0,
            benchmarking_cpu_ops=100,
            benchmarking_data_size=1000,
        )
    elif request.method == PlacementMethod.LATENCY:
        start = time.time()
        ranked_platforms = [
            RankedPlatform(
                platform_id=s.cluster_id,
                confidence_score=s.score
            ) for s in (await get_overall_system_metrics_benchmark()).cluster_scores
        ]
        return PlacementResponse(
            success=True,
            request_id=f"req_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}",
            timestamp=timestamp,
            workload_id=request.workload_id,
            ranked_platforms=ranked_platforms,
            metadata=PlacementMetadata(
                processing_time_ms=int((time.time() - start) * 1000),
                optimization_criteria=request.optimization_criteria,
                returned_platforms=len(ranked_platforms)
            ),
            error=None
        )
    raise HTTPException(400, "Unsupported method")


@app.get('/score')
async def get_score(
    service_name: str,
    network_weight: float = 1.0,
    compute_weight: float = 1.0,
    energy_weight: float = 0.0,
    co2_weight: float = 1.0,
    cpu_load_weight: float = 1.0,
    cpu_pressure_weight: float = 1.0,
    benchmarking_cpu_ops: int = 100,
    benchmarking_data_size: int = 1000,
) -> dict[str, Score]:
    return (await benchmark_listener.request_benchmarks(
        service_name=service_name,
        network_weight=network_weight,
        compute_weight=compute_weight,
        energy_weight=energy_weight,
        co2_weight=co2_weight,
        cpu_load_weight=cpu_load_weight,
        cpu_pressure_weight=cpu_pressure_weight,
        benchmarking_cpu_ops=benchmarking_cpu_ops,
        benchmarking_data_size=benchmarking_data_size,
    )).scores

@app.get("/network-metrics", response_model=NetworkMetricsResponse)
async def get_network_metrics(
        wifi_device_name: str = "",
        five_g_device_name: Optional[str] = None,
        window_size: int = 1
) -> NetworkMetricsResponse:
    nic_metrics: List[NicMetric] = []
    # ================= WIFI =================
    wifi_name_for_service: Optional[str] = wifi_device_name or None
    wifi_metrics_list = wifi_service.get_wifi_metrics(
        wifi_name_for_service, None, None, window_size
    )

    interface_map: dict[str, WifiNicMetric] = {}
    for wifi_metric in wifi_metrics_list:
        if wifi_metric.ts is None:
            continue
        timestamp = int(wifi_metric.ts * 1000)
        for interface in getattr(wifi_metric, "wifi", []):

            iface_name = interface.iface
            if iface_name not in interface_map:
                interface_map[iface_name] = WifiNicMetric(
                    nic_id=iface_name,
                    values=[]
                )
            rssi_value: Optional[int] = None
            if (
                not getattr(interface, "error", True)
                and getattr(interface, "connected", False)
                and getattr(interface, "rssi_dbm", None) is not None
            ):
                rssi_value = interface.rssi_dbm

            interface_map[iface_name].values.append(
                WifiValue(
                    ts=timestamp,
                    rssi=rssi_value
                )
            )

    nic_metrics.extend(interface_map.values())

    # ================= 5G =================
    if five_g_device_name:
        five_g_metrics = ue_status_service.get_ue_status(
            five_g_device_name, None, None, window_size
        ) or []
        five_g_values: List[FiveGValue] = []
        for metric in five_g_metrics:
            if metric.request_started_at is None:
                continue

            five_g_values.append(
                FiveGValue(
                    ts=int(metric.request_started_at * 1000),
                    rsrp=metric.RSRP,
                    rsrq=metric.RSRQ,
                    snr=metric.SNR
                )
            )

        if five_g_values:
            nic_metrics.append(
                FiveGNicMetric(
                    nic_id="5G",
                    values=five_g_values
                )
            )

    # ================= Network Latency =================
    benchmarks = await benchmark_service.get_benchmarks_for_all_client_hosts() or []
    network_latency_series: List[NetworkLatency] = []
    network_benchmark_data_sent: Optional[int] = None
    for benchmark in benchmarks:
        if network_benchmark_data_sent is None:
            network_benchmark_data_sent = getattr(benchmark, "requested_benchmark_data_size", None)

        ts_ms = int(getattr(benchmark, "timestamp", 0) * 1000)
        network_latency_series.append(
            NetworkLatency(
                ts=ts_ms,
                network_time_sec=getattr(benchmark, "network_time", 0.0),
                worker_node_host=getattr(benchmark, "worker_node_host", ""),
                client_host=getattr(benchmark, "client_host", ""),
                client_name=getattr(benchmark, "client_name", "")
            )
        )

    network_latency_series.sort(key=lambda x: x.ts)
    return NetworkMetricsResponse(
        metadata=NetworkMetricMetadata(
            window_samples=window_size,
            benchmark_data_sent_b=network_benchmark_data_sent
        ),
        payload=NetworkMetricPayload(
            nic_metrics=nic_metrics,
            network_latency=network_latency_series
        )
    )


@app.exception_handler(500)
async def internal_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    error_msg = traceback.format_exc()
    return JSONResponse(status_code=422, content=jsonable_encoder(
        {
            "code": 422,
            "msg": str(exc),
            "detail": error_msg.splitlines(),
        }
    ))


class StandaloneApplication(BaseApplication):  # type: ignore
    def __init__(self, app: FastAPI, options: dict[str, Any] | None = None) -> None:
        self.options = options or {}
        self.application = app
        super().__init__()

    def load_config(self) -> None:
        config = {
            key: value
            for key, value in self.options.items()
            if key in self.cfg.settings and value is not None
        }
        for key, value in config.items():
            self.cfg.set(key.lower(), value)

    def load(self) -> FastAPI:
        return self.application


@app.on_event("startup")
async def startup() -> None:
    """Start the RabbitMQ consumer as a background task."""
    if os.getenv("SKIP_MQ_LISTENERS", '').lower() == 'true':
        return
    await experiment_service.setup()
    await span_service.setup()
    fdeg = FileDistributedEndpointGenerator()
    routers = await fdeg.populate_routers()
    distributed_endpoint_generator.set_routers(routers)
    
    file_config = await fdeg.get_config()
    five_g_ues = file_config.distributed.get(DeviceType.five_g_ue, [])
    distributed_endpoint_generator.set_five_g_ues(five_g_ues)
    
    intercomponent_service.start_rabbitmq_consumers()
    watch_listener.run()


if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 8000))
    # Calculate the number of workers
    # Rule of thumb: (2 * number_of_cpu_cores) + 1
    workers = (multiprocessing.cpu_count() * 2) + 1

    logger.info(f"Starting SeQaM API with {workers} workers")

    # Gunicorn configuration options
    options = {
        "bind": f"0.0.0.0:{port}",
        "workers": workers,
        "worker_class": "uvicorn.workers.UvicornWorker",
    }

    StandaloneApplication(app, options).run()
