import asyncio
import logging
import time
from asyncio import Task

from ModuleManagement.DataModels.event import WatchDeviceEvent, DeviceType
from edpapi_fh_dortmund_project_emulate.communication.benchmark_listener import BenchmarkListener
from edpapi_fh_dortmund_project_emulate.communication.chat_listener import publish_text_on_chat
from edpapi_fh_dortmund_project_emulate.energy.energy_spy import EnergySpy
from edpapi_fh_dortmund_project_emulate.metric.router_service import RouterService
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_spy import FiveGSpy
from seqam_mqtt_spy_fh_dortmund_project_emulate.mqtt_spy import MqttSpy
from seqam_wifi_spy_fh_dortmund_project_emulate.wifi_spy import WiFiSpy
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker
from seqam_data_fh_dortmund_project_emulate.constants import TERM_SEPERATOR

logger = logging.getLogger(__name__)


def format_watch_key(src_device_type: DeviceType, src_device_name: str) -> str:
    return f'{src_device_type}_{src_device_name}'


def format_watch_key_by_event(watch_device_event: WatchDeviceEvent) -> str:
    return format_watch_key(watch_device_event.src_device_type, watch_device_event.src_device_name)


class WatchService(BackgroundAsyncWorker):
    def __init__(
        self,
        router_service: RouterService,
        distributed_endpoint_generator: DistributedEndpointGenerator,
        five_g_spy: FiveGSpy,
        wifi_spy: WiFiSpy,
        benchmark_listener: BenchmarkListener,
        mqtt_spy: MqttSpy,
    ):
        self.five_g_spy = five_g_spy
        self.wifi_spy = wifi_spy
        self._router_service = router_service
        self._tasks: dict[str, Task[None]] = {}
        self.distributed_endpoint_generator = distributed_endpoint_generator
        self.energy_spy = EnergySpy()
        self.benchmark_listener = benchmark_listener
        self.mqtt_spy = mqtt_spy

    async def take_sample(self, watch_device_event: WatchDeviceEvent) -> None:
        logger.debug(f'Take sample for {watch_device_event}')
        try:
            if watch_device_event.src_device_type == DeviceType.router:
                await self._router_service.get_router_metrics(
                    watch_device_event.src_device_name, save_to_db=True, from_cache=False
                )
            elif watch_device_event.src_device_type == DeviceType.five_g_ue:
                self._run_in_background(self.five_g_spy.spy_5g_ue(watch_device_event))
            elif watch_device_event.src_device_type == DeviceType.wifi_ue:
                self._run_in_background(self.wifi_spy.spy_wifi(watch_device_event))
            elif watch_device_event.src_device_type == DeviceType.mqtt_broker:
                self._run_in_background(self.mqtt_spy.spy_mqtt(watch_device_event, watch_device_event.src_device_name))
            elif watch_device_event.src_device_type == DeviceType.energy_meter:
                self._run_in_background(
                    self.energy_spy.spy_key_energy_consumption_values(watch_device_event)
                )
            elif watch_device_event.src_device_type == DeviceType.benchmark_client:
                self._run_in_background(
                    self.benchmark_listener.request_benchmarks(
                        service_name=watch_device_event.benchmarking_service_name,
                        network_weight=watch_device_event.benchmarking_network_weight,
                        compute_weight=watch_device_event.benchmarking_compute_weight,
                        energy_weight=watch_device_event.benchmarking_energy_weight,
                        co2_weight=watch_device_event.benchmarking_co2_weight,
                        cpu_load_weight=watch_device_event.benchmarking_cpu_load_weight,
                        cpu_pressure_weight=watch_device_event.benchmarking_cpu_pressure_weight,
                        benchmarking_cpu_ops=watch_device_event.benchmarking_cpu_ops,
                        benchmarking_data_size=watch_device_event.benchmarking_data_size,
                        component_names=watch_device_event.src_device_name.split(TERM_SEPERATOR),
                    )
                )
        except Exception as e:
            logger.error(
                f'Cannot get sample for {watch_device_event.src_device_name}.'
                f'{watch_device_event.src_device_type}: {e.__class__} {e}'
            )

    def cancel_watch(self, src_device_type: DeviceType, src_device_name: str) -> bool:
        task_key = format_watch_key(src_device_type, src_device_name)
        maybe_task = self._tasks.pop(task_key, None)
        if maybe_task:
            logger.info(f'Watcher {task_key} is cancelled.')
            maybe_task.cancel()
            return True
        logger.error(f'Watcher {task_key} not found.')
        return False

    async def watch_device(self, init_watch_device_event: WatchDeviceEvent) -> Task[None]:
        logger.info(f'Watch device for {init_watch_device_event}')
        task_key = format_watch_key_by_event(init_watch_device_event)
        task = asyncio.create_task(self._watch_device(init_watch_device_event))
        self._tasks[task_key] = task
        return task

    async def _watch_device(self, init_watch_device_event: WatchDeviceEvent) -> None:
        if init_watch_device_event.src_device_type in (DeviceType.ue, DeviceType.server):
            return None  # TODO: implement watching of other device types
        await publish_text_on_chat('watch_service', f'I am watching {init_watch_device_event}')
        while True:
            time_before_sampling = time.time()
            await self.take_sample(init_watch_device_event)
            time_after_sampling = time.time()
            await asyncio.sleep(
                max(
                    init_watch_device_event.interval / 1000.0 -
                    (time_after_sampling - time_before_sampling),
                    0.0
                )
            )
