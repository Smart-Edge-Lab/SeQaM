import logging
import time
from datetime import datetime, timezone
import aiohttp

from ModuleManagement.DataModels.event import WatchDeviceEvent
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.five_g_device_fetcher import FiveGDeviceFetcher
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus, ParsedUeRtt
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator

logger = logging.getLogger(__name__)


class QuectelDeviceFetcher(FiveGDeviceFetcher):
    def __init__(self, distributed_endpoint_generator: DistributedEndpointGenerator):
        self.distributed_endpoint_generator = distributed_endpoint_generator

    async def fetch_status(self, event: WatchDeviceEvent) -> ParsedUeStatus:
        host, port = await self.distributed_endpoint_generator.get_device_host_port(event)

        url = f"http://{host}:{port}/metrics"
        
        time_before = time.time()
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                json_ = await resp.json()
                time_after = time.time()
                logger.info(f"GET Quectel {event.src_device_name} metrics took {time_after - time_before} seconds")
                
                # Parse JSON: {"error":null,"ok":true,"qrsrp_dbm":-97,"qrsrq_db":11,"qsinr_db":-10,"rat":"NR5G","raw":"...","ts":1771320506.5622559}
                ts = json_.get('ts', time.time())
                dt = datetime.fromtimestamp(ts, timezone.utc)
                
                return ParsedUeStatus(
                    time=dt,
                    status=json_.get('rat', 'unknown'),
                    ip='', # Not provided in the sample
                    PCI='', # Not provided in the sample
                    RSRP=float(json_.get('qrsrp_dbm', 0)),
                    RSRP_unit='dBm',
                    RSRQ=float(json_.get('qrsrq_db', 0)),
                    RSRQ_unit='dB',
                    SNR=float(json_.get('qsinr_db', 0)),
                    SNR_unit='dB',
                    LATITUDE=0.0,
                    LONGITUDE=0.0,
                    Timestamp=dt
                )

    async def fetch_rtt(self, event: WatchDeviceEvent) -> ParsedUeRtt:
        # RTT not provided by Quectel metrics endpoint in the sample
        return ParsedUeRtt(
            time=datetime.now(timezone.utc),
            min=0.0,
            min_unit='ms',
            avg=0.0,
            avg_unit='ms',
            max=0.0,
            max_unit='ms'
        )
