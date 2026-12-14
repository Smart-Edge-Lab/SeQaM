from datetime import datetime
from typing import List

from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics


def export_experiment_to_csv(
    data: List[ExperimentStatistics],
    span_name: str = 'e2e-latency',
    minimal_segment_duration: float = 1000.0,
) -> str:
    rows = [
        'provider,\tTime,\tSize,\tRTT,\tRSRP,\tRSRQ,\tSINR,\tLatitude,\tLongitude,\tSpeed'
    ]

    for e in data:
        ue_statuses = sorted(e.five_g_ue_status or [], key=lambda x: x.request_started_at or 0)
        metrics = sorted(e.metrics or [], key=lambda x: x.time)
        span_stats = e.span_statistics or []
        e2e_span = next((item for item in span_stats if item.name == span_name), None)
        spans = e2e_span.raw_data if e2e_span and e2e_span.raw_data else []

        for span in spans:
            t_span = span.timestamp  # ms
            
            # Find nearest UE status within threshold
            matching_ue = None
            min_ue_diff = float('inf')
            for ue in ue_statuses:
                if ue.request_started_at is not None:
                    t_ue = ue.request_started_at * 1000
                    diff = abs(t_ue - t_span)
                    if diff <= minimal_segment_duration:
                        if diff < min_ue_diff:
                            min_ue_diff = diff
                            matching_ue = ue
                    elif t_ue > t_span + minimal_segment_duration:
                        break
            
            if not matching_ue:
                continue
                
            # Find nearest metric within threshold
            matching_metric = None
            min_metric_diff = float('inf')
            for m in metrics:
                if m.gps_coordinates:
                    pc_time_str = m.gps_coordinates.pc_time
                    try:
                        try:
                            t_metric = float(pc_time_str) * 1000
                        except ValueError:
                            t_metric = datetime.fromisoformat(pc_time_str).timestamp() * 1000
                            
                        diff = abs(t_metric - t_span)
                        if diff <= minimal_segment_duration:
                            if diff < min_metric_diff:
                                min_metric_diff = diff
                                matching_metric = m
                        elif t_metric > t_span + minimal_segment_duration:
                            break
                    except Exception:
                        continue
            
            if not matching_metric:
                continue
            
            # Found triplet
            t_ue = (matching_ue.request_started_at or 0) * 1000
            gps_coordinates = matching_metric.gps_coordinates
            pc_time_str = gps_coordinates.pc_time if gps_coordinates else '0'
            try:
                t_metric = float(pc_time_str) * 1000
            except ValueError:
                t_metric = datetime.fromisoformat(pc_time_str).timestamp() * 1000
            
            avg_time_ms = (t_ue + t_span + t_metric) / 3
            time_val = datetime.fromtimestamp(avg_time_ms / 1000.0).isoformat()
            
            provider = matching_ue.ue_name or ""
            size = span.tags.get("Size", "")
            rtt = span.duration
            rsrp = matching_ue.RSRP
            rsrq = matching_ue.RSRQ
            sinr = matching_ue.SNR
            lat = gps_coordinates.latitude if gps_coordinates else None
            lon = gps_coordinates.longitude if gps_coordinates else None
            speed = gps_coordinates.speed_kmh_raw if gps_coordinates else None
            
            rows.append(f'{provider},\t{time_val},\t{size},\t{rtt},\t{rsrp},\t{rsrq},\t{sinr},\t{lat},\t{lon},\t{speed}')

    return "\n".join(rows)
