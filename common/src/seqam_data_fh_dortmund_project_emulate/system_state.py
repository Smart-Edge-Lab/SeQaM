from datetime import datetime, timezone

from pydantic import BaseModel, computed_field

from seqam_data_fh_dortmund_project_emulate import Common
from seqam_data_fh_dortmund_project_emulate.cpu import CpuState, CpuCoreTime
from seqam_data_fh_dortmund_project_emulate.memory import MemoryState
from seqam_data_fh_dortmund_project_emulate.net import NetState
from seqam_data_fh_dortmund_project_emulate.gpu import GpuState


class GpsCoordinates(BaseModel):
    longitude: float
    latitude: float
    altitude_m: float
    is_valid_fix: bool
    speed_kmh_filtered: float
    speed_kmh_raw: float
    pc_time: str

class Process(BaseModel):
    pid: int
    parent_pid: int
    cmd: str
    percent: float
    cpu_time: CpuCoreTime | None = None


class Pods(BaseModel):
    running: int
    total: int


class ClockDrift(BaseModel):
    time: float
    host: str
    offset_seconds: float


class SystemState(Common):
    host: str | None = None
    cluster_id: str | None = None
    time: float

    @computed_field  # type: ignore
    @property
    def time_humanreadable(self) -> datetime:
        return datetime.fromtimestamp(
            self.time, timezone.utc
        )

    cpu_state: CpuState | None = None
    memory_state: MemoryState | None = None
    io_state: NetState | None = None
    gpu_state: list[GpuState] | None = None
    net_state: list[NetState] | None = None
    processes: list[Process] | None = None
    gps_coordinates: GpsCoordinates | None = None
    pods: Pods | None = None
