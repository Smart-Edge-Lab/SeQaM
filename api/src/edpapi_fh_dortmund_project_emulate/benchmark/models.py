from datetime import datetime
from typing import List, Optional, Literal, Union

from pydantic import BaseModel
from enum import Enum


class SystemMetricsBenchmark(BaseModel):
    node_name: str
    cluster_id: str
    util: float
    pressure: float
    steal: float
    cores: float
    pods: float


class ClusterScore(BaseModel):
    cluster_id: str
    score: float


class NodeScore(ClusterScore):
    node_name: str


class OverallSystemMetricsBenchmark(BaseModel):
    raw: list[SystemMetricsBenchmark]
    normalized: list[SystemMetricsBenchmark]
    node_scores: list[NodeScore]
    cluster_scores: list[ClusterScore]


class Score(BaseModel):
    ip: str
    port: int
    score: float
    service_name: str
    co2_rank: float | None
    cluster_id: str


class BenchmarkScores(BaseModel):
    request_init_time: datetime | None = None
    request_end_time: datetime | None = None
    request_duration: float | None = None
    scores: dict[str, Score] = {}
    BENCHMARKING_IN_PROGRESS: bool
    ACTUAL_CLIENT_BENCHMARK_COUNT: int
    DESIRED_CLIENT_BENCHMARK_COUNT: int

# -------- Request Models --------

class Coordinates(BaseModel):
    lat: float
    lon: float


class HardwareReference(BaseModel):
    cpu_cores: int
    ram_gb: int
    gpu_available: bool


class AvailablePlatform(BaseModel):
    platform_id: str
    name: str
    provider: str
    location: str
    country: str
    region: str
    coordinates: Coordinates
    hardware_reference: HardwareReference


class PlatformData(BaseModel):
    available_platforms: List[AvailablePlatform]


class WorkloadRequirements(BaseModel):
    cpu_cores: int
    memory_gb: int

class PlacementMethod(str, Enum):
    WEIGHTED = "weighted"
    LATENCY = "latency"

class PlacementRequest(BaseModel):
    workload_id: str
    workload_requirements: WorkloadRequirements
    optimization_criteria: str
    platform_data: PlatformData
    method: PlacementMethod = PlacementMethod.WEIGHTED


# -------- Response Models --------

class RankedPlatform(BaseModel):
    platform_id: str
    confidence_score: float


class PlacementMetadata(BaseModel):
    processing_time_ms: int
    optimization_criteria: str
    returned_platforms: int


class PlacementResponse(BaseModel):
    success: bool
    request_id: str
    timestamp: datetime
    workload_id: str
    ranked_platforms: List[RankedPlatform]
    metadata: PlacementMetadata
    error: Optional[str] = None


class WifiValue(BaseModel):
    ts: int
    rssi: Optional[int]


class FiveGValue(BaseModel):
    ts: int
    rsrp: float
    rsrq: float
    snr: float


class WifiNicMetric(BaseModel):
    nic_id: str   # wlan0, wlan1, wlan2
    values: List[WifiValue]


class FiveGNicMetric(BaseModel):
    nic_id: Literal["5G"]
    values: List[FiveGValue]


NicMetric = Union[WifiNicMetric, FiveGNicMetric]


class NetworkLatency(BaseModel):
    ts: int
    network_time_sec: float
    worker_node_host: str
    client_host: str
    client_name: str


class NetworkMetricMetadata(BaseModel):
    window_samples: int
    benchmark_data_sent_b: Optional[int]


class NetworkMetricPayload(BaseModel):
    nic_metrics: List[NicMetric]
    network_latency: List[NetworkLatency]


class NetworkMetricsResponse(BaseModel):
    metadata: NetworkMetricMetadata
    payload: NetworkMetricPayload