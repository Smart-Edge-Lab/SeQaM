import logging
from datetime import datetime

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union, Tuple

logger = logging.getLogger(__name__)


class PortSummary(BaseModel):
    num_outputs: int
    num_inputs: int
    num_sensors: int
    num_adc: int
    peak_period: int
    batches: int

class LastReply(BaseModel):
    unixts: int
    age: int
    delay: int

class NtpSource(BaseModel):
    lastreply: LastReply
    dns: int

class NtpClient(BaseModel):
    source: List[NtpSource]

class SystemTime(BaseModel):
    hour: int
    minute: int
    second: int
    day: int
    month: int
    year: int
    dow: int

class Clock(BaseModel):
    running: int
    unixts: int
    correction_coefficient: float
    ntpclient: NtpClient
    systemtime: SystemTime
    localtime: SystemTime

class Ip4(BaseModel):
    ipcfg: Tuple[int, str]
    max_sock_cnt: int

class Ip6(BaseModel):
    addr: List[Any]

class HttpTask(BaseModel):
    taskId: int
    time: int
    locked: int
    free: int
    keep_alive: int

class ResolverResult(BaseModel):
    ip: str
    af: int

class Resolver(BaseModel):
    query: Optional[str]
    state: int
    timeout: int
    ttl: int
    result: List[ResolverResult]

class DnsState(BaseModel):
    syslog: List[int]
    ipacl: List[int]
    traps: List[int]
    wdog: List[int]
    smtp: List[int]
    resolver: List[Resolver]

class DisplaySensor(BaseModel):
    name: str
    vector: str

class Has(BaseModel):
    amp_meter: int
    amp_diff: int
    amp_rcmb: int
    amp_neutral: int
    messages: int
    beeper: int
    snmp: int
    gsm: int
    sntp: int
    email: int
    twin: int
    ets: int
    slave: int
    serialconsole: int
    ext12vout: int
    ext3vout: int
    brightness: int
    buttonlock: int
    internal_temp: int
    display: int
    display_sensor_ext: Optional[List[List[DisplaySensor]]] = None
    fan: int
    ovp: int
    tlsopts: int
    alt_rel_inp_leds: int

class Buttons(BaseModel):
    ok: int
    select: Optional[int] = None

class Bank(BaseModel):
    size: int
    name: str
    ports: List[int]
    power: int
    fuse: Optional[Any] = None

class Flash(BaseModel):
    id: int
    page_size: int
    page_num: int

class Hardware(BaseModel):
    num_powerports: int
    num_inputs: int
    num_idt: int
    num_slave_idt: int
    outlet_name: str
    has: Has
    buttons: Buttons
    outtype: int
    poe: int
    stopinput: Optional[Any]
    dhcp_cont_fail: int
    device_sensors: Dict[str, Any]
    banks: List[Bank]
    single_ovp: Optional[int] = None
    power: List[Dict[str, List[Any]]]
    powersupply: Dict[str, List[Any]]
    flash: Flash

class SensorValueOptions(BaseModel):
    sumRowIndex: Optional[int]
    valid: int

class SensorValue(BaseModel):
    type: int
    num: int
    index: int
    options: SensorValueOptions
    values: List[Any]

class Output(BaseModel):
    name: str
    state: int
    sw_cnt: int
    type: int
    batch: List[int]
    wdog: List[Optional[Union[int, str]]]

class EnergyData(BaseModel):
    inputs: List[Any]
    adc: Optional[List[Any]] = None
    port_summary: PortSummary
    clock: Clock
    ip4: Optional[Ip4] = None
    ip6: Optional[Ip6] = None
    phy_regs: Optional[Dict[str, str]] = None
    http: Optional[List[HttpTask]] = None
    dns_state: Optional[DnsState] = None
    hardware: Hardware
    sensor_values: List[SensorValue]
    version: List[List[int]]
    outputs: List[Output]


class KeyEnergyConsumptionValues(BaseModel):
    device_name: str | None = None
    time: datetime | None = None
    Voltage: float | None = Field(..., description="The current electrical potential supplied to the device.")
    Current: float | None = Field(..., description="The amount of electrical current being drawn by the connected device.")
    Active_Power: float | None = Field(..., description="The real power being used by the device to do work (in W).")
    Apparent_Power: float | None = Field(..., description="The total power in the circuit, which includes both active and reactive power.")
    Power_Factor: float | None = Field(..., description="The ratio of active power to apparent power. A value of 1.0 indicates perfect efficiency.")
    Total_Energy: float | None = Field(..., description="The cumulative energy consumption over time (in kWh).")

    @classmethod
    def from_sensor_values(cls, sensor_values: List[SensorValue]) -> 'KeyEnergyConsumptionValues | None':
        try:
            def get_v(data_point: Any) -> float:
                if isinstance(data_point, dict):
                    v = data_point.get('v')
                    return float(v) if v else 0.0
                elif hasattr(data_point, 'v'):
                    return float(data_point.v)
                return 0.0

            base_values = sensor_values[0].values[0]

            # Extract raw values
            voltage_raw = get_v(base_values[0])
            current_raw = get_v(base_values[8])
            active_power_raw = get_v(base_values[4])
            apparent_power_raw = get_v(base_values[10])
            power_factor_raw = get_v(base_values[18])
            total_energy_raw = get_v(base_values[12])

            # Perform conversions
            total_energy_kwh = total_energy_raw / 1000 if total_energy_raw is not None else None

            return cls(
                Voltage=voltage_raw,
                Current=current_raw,
                Active_Power=active_power_raw,
                Apparent_Power=apparent_power_raw,
                Power_Factor=power_factor_raw,
                Total_Energy=total_energy_kwh,
            )
        except (IndexError, TypeError, KeyError) as e:
            logger.warning(f"Could not extract key energy values due to an error: {e}")
            return None
