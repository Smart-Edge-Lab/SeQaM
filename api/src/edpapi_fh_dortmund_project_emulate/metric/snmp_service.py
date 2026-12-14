from typing import AsyncGenerator

from puresnmp import V2C, Client, PyWrapper
from puresnmp.varbind import PyVarBind
from edpapi_fh_dortmund_project_emulate.metric.router_emulator import RouterEmulator, EmulatedInterfaceConfig


class SnmpService:
    def __init__(self, host: str, emulate: bool) -> None:
        self.host = host
        self._emulator: RouterEmulator | None = None
        self._client: PyWrapper | None = None
        if emulate:
            self._emulator = RouterEmulator()
        else:
            self._client = PyWrapper(
                Client(ip=host, port=161, credentials=V2C("public"))
            )

    def get_router_emulator_config(self) -> dict[str, EmulatedInterfaceConfig] | None:
        return self._emulator.config if self._emulator else None

    def update_router_emulator_config(self, config: dict[str, EmulatedInterfaceConfig]) -> dict[str, EmulatedInterfaceConfig] | None:
        if self._emulator is not None:
            self._emulator.config.update(config)
            return self._emulator.config
        return None

    async def get_value_by_oid(self, oid: str) -> str:
        return str(await self._client.get(oid=oid)) if self._client else (
            await self._emulator.get(oid=oid) if self._emulator else ''
        )

    @staticmethod
    async def _empty_async_generator() -> AsyncGenerator[PyVarBind, None]:
        if False:
            yield PyVarBind()

    async def snmp_walk(self, oid: str) ->  AsyncGenerator[PyVarBind, None]:
        async for x in self._client.walk(oid=oid) if self._client else (
            self._emulator.walk(oid=oid) if self._emulator else self._empty_async_generator()
        ):
            yield x
