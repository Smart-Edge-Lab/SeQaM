import logging
from typing import Any, TYPE_CHECKING

from ModuleManagement.DataModels.event import EventFactory, StopModuleEvent, Module
from edpapi_fh_dortmund_project_emulate.communication.listener import JsonListener, publish
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker

if TYPE_CHECKING:
    from edpapi_fh_dortmund_project_emulate.event.event_service import EventService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


EXPERIMENT_QUEUE_NAME = "experiment_events"


class ExperimentListener(JsonListener, BackgroundAsyncWorker):
    def __init__(self) -> None:
        self.event_service: 'EventService | None' = None

    def set_event_service(self, event_service: 'EventService') -> 'EventService':
        self.event_service = event_service
        return event_service

    def get_queue_name(self) -> str:
        return EXPERIMENT_QUEUE_NAME

    async def on_json_message(self, message: dict[str, Any]) -> None:
        event = EventFactory.create(**message)
        if isinstance(event, StopModuleEvent):
            if event.module == Module.experiment_dispatcher:
                logger.info("Received StopModuleEvent for experiment_dispatcher via RabbitMQ")
                if self.event_service:
                    await self.event_service.cancel_central_task()
                else:
                    logger.error("EventService not set in ExperimentListener")
        else:
            logger.error(f"Unimplemented handler for event {event}")


async def stop_experiment(stop_event: StopModuleEvent) -> None:
    logger.info("Publishing stop_experiment to all instances")
    await publish(EXPERIMENT_QUEUE_NAME, stop_event.model_dump_json())
