import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Coroutine, Callable

import uvicorn
from fastapi import FastAPI
from asyncio import Task

from kubernetes import client, config as k8s_config
from kubernetes.client.rest import ApiException


ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir))
sys.path.insert(0, ROOT_PATH)


from seqam_data_fh_dortmund_project_emulate.health import HealthStatus
from ModuleManagement.Constants import DistrInfrastructureEventConstants
from DistributedModules.EventManager.Infrastructure.Stress.StressHandlerModule import handle_stress_event
from ModuleManagement.DataModels.event import WatchDeviceEvent, CpuLoadEvent, MemoryLoadEvent, EventFactory, \
    DeviceEvent, StopWatchEvent, StopCpuLoadEvent
from DistributedModules.metrics.cpu_metrics_collector import CpuMetricsCollector
from ModuleManagement.os_utils import kill_all_processes
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import ComponentType
from seqam_component_vocabulary_fh_dortmund_project_emulate.component_registrator_service import \
    IS_DRY_RUN, RegistratorService, DEVICE_NAME, DEVICE_TYPE
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import process_command
from seqam_data_fh_dortmund_project_emulate.config import ExperimentConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

app = FastAPI()
experiment_tasks: set[Task] = set()

def spawn_stressing_pods(event: CpuLoadEvent, start_at: float):
    if event.pods <= 1:
        return

    # Check if already in stressing pod mode to prevent infinite recursion
    if os.getenv('SEQAM_STRESSING_POD_MODE', '').strip().lower() == 'true':
        return

    try:
        k8s_config.load_incluster_config()
    except Exception:
        logger.error("Failed to load in-cluster config. Not running in K8s?")
        return

    v1 = client.CoreV1Api()
    namespace = os.getenv('SEQAM_POD_NAMESPACE', 'default')
    image = os.getenv('SEQAM_IMAGE_NAME')
    node_name = os.getenv('SEQAM_DEVICE_NAME')

    if not image:
        logger.error("SEQAM_IMAGE_NAME not set, cannot spawn pods.")
        return

    for i in range(event.pods - 1):
        action_name = event.action.replace('_', '-')
        pod_name = f"stress-pod-{action_name}-{int(time.time())}-{i}"
        
        # Clone event and set pods to 1 for the new pod to prevent it from spawning more
        new_event_payload = event.payload()
        new_event_payload['pods'] = 1

        pod_manifest = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"name": pod_name},
            "spec": {
                "nodeName": node_name,
                "restartPolicy": "Never",
                "containers": [{
                    "name": "stress-container",
                    "image": image,
                    "env": [
                        {"name": "SEQAM_STRESSING_POD_MODE", "value": "true"},
                        {"name": "SEQAM_COMMAND_JSON", "value": json.dumps(new_event_payload)},
                        {"name": "SEQAM_COMMAND_START_AT", "value": str(start_at)},
                        {"name": "DISTRIBUTED_EVENT_MANAGER_PORT", "value": os.getenv('DISTRIBUTED_EVENT_MANAGER_PORT', '9001')},
                        {"name": "SEQAM_DEVICE_TYPE", "value": os.getenv('SEQAM_DEVICE_TYPE', 'server')},
                        {"name": "SEQAM_DEVICE_NAME", "value": node_name},
                    ]
                }]
            }
        }
        try:
            v1.create_namespaced_pod(namespace=namespace, body=pod_manifest)
            logger.info(f"Spawned additional stress pod: {pod_name} on node {node_name}")
        except ApiException as e:
            logger.error(f"Exception when calling CoreV1Api->create_namespaced_pod: {e}")

class DistrEventManagerModule:

    _instance = None

    @staticmethod
    def get_instance():

        if DistrEventManagerModule._instance is None:
            DistrEventManagerModule._instance = DistrEventManagerModule()
        return DistrEventManagerModule._instance

    def __init__(self):

        if DistrEventManagerModule._instance is not None:
            raise Exception("Singleton: there can only be one object")


@app.get(DistrInfrastructureEventConstants.HEALTH_ROUTE)
def get_health() -> HealthStatus:
    return HealthStatus(version=os.getenv('VERSION', 'unknown'))

@app.post(DistrInfrastructureEventConstants.CPU_LOAD_ROUTE)
async def handler_cpu_related_events(event: CpuLoadEvent):
    if event.pods > 1:
        await asyncio.to_thread(spawn_stressing_pods, event, 0)
    return await asyncio.to_thread(handle_stress_event, event)


