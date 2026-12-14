import asyncio
import logging
import os
from datetime import datetime
import time
from collections import defaultdict
import uuid

from starlette.websockets import WebSocket, WebSocketDisconnect

from ModuleManagement.DataModels.event import WatchDeviceEvent, DeviceType
from edpapi_fh_dortmund_project_emulate.benchmark.benchmark_service import BenchmarkService
from edpapi_fh_dortmund_project_emulate.benchmark.models import BenchmarkScores, Score, PlacementResponse, \
    PlacementMetadata, RankedPlatform
from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheService, CacheServiceFactory, \
    CacheServiceInRedis
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from edpapi_fh_dortmund_project_emulate.communication.listener import ModelListener, publish
from edpapi_fh_dortmund_project_emulate.communication.message import BenchmarkRequest
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello
from seqam_data_fh_dortmund_project_emulate.benchmark import Benchmark

BENCHMARK_COLLECTION_TRY_DELAY = .1
BENCHMARK_COLLECTION_WAIT_TRIES = 50

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


RABBIT_BENCHMARK_EXCHANGE = os.getenv('RABBIT_BENCHMARK_EXCHANGE', 'benchmark')
BENCHMARKING_IN_PROGRESS = "BENCHMARKING_IN_PROGRESS"
ACTUAL_CLIENT_BENCHMARK_COUNT = 'ACTUAL_CLIENT_BENCHMARK_COUNT'
DESIRED_CLIENT_BENCHMARK_COUNT = "DESIRED_CLIENT_BENCHMARK_COUNT"
CACHED_BENCHMARKING_SCORES = "CACHED_BENCHMARKING_SCORES"


