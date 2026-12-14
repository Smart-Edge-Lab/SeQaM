import random
import time
from typing import AsyncGenerator

from pydantic import BaseModel
from puresnmp.varbind import PyVarBind

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from edpapi_fh_dortmund_project_emulate.common.utils import get_last_octet

BYTES_RECV_OID = "1.3.6.1.2.1.2.2.1.10."
BYTES_SENT_OID = "1.3.6.1.2.1.2.2.1.16."
BANDWIDTH_OID = "1.3.6.1.2.1.2.2.1.5."

CUMULATIVE_OIDS = [
    BYTES_RECV_OID,
    BYTES_SENT_OID,
]

RESOLUTION = 2**32


PERCENTAGE_OIDS = [
    "1.3.6.1.4.1.9.9.109.1.1.1.1.5",
    "1.3.6.1.2.1.25.3.3.1.2",
]


class EmulatedInterfaceConfig(BaseModel):
    bytes_sent_per_second: int = 100
    bytes_recv_per_second: int = 10
    bandwidth: int = 1000000000


class CumulativeValue(BaseModel):
    value: int = 0
    timestamp: float = time.time()

    def add(self, what: int) -> int:
        self.value = (self.value + what) % RESOLUTION
        self.timestamp = time.time()
        return self.value


class RouterEmulator:
    def __init__(self) -> None:
        self.cumulative_data = CacheServiceFactory.get("router_emulator", CumulativeValue)
        self.config = {
            f'eth{i}': EmulatedInterfaceConfig()
            for i in range(3)
        }

    async def get(self, oid: str) -> str:
        last_oid_octet = get_last_octet(oid)
        if oid == "1.3.6.1.2.1.25.2.3.1.5.65536":  # total memory
            return '20000'
        if oid.startswith(BANDWIDTH_OID) or any([oid.startswith(prefix) for prefix in CUMULATIVE_OIDS]):
            iconf = self.config[f'eth{last_oid_octet - 1}']
            if oid.startswith(BANDWIDTH_OID):
                return str(iconf.bandwidth)
            value = await self.cumulative_data.get_pydantic(oid)
            if not value:
                value = CumulativeValue()
                await self.cumulative_data.set_pydantic(oid, value)
            rate = (
                iconf.bytes_recv_per_second if oid.startswith(BYTES_RECV_OID) else iconf.bytes_sent_per_second
            )
            new_value = value.add(int((time.time() - value.timestamp) * rate))
            await self.cumulative_data.set_pydantic(oid, value)
            return str(new_value)
        return str(random.randint(1, 10000))

    async def walk(self, oid: str) -> AsyncGenerator[PyVarBind, None]:
        if oid == '1.3.6.1.2.1.2.2.1.2':
            for i, c in enumerate(self.config.keys()):
                yield PyVarBind(oid=f'{oid}.{i+1}', value=c)
        elif oid in PERCENTAGE_OIDS:
            for i in range(1, 5):
                yield PyVarBind(oid=f'{oid}.{i}', value=str(random.randint(1, 100)))
