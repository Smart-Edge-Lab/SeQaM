from datetime import datetime

from pydantic import BaseModel


class NetSpyData(BaseModel):
    data_size_mb: float
    avg_packet_size: float
    avg_packet_rate: float
    packet_count: float
    throughput: float
    utilization: float


class NetSpyMetrics(BaseModel):
    time: datetime
    name: str | None
    up: NetSpyData
    dn: NetSpyData
