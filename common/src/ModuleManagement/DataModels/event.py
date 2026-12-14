from enum import Enum
from typing import Any

from pydantic import BaseModel

from ModuleManagement.Constants import StressEventConstants


def is_private_field(field_name: str) -> bool:
    return (
        field_name in ('action', 'experiment_context')
    )


def is_hidden_field(field_name: str) -> bool:
    return (
        field_name.startswith('hidden_') or
        is_private_field(field_name)
    )

class Event(BaseModel):
    action: str
    experiment_context: dict[str, str] | None = None
    comment: str | None = None

    def payload(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)

    def get_console_command(self) -> str:
        command = [
            self.action
        ] + [f'{k}:{v}' for k, v in self.payload().items() if not is_private_field(k)]
        return ' '.join(command)


class Protocol(str, Enum):
    tcp = 'tcp'
    udp = 'udp'


class StartCea(Event):
    client_count: int
    client_dm_id: str = "f29ba9a3-ccf5-4ffb-8cf5-59c5c680566d"
    client_cores: int
    client_cpu_ops: int
    client_instruction_type: int = 0
    client_profile: int = 0
    request_size: int
    wait_time: int
    server_dm_id: str = "f29ba9a3-ccf5-4ffb-8cf5-59c5c680566d"
    server_cores: int
    server_cpu_ops: int
    server_instruction_type: int = 0
    server_profile: int = 0
    response_size: int
    protocol: Protocol

    def to_service_payload(self) -> dict[str, Any]:
        return {
          "numberOfClients": self.client_count,
          "clientDmId": self.client_dm_id,
          "numberOfClientCores": self.client_cores,
          "numberOfClientInstructions": self.client_cpu_ops,
          "typeOfClientInstructions": self.client_instruction_type,
          "clientProfile": self.client_profile,
          "requestSize": self.request_size,
          "waitTime": self.wait_time,
          "serverDmId": self.server_dm_id,
          "numberOfServerCores": self.server_cores,
          "numberOfServerInstructions": self.server_cpu_ops,
          "typeOfServerInstructions": self.server_instruction_type,
          "serverProfile": self.server_profile,
          "responseSize": self.response_size,
          "networkProtocol": 1 if self.protocol == Protocol.tcp else 2,
        }


class HelpEvent(Event):
    command: str | None = None


class HelloEvent(Event):
    pass


class StrEnum(str, Enum):
    def __str__(self) -> str:
        return str(self.value)

    def __repr__(self) -> str:
        return str(self.value)


class DeviceType(StrEnum):
    ue = 'ue'
    server = 'server'
    router = 'router'
    five_g_ue = '5g_ue'
    wifi_ue = 'wifi_ue'
    energy_meter = 'energy_meter'
    benchmark_client = 'benchmark_client'
    mqtt_broker = 'mqtt_broker'


class Module(StrEnum):
    experiment_dispatcher = "experiment_dispatcher"
    sap = 'sap'


class DeviceEvent(Event):
    src_device_type: DeviceType
    src_device_name: str


class FiveGModemVendor(str, Enum):
    teltonika = 'teltonika'
    GL = 'GL'
    quectel = 'quectel'
    direct = 'direct'

    def __str__(self) -> str:
        return str(self.value)
    def __repr__(self) -> str:
        return str(self.value)


class WatchDeviceEvent(DeviceEvent):
    interval: int
    metrics: str | None = None
    vendor: FiveGModemVendor = FiveGModemVendor.direct
    emulate: bool = False
    token: str | None = None
    benchmarking_service_name: str = 'x'
    benchmarking_network_weight: float = 1.0
    benchmarking_compute_weight: float = 1.0
    benchmarking_energy_weight: float = 0.0
    benchmarking_co2_weight: float = 1.0
    benchmarking_cpu_load_weight: float = 1.0
    benchmarking_cpu_pressure_weight: float = 1.0
    benchmarking_cpu_ops: int = 100
    benchmarking_data_size: int = 1000
    hidden_handler_id: str | None = None
    hidden_request_started_at: float | None = None
    hidden_request_ended_at: float | None = None


class StopWatchEvent(DeviceEvent):
    """
    stop watch event
    """
    hidden_handler_id: str | None = None


