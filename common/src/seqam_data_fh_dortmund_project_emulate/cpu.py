from datetime import datetime
from typing import Annotated

from fastapi import Body
from pydantic import BaseModel


class CpuCoreTime(BaseModel):
    idle: float | None = None
    user: float | None = None #  time spent in user mode.
    system: float | None = None #  time spent in kernel mode.
    nice: float | None = None
    iowait: float | None = None
    irq: float | None = None
    softirq: float | None = None
    steal: float | None = None
    guest: float | None = None
    guest_nice: float | None = None


class CpuCoreTemperature(BaseModel):
    label: str
    temperature: float


class Pressure(BaseModel):
    avg10: float = 0.00
    avg60: float = 0.00
    avg300: float = 0.00
    total: int = 0
    diff200ms: int = 0


class CpuLoad(BaseModel):
    core: int
    percentage: Annotated[float, Body(description='load of CPU core as percent')]


class Cpu(BaseModel):
    """
    .. code-block:: json
        {
            "cpu-load": [
              {
                "core": 0,
                "percentage": 10
              }
            ],
            "t0": 1722235579726,
            "t1": 1722235699726,
            "t1-t0": 120000
        }
    """
    cpu_load: Annotated[list[CpuLoad], Body(alias='cpu-load')]
    t0: Annotated[float, Body(description='measurement start time')]
    t0_datetime: Annotated[datetime | None, Body(description='measurement start time as datetime')] = None
    t1: Annotated[float, Body(description='measurement end time')]
    t1_datetime: Annotated[datetime | None, Body(description='measurement end time as datetime')] = None
    t1_t0: Annotated[float, Body(
        description='difference between t1 and t0',
        alias='t1-t0'
    )]


class CpuState(BaseModel):
    cpu: Cpu | None = None
    core_times: list[CpuCoreTime] | None = None
    core_times_diff200ms: CpuCoreTime | None = None
    core_temperatures: list[CpuCoreTemperature] | None = None
    pressure_some: Pressure | None = None
    pressure_full: Pressure | None = None
