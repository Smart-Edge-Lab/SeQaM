from pydantic import BaseModel

from seqam_data_fh_dortmund_project_emulate.cpu import Pressure


class NetState(BaseModel):
    """
    bytes_sent: number of bytes sent
    bytes_recv: number of bytes received
    packets_sent: number of packets sent
    packets_recv: number of packets received
    """
    nic: str
    bytes_sent: int
    bytes_recv: int
    bytes_sent_per_second: float | None = None
    bytes_recv_per_second: float | None = None
    packets_sent: int | None = None
    packets_recv: int | None = None
    bandwidth: int | None = None
    up_link_utilization: float | None = None
    dn_link_utilization: float | None = None
    pressure_some: Pressure | None = None
    pressure_full: Pressure | None = None