class BenchmarkListener(ModelListener[BenchmarkRequest]):
    benchmark_client_ws: dict[str, WebSocket] = {}

    def __init__(
        self,
        benchmark_service: BenchmarkService,
        distributed_endpoint_generator: DistributedEndpointGenerator,
        db_service: DbService,
    ):
        super().__init__(BenchmarkRequest)
        self.benchmark_clients: CacheService[Hello] = CacheServiceFactory.get('benchmark_clients', Hello)
        self.benchmark_scores_cache = CacheServiceFactory.get('benchmark_scores', BenchmarkScores)
        self.benchmark_service = benchmark_service
        self.distributed_endpoint_generator = distributed_endpoint_generator
        self.db_service = db_service

    def get_queue_name(self) -> str:
        return RABBIT_BENCHMARK_EXCHANGE

    async def on_model_message(self, benchmark_request: BenchmarkRequest) -> None:
        for component_name in benchmark_request.component_names:
            ws = self.benchmark_client_ws.get(component_name)
            benchmark_client = await self.benchmark_clients.get_pydantic(component_name)
            if ws and benchmark_client:
                logger.info(f'Requested benchmark for {benchmark_client}')
                await ws.send_text(
                    WatchDeviceEvent(
                        action="watch_device",
                        interval=0,
                        src_device_type=benchmark_client.device_type or DeviceType.ue,
                        src_device_name=benchmark_client.device_name or '',
                        benchmarking_cpu_ops=benchmark_request.benchmarking_cpu_ops,
                        benchmarking_data_size=benchmark_request.benchmarking_data_size,
                    ).model_dump_json()
                )

    async def accept(self, websocket: WebSocket, hello: Hello) -> None:
        component_name = hello.component_name or ''
        self.benchmark_client_ws[component_name] = websocket
        await self.benchmark_clients.set_pydantic(component_name, hello)
        logger.info(f'benchmarking client {hello.component_name} added to connections.')
        try:
            while True:
                try:
                    benchmarks_json = await websocket.receive_json()
                    benchmarks = [
                        Benchmark(**b)
                        for b in benchmarks_json
                    ]
                    await self.benchmark_service.save_benchmarks(benchmarks, hello.component_host)
                    await CacheServiceInRedis.inc(ACTUAL_CLIENT_BENCHMARK_COUNT)
                except WebSocketDisconnect:
                    await self.disconnect(component_name)
                    logger.info(f'benchmarking client {component_name} disconnected gracefully.')
                    break
        finally:
            await self.disconnect(component_name)
            logger.info(f'benchmarking client {hello.component_name} removed from connections.')

    async def disconnect(self, component_name: str) -> None:
        self.benchmark_client_ws.pop(component_name, None)
        await self.benchmark_clients.delete(component_name)

    async def get_benchmark_client_names(self) -> list[str]:
        return await self.benchmark_clients.keys()

    async def request_benchmarks(
        self,
        service_name: str,
        network_weight: float,
        compute_weight: float,
        energy_weight: float,
        co2_weight: float,
        cpu_load_weight: float,
        cpu_pressure_weight: float,
        benchmarking_cpu_ops: int,
        benchmarking_data_size: int,
        component_names: list[str] | None = None,
    ) -> BenchmarkScores:
        request_init_time = datetime.now()
        try:
            if await CacheServiceInRedis.get_and_set_bool(BENCHMARKING_IN_PROGRESS, True):
                for i in range(BENCHMARK_COLLECTION_WAIT_TRIES):
                    await asyncio.sleep(BENCHMARK_COLLECTION_TRY_DELAY)
                    if not await CacheServiceInRedis.get_int(BENCHMARKING_IN_PROGRESS):
                        break
                cached_scores = await self.benchmark_scores_cache.get_pydantic(CACHED_BENCHMARKING_SCORES)
                if cached_scores:
                    return cached_scores
                else:
                    raise RuntimeError("no scores")
            component_names = component_names or await self.benchmark_clients.keys()
            benchmark_request = BenchmarkRequest(
                component_names=component_names,
                benchmarking_cpu_ops=benchmarking_cpu_ops,
                benchmarking_data_size=benchmarking_data_size,
            )
            desired_client_benchmark_count = len(benchmark_request.component_names)
            await CacheServiceInRedis.set_int(DESIRED_CLIENT_BENCHMARK_COUNT, desired_client_benchmark_count)
            await CacheServiceInRedis.set_int(ACTUAL_CLIENT_BENCHMARK_COUNT, 0)
            await publish(RABBIT_BENCHMARK_EXCHANGE, benchmark_request.model_dump_json())

            logger.info(f"Requested benchmark for {desired_client_benchmark_count} clients")
            actual_client_benchmark_count = 0
            for i in range(BENCHMARK_COLLECTION_WAIT_TRIES):
                await asyncio.sleep(BENCHMARK_COLLECTION_TRY_DELAY)
                actual_client_benchmark_count = await CacheServiceInRedis.get_int(ACTUAL_CLIENT_BENCHMARK_COUNT) or 0
                logger.info(f"Client benchmark count: {actual_client_benchmark_count} < {desired_client_benchmark_count}")
                if actual_client_benchmark_count >= desired_client_benchmark_count:
                    break

            async def score(worker_node: str, p: float) -> Score:
                node_name, node_type = worker_node.rsplit('.', 1)
                dev_config = await self.distributed_endpoint_generator.get_dist_component_info(
                    DeviceType(node_type),
                    node_name,
                )
                return Score(
                    ip=dev_config.host or '',
                    port=5001,
                    score=p,
                    service_name=service_name,
                    co2_rank=dev_config.co2_rank,
                    cluster_id=dev_config.k8s_cluster_id or '',
                )

            res = BenchmarkScores(
                request_init_time=request_init_time,
                scores={
                    worker_node: await score(worker_node, p) for worker_node, p in
                    (await self.benchmark_service.get_worker_node_probabilities(
                        benchmark_request.component_names,
                        network_weight=network_weight,
                        compute_weight=compute_weight,
                        energy_weight=energy_weight,
                        co2_weight=co2_weight,
                        cpu_load_weight=cpu_load_weight,
                        cpu_pressure_weight=cpu_pressure_weight,
                    )).items()
                },
                DESIRED_CLIENT_BENCHMARK_COUNT=desired_client_benchmark_count,
                ACTUAL_CLIENT_BENCHMARK_COUNT=actual_client_benchmark_count,
                BENCHMARKING_IN_PROGRESS=False,
            )

            self.db_service.ainsert_dicts('seqam_fh_dortmund_project_emulate.scores', [
                {
                    "timestamp": datetime.now(),
                    "service_name": score_obj.service_name,
                    "worker_node": worker_node,
                    "score": score_obj.score,
                    "ip": score_obj.ip,
                    "co2_rank": score_obj.co2_rank,
                    "cluster_id": score_obj.cluster_id,
                }
                for worker_node, score_obj in res.scores.items()
            ])
            res.request_end_time = datetime.now()
            res.request_duration = (
                (res.request_end_time - res.request_init_time).seconds
                if res.request_init_time and res.request_end_time
                else None
            )
            await self.benchmark_scores_cache.set_pydantic(CACHED_BENCHMARKING_SCORES, res)
        finally:
            await CacheServiceInRedis.get_and_set_bool(BENCHMARKING_IN_PROGRESS, False)
        return res
    
    async def request_cluster_placement(
            self,
            workload_id: str,
            requested_platform_ids: set[str],
            optimization_criteria: str,
            service_name: str,
            network_weight: float,
            compute_weight: float,
            energy_weight: float,
            co2_weight: float,
            cpu_load_weight: float,
            cpu_pressure_weight: float,
            benchmarking_cpu_ops: int,
            benchmarking_data_size: int,
    ) -> PlacementResponse:

        start = time.time()

        benchmark_scores = await self.request_benchmarks(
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

        # -------- group by cluster_id --------
        cluster_scores = defaultdict(list)

        for score_obj in benchmark_scores.scores.values():
            if score_obj.cluster_id and score_obj.score is not None:
                cluster_scores[score_obj.cluster_id].append(score_obj.score)

        raw_cluster_score = {}
        for cluster_id, scores in cluster_scores.items():
            if cluster_id in requested_platform_ids:
                raw_cluster_score[cluster_id]  = sum(scores)

        total_cluster_score = sum(raw_cluster_score.values())
        ranked_platforms: list[RankedPlatform] = []

        for cluster_id, cluster_total_score in raw_cluster_score.items():
            normalized_score = (
                cluster_total_score / total_cluster_score
                if total_cluster_score > 0 else 0
            )
            ranked_platforms.append(RankedPlatform(
                platform_id=cluster_id,
                confidence_score=normalized_score
            ))

        ranked_platforms.sort(
            key=lambda x: x.confidence_score,
            reverse=True
        )

        request_id = f"req_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"

        return PlacementResponse(
            success=True,
            request_id=request_id,
            timestamp=datetime.utcnow(),
            workload_id=workload_id,
            ranked_platforms=ranked_platforms,
            metadata=PlacementMetadata(
                processing_time_ms=int((time.time() - start) * 1000),
                optimization_criteria=optimization_criteria,
                returned_platforms=len(ranked_platforms)
            ),
            error=None,
        )
