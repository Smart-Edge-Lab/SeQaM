import asyncio
import logging
import os

import aiohttp

from edpapi_fh_dortmund_project_emulate.five_g_modem.teltonika import TeltonikaModemResponse

TELTONIKA_5G_MODEM_API = os.getenv("TELTONIKA_5G_MODEM_API")
TELTONIKA_5G_MODEM_USER = os.getenv("TELTONIKA_5G_MODEM_USER")
TELTONIKA_5G_MODEM_PASS = os.getenv("TELTONIKA_5G_MODEM_PASS")


logger = logging.getLogger(__name__)


class TeltonikaModemService:

    LOGIN_RETRY_DELAY_SECONDS = 3
    token = None

    @classmethod
    async def login(cls) -> str:
        async with aiohttp.ClientSession() as session:
            res = await session.post(
                f'{TELTONIKA_5G_MODEM_API}/login',
                json={
                    "username": TELTONIKA_5G_MODEM_USER,
                    "password": TELTONIKA_5G_MODEM_PASS
                },
                ssl=False,
            )
            try:
                res.raise_for_status()
                token = (await res.json()).get('data', {}).get('token')
                if token:
                    cls.token = str(token)
                    return cls.token
            except aiohttp.ClientResponseError as e:
                logger.error(f'Failed to get token: {e}')
            await asyncio.sleep(cls.LOGIN_RETRY_DELAY_SECONDS)
            return await cls.login()

    @classmethod
    async def get_modem_status(cls) -> TeltonikaModemResponse:
        if not cls.token:
            await cls.login()
        async with aiohttp.ClientSession() as session:
            res = await session.get(
                f'{TELTONIKA_5G_MODEM_API}/modems/status',
                headers={"Authorization": f"Bearer {cls.token}"},
                ssl=False,
            )
            try:
                res.raise_for_status()
                return TeltonikaModemResponse(**await res.json())
            except aiohttp.ClientResponseError as e:
                logger.error(f'Failed to get modem status: {e}')
                cls.token = None
                await asyncio.sleep(cls.LOGIN_RETRY_DELAY_SECONDS)
                return await cls.get_modem_status()
