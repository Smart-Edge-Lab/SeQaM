import asyncio
import unittest

from edpapi_fh_dortmund_project_emulate.metric.snmp_service import SnmpService


async def emulate_router() -> None:
    router = SnmpService("some", emulate=True)

    async for var_bind in router.snmp_walk('1.3.6.1.2.1.2.2.1.2'):
        print(var_bind.oid, var_bind.value)


class RouterEmulatorTest(unittest.TestCase):

    def test_router_emulator(self) -> None:
        asyncio.run(emulate_router())
