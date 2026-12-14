import asyncio
import random
from datetime import datetime

from ModuleManagement.DataModels.event import WatchDeviceEvent
from edpapi_fh_dortmund_project_emulate.five_g_modem.five_g_modem_service import FiveGModemService
from seqam_5g_spy_data_fh_dortmund_project_emulate.utils import NaN
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.five_g_device_fetcher import FiveGDeviceFetcher
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import DistributedEndpointGenerator
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus, ParsedUeRtt


class GL5GDeviceFetcher(FiveGDeviceFetcher):
    def __init__(self, five_g_modem_service: FiveGModemService):
        self.five_g_modem_service = five_g_modem_service

    async def fetch_status(self, event: WatchDeviceEvent) -> ParsedUeStatus:
        """
        fetches 5G user-equipment device status

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE status
        """
        now = datetime.now()
        modem_status, servingcell = await asyncio.gather(
            self.five_g_modem_service.get_modem_status(event),
            self.five_g_modem_service.get_modem_servingcell(event)
        )
        signal = max(modem_status.result.signals, key=lambda x: x.timestamp or 0)
        
        pci = ''
        rsrp = signal.rsrp or 0
        rsrq = signal.rsrq or 0
        snr = signal.sinr or 0
        
        if servingcell.get("5g"):
            pci = str(servingcell["5g"]["pci"])
            rsrp = servingcell["5g"]["rsrp"]
            rsrq = servingcell["5g"]["rsrq"]
            snr = servingcell["5g"]["sinr"]
        elif servingcell.get("lte"):
            pci = str(servingcell["lte"]["pci"])
            rsrp = servingcell["lte"]["rsrp"]
            rsrq = servingcell["lte"]["rsrq"]
            snr = servingcell["lte"]["sinr"]

        return ParsedUeStatus(
            time=now,
            status=str(signal.mode),
            ip=signal.network_type,
            PCI=pci,
            RSRP=float(rsrp),
            RSRP_unit='',
            RSRQ=float(rsrq),
            RSRQ_unit='',
            SNR=float(snr),
            SNR_unit='',
            strength=signal.strength,
            LATITUDE=NaN,
            LONGITUDE=NaN,
            Timestamp=datetime.fromtimestamp(signal.timestamp),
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
