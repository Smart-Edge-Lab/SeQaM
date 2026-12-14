from enum import Enum

from pydantic import BaseModel

from ModuleManagement.DataModels.event import DeviceType


class ComponentType(str, Enum):
    chat = 'chat'
    distributed_event_manager = 'distributed_event_manager'
    network_event_manager = 'network_event_manager'
    net_spy = 'net_spy'
    benchmark_agent = 'benchmark_agent'
    benchmark_client = 'benchmark_client'
    local_resource_fetcher = 'local_resource_fetcher'

    def __str__(self) -> str:
        return str(self.value)


class Hello(BaseModel):
    component_type: ComponentType
    component_name: str | None
    component_host: str | None = None
    component_port: int | None = None
    device_type: DeviceType | None = None
    device_name: str | None = None
    co2_rank: float | None = None
    proxy_url: str | None = None
    k8s_cluster_id: str | None = None
