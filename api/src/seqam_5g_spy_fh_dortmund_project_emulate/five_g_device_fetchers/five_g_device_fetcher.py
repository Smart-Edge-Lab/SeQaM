import abc

from ModuleManagement.DataModels.event import WatchDeviceEvent
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus, ParsedUeRtt


class FiveGDeviceFetcher:
    @abc.abstractmethod
    async def fetch_status(self, event: WatchDeviceEvent) -> ParsedUeStatus:
        """
        fetches 5G user-equipment device status

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE status
        """

    @abc.abstractmethod
    async def fetch_rtt(self, event: WatchDeviceEvent) -> ParsedUeRtt:
        """
        fetches 5G user-equipment device rtt

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE rtt
        """
