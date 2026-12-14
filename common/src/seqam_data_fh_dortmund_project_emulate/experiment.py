from datetime import datetime

from pydantic import BaseModel, computed_field

from seqam_data_fh_dortmund_project_emulate import ms_to_datetime
from seqam_data_fh_dortmund_project_emulate.energy import KeyEnergyConsumptionValues
from seqam_data_fh_dortmund_project_emulate.metric.router import RouterLoad
from seqam_data_fh_dortmund_project_emulate.span import SpanStatistics
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeRtt, ParsedUeStatus
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState, ClockDrift
from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyMetrics
from seqam_data_fh_dortmund_project_emulate.wifi import WiFiMetrics
from seqam_data_fh_dortmund_project_emulate.mqtt import MqttMessage


class ExperimentStatistics(BaseModel):
    commands: list[str]
    indexes: list[int]
    start_time: int

    @computed_field  # type: ignore
    @property
    def start_time_human_readable(self) -> datetime:
        return ms_to_datetime(self.start_time)

    end_time: int

    @computed_field  # type: ignore
    @property
    def end_time_human_readable(self) -> datetime:
        return ms_to_datetime(self.end_time)

    @computed_field  # type: ignore
    @property
    def duration(self) -> int:
        return self.end_time - self.start_time

    span_statistics: list[SpanStatistics] | None = None
    metrics: list[SystemState] | None = None
    clock_drifts: list[ClockDrift] | None = None
    router_metrics: list[RouterLoad] | None = None
    net_spy_metrics: list[NetSpyMetrics] | None = None
    five_g_ue_status: list[ParsedUeStatus] | None = None
    five_g_ue_rtt: list[ParsedUeRtt] | None = None
    wifi_metrics: list[WiFiMetrics] | None = None
    energy_consumption: list[KeyEnergyConsumptionValues] | None = None
    mqtt_messages: list[MqttMessage] | None = None
