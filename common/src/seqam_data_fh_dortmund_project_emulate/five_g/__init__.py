from datetime import datetime

from pydantic import BaseModel


class ParsedUeRtt(BaseModel):
    time: datetime | None = None
    min: float
    min_unit: str
    avg: float
    avg_unit: str
    max: float
    max_unit: str


class ParsedUeStatus(BaseModel):
    ue_name: str | None = None
    request_started_at: float | None = None
    request_ended_at: float | None = None
    time: datetime
    status: str
    ip: str
    PCI: str
    RSRP: float
    RSRP_unit: str
    RSRQ: float
    RSRQ_unit: str
    SNR: float
    SNR_unit: str
    strength: float | None = None
    LATITUDE: float | None = None
    LONGITUDE: float | None = None
    Timestamp: datetime