class StopCpuLoadEvent(DeviceEvent):
    pass


class StopNetworkLoadEvent(DeviceEvent):
    pass


class SetBsPowerEvent(DeviceEvent):
    power: int


class SshEvent(DeviceEvent):
    command: str


class EdpEvent(Event):
    module: Module = Module.experiment_dispatcher


class Source(str, Enum):
    file = 'file'
    cache = 'cache'

    def __str__(self) -> str:
        return str(self.value)


class StartModuleEvent(EdpEvent):
    source: Source = Source.file

    def payload(self) -> dict[str, Any]:
        p = super(StartModuleEvent, self).payload()
        p.update(
            {
                "start": "True",
            }
        )
        return p


class StopModuleEvent(EdpEvent):
    def payload(self) -> dict[str, Any]:
        p = super(StopModuleEvent, self).payload()
        p.update(
            {
                "start": "False",
            }
        )
        return p


class ExitEdpEvent(EdpEvent):
    pass


class DurableEvent(Event):
    time: str

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        if not self.time.endswith(tuple(StressEventConstants.TIME_UNITS)):
            raise ValueError("Time unit is wrong.")


class NopEvent(DurableEvent):
    pass


class StressMode(str, Enum):
    static = 'stat'
    random = 'rand'
    increasing = 'inc'
    decreasing = 'dec'

    def __str__(self) -> str:
        return str(self.value)


class StressEvent(DurableEvent, DeviceEvent):
    # This class is used to represent a stress event that can be applied to the infrastructure.
    # It is used to store the details of the event and to validate the event before applying it.

    # Required fields that must be present in the event
    load: str
    mode: StressMode | None = None
    random_seed: int | None = None
    load_min: int | None = None
    load_max: int | None = None
    load_step: int | None = None
    time_step: int | None = None


class CpuLoadEvent(StressEvent):
    cores: int
    pods: int = 1

class GpuLoadEvent(DeviceEvent):
    rps: int
    duration: int = 30
    warmup: bool = True
    max_concurrent: int = 32

class MemoryLoadEvent(StressEvent):
    workers: int

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        if not self.load.endswith(tuple(StressEventConstants.MEMORY_UNITS)):
            raise ValueError("Memory load is wrong. Please send a number followed by a unit (b, k, m, g)")


class NetworkEvent(DurableEvent, DeviceEvent):
    interface: str | None = None


class ExtendedNetworkEvent(NetworkEvent):
    dst_device_type: DeviceType | None = None
    dst_device_name: str | None = None


class MigrateEvent(ExtendedNetworkEvent):
    pass


class ConnectEvent(ExtendedNetworkEvent):
    pass


class DisconnectEvent(ExtendedNetworkEvent):
    pass


class ChangeBandwidthEvent(NetworkEvent):
    bandwidth: str


class GenerateNetworkLoadEvent(ExtendedNetworkEvent, StressEvent):
    hidden_destination_host: str | None = None
    udp: bool = False


class EventFactory:
    ACTION_TO_EVENT_CLASS: dict[str, type[Event]] = {
        'help': HelpEvent,
        'hello': HelloEvent,
        'ssh': SshEvent,
        'start_module': StartModuleEvent,
        "exit": ExitEdpEvent,
        "stop_module": StopModuleEvent,
        'start_cea': StartCea,

        "cpu_load": CpuLoadEvent,
        "memory_load": MemoryLoadEvent,
        "gpu_load": GpuLoadEvent,

        "network_bandwidth": ChangeBandwidthEvent,
        "network_load": GenerateNetworkLoadEvent,
        "migrate": MigrateEvent,
        "connect": ConnectEvent,
        "disconnect": DisconnectEvent,
        "watch_device": WatchDeviceEvent,
        "stop_watch": StopWatchEvent,
        "stop_cpu_load": StopCpuLoadEvent,
        "stop_network_load": StopNetworkLoadEvent,
        'set_bs_power': SetBsPowerEvent,
        'nop': NopEvent,
    }

    @classmethod
    def create(cls, **kwargs: Any) -> Event:
        action = kwargs.get('action', '').lower()
        return cls.ACTION_TO_EVENT_CLASS[action](**kwargs)
