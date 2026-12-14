import asyncio
import json
import logging
import os
import sys
import time
import uuid

import aiohttp
from websockets.asyncio.client import connect, ClientConnection

BENCHMARK_TIMEOUT = 3

ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_PATH)

from seqam_data_fh_dortmund_project_emulate.config_util import resolve_component_urls
from ModuleManagement.DataModels.event import DeviceType, EventFactory, WatchDeviceEvent
from benchmark_common_fh_dortmund_project_emulate.data import BenchmarkPayload
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_data_fh_dortmund_project_emulate.config import ScenarioConfig
from seqam_data_fh_dortmund_project_emulate.benchmark import Benchmark
from seqam_data_fh_dortmund_project_emulate.api_util import api_get, get_ws_url


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


DEVICE_HOST = os.getenv('SEQAM_DEVICE_HOST', '')
COMPONENT_NAME = os.getenv('SEQAM_COMPONENT_NAME', str(uuid.uuid4()))
DEVICE_NAME = os.getenv('SEQAM_DEVICE_NAME', COMPONENT_NAME)


async def benchmark_pod(
    worker_node_host: str,
    benchmark_url: str,
    proxy_url: str | None,
    watch_device: WatchDeviceEvent,
) -> Benchmark:
    start_time = time.time()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            benchmark_url,
            proxy=proxy_url,
            timeout=BENCHMARK_TIMEOUT,
            json=BenchmarkPayload(
                body='request-body',
                cpu_ops=watch_device.benchmarking_cpu_ops,
                expected_response_length=watch_device.benchmarking_data_size,
                compute_time=0,
            ).model_dump()
        ) as response:
            benchmark_resp = BenchmarkPayload(**await response.json())
            end_time = time.time()
            e2e = end_time - start_time
            compute_time = benchmark_resp.compute_time
            return Benchmark(
                timestamp=start_time,
                e2e=e2e,
                compute_time=compute_time,
                network_time=e2e - compute_time,
                worker_node_host=worker_node_host,
                client_host=DEVICE_HOST,
                client_name=COMPONENT_NAME,
                requested_benchmark_data_size=watch_device.benchmarking_data_size
            )


async def main() -> None:
    try:
        logger.info(f"Starting benchmarking client {os.getenv('VERSION')} on {DEVICE_NAME}")
        async with connect(get_ws_url()) as websocket:
            await websocket.send(
                Hello(
                    component_type=ComponentType.benchmark_client,
                    component_name=COMPONENT_NAME,
                    device_type=DeviceType.benchmark_client,
                    device_name=DEVICE_NAME,
                ).model_dump_json()
            )
            logger.info(f'Benchmarking client {COMPONENT_NAME} was connected to SeQaM API.')
            try:
                while True:
                    event_bytes = await asyncio.wait_for(websocket.recv(), timeout=30.0)
                    event_json = json.loads(event_bytes)
                    event = EventFactory.create(**event_json)
                    if isinstance(event, WatchDeviceEvent):
                        await _do_benchmark(websocket, event)
                    else:
                        logger.error(f'Unexpected event type: {type(event)}')
            finally:
                await websocket.close()
    except asyncio.TimeoutError:
        await main()
    except Exception as ex:
        logger.error(f'Exception occurred: {ex}', exc_info=ex, stack_info=True)
        await asyncio.sleep(3)
        await main()


async def _do_benchmark(websocket: ClientConnection, watch_device: WatchDeviceEvent) -> None:
    logger.info(f'Benchmarking {COMPONENT_NAME} on {DEVICE_HOST}')
    scenario_config = ScenarioConfig(**await api_get('/config/ScenarioConfig.json'))
    benchmark_pods = resolve_component_urls(scenario_config, "benchmark", watch_device.metrics)
    logger.info(f'benchmark pods: {benchmark_pods}')
    abenchmarks = [
        benchmark_pod(worker_node_host, benchmark_url, proxy_url, watch_device)
        for worker_node_host, (benchmark_url, proxy_url)
        in benchmark_pods.items()
    ]
    benchmarks = [
        b for b in
        await asyncio.gather(*abenchmarks, return_exceptions=True)
        if isinstance(b, Benchmark)
    ]
    logger.info(f'benchmarks: {benchmarks}')
    resp = await websocket.send(json.dumps([
        b.model_dump_without_time()
        for b in benchmarks
    ]))
    logger.info(f'save benchmarks: {resp}')


if __name__ == "__main__":
    asyncio.run(main())
