import os
from typing import Any

from ModuleManagement.DataModels.event import DeviceType
from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceInRedis
from edpapi_fh_dortmund_project_emulate.co2.co2_rank_service import Co2RankService
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator, \
    _get_paths_for_components
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_data_fh_dortmund_project_emulate.config import ScenarioConfig, DeviceConfig


def is_static_co2(co2_rank: float | None) -> bool | Any:
    if os.getenv("GET_WIND_FORECAST", '').lower() != 'true':
        return True
    return co2_rank is None or co2_rank > 0.01


class DbDistributedEndpointGenerator(DistributedEndpointGenerator):
    def __init__(self) -> None:
        super().__init__()
        from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
        self.db_service = DbService()
        self.table_name = "seqam_fh_dortmund_project_emulate.scenario_config"
        self._routers: list[DeviceConfig] = []
        self._five_g_ues: list[DeviceConfig] = []

    def set_routers(self, routers: list[DeviceConfig]) -> None:
        self._routers = routers

    def set_five_g_ues(self, five_g_ues: list[DeviceConfig]) -> None:
        self._five_g_ues = five_g_ues

    async def register_component(self, component_hello: Hello) -> DeviceConfig:
        if not (component_hello.device_type and component_hello.device_name):
            raise ValueError(f"Component {component_hello} has no device type or name")
        component_info = {
            "device_type": str(component_hello.device_type),
            "device_name": component_hello.device_name or '',
            "component_type": str(component_hello.component_type),
            "component_name": component_hello.component_name,
            "component_host": component_hello.component_host or '',
            "component_port": component_hello.component_port or 0,
            "co2_rank": component_hello.co2_rank,
            "proxy_url": component_hello.proxy_url,
            "k8s_cluster_id": component_hello.k8s_cluster_id,
        }
        self.db_service.ainsert_dict(self.table_name, component_info)
        return DeviceConfig(
            name=component_hello.device_name,
            component_type=component_hello.component_type,
            description=component_hello.component_name,
            host=component_hello.component_host,
            port=component_hello.component_port or [],
            co2_rank=component_hello.co2_rank,
            proxy_url=component_hello.proxy_url,
            k8s_cluster_id=component_hello.k8s_cluster_id,
        )

    async def get_dist_component_info(self, device_type: DeviceType, device_name: str) -> DeviceConfig:
        if device_type == DeviceType.router:
            router = next(
                (r for r in self._routers if r.name == device_name), None
            )
            if not router:
                raise ValueError(f"Component {device_name}.{device_type} not found")
            return router
        elif device_type in (DeviceType.five_g_ue, DeviceType.wifi_ue):
            device = next(
                (d for d in self._five_g_ues if d.name == device_name), None
            )
            if device:
                return device
        query = (
            "SELECT component_type, component_host, component_port, co2_rank, proxy_url, k8s_cluster_id "
            f"FROM {self.table_name} FINAL WHERE device_name = %(device_name)s AND device_type = %(device_type)s"
        )
        parameters = {"device_name": device_name, "device_type": str(device_type)}
        result = await self.db_service.aquery(query, parameters)

        if not result or not result.result_rows:
            raise ValueError(f"Component {device_name}.{device_type} not found")

        component_types: list[ComponentType] = []
        ports: list[int] = []
        host: str | None = None
        co2_rank: float | None = None
        proxy_url: str | None = None
        k8s_cluster_id: str | None = None

        for row in result.result_rows:
            component_type, h, port, r, p_url, k_cid = row
            component_types.append(component_type)
            ports.append(port)
            if host is None:
                host = h
            if co2_rank is None:
                co2_rank = r
            if proxy_url is None:
                proxy_url = p_url
            if k8s_cluster_id is None:
                k8s_cluster_id = k_cid

        return DeviceConfig(
            name=device_name,
            component_type=component_types,
            host=host or '',
            port=ports,
            paths=_get_paths_for_components(component_types),
            co2_rank=co2_rank if is_static_co2(co2_rank) else await Co2RankService.get_co2_rank(),
            proxy_url=proxy_url,
            k8s_cluster_id=k8s_cluster_id,
        )

    async def get_device_name_by_host(self, host: str) -> str:
        query = f"SELECT device_name, component_type FROM {self.table_name} FINAL WHERE component_host = %(host)s LIMIT 1"
        parameters = {"host": host}
        result = await self.db_service.aquery(query, parameters)
        if result and result.result_rows:
            device_name, component_type = result.result_rows[0]
            return f"{device_name}.{component_type}"
        return f"ip-{host}"

    async def get_config(self) -> ScenarioConfig:
        query = f"SELECT device_type, device_name, component_type, component_host, component_port, co2_rank, proxy_url, k8s_cluster_id FROM {self.table_name} FINAL"
        result = await self.db_service.aquery(query)

        if not result or not result.result_rows:
            return ScenarioConfig(distributed={})

        # Group by device_type and device_name
        devices: dict[tuple[DeviceType, str], list[dict[str, Any]]] = {}
        for row in result.result_rows:
            device_type, device_name, component_type, component_host, component_port, co2_rank, proxy_url, k8s_cluster_id = row
            key = (DeviceType(device_type), device_name)
            if key not in devices:
                devices[key] = []
            devices[key].append({
                "component_type": ComponentType(component_type),
                "component_host": component_host,
                "component_port": component_port,
                "co2_rank": co2_rank,
                "proxy_url": proxy_url,
                "k8s_cluster_id": k8s_cluster_id,
            })

        distributed: dict[DeviceType, list[DeviceConfig]] = {}
        for (device_type, device_name), components in devices.items():
            if device_type not in distributed:
                distributed[device_type] = []

            component_types = [c["component_type"] for c in components]
            ports = [c["component_port"] for c in components]
            host = components[0]["component_host"]
            co2_rank = next((c["co2_rank"] for c in components if c["co2_rank"] is not None), None)
            proxy_url = next((c["proxy_url"] for c in components if c["proxy_url"] is not None), None)
            k8s_cluster_id = next((c["k8s_cluster_id"] for c in components if c["k8s_cluster_id"] is not None), None)

            distributed[device_type].append(
                DeviceConfig(
                    name=device_name,
                    component_type=component_types,
                    host=host,
                    port=ports,
                    paths=_get_paths_for_components(component_types),
                    co2_rank=co2_rank if is_static_co2(co2_rank) else await Co2RankService.get_co2_rank(),
                    proxy_url=proxy_url,
                    k8s_cluster_id=k8s_cluster_id,
                )
            )
        distributed[DeviceType.router] = self._routers
        distributed[DeviceType.five_g_ue] = list(
            set(
                distributed.get(DeviceType.five_g_ue, [])
            ).union(self._five_g_ues)
        )
        return ScenarioConfig(distributed=distributed)

    async def delete_config(self) -> bool:
        try:
            query = f"DELETE FROM {self.table_name} WHERE TRUE"
            await self.db_service.aquery(query)
            return await CacheServiceInRedis.delete_all()
        except Exception:
            raise
