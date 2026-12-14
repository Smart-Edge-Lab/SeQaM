from typing import Any
from pydantic import BaseModel


class WiFiInterfaceMetrics(BaseModel):
    iface: str
    connected: bool | None = None
    ssid: str | None = None
    bssid: str | None = None
    freq_mhz: int | None = None
    rssi_dbm: int | None = None
    tx_bitrate_mbps: float | None = None
    error: str | None = None
    detail: str | None = None


class WiFiMetrics(BaseModel):
    ts: float
    wifi: list[WiFiInterfaceMetrics]
