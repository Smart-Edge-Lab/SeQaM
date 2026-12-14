import csv
import json
import os
import sys
from datetime import datetime
from typing import Any

import requests
from pydantic import BaseModel

ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, 'common/src'))
sys.path.insert(0, ROOT_PATH)


from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics


CACHE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), 'cache'))


class CsvRow(BaseModel):
    trace_id: str
    provider: str
    time: str
    size: int
    spans: dict[str, float]
    RSRP: float
    RSRQ: float
    SINR: float
    latitude: float
    longitude: float
    speed: float


def url_to_filename(url: str) -> str:
    """
    Converts a url to a filename usable on linux and Windows os
    """
    return url.replace(':', '_').replace('/', '_').replace(
        '?', '_'
    ).replace('&', '_').replace('=', '_')


def get_data(url: str) -> Any:
    file_path = os.path.join(CACHE_PATH, url_to_filename(url) + '.json')
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            return json.load(f)
    text = requests.get(url).text
    with open(file_path, 'w') as f:
        f.write(text)
    return json.loads(text)


def export_experiment_to_csv(
    data: list[ExperimentStatistics]
) -> list[CsvRow]:
    traces: dict[str, CsvRow] = {}
    all_statuses = []
    all_metrics = []
    for e in data:
        if e.five_g_ue_status:
            all_statuses.extend(e.five_g_ue_status)
        if e.metrics:
            all_metrics.extend(e.metrics)

    trace_start_times: dict[str, float] = {}

    for e in data:
        if not e.span_statistics:
            continue
        for s in e.span_statistics:
            if not s.raw_data:
                continue
            for r in s.raw_data:
                trace_id = r.trace_id
                if trace_id not in traces:
                    traces[trace_id] = CsvRow(
                        trace_id=trace_id,
                        provider='',
                        time='',
                        size=0,
                        spans={},
                        RSRP=0,
                        RSRQ=0,
                        SINR=0,
                        latitude=0,
                        longitude=0,
                        speed=0,
                    )
                row = traces[trace_id]
                row.spans[r.name or ''] = r.duration

                p = r.tags.get('network.provider', '')
                if p:
                    row.provider = p
                s = r.tags.get('frame.size_bytes')
                if s:
                    row.size = s

                ts = r.timestamp / 1000.0
                if trace_id not in trace_start_times or ts < trace_start_times[trace_id]:
                    trace_start_times[trace_id] = ts

    for trace_id, row in traces.items():
        start_time = trace_start_times.get(trace_id)
        if start_time:
            row.time = datetime.fromtimestamp(start_time).isoformat(timespec='milliseconds')

            relevant_statuses = [s for s in all_statuses if s.request_started_at is not None]
            if row.provider:
                p_statuses = [s for s in relevant_statuses if s.ue_name == row.provider]
                if p_statuses:
                    relevant_statuses = p_statuses

            if relevant_statuses:
                nearest_s = min(relevant_statuses, key=lambda x: abs(x.request_started_at - start_time))
                row.RSRP = nearest_s.RSRP
                row.RSRQ = nearest_s.RSRQ
                row.SINR = nearest_s.SNR

            relevant_metrics = [m for m in all_metrics if m.time is not None and m.gps_coordinates is not None]
            if relevant_metrics:
                nearest_m = min(relevant_metrics, key=lambda x: abs(x.time - start_time))
                row.latitude = nearest_m.gps_coordinates.latitude
                row.longitude = nearest_m.gps_coordinates.longitude
                row.speed = nearest_m.gps_coordinates.speed_kmh_raw

    return list(traces.values())


def format_csv_file(rows: list[CsvRow]) -> str:
    """
    Formats a list of rows into a csv file with the following columns:
    trace_id, provider, Time, avg(Size), avg(Span1), avg(Span2), ..., RSRP, RSRQ, SINR, Latitude, Longitude, Speed, count(Size), count(Span1), count(Span2), ..., count(RSRP), count(RSRQ), count(SINR), count(Latitude), count(Longitude), count(Speed),

    where trace_id, provider and time are strings from the CsvRow,
    avg(Size) is the average value of `CsvRow.size` values,
    avg(Span1) is the average value of `CsvRow.spans` values for the first key,
    avg(Span2) is the average value of `CsvRow.spans` values for the second key,
    and so on,
    RSRP is the nearest value of `CsvRow.RSRP` values,
    RSRQ is the nearest value of `CsvRow.RSRQ` values,
    SINR is the nearest value of `CsvRow.SINR` values,
    Latitude is the nearest value of `CsvRow.latitude` values,
    Longitude is the nearest value of `CsvRow.longitude` values,
    Speed is the nearest value of `CsvRow.speed` values,
    count(*) are counts of all these values in appropriate lists
    """
    if not rows:
        return ""

    span_names = set()
    for row in rows:
        span_names.update(row.spans.keys())
    span_names = sorted(list(span_names))

    def avg(lst: list[float]) -> float:
        non_nones = [l for l in lst if l is not None] if lst else []
        return sum(non_nones) / len(non_nones) if non_nones else 0.0

    header = ['trace_id', 'provider', 'Time', 'Size']
    header.extend([f'{s}' for s in span_names])
    header.extend(['RSRP', 'RSRQ', 'SINR', 'Latitude', 'Longitude', 'Speed'])

    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(header)

    for row in rows:
        csv_row = [row.trace_id, row.provider, row.time, row.size]
        csv_row.extend([str(row.spans.get(s or '', '')) for s in span_names])
        csv_row.extend([str(row.RSRP), str(row.RSRQ), str(row.SINR), str(row.latitude), str(row.longitude), str(row.speed)])
        writer.writerow(csv_row)

    return output.getvalue()


if __name__ == '__main__':
    # url = 'http://localhost:8000/observations/apps/yolo-sequential?from_time=2026-04-20T08:30&to_time=2026-04-20T09:30&extra_statistics=false&raw_data=true&nanos=false&include=metrics,five_g_ue_status'
    url = 'http://203.0.113.10:8000/experiments/sequential-23.04.2026T10:07:23/apps/yolo-seq?extra_statistics=false&raw_data=true&nanos=false&include=metrics,five_g_ue_status'
    data = get_data(url)
    rows = export_experiment_to_csv([ExperimentStatistics(**d) for d in data])
    formatted = format_csv_file(rows)
    csv_file_path = os.path.join(CACHE_PATH, url_to_filename(url) + '.csv')
    with open(csv_file_path, 'w') as f:
        f.write(formatted)
