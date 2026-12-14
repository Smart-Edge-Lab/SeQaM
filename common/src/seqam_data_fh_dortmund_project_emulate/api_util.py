import os
from typing import Any


SEQAM_API_HOST = os.getenv("API_HOST")
SEQAM_API_PORT = os.getenv("API_PORT", "8000")


def get_api_url(api_path: str) -> str:
    return f'http://{SEQAM_API_HOST}:{SEQAM_API_PORT}{api_path}'


def get_ws_url() -> str:
    return f'ws://{SEQAM_API_HOST}:{SEQAM_API_PORT}/console/ws'


async def api_post(api_path: str, body: dict[str, Any] | list[dict[str, Any]]) -> Any:
    url = get_api_url(api_path)
    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=body) as response:
            return await response.json()


async def api_get(api_path: str) -> Any:
    url = get_api_url(api_path)
    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            return await response.json()
