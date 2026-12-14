from typing import Annotated

from fastapi import Body
from pydantic import BaseModel

from seqam_data_fh_dortmund_project_emulate.cpu import CpuLoad
from seqam_data_fh_dortmund_project_emulate.memory import MemoryState
from seqam_data_fh_dortmund_project_emulate.net import NetState


class RouterMetrics(BaseModel):
    time: float | None = None
    interfaces: list[NetState]
    cpu: list[CpuLoad]
    memory: MemoryState
    base_metrics: dict[str, dict[str, str | int]]


class WatchRouterMetricsRequest(BaseModel):
    host: str | None = None
    delay: Annotated[float, Body(description='Pause between subsequent metric takes in seconds')]
