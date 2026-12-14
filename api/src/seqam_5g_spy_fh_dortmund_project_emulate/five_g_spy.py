import logging
import time

from ModuleManagement.DataModels.event import WatchDeviceEvent, FiveGModemVendor
from edpapi_fh_dortmund_project_emulate.five_g_modem.five_g_modem_service import FiveGModemService
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.direct_5g_device_fetcher import \
    Direct5GDeviceFetcher
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.emulated_5g_device_fetcher import \
    Emulated5GDeviceFetcher
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.five_g_device_fetcher import FiveGDeviceFetcher
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.gl_5g_device_fetcher import GL5GDeviceFetcher
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.teltonika_5g_device_fetcher import \
    Teltonika5GDeviceFetcher
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.quectel_device_fetcher import QuectelDeviceFetcher
from seqam_5g_spy_fh_dortmund_project_emulate.ue_rtt_service import UeRttService
from seqam_5g_spy_fh_dortmund_project_emulate.ue_status_service import UeStatusService
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator

logger = logging.getLogger(__name__)


class FiveGSpy:
    def __init__(
        self,
        ue_status_service: UeStatusService,
        ue_rtt_service: UeRttService,
        distributed_endpoint_generator: DistributedEndpointGenerator,
    ):
        self.ue_status_service = ue_status_service
        self.ue_rtt_service = ue_rtt_service
        self.emulated_5g_fetcher = Emulated5GDeviceFetcher()
        self.direct_5g_fetcher = Direct5GDeviceFetcher()
        self.gl_5g_fetcher = GL5GDeviceFetcher(FiveGModemService(distributed_endpoint_generator))
        self.teltonika_5g_fetcher = Teltonika5GDeviceFetcher()
        self.quectel_5g_fetcher = QuectelDeviceFetcher(distributed_endpoint_generator)

    async def spy_5g_ue(self, event: WatchDeviceEvent) -> None:
        metrics = (event.metrics or '').split(',')
        is_all = not event.metrics
        five_g_fetcher = self.get_fetcher(event)
        if is_all or 'status' in metrics:
            started_at = time.time()
            ue_status = await five_g_fetcher.fetch_status(event)
            ended_at = time.time()
            ue_status.request_started_at = started_at
            ue_status.request_ended_at = ended_at
            self.ue_status_service.save_ue_status(
                ue_name=event.src_device_name,
                ue_status=ue_status,
            )
        else:
            logger.info(f'No Status: {metrics}')
        if is_all or 'rtt' in metrics:
            self.ue_rtt_service.save_ue_rtt(
                ue_name=event.src_device_name,
                ue_rtt=await five_g_fetcher.fetch_rtt(event),
            )
        else:
            logger.info(f'No Rtt: {metrics}')

    def get_fetcher(self, event: WatchDeviceEvent) -> FiveGDeviceFetcher:
        five_g_fetcher: FiveGDeviceFetcher = self.direct_5g_fetcher
        if event.emulate:
            five_g_fetcher = self.emulated_5g_fetcher
        elif event.vendor == FiveGModemVendor.GL:
            five_g_fetcher = self.gl_5g_fetcher
        elif event.vendor == FiveGModemVendor.teltonika:
            five_g_fetcher = self.teltonika_5g_fetcher
        elif event.vendor == FiveGModemVendor.quectel:
            five_g_fetcher = self.quectel_5g_fetcher
        return five_g_fetcher
