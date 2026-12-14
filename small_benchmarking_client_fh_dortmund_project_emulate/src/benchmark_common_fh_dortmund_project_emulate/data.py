from pydantic import BaseModel


class BenchmarkPayload(BaseModel):
    body: str
    cpu_ops: int
    expected_response_length: int
    compute_time: float
