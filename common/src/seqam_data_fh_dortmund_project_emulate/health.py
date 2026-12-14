from pydantic import BaseModel


class HealthStatus(BaseModel):
    version: str
