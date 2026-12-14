import asyncio
import logging
import os
import shlex
import sys
import time
import uvicorn
from fastapi import FastAPI
from asyncio import Future
from concurrent.futures import ProcessPoolExecutor


ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
sys.path.insert(0, ROOT_PATH)

from seqam_data_fh_dortmund_project_emulate.health import HealthStatus
from NetworkModules.EventManager.Networking.Implementer.NetworkImplementer import invoke_network_bandwidth
from stress_network import invoke_network_load
from ModuleManagement.Constants import DistrNetworkEventConstants
from ModuleManagement.os_utils import run_os_process, kill_all_processes
from ModuleManagement.DataModels.event import GenerateNetworkLoadEvent, ChangeBandwidthEvent, EventFactory, \
    DeviceEvent, StopNetworkLoadEvent
from seqam_component_vocabulary_fh_dortmund_project_emulate.component_registrator_service import \
    RegistratorService, DEVICE_NAME, DEVICE_TYPE
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import ComponentType
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import process_command
from seqam_data_fh_dortmund_project_emulate.config import ExperimentConfig


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


app = FastAPI()
executor = ProcessPoolExecutor()
experiment_tasks: set[Future] = set()


@app.get(DistrNetworkEventConstants.HEALTH_ROUTE)
def get_health() -> HealthStatus:
    return HealthStatus(version=os.getenv('VERSION', 'unknown'))

@app.post(DistrNetworkEventConstants.BANDWIDTH_ROUTE)
async def handler_bandwidth_related_events(event: ChangeBandwidthEvent) -> ChangeBandwidthEvent:
    logger.info(event)
    await asyncio.to_thread(invoke_network_bandwidth, event)
    return event

@app.post(DistrNetworkEventConstants.NETWORK_LOAD_ROUTE)
async def handler_network_load_related_events(event: GenerateNetworkLoadEvent) -> list[str]:
    logger.info(event)
    return await asyncio.to_thread(invoke_network_load, event)


@app.post(DistrNetworkEventConstants.STOP_NETWORK_LOAD_ROUTE)
async def handler_stop_network_load_event(event: StopNetworkLoadEvent) -> StopNetworkLoadEvent:
    kill_all_processes()
    return event


@app.post(DistrNetworkEventConstants.EXPERIMENT_ROUTE)
async def run_experiment(config: ExperimentConfig) -> dict[str, str]:
    # Cancel any previously running experiment tasks
    for task in experiment_tasks:
        task.cancel()
    experiment_tasks.clear()
    loop = asyncio.get_running_loop()
    task = loop.run_in_executor(executor, _run_experiment, config)
    experiment_tasks.add(task)
    task.add_done_callback(experiment_tasks.discard)
    return {"status": "experiment started"}


def _run_experiment(config: ExperimentConfig) -> None:
    start_timestamp = config.start_timestamp or time.time()
    logger.info(f"Starting experiment: {config.experiment_name} at {start_timestamp}")

    for event_config in config.eventList:
        try:
            json_command = process_command(event_config.command)
            event_obj = EventFactory.create(**json_command)
            event_obj.experiment_context = config.experiment_context
            if isinstance(event_obj, DeviceEvent):
                if event_obj.src_device_name == DEVICE_NAME and str(event_obj.src_device_type) == DEVICE_TYPE:

                    execution_time_sec = event_config.executionTime / 1000.0
                    scheduled_time = start_timestamp + execution_time_sec
                    delay = max(0.0, scheduled_time - time.time())

                    logger.info(f"Scheduling event {event_obj.action} for device {DEVICE_NAME} with delay {delay:.2f}s")
                    time.sleep(delay)
                    logger.info(f"Executing scheduled event: {event_obj.action}")

                    if isinstance(event_obj, ChangeBandwidthEvent):
                        invoke_network_bandwidth(event_obj)
                    elif isinstance(event_obj, GenerateNetworkLoadEvent):
                        invoke_network_load(event_obj)
                    elif isinstance(event_obj, StopNetworkLoadEvent):
                        kill_all_processes()

        except Exception as e:
            logger.error(f"Failed to process or schedule event '{event_config.command}': {e}")


@app.delete(DistrNetworkEventConstants.EXPERIMENT_ROUTE)
async def stop_experiment() -> dict[str, str]:
    logger.info(f"Stopping {len(experiment_tasks)} scheduled experiment tasks.")
    for task in experiment_tasks:
        task.cancel()
    experiment_tasks.clear()
    kill_all_processes()
    return {"status": "experiment stopped"}


async def main() -> None:
    run_os_process(shlex.split('iperf3 -s -D'))
    port = int(os.environ.get('NETWORK_EVENT_MANAGER_PORT') or 8887)
    await RegistratorService(ComponentType.network_event_manager, port).register_me()
    
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == '__main__':
    asyncio.run(main())
