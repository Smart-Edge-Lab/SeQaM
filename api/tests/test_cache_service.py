import time
import unittest
from datetime import datetime

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory, CacheBackend
from edpapi_fh_dortmund_project_emulate.metric.Ram import Ram
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import now_with_tz
from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyData, NetSpyMetrics


class CacheServiceTest(unittest.TestCase):
    async def test_can_write_and_read_ram_model(self) -> None:
        expected = Ram(
            free=100,
            total=1000,
            t=time.time(),
            t_datetime=datetime.now(),
        )
        cache = CacheServiceFactory.get('ram_service', Ram, cache_backend=CacheBackend.memory)
        await cache.set_pydantic('some', expected)
        actual = await cache.get_pydantic('some')
        self.assertEqual(expected, actual)

    async def test_can_write_and_read_net_spy_metrics(self) -> None:
        net_spy_metrics = NetSpyMetrics(
            time=now_with_tz(),
            name='some',
            up=NetSpyData(
                data_size_mb=1.0,
                avg_packet_size=2.0,
                avg_packet_rate=3.0,
                packet_count=4.0,
                throughput=5.0,
                utilization=6.0,
            ),
            dn=NetSpyData(
                data_size_mb=1.0,
                avg_packet_size=2.0,
                avg_packet_rate=3.0,
                packet_count=4.0,
                throughput=5.0,
                utilization=6.0,
            )
        )
        cache = CacheServiceFactory.get('net_spy_service', NetSpyMetrics, cache_backend=CacheBackend.memory)
        await cache.set_pydantic('some', net_spy_metrics)
        actual = await cache.get_pydantic('some')
        self.assertEqual(net_spy_metrics, actual)
