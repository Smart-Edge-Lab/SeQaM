from datetime import datetime, timezone

from pydantic import BaseModel

from seqam_5g_spy_data_fh_dortmund_project_emulate.utils import split_value_and_unit, to_float
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus


class CellInfo(BaseModel):
    PCI: str
    RSRP: str
    RSRQ: str
    SNR: str
    LATITUDE: str
    LONGITUDE: str
    Timestamp: datetime


class UeStatus(BaseModel):
    status: str
    ip: str
    cell_info: CellInfo


def parse(ue_status: UeStatus) -> 'ParsedUeStatus':
    rsrp, rsrp_unit = split_value_and_unit(ue_status.cell_info.RSRP)
    rsrq, rsrq_unit = split_value_and_unit(ue_status.cell_info.RSRQ)
    snr, snr_unit = split_value_and_unit(ue_status.cell_info.SNR)
    return ParsedUeStatus(
        time=datetime.now(timezone.utc),
        status=ue_status.status,
        ip=ue_status.ip,
        PCI=ue_status.cell_info.PCI,
        RSRP=rsrp,
        RSRP_unit=rsrp_unit,
        RSRQ=rsrq,
        RSRQ_unit=rsrq_unit,
        SNR=snr,
        SNR_unit=snr_unit,
        LATITUDE=to_float(ue_status.cell_info.LATITUDE),
        LONGITUDE=to_float(ue_status.cell_info.LONGITUDE),
        Timestamp=ue_status.cell_info.Timestamp,
    )


