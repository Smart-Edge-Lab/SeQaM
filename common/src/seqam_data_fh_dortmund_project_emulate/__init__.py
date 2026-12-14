from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel


def ms_to_datetime(ms_since_epoch: int) -> datetime:
    """
    Convert milliseconds since epoch to datetime.

    :param ms_since_epoch:
    :return:
    """
    return datetime.fromtimestamp(
        ms_to_sec(ms_since_epoch), timezone.utc
    )


def ms_to_sec(ms: int) -> float:
    """
    Convert milliseconds to seconds.

    :param ms:
    :return:
    """
    return ms / 1000.0


def sec_to_ms(sec: float) -> int:
    """
    Convert seconds to milliseconds.

    :param sec: seconds to convert.
    :return:
    """
    return int(sec * 1000.0)


class Common(BaseModel):
    def model_dump_without_time(self) -> dict[str, Any]:
        dump = self.model_dump()
        return {
            name: value
            for name, value in dump.items()
            if not isinstance(value, datetime)
        }
