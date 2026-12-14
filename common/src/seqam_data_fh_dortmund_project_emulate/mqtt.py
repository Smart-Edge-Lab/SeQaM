from pydantic import BaseModel

class MqttMessage(BaseModel):
    broker_host: str
    topic: str
    payload: str
    ts: float
