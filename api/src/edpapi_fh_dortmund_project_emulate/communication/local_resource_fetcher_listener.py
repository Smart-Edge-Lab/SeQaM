import asyncio
import json
import logging
import uuid
from typing import Dict, Any
from urllib.parse import urlparse

import aiohttp
from pydantic import BaseModel
from starlette.websockets import WebSocket, WebSocketDisconnect

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from edpapi_fh_dortmund_project_emulate.common.seqam_api_instance_helper import SeqamApiInstanceHelper
from edpapi_fh_dortmund_project_emulate.communication.listener import JsonListener, publish
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello
from seqam_component_vocabulary_fh_dortmund_project_emulate.message import (
    LocalResourceFetchResponse,
    LocalResourceFetchRequest,
    DistributedLocalResourceFetchRequest,
    DistributedLocalResourceFetchResponse,
)
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker

logger = logging.getLogger(__name__)


def fetcher_queue_name(instance_id: str) -> str:
    return f"fetcher_{instance_id}"


class LocalResourceFetcherListener(JsonListener, BackgroundAsyncWorker):
    _instance: 'LocalResourceFetcherListener | None' = None

    @classmethod
    def instance(cls) -> 'LocalResourceFetcherListener':
        if cls._instance is None:
            cls._instance = LocalResourceFetcherListener()
        return cls._instance

    def __init__(self) -> None:
        self.fetcher_ws: Dict[str, WebSocket] = {}
        self.pending_requests: Dict[str, asyncio.Future[dict[str, Any]]] = {}
        self.fetcher_to_instance = CacheServiceFactory.get('fetcher_to_instance', BaseModel)

    def get_queue_name(self) -> str:
        return fetcher_queue_name(SeqamApiInstanceHelper.get_instance_id())

    def run(self) -> None:
        self._run_in_background(self.listen())

    async def on_json_message(self, message: dict[str, Any]) -> None:
        if "initiator_instance_id" in message:
            if "response" in message:
                # This is a response back to the initiator
                res = DistributedLocalResourceFetchResponse(**message)
                if res.initiator_instance_id == SeqamApiInstanceHelper.get_instance_id():
                    if res.request_id in self.pending_requests:
                        future = self.pending_requests.pop(res.request_id)
                        if not future.done():
                            future.set_result(res.response)
            else:
                # This is a request from another instance
                req = DistributedLocalResourceFetchRequest(**message)
                try:
                    # Use local fetch to get response
                    response_payload = await self._local_fetch(
                        component_name=req.component_name,
                        method=req.method,
                        url=req.url,
                        payload=req.payload,
                        request_id=req.request_id
                    )
                    # Send response back to initiator instance queue
                    resp = DistributedLocalResourceFetchResponse(
                        request_id=req.request_id,
                        response=response_payload,
                        initiator_instance_id=req.initiator_instance_id
                    )
                    await publish(fetcher_queue_name(req.initiator_instance_id), resp.model_dump_json())
                except Exception as e:
                    logger.error(f"Error handling distributed fetch request: {e}")
        else:
            logger.error(f"Unknown distributed message: {message}")

    async def accept(self, websocket: WebSocket, hello: Hello) -> None:
        component_name = hello.component_name or str(uuid.uuid4())
        self.fetcher_ws[component_name] = websocket
        instance_id = SeqamApiInstanceHelper.get_instance_id()
        await self.fetcher_to_instance.set(component_name, instance_id)
        logger.info(f"Local resource fetcher '{component_name}' connected to instance {instance_id}.")
        try:
            while True:
                try:
                    data = await websocket.receive_json()
                    response = LocalResourceFetchResponse(**data)
                    if response.request_id in self.pending_requests:
                        future = self.pending_requests.pop(response.request_id)
                        if not future.done():
                            future.set_result(response.response)
                except WebSocketDisconnect:
                    logger.info(f"Local resource fetcher '{component_name}' disconnected.")
                    break
                except Exception as e:
                    logger.error(f"Error in local resource fetcher '{component_name}': {e}")
                    break
        finally:
            self.fetcher_ws.pop(component_name, None)
            # Potentially check if still the same instance before deleting
            current_owner = await self.fetcher_to_instance.get(component_name)
            if current_owner == instance_id:
                await self.fetcher_to_instance.delete(component_name)

    async def fetch(self, component_name: str, method: str, url: str, payload: dict[str, Any] | None) -> dict[str, Any]:
        target_instance_id = await self.fetcher_to_instance.get(component_name)
        if not target_instance_id:
            raise RuntimeError(f"Local resource fetcher '{component_name}' not connected.")

        if target_instance_id == SeqamApiInstanceHelper.get_instance_id():
            return await self._local_fetch(component_name, method, url, payload)
        else:
            # Send distributed request
            request_id = str(uuid.uuid4())
            future = asyncio.get_event_loop().create_future()
            self.pending_requests[request_id] = future
            
            req = DistributedLocalResourceFetchRequest(
                method=method,
                request_id=request_id,
                url=url,
                payload=payload,
                initiator_instance_id=SeqamApiInstanceHelper.get_instance_id(),
                component_name=component_name
            )
            
            await publish(fetcher_queue_name(target_instance_id), req.model_dump_json())
            
            try:
                return await asyncio.wait_for(future, timeout=10.0)
            except asyncio.TimeoutError:
                self.pending_requests.pop(request_id, None)
                raise RuntimeError(
                    f"Timeout waiting for distributed response from instance {target_instance_id} for "
                    f"request id {request_id}, request {req}, fetcher '{component_name}'"
                )

    async def _local_fetch(self, component_name: str, method: str, url: str, payload: dict[str, Any] | None, request_id: str | None = None) -> dict[str, Any]:
        ws = self.fetcher_ws.get(component_name)
        if not ws:
            raise RuntimeError(f"Local resource fetcher '{component_name}' not connected on this instance.")

        req_id = request_id or str(uuid.uuid4())
        future = asyncio.get_event_loop().create_future()
        self.pending_requests[req_id] = future

        request = LocalResourceFetchRequest(
            method=method,
            request_id=req_id,
            url=url,
            payload=payload
        )

        await ws.send_json(request.model_dump())

        try:
            return await asyncio.wait_for(future, timeout=10.0)
        except asyncio.TimeoutError:
            self.pending_requests.pop(req_id, None)
            raise RuntimeError(f"Timeout waiting for local response from fetcher '{component_name}'")


async def call_resource(
    method: str,
    url: str,
    payload: dict[str, Any] | None,
    proxy_url: str | None,
) -> dict[str, Any]:
    proxy = urlparse(proxy_url) if proxy_url else None

    if proxy and proxy.scheme == 'seqam':
        return await (LocalResourceFetcherListener.instance().fetch(
            component_name=proxy.netloc,
            method=method,
            url=url,
            payload=payload
        ))

    async with aiohttp.ClientSession() as session:
        m = dict(get=session.get, post=session.post, delete=session.delete, ).get(method, session.post)
        res = await m(
            url=url,
            json=payload,
            proxy=proxy_url,
        )
        res.raise_for_status()
        return await res.json(content_type=None)  # type: ignore
