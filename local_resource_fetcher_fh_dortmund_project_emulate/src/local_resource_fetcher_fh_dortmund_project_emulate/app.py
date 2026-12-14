import asyncio
import json
import logging
import os
import sys
import uuid

import aiohttp
from websockets.asyncio.client import connect

ROOT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_PATH)

from seqam_data_fh_dortmund_project_emulate.api_util import get_ws_url
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_component_vocabulary_fh_dortmund_project_emulate.message import LocalResourceFetchRequest, LocalResourceFetchResponse
from ModuleManagement.DataModels.event import DeviceType


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)


COMPONENT_NAME = os.getenv('SEQAM_COMPONENT_NAME', f"fetcher-{uuid.uuid4().hex[:6]}")
DEVICE_NAME = os.getenv('SEQAM_DEVICE_NAME', COMPONENT_NAME)


async def main() -> None:
    try:
        logger.info(f"Starting local resource fetcher {os.getenv('VERSION')} on {DEVICE_NAME}")
        async with connect(get_ws_url()) as websocket:
            await websocket.send(
                Hello(
                    component_type=ComponentType.local_resource_fetcher,
                    component_name=COMPONENT_NAME,
                    device_type=DeviceType.ue,  # Assuming UE for local fetcher
                    device_name=DEVICE_NAME,
                ).model_dump_json()
            )
            logger.info(f'Local resource fetcher {COMPONENT_NAME} was connected to SeQaM API.')
            try:
                while True:
                    msg_text = await asyncio.wait_for(websocket.recv(), timeout=60.0)
                    msg_json = json.loads(msg_text)
                    
                    if "request_id" in msg_json and "url" in msg_json:
                        request = LocalResourceFetchRequest(**msg_json)
                        logger.info(f"Received {request.method} request {request.request_id} for {request.url}")
                        
                        async with aiohttp.ClientSession() as session:
                            try:
                                async with dict(
                                    get=session.get,
                                    post=session.post,
                                    delete=session.delete,
                                ).get(request.method)(request.url, json=request.payload) as response:
                                    resp_json = await response.json(content_type=None)
                                    await websocket.send(
                                        LocalResourceFetchResponse(
                                            request_id=request.request_id,
                                            response=resp_json
                                        ).model_dump_json()
                                    )
                                    logger.info(f"Sent response for {request.request_id}")
                            except Exception as e:
                                logger.error(f"Error fetching {request.url}: {e}")
                                # Send error response? Requirement says "send response payload back", 
                                # if it fails maybe we should send something indicating failure.
                                # For now just log.
                    else:
                        logger.warning(f"Received unknown message: {msg_text}")
            finally:
                await websocket.close()
    except asyncio.TimeoutError:
        logger.info("Keep-alive timeout, reconnecting...")
        await main()
    except Exception as ex:
        logger.error(f'Exception occurred: {ex}', exc_info=ex, stack_info=True)
        await asyncio.sleep(5)
        await main()


if __name__ == "__main__":
    asyncio.run(main())
