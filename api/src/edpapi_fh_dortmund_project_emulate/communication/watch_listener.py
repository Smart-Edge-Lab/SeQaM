import asyncio
import logging
from asyncio import Task
from typing import Any

from ModuleManagement.DataModels.event import EventFactory, StopWatchEvent, WatchDeviceEvent, DeviceType
from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from edpapi_fh_dortmund_project_emulate.common.seqam_api_instance_helper import SeqamApiInstanceHelper
from edpapi_fh_dortmund_project_emulate.communication.chat_listener import publish_text_on_chat
from edpapi_fh_dortmund_project_emulate.communication.listener import JsonListener, publish
from edpapi_fh_dortmund_project_emulate.watch.watch_service import WatchService, format_watch_key, \
    format_watch_key_by_event
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


CANCELLING_RETRIES = 7


def watcher_queue_name(seqam_api_instance_id: str) -> str:
    return f"watcher_{seqam_api_instance_id}"


class WatchListener(JsonListener, BackgroundAsyncWorker):
    def __init__(self, watch_service: WatchService):
        self.watch_service = watch_service
        self._cache = CacheServiceFactory.get('WatchService', WatchDeviceEvent)

    def run(self) -> None:
        self._run_in_background(self.listen())

    def get_queue_name(self) -> str:
        return watcher_queue_name(SeqamApiInstanceHelper.get_instance_id())

    async def on_json_message(self, message: dict[str, Any]) -> None:
        event = EventFactory.create(**message)
        if isinstance(event, StopWatchEvent):
            if event.hidden_handler_id == SeqamApiInstanceHelper.get_instance_id():
                logger.info(f"Seqam instance {SeqamApiInstanceHelper.get_instance_id()} stops watch event: {event}")
                if self.watch_service.cancel_watch(event.src_device_type, event.src_device_name):
                    await self._cache.delete(format_watch_key(event.src_device_type, event.src_device_name))
                    await publish_text_on_chat('watch_listener', f"I stopped old watcher {event}")
                else:
                    logger.error(f"The watcher {event} was not cancelled")
            else:
                logger.error(f"Seqam instance {SeqamApiInstanceHelper.get_instance_id()} received unexpected event {event}")
        else:
            logger.error(f"Unimplemented handler for event {event}")

    async def cancel_watch(self, src_device_type: DeviceType, src_device_name: str) -> WatchDeviceEvent | None:
        logger.info(f'cancel watcher {src_device_name}.{src_device_type}')
        watch_event = await self._cache.get_pydantic(format_watch_key(src_device_type, src_device_name))
        if watch_event is None:
            logger.error(f"No watch event for {src_device_name}.{src_device_type}")
            return None

        stop_event = StopWatchEvent(
            action='stop_watch',
            src_device_type=src_device_type,
            src_device_name=src_device_name,
            hidden_handler_id=watch_event.hidden_handler_id,
        )
        await publish(watcher_queue_name(stop_event.hidden_handler_id or ''), stop_event.model_dump_json())
        return watch_event

    async def get_watcher(self, src_device_type: DeviceType, src_device_name: str) -> WatchDeviceEvent | None:
        return await self._cache.get_pydantic(format_watch_key(src_device_type, src_device_name))

    async def watch_device(self, init_watch_device_event: WatchDeviceEvent) -> Task[None]:
        await self.cancel_watch(
            init_watch_device_event.src_device_type,
            init_watch_device_event.src_device_name
        )
        task_key = format_watch_key_by_event(init_watch_device_event)
        for i in range(CANCELLING_RETRIES):
            if not await self._cache.get_pydantic(task_key):
                init_watch_device_event.hidden_handler_id = SeqamApiInstanceHelper.get_instance_id()
                await self._cache.set_pydantic(
                    task_key,
                    init_watch_device_event
                )
                return await self.watch_service.watch_device(init_watch_device_event)
            else:
                logger.info(f"Waiting until previous watcher {task_key} is cancelled #{i}")
                await asyncio.sleep(1)
        logger.error(f"Cannot stop previous {task_key} watcher after {CANCELLING_RETRIES} retries")
        logger.info(f'So consider {task_key} already canceled, remove it from the cache and try again')
        await self._cache.delete(task_key)
        return await self.watch_device(init_watch_device_event)
