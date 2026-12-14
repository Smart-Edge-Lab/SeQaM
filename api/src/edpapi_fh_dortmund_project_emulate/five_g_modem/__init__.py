from pydantic import BaseModel, Field


# This file contains Pydantic models generated from a sample JSON structure
# representing the status of a 5G modem. These models can be used with frameworks
# like FastAPI or for data validation and settings management in Python applications.

class Signal(BaseModel):
    """
    Represents the signal quality metrics of the SIM card.
    """
    slot: int
    sinr: int | None = None
    rssi: int | None = None
    strength: int
    rsrq: int | None = None
    timestamp: int
    mode: int
    rsrp: int | None = None
    network_type: str


class Result(BaseModel):
    """
    Contains the main data payload from the API result.
    """
    level: dict[str, dict[str, list[int]]]
    signals: list[Signal]


class ModemStatus(BaseModel):
    """
    The root model for the entire JSON RPC response.
    """
    id: int
    jsonrpc: str
    result: Result
