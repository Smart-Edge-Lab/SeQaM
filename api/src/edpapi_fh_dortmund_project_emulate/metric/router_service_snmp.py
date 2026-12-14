import logging
import sys
import time
from typing import Any

from pydantic import BaseModel

from ModuleManagement.DataModels.event import DeviceType
from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, time_range_clause, limit_clause
from edpapi_fh_dortmund_project_emulate.common.utils import get_last_octet
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from edpapi_fh_dortmund_project_emulate.metric.router_emulator import EmulatedInterfaceConfig
from edpapi_fh_dortmund_project_emulate.metric.snmp_service import SnmpService
from edpapi_fh_dortmund_project_emulate.metric.utils import enrich_net_states_with_bps, save_to_router_load
from seqam_data_fh_dortmund_project_emulate.cpu import CpuLoad
from edpapi_fh_dortmund_project_emulate.metric.MetricService import MetricService
from edpapi_fh_dortmund_project_emulate.metric.router_service import RouterService
from edpapi_fh_dortmund_project_emulate.metric.router import RouterMetrics
from seqam_data_fh_dortmund_project_emulate.metric.router import RouterLoad
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.memory import MemoryState
from seqam_data_fh_dortmund_project_emulate.net import NetState


logger = logging.getLogger(__name__)


async def get_snmp_data(client: SnmpService, oids: list[str]) -> list[str]:
    """
    Function to get SNMP data for multiple OIDs
    """
    return [
        await client.get_value_by_oid(oid)
        for oid in oids
    ]


async def walk_snmp_data(client: SnmpService, oid: str) -> dict[int, str]:
    results = {}
    async for var_bind in client.snmp_walk(oid):
        bind_oid = var_bind.oid
        last_oid_octet = get_last_octet(bind_oid)
        results[last_oid_octet] = var_bind.value.decode("utf-8") if isinstance(
            var_bind.value, bytes
        ) else str(var_bind.value)
    return results


class HostInterfaces(BaseModel):
    host_interfaces: dict[int, str]


async def discover_interface_indexes_and_names(client: SnmpService) -> HostInterfaces:
    return HostInterfaces(host_interfaces=await walk_snmp_data(client, '1.3.6.1.2.1.2.2.1.2'))


