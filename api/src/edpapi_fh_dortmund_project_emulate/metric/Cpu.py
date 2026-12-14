from pydantic import BaseModel

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory


class CoreIdleTimes(BaseModel):
    time: float
    idle_times: dict[int, float]


class CpuService:
    def __init__(self) -> None:
        self.data = CacheServiceFactory.get('cpu_service', CoreIdleTimes)

    async def get_last_idle_times(self, host_name: str) -> CoreIdleTimes | None:
        """
        Returns {core: idle_time} dictionary and time when that state was observed
        on the host with given host_name.

        :param host_name: host name where cpu idle times are measured
        :return: tuple of observation time and {core: idle_time} dictionary
        """
        return await self.data.get_pydantic(host_name)

    async def set_last_idle_times(self, host_name: str, time: float, idle_times: dict[int, float]) -> None:
        await self.data.set_pydantic(host_name, CoreIdleTimes(time=time, idle_times=idle_times))
