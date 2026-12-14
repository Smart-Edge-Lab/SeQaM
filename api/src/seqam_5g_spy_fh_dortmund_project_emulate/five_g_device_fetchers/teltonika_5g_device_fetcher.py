import random
from datetime import datetime

from ModuleManagement.DataModels.event import WatchDeviceEvent
from edpapi_fh_dortmund_project_emulate.five_g_modem.teltonika.modem_service import TeltonikaModemService
from seqam_5g_spy_data_fh_dortmund_project_emulate.utils import NaN
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.five_g_device_fetcher import FiveGDeviceFetcher
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus, ParsedUeRtt


class Teltonika5GDeviceFetcher(FiveGDeviceFetcher):
    async def fetch_status(self, event: WatchDeviceEvent) -> ParsedUeStatus:
        """
        fetches 5G user-equipment device status

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE status
        """
        now = datetime.now()
        modem_status = await TeltonikaModemService.get_modem_status()
        head_modem = modem_status.data[0]
        head_cell_info = head_modem.cell_info[0]
        return ParsedUeStatus(
            time=now,
            status=str(head_modem.state),
            ip='',
            PCI=str(head_cell_info.pcid),
            RSRP=head_cell_info.rsrp,
            RSRP_unit='',
            RSRQ=head_cell_info.rsrq,
            RSRQ_unit='',
            SNR=head_cell_info.sinr,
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