class RouterServiceSnmp(RouterService):
    def get_router_load(
        self,
        router_name: str | None,
        nic: str | None,
        limit: int | None,
        start_time: int | None,
        end_time: int | None,
    ) -> list[RouterLoad]:
        host_clause = f"host = 'router/{router_name}'" if router_name else "TRUE"
        nic_clause = f"AND nic = '{nic}'" if nic else ""
        time_clause = (
            f'''
            AND {time_range_clause(start_time, end_time)}
            ''' if start_time and end_time else ''
        )

        sql = f'''
            SELECT host, time, nic,
                bytes_sent, bytes_recv,
                cum_bytes_sent, cum_bytes_recv,
                time_diff
            FROM {DB_NAME}.router_load
            WHERE {host_clause}
                {nic_clause}
                {time_clause}
            {limit_clause(limit)}
        '''
        res = self.db_service.query(sql)
        return [
            RouterLoad(
                host=row[0],
                time=row[1],
                nic=row[2],
                bytes_sent=row[3],
                bytes_recv=row[4],
                cum_bytes_sent=row[5],
                cum_bytes_recv=row[6],
                time_diff=row[7]
            ) for row in res.result_rows
        ] if res else []

    host_last_metrics = CacheServiceFactory.get("host_last_metrics", RouterMetrics)
    host_interfaces = CacheServiceFactory.get("host_interfaces", HostInterfaces)
    _snmp_clients: dict[str, SnmpService] = {}

    def __init__(self, metric_service: MetricService, distributed_endpoint_generator: DistributedEndpointGenerator, db_service: DbService):
        super().__init__()
        self.metric_service: MetricService = metric_service
        self._end_point_obj = distributed_endpoint_generator
        self.db_service: DbService = db_service

    def get_snmp_client_for_host(self, router_name: str, host: str, emulate: bool) -> SnmpService:
        return self._snmp_clients[router_name] if router_name in self._snmp_clients else self._snmp_clients.setdefault(
            router_name,
            SnmpService(host, emulate)
        )

    def get_router_emulator_config(self, router_name: str) -> dict[str, EmulatedInterfaceConfig] | None:
        return (
            self._snmp_clients[router_name].get_router_emulator_config()
            if router_name in self._snmp_clients else None
        )

    def update_router_emulator_config(
        self, router_name: str, config: dict[str, EmulatedInterfaceConfig]
    ) -> dict[str, EmulatedInterfaceConfig] | None:
        return (
            self._snmp_clients[router_name].update_router_emulator_config(config)
            if router_name in self._snmp_clients else None
        )

    async def get_router_metrics(
        self,
        router_name: str,
        save_to_db: bool,
        from_cache: bool,
    ) -> RouterMetrics | None:
        if from_cache:
            return await self.host_last_metrics.get_pydantic(router_name)
        config = await self._end_point_obj.get_dist_component_info(DeviceType.router, router_name)

        host = config.host or ''
        emulate = config.emulate or False

        base_oids: list[str] = []
        base_oids_with_names = config.base_oids or {}
        for metric_group_oids in base_oids_with_names.values():
            for oid in metric_group_oids.values():
                base_oids.append(oid)

        interface_ids_and_names = await self.host_interfaces.get_pydantic(host)
        snmp_client = self.get_snmp_client_for_host(router_name, host, emulate)
        if not interface_ids_and_names:
            interface_ids_and_names = await discover_interface_indexes_and_names(snmp_client)
            await self.host_interfaces.set_pydantic(host, interface_ids_and_names)

        interface_oids_with_names: dict[str, Any] = config.interface_oids or {}
        all_interface_oids = []
        for i in interface_ids_and_names.host_interfaces.keys():
            all_interface_oids.extend([
                f'{oid}{i}'
                for oid in interface_oids_with_names.values()
            ])

        # Collect SNMP data
        memory_oids_with_names: dict[str, str] = config.memory_oids or {}
        memory_oids = list(memory_oids_with_names.values())
        all_oids = base_oids + all_interface_oids + memory_oids
        tx = time.time()
        snmp_data = await get_snmp_data(snmp_client, all_oids)
        ty = time.time()
        if not snmp_data:
            logger.error(f'Cannot fetch any data for {router_name}: {config}')
            return None
        cpus_oid = config.cpus_oid or ''
        cpu_loads = [
            CpuLoad(
                core=core,
                percentage=float(load),
            )
            for core, load in
            (await walk_snmp_data(snmp_client, cpus_oid)).items()
        ]
        net_states = [
            NetState(
                nic=name,
                **{  # type: ignore
                    key: int(snmp_data[len(base_oids) + index * len(interface_oids_with_names) + j])
                    for j, key in enumerate(interface_oids_with_names.keys())
                }
            )
            for index, name in enumerate(interface_ids_and_names.host_interfaces.values())
        ]
        memory_state = MemoryState(
            **{
                key: snmp_data[len(base_oids) + len(all_interface_oids) + i]
                for i, key in enumerate(memory_oids_with_names.keys())
            }
        )

        metrics = RouterMetrics(
            time=(tx + ty) / 2,
            interfaces=net_states,
            cpu=cpu_loads,
            memory=memory_state,
            base_metrics={
                metric_group_name: {
                    metric_name: snmp_data[base_oids.index(oid)]
                    for metric_name, oid in metric_group_oids.items()
                } for metric_group_name, metric_group_oids in base_oids_with_names.items()
            }
        )
        return await self._enrich_metrics(metrics, router_name, save_to_db)

    async def _enrich_metrics(self, current_metrics: RouterMetrics, router_name: str, save_to_db: bool) -> RouterMetrics:
        try:
            last_metrics = await self.host_last_metrics.get_pydantic(router_name)
            cur_time = current_metrics.time if current_metrics and current_metrics.time else 0.0
            host_with_device_type = f'{router_name}.router'
            if last_metrics and current_metrics:
                prev_time = last_metrics.time or 0.0
                current_interface_metrics = current_metrics.interfaces
                enrich_net_states_with_bps(
                    current_interface_metrics,
                    last_metrics.interfaces,
                    cur_time,
                    prev_time,
                )
                if save_to_db:
                    save_to_router_load(cur_time, current_interface_metrics, host_with_device_type, prev_time)
            if current_metrics:
                await self.host_last_metrics.set_pydantic(router_name, current_metrics)
                if save_to_db:
                    self.metric_service.save_cpu_load(host_with_device_type, cur_time, current_metrics.cpu)
                    self.metric_service.save_memory_load(host_with_device_type, cur_time, current_metrics.memory)
        except Exception as err:
            sys.stderr.write(f'{err.__class__} {err}\n')
        return current_metrics
