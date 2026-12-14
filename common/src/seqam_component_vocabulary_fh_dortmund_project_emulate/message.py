from typing import Any

from pydantic import BaseModel


class LocalResourceFetchRequest(BaseModel):
    method: str
    request_id: str
    url: str
    payload: dict[str, Any] | None


class LocalResourceFetchResponse(BaseModel):
    request_id: str
    response: dict[str, Any]


class DistributedLocalResourceFetchRequest(LocalResourceFetchRequest):
    initiator_instance_id: str
    component_name: str


class DistributedLocalResourceFetchResponse(LocalResourceFetchResponse):
    initiator_instance_id: str
