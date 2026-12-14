import logging
import os
import time
from typing import Any

import aiohttp

from ModuleManagement.DataModels.event import WatchDeviceEvent
from seqam_data_fh_dortmund_project_emulate.wifi import WiFiMetrics
from seqam_wifi_spy_fh_dortmund_project_emulate.wifi_service import WiFiService

logger = logging.getLogger(__name__)

WIFI_SERVICE_URL = os.getenv("WIFI_SERVICE_URL")


class WiFiSpy:
    def __init__(self, wifi_service: WiFiService):
        self.wifi_service = wifi_service

    async def fetch_wifi_metrics(self, event: WatchDeviceEvent) -> WiFiMetrics | None:
        if not WIFI_SERVICE_URL:
            logger.error("WIFI_SERVICE_URL not set")
            return None
            
        ue_name = event.src_device_name
        time_before = time.time()
        try:
            async with aiohttp.ClientSession() as session:
                # Assuming the endpoint is similar to 5G: /wifi/status/{ue_name}
                # or just /wifi/{ue_name} as the ticket doesn't specify entity_name
                url = f'{WIFI_SERVICE_URL}/wifi'
                async with session.get(url) as resp:
                    if resp.status != 200:
                        logger.error(f"Failed to fetch WiFi metrics for {ue_name}: {resp.status}")
                        return None
                    json_ = await resp.json()
                    time_after = time.time()
                    logger.info(f"GET WiFi {ue_name} took {time_after - time_before} seconds")
                    return WiFiMetrics(**json_)
        except Exception as e:
            logger.error(f"Error fetching WiFi metrics for {url}: {e}")
            return None

    async def spy_wifi(self, event: WatchDeviceEvent) -> None:
        metrics = (event.metrics or '').split(',')
        is_all = not event.metrics
        
        if is_all or 'wifi' in metrics:
            wifi_metrics = await self.fetch_wifi_metrics(event)
            if wifi_metrics:
                self.wifi_service.save_wifi_metrics(
                    device_name=event.src_device_name,
                    wifi_metrics=wifi_metrics
                )
        else:
            logger.info(f'No WiFi metrics requested: {metrics}')
