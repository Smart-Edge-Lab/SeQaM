import logging
from collections import defaultdict
from typing import Callable

import numpy
from pydantic import BaseModel

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory, CacheService
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from edpapi_fh_dortmund_project_emulate.metric.MetricService import MetricService
from seqam_data_fh_dortmund_project_emulate.benchmark import Benchmark
from ModuleManagement.DataModels.event import DeviceType

from seqam_data_fh_dortmund_project_emulate.cpu import CpuState

ALL_CLIENTS = 'all_clients'


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def cost_fun(
    benchmark: Benchmark,
    network_weight: float,
    compute_weight: float,
    energy_weight: float,
    co2_weight: float,
    cpu_load_weight: float,
    cpu_pressure_weight: float,
) -> float:
    """
    Compute cost function
    """
    return (
        network_weight * benchmark.network_time +
        compute_weight * benchmark.compute_time +
        energy_weight * (benchmark.energy_rank or 0.0) +
        co2_weight * (benchmark.co2_rank or 1.0) +
        cpu_load_weight * (benchmark.cpu_load or 1.0) +
        cpu_pressure_weight * (benchmark.cpu_pressure or 1.0)
    )


def max_by(benchmarks: list[Benchmark], fun: Callable[[Benchmark], float]) -> float | None:
    return numpy.max([fun(benchmark) for benchmark in benchmarks]) if benchmarks else None


def normalize(benchmarks: list[Benchmark]) -> list[Benchmark]:
    max_network_time = max_by(benchmarks, lambda x: x.network_time)
    max_compute_time = max_by(benchmarks, lambda x: x.compute_time)
    max_cpu_pressure = max_by(benchmarks, lambda x: x.cpu_pressure or 0.0)
    return [
        benchmark.model_copy(
            update=dict(
                e2e=benchmark.network_time / max_network_time
                    if max_network_time else 0.0,
                compute_time=benchmark.compute_time / max_compute_time
                    if max_compute_time else 0.0,
                cpu_pressure=(benchmark.cpu_pressure or 0.0) / max_cpu_pressure
                    if max_cpu_pressure else 0.0,
            ),
        )
        for benchmark in benchmarks
    ]


