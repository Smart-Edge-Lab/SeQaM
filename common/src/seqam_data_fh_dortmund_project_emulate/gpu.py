from pydantic import BaseModel


class GpuProcess(BaseModel):
    pid: int
    used_gpu_memory: int | None = None
    gpu_instance_id: int
    compute_instance_id: int


class GpuState(BaseModel):
    index: int
    name: str
    total_memory: int
    free_memory: int
    used_memory: int
    gpu_utilization: float | None = None
    memory_utilization: float | None = None
    power_usage: float | None = None
    temperature: float | None = None
    processes: list[GpuProcess] | None = None

