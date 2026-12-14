from datetime import datetime

from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.net import NetState


def get_metrics_by_nic(interfaces: list[NetState]) -> dict[str, NetState]:
    metrics_by_nic = {}
    for ns in interfaces:
        metrics_by_nic[ns.nic] = ns
    return metrics_by_nic


def enrich_net_states_with_bps(
    current_metrics: list[NetState],
    last_metrics: list[NetState],
    cur_time: float,
    prev_time: float,
) -> None:
    current_metrics_by_nic = get_metrics_by_nic(current_metrics)
    last_metrics_by_nic = get_metrics_by_nic(last_metrics)
    for nic, ns in current_metrics_by_nic.items():
        last_ns = last_metrics_by_nic.get(nic)
        if not last_ns:
            continue
        last_cum_bytes_sent = last_ns.bytes_sent if last_ns else 0
        metrics_time = (cur_time - prev_time) if prev_time else 1.0
        ns.bytes_sent_per_second = (
            (ns.bytes_sent - last_cum_bytes_sent) / metrics_time
            if ns.bytes_sent >= last_cum_bytes_sent
            else (last_ns.bytes_sent_per_second if last_ns else 0)
        )
        last_cum_bytes_recv = last_ns.bytes_recv if last_ns else 0
        ns.bytes_recv_per_second = (
            (ns.bytes_recv - last_cum_bytes_recv) / metrics_time
            if ns.bytes_recv >= last_cum_bytes_recv
            else (last_ns.bytes_recv_per_second if last_ns else 0)
        )
        bandwidth_in_bytes = ns.bandwidth / 8.0 if ns.bandwidth else None
        ns.up_link_utilization = (
            100.0 * ns.bytes_sent_per_second / bandwidth_in_bytes
            if ns.bytes_sent_per_second and bandwidth_in_bytes else None
        )
        ns.dn_link_utilization = (
            100.0 * ns.bytes_recv_per_second / bandwidth_in_bytes
            if ns.bytes_recv_per_second and bandwidth_in_bytes else None
        )


def save_to_router_load(cur_time: float, current_interface_metrics: list[NetState], device_name_and_type: str, prev_time: float) -> None:
    db_service = DbService()
    db_service.ainsert_dicts(f'{DB_NAME}.router_load',
        [
            dict(
                host=device_name_and_type,
                time=datetime.fromtimestamp(cur_time),
                nic=ns.nic,
                bytes_sent=int(ns.bytes_sent_per_second or 0),
                bytes_recv=int(ns.bytes_recv_per_second or 0),
                cum_bytes_sent=ns.bytes_sent,
                cum_bytes_recv=ns.bytes_recv,
                time_diff=cur_time - (prev_time or 0),
            )
            for ns in current_interface_metrics
        ]
    )