class BenchmarkService:
    def __init__(self, metric_service: MetricService, distributed_endpoint_generator: DistributedEndpointGenerator) -> None:
        self.client_hosts_cache = CacheServiceFactory.get(self.__class__.__name__, BaseModel)
        self.metric_service = metric_service
        self.distributed_endpoint_generator = distributed_endpoint_generator

    async def save_benchmarks(self, benchmarks: list[Benchmark], client_host: str | None) -> None:
        logger.info(f'save benchmarks: {benchmarks}')
        if not benchmarks:
            return
        benchmark = benchmarks[0]
        if benchmark.client_host:
            client_host = benchmark.client_host
        if not client_host:
            client_host = benchmark.client_name

        cache_per_client_host = self.get_cache_per_client_host(client_host)
        cache_per_client_name = self.get_cache_per_client_name(benchmark.client_name)

        scenario_config = await self.distributed_endpoint_generator.get_config()
        servers = scenario_config.distributed.get(DeviceType.server, [])

        for benchmark in benchmarks:
            worker_node_metrics = await self.metric_service.get_host_metrics(benchmark.worker_node_host, 1)
            node_metrics_ = worker_node_metrics[0] if worker_node_metrics else None
            cpu_state: CpuState | None = node_metrics_.cpu_state if node_metrics_ else None
            cpu_load = cpu_state.cpu.cpu_load if (
                cpu_state and cpu_state.cpu
            ) else None
            cpu_pressure = (
                cpu_state.pressure_some.avg10
                if cpu_state and cpu_state.pressure_some
                else None
            )
            avg_cpu_load = float(
                numpy.mean([c.percentage for c in cpu_load])
            ) / 100.0 if cpu_load else None
            benchmark.cpu_load = avg_cpu_load
            benchmark.cpu_pressure = cpu_pressure
            benchmark.energy_rank = (
                    1.0 - avg_cpu_load
            ) if avg_cpu_load else None
            for server in servers:
                if server.name == benchmark.worker_node_host:
                    benchmark.co2_rank = server.co2_rank
                    break
            benchmark.client_host = client_host
            logger.info(f'save benchmark: {benchmark}')
            await cache_per_client_host.set_pydantic(benchmark.worker_node_host, benchmark)
            await cache_per_client_name.set_pydantic(benchmark.worker_node_host, benchmark)
        await self.client_hosts_cache.set(client_host, "")

    def get_cache_per_client_host(self, client_host: str) -> CacheService[Benchmark]:
        return CacheServiceFactory.get(f'{self.__class__.__name__}_{client_host}', Benchmark)

    def get_cache_per_client_name(self, client_name: str) -> CacheService[Benchmark]:
        return CacheServiceFactory.get(f'{self.__class__.__name__}_{client_name}', Benchmark)

    async def get_client_hosts(self) -> list[str]:
        return await self.client_hosts_cache.keys()

    async def get_benchmarks_for_all_client_hosts(self) -> list[Benchmark]:
        res = []
        for client in await self.get_client_hosts():
            logger.info(f'get benchmarks for client host: {client}')
            cache_per_client_host = self.get_cache_per_client_host(client)
            res.extend(await cache_per_client_host.values())
        return res

    async def get_benchmarks_for_client_names(self, client_names: list[str]) -> list[Benchmark]:
        """
        Returns a list of Benchmark instances corresponding to the given client_names.
        """
        res: list[Benchmark] = []
        for client_name in client_names:
            cache_per_client_name = self.get_cache_per_client_name(client_name)
            values = await cache_per_client_name.values()
            logger.info(f'get benchmarks for client name {client_name}: {values}')
            res.extend(values)
        return res

    async def get_worker_node_costs_for_client_names(
        self,
        client_names: list[str],
        network_weight: float,
        compute_weight: float,
        energy_weight: float,
        co2_weight: float,
        cpu_load_weight: float,
        cpu_pressure_weight: float,
    ) -> dict[str, list[float]]:
        """
        Returns a dict of worker node costs corresponding to the given client_names.
        """
        data = [
            (benchmark.worker_node_host, cost_fun(
                benchmark=benchmark,
                network_weight=network_weight,
                compute_weight=compute_weight,
                energy_weight=energy_weight,
                co2_weight=co2_weight,
                cpu_load_weight=cpu_load_weight,
                cpu_pressure_weight=cpu_pressure_weight,
            ))
            for benchmark in normalize(await self.get_benchmarks_for_client_names(client_names))
        ]
        # Create a defaultdict where the default value for a new key is an empty list
        result_dict: dict[str, list[float]] = defaultdict(list)

        # Loop through the data and append values to the list for each key
        for key, value in data:
            result_dict[key].append(value)
        return result_dict

    async def get_worker_node_probabilities(
        self,
        client_names: list[str],
        network_weight: float,
        compute_weight: float,
        energy_weight: float,
        co2_weight: float,
        cpu_load_weight: float,
        cpu_pressure_weight: float,
    ) -> dict[str, float]:
        """
        Returns a dict of worker node probabilities corresponding to the given client_names.
        """
        worker_node_costs_for_client_names = {
            worker_node: float(numpy.mean(costs))
            for worker_node, costs in (await self.get_worker_node_costs_for_client_names(
                client_names=client_names,
                network_weight=network_weight,
                compute_weight=compute_weight,
                energy_weight=energy_weight,
                co2_weight=co2_weight,
                cpu_load_weight=cpu_load_weight,
                cpu_pressure_weight=cpu_pressure_weight,
            )).items()
        }
        cost_sum = numpy.sum(list(worker_node_costs_for_client_names.values()))

        logger.info(f'worker node costs for client names: {worker_node_costs_for_client_names}, cost sum: {cost_sum}')
        p_i_hat = {
            worker_node: 1 - ( cost / cost_sum )
            for worker_node, cost in worker_node_costs_for_client_names.items()
        }

        num_worker_nodes = len(p_i_hat)
        sigma_p_hat = sum(p_i_hat.values())
        try:

            correction_term = (1 - sigma_p_hat) / num_worker_nodes
        except ZeroDivisionError:
            logger.error("Division by zero when calculating correction term (no worker nodes, set correction_term = 0 )")
            correction_term = 0

        p_i = {
            worker_node: p_hat + correction_term
            for worker_node, p_hat in p_i_hat.items()
        }
        logger.info(
            f'p_i_hat: {p_i_hat}, sigma_p_hat: {sigma_p_hat}, '
            f'correction_term: {correction_term}, final probabilities: {p_i}'
        )

        return p_i

    async def get_benchmarks_for_client_host(self, client_host: str) -> list[Benchmark]:
        per_client = self.get_cache_per_client_host(client_host)
        return await per_client.values()

    async def get_optimal_worker_node(
        self,
        client_host: str,
        network_weight: float,
        compute_weight: float,
        energy_weight: float,
        co2_weight: float,
        cpu_load_weight: float,
        cpu_pressure_weight: float,
    ) -> str:
        benchmarks = normalize(await self.get_benchmarks_for_client_host(client_host))
        benchmarks.sort(
            key=lambda benchmark: cost_fun(
                benchmark=benchmark,
                network_weight=network_weight,
                compute_weight=compute_weight,
                energy_weight=energy_weight,
                co2_weight=co2_weight,
                cpu_load_weight=cpu_load_weight,
                cpu_pressure_weight=cpu_pressure_weight,
            )
        )
        return benchmarks[0].worker_node_host
