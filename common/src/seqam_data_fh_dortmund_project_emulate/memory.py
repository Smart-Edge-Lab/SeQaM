from pydantic import BaseModel

from seqam_data_fh_dortmund_project_emulate.cpu import Pressure


class MemoryState(BaseModel):
    """
    total: total physical memory (exclusive swap).

    available: the memory that can be given instantly to processes without the system going into swap.
    This is calculated by summing different memory metrics that vary depending on the platform.
    It is supposed to be used to monitor actual memory usage in a cross platform fashion.
    """
    total: int
    available: int
    temperature: float | None = None
    pressure_some: Pressure | None = None
    pressure_full: Pressure | None = None

    def __init__(self, **kwargs) -> None:  # type: ignore
        maybe_used = kwargs.pop('used', '')
        maybe_available = kwargs.get('available', '')
        if maybe_used and maybe_available:
            kwargs['total'] = int(maybe_used) + int(maybe_available)
        elif maybe_used:
            kwargs['available'] = int(kwargs['total']) - int(maybe_used)

        super().__init__(**kwargs)
