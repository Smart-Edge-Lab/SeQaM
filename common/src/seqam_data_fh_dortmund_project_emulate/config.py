from typing import Any

from pydantic import BaseModel

from ModuleManagement.DataModels.event import DeviceType
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import ComponentType


class PathConfig(BaseModel):
    endpoint: str


class DeviceConfig(BaseModel):
    name: str
    component_type: ComponentType | list[ComponentType] = []
    host: str | None = None
    port: int | list[int] = []
    paths: list[dict[str, PathConfig]] = []
    description: str | None = None
    vendor: str | None = None
    co2_rank: float | None = None
    proxy_url: str | None = None
    k8s_cluster_id: str | None = None

    ssh_port: int | None = None
    ssh_user: str | None = None

    extends: str | None = None
    base_oids: dict[str, dict[str, str]] | None = None
    interface_oids: dict[str, str] | None = None
    memory_oids: dict[str, str] | None = None
    cpus_oid: str | None = None
    emulate: bool | None = None

    def __hash__(self) -> int:
        return hash((self.name, self.host))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, DeviceConfig):
            return False
        return self.name == other.name and self.host == other.host


class ScenarioConfig(BaseModel):
    distributed: dict[DeviceType, list[DeviceConfig]]


class EventConfig(BaseModel):
    command: str
    executionTime: int


class ExperimentConfig(BaseModel):
    experiment_name: str
    start_timestamp: float | None = None
    end_timestamp: float | None = None
    eventList: list[EventConfig]
    experiment_context: dict[str, str] | None = None
    execute_immediately: bool = False
