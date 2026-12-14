import logging
import os
import time
from datetime import datetime
from typing import Any

import aiohttp

from ModuleManagement.DataModels.event import WatchDeviceEvent
from seqam_5g_spy_data_fh_dortmund_project_emulate import ue_status, ue_rtt
from seqam_5g_spy_fh_dortmund_project_emulate.five_g_device_fetchers.five_g_device_fetcher import FiveGDeviceFetcher
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus, ParsedUeRtt


logger = logging.getLogger(__name__)

MECS_WARE_5G_URL = os.getenv("MECS_WARE_5G_URL")
MECS_WARE_5G_SSL = os.getenv("MECS_WARE_5G_SSL", '').lower() == 'true'
MECS_WARE_5G_LOGIN = os.getenv("MECS_WARE_5G_LOGIN", '')
MECS_WARE_5G_PASSWORD = os.getenv("MECS_WARE_5G_PASSWORD", '')


async def _spy_5g_ue(
    event: WatchDeviceEvent,
    entity_name: str,
) -> Any:
    time_before = time.time()
    ue_name = event.src_device_name
    async with aiohttp.ClientSession() as session:
        async with session.get(
                f'{MECS_WARE_5G_URL}/5g/ue/{entity_name}/{ue_name}',
                ssl=MECS_WARE_5G_SSL,
                auth=aiohttp.BasicAuth(MECS_WARE_5G_LOGIN, MECS_WARE_5G_PASSWORD),
        ) as resp:
            json_ = await resp.json()
            time_after = time.time()
            logger.info(f"GET 5G {ue_name} UE {entity_name} {json_} took {time_after - time_before} seconds")
            return json_


class Direct5GDeviceFetcher(FiveGDeviceFetcher):
    async def fetch_status(self, event: WatchDeviceEvent) -> ParsedUeStatus:
        """
        fetches 5G user-equipment device status

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE status
        """
        json_ = await _spy_5g_ue(event, 'status')
        return ue_status.parse(ue_status.UeStatus(**json_))

    async def fetch_rtt(self, event: WatchDeviceEvent) -> ParsedUeRtt:
        """
        fetches 5G user-equipment device rtt

        :param event: the requested WatchDeviceEvent
        :return: the parsed UE rtt
        """
        json_ = await _spy_5g_ue(event, 'rtt')
        return ue_rtt.parse(ue_rtt.UeRtt(**json_))
