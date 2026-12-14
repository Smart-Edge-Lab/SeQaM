from datetime import datetime, timezone

from pydantic import BaseModel

from seqam_5g_spy_data_fh_dortmund_project_emulate.utils import split_value_and_unit
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeRtt


class Rtt(BaseModel):
    min: str
    avg: str
    max: str


class UeRtt(BaseModel):
    RTT: Rtt


def parse(ue_rtt: UeRtt) -> 'ParsedUeRtt':
    min, min_unit = split_value_and_unit(ue_rtt.RTT.min)
    avg, avg_unit = split_value_and_unit(ue_rtt.RTT.avg)
    max, max_unit = split_value_and_unit(ue_rtt.RTT.max)
    return ParsedUeRtt(
        time=datetime.now(timezone.utc),
        min=min,
        min_unit=min_unit,
        avg=avg,
        avg_unit=avg_unit,
        max=max,
        max_unit=max_unit,
    )