@app.post(DistrInfrastructureEventConstants.MEMORY_LOAD_ROUTE)
async def handler_memory_related_events(event: MemoryLoadEvent):
    return await asyncio.to_thread(handle_stress_event, event)


@app.post(DistrInfrastructureEventConstants.WATCH_ROUTE)
async def handle_watch_event(event: WatchDeviceEvent) -> dict[str, str]:
    CpuMetricsCollector.update_watcher(event)
    return {'status': 'ok'}


@app.post(DistrInfrastructureEventConstants.STOP_WATCH_ROUTE)
async def handle_stop_watch_event(event: StopWatchEvent) -> dict[str, str]:
    CpuMetricsCollector.stop()
    return {'status': 'stopped'}


@app.post(DistrInfrastructureEventConstants.STOP_CPU_LOAD_ROUTE)
async def handle_stop_cpu_load_event(event: StopCpuLoadEvent) -> StopCpuLoadEvent:
    kill_all_processes()
    return event


@app.get(DistrInfrastructureEventConstants.WATCH_ROUTE)
async def get_watch_event() -> WatchDeviceEvent | None:
    return CpuMetricsCollector.event


async def execute_scheduled_event(delay: float, event, handler):
    await asyncio.sleep(delay)
    logger.info(f"Executing scheduled event: {event.action}")
    await handler(event)


@app.post(DistrInfrastructureEventConstants.EXPERIMENT_ROUTE)
async def run_experiment(config: ExperimentConfig) -> dict[str, str]:
    # Cancel any previously running experiment tasks
    for task in experiment_tasks:
        task.cancel()
    experiment_tasks.clear()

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

                    if isinstance(event_obj, CpuLoadEvent) and event_obj.pods > 1:
                        await asyncio.to_thread(spawn_stressing_pods, event_obj, scheduled_time)

                    routine = handle_event(delay, event_obj)

                    if routine:
                        task = asyncio.create_task(routine)
                        experiment_tasks.add(task)
                        task.add_done_callback(experiment_tasks.discard)

        except Exception as e:
            logger.error(f"Failed to process or schedule event '{event_config.command}': {e}")

    return {"status": "experiment started"}


def handle_event(delay: float, event_obj) -> Coroutine[Any, Any, None] | None:
    handler: Any = None
    if isinstance(event_obj, CpuLoadEvent):
        handler = handler_cpu_related_events
    elif isinstance(event_obj, MemoryLoadEvent):
        handler = handler_memory_related_events
    elif isinstance(event_obj, WatchDeviceEvent):
        handler = handle_watch_event
    elif isinstance(event_obj, StopWatchEvent):
        handler = handle_stop_watch_event
    elif isinstance(event_obj, StopCpuLoadEvent):
        handler = handle_stop_cpu_load_event
    return execute_scheduled_event(delay, event_obj, handler) if handler else None


@app.delete(DistrInfrastructureEventConstants.EXPERIMENT_ROUTE)
async def stop_experiment() -> dict[str, str]:
    logger.info(f"Stopping {len(experiment_tasks)} scheduled experiment tasks.")
    for task in experiment_tasks:
        task.cancel()
    experiment_tasks.clear()
    kill_all_processes()
    return {"status": "experiment stopped"}


async def main() -> None:
    if os.getenv('SEQAM_STRESSING_POD_MODE', '').strip().lower() == 'true':
        json_command = json.loads(
            os.getenv('SEQAM_COMMAND_JSON', '')
        )
        event_obj = EventFactory.create(**json_command)
        start_at = float(
            os.getenv('SEQAM_COMMAND_START_AT', 0)
        )
        dt_utc = datetime.fromtimestamp(start_at, timezone.utc)
        logger.info(
            f"Running in the Stressing pod mode. "
            f"Starting at {dt_utc.strftime('%Y-%m-%d %H:%M:%S %Z')}."
            f"Command: {json_command}"
        )
        routine = handle_event(max(0.0, start_at - time.time()), event_obj)
        return (await routine) if routine else None

    port = int(os.environ.get('DISTRIBUTED_EVENT_MANAGER_PORT') or 9001)
    await RegistratorService(ComponentType.distributed_event_manager, port=port).register_me()

    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="info")
    server = uvicorn.Server(config)
    
    server_task = asyncio.create_task(server.serve())
    metrics_task = (
        asyncio.create_task(CpuMetricsCollector.collect_metrics()) if not IS_DRY_RUN
        else None
    )

    if IS_DRY_RUN:
        await asyncio.sleep(5000)
        server_task.cancel()
    else:
        if metrics_task:
            await asyncio.gather(server_task, metrics_task)
        else:
            await server_task
        CpuMetricsCollector.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
