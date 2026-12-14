from enum import Enum


class NetDirection(str, Enum):
    received = "received"
    sent = "sent"

    def __str__(self) -> str:
        return self.value
