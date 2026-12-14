from datetime import datetime

from pydantic import BaseModel


class RouterLoad(BaseModel):
    host: str
    time: datetime
    nic: str
    bytes_sent: int
    bytes_recv: int
    cum_bytes_sent: int
    cum_bytes_recv: int
    time_diff: float
