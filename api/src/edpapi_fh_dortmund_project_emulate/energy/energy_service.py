
import asyncio
import logging
import os

import aiohttp
from pydantic import ValidationError

from seqam_data_fh_dortmund_project_emulate.energy import EnergyData

GUDE_EXPERT_POWER_CONTROL_URL = os.getenv("GUDE_EXPERT_POWER_CONTROL_URL")

logger = logging.getLogger(__name__)


class EnergyService:
    REQUEST_RETRY_DELAY_SECONDS = 5

    @classmethod
    async def get_energy_data(cls) -> EnergyData | None:
        if not GUDE_EXPERT_POWER_CONTROL_URL:
            logger.error("GUDE_EXPERT_POWER_CONTROL_URL environment variable not set.")
            return None

        url = f"http://{GUDE_EXPERT_POWER_CONTROL_URL}/status.json"

        async with aiohttp.ClientSession() as session:
            try:
                res = await session.post(url, data='components=8963843', ssl=False)
                res.raise_for_status()

                # The file is a .js file, so the content type might not be application/json.
                # aiohttp's json() can take a content_type=None argument to try parsing anyway.
                json_data = await res.json(content_type=None)

                return EnergyData(**json_data)

            except aiohttp.ClientResponseError as e:
                logger.error(f'Failed to get energy data: {e}')
                await asyncio.sleep(cls.REQUEST_RETRY_DELAY_SECONDS)
                return await cls.get_energy_data()  # Retry
            except ValidationError as e:
                logger.error(
                    f"Failed to parse energy data into Pydantic model: {e}\n"
                    f"{json_data}"
                )
                return None
            except Exception as e:
                logger.error(f"An unexpected error occurred while fetching energy data: {e}")
                await asyncio.sleep(cls.REQUEST_RETRY_DELAY_SECONDS)
                return await cls.get_energy_data()  # Retry
