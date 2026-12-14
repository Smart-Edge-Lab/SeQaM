from datetime import datetime, timezone

from pydantic import computed_field

from seqam_data_fh_dortmund_project_emulate import Common


class Benchmark(Common):
    timestamp: float
    e2e: float
    network_time: float
    compute_time: float
    worker_node_host: str
    client_host: str
    client_name: str
    co2_rank: float | None = None
    energy_rank: float | None = None
    cpu_load: float | None = None
    cpu_pressure: float | None = None
    requested_benchmark_data_size: int | None = None

    @computed_field  # type: ignore
    @property
    def time(self) -> datetime:
        return datetime.fromtimestamp(
        self.timestamp, timezone.utc
    )
