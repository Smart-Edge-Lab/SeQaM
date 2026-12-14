import random
from datetime import datetime

from ModuleManagement.DataModels.event import WatchDeviceEvent
from seqam_5g_spy_data_fh_dortmund_project_emulate.utils import NaN
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.five_g_device_fetcher import FiveGDeviceFetcher
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus, ParsedUeRtt


class Emulated5GDeviceFetcher(FiveGDeviceFetcher):
    async def fetch_status(self, event: WatchDeviceEvent) -> ParsedUeStatus:
        """
        fetches 5G user-equipment device status

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE status
        """
        now = datetime.now()
        return ParsedUeStatus(
            time=now,
            status='ok',
            ip='',
            PCI='',
            RSRP=random.random(),
            RSRP_unit='',
            RSRQ=random.random(),
            RSRQ_unit='',
            SNR=random.random(),
            SNR_unit='',
            LATITUDE=NaN,
            LONGITUDE=NaN,
            Timestamp=now,
        )

    async def fetch_rtt(self, event: WatchDeviceEvent) -> ParsedUeRtt:
        """
        fetches 5G user-equipment device rtt

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE rtt
        """
        return ParsedUeRtt(
            time=datetime.now(),
            min=random.random(),
            min_unit='',
            avg=random.random(),
            avg_unit='',
            max=random.random(),
            max_unit='',
        )
