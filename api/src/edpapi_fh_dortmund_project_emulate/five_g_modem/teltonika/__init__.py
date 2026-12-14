"""Pydantic models for Teltonika 5G modem data."""
from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class CellInfo(BaseModel):
    """Pydantic model for cell information."""
    lac: str
    mcc: str
    rsrp: int
    ue_state: int
    bandwidth: str
    sinr: int
    rsrq: int
    nr_arfcn: int = Field(alias='nr-arfcn')
    cellid: str
    mnc: str
    earfcn: str
    uarfcn: str
    arfcn: str
    pcid: int
    tac: str


class ServiceModes(BaseModel):
    """Pydantic model for service modes."""
    four_g: List[str] = Field(alias='4G')
    three_g: List[str] = Field(alias='3G')
    five_g_sa: List[str] = Field(alias='5G_SA')
    five_g_nsa: List[str] = Field(alias='5G_NSA')


class CaSignal(BaseModel):
    """Pydantic model for CA signal."""
    band: str
    bandwidth: str
    frequency: int


class TeltonikaModemData(BaseModel):
    """Pydantic model for Teltonika modem data."""
    operators_scan: bool
    pinleft: int
    operator_state: str
    wwan_gnss_conflict: bool
    sim_count: int
    modem_state_id: int
    pinstate: str
    manufacturer: str
    mobile_dfota: bool
    auto_2g_bands: bool
    sinr: int
    state_id: int
    sim_switch_enabled: bool
    conntype: str
    state: str
    temperature: int
    serial: str
    imsi: str
    is_busy: int
    cellid: str
    mode: int
    ipv6: bool
    primary: bool
    builtin: bool
    simstate_id: int
    netstate_id: int
    simstate: str
    txbytes: int
    nr5g_sa_disabled: bool
    rsrp: int
    rxbytes: int
    cell_info: List[CellInfo]
    mobile_stage: int
    data_conn_state_id: int
    oper: str
    csd: bool
    operator: str
    version: str
    model: str
    busy_state: str
    imei: str
    data_off: bool
    active_sim: int
    busy_state_id: int
    low_signal_reconnect: bool
    pukleft: int
    rssi: int
    name: str
    service_modes: ServiceModes
    pinstate_id: int
    rsrq: int
    data_conn_state: str
    ca_signal: List[CaSignal]
    baudrate: int
    provider: str
    multi_apn: bool
    framed_routing: bool
    band: str
    lac: str
    id: str
    operator_state_id: int
    auto_5g_mode: bool
    sc_band_av: str
    netstate: str
    volte_supported: bool
    ntype: str
    tac: str
    dynamic_mtu: bool
    iccid: str
    no_ussd: bool
    auto_3g_bands: bool
    volte: bool
    signal: int


class TeltonikaModemResponse(BaseModel):
    """Pydantic model for Teltonika modem response."""
    success: bool
    data: List[TeltonikaModemData]
