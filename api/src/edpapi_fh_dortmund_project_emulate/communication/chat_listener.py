import logging
import os

from typing import TYPE_CHECKING

from starlette.websockets import WebSocket, WebSocketDisconnect

from edpapi_fh_dortmund_project_emulate.communication.listener import Listener, publish
from edpapi_fh_dortmund_project_emulate.communication.message import Message
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import process_command

if TYPE_CHECKING:
    from edpapi_fh_dortmund_project_emulate.event.event_service import EventService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

RABBIT_CHAT_EXCHANGE = os.getenv('RABBITMQ_CHAT_EXCHANGE', 'chat')


class ChatListener(Listener):
    chat_connections: set[WebSocket] = set()

    def __init__(self, event_service: "EventService"):
        self.event_service = event_service

    def get_queue_name(self) -> str:
        return RABBIT_CHAT_EXCHANGE

    async def on_message(self, message: str) -> None:
        for chat in self.chat_connections:
            try:
                await chat.send_text(message)
            except Exception as e:
                logger.error(f'Error sending message: {e}')

    async def accept(self, websocket: WebSocket, hello: Hello) -> None:
        self.chat_connections.add(websocket)
        logger.info(f'chat introduced itself as {hello.component_name}')
        try:
            while True:
                try:
                    data = await websocket.receive_text()
                    logger.info(f'chat {hello.component_name}: {data}\n')
                    json_command = process_command(data)

                    await self.event_service.post_event(json_command)

                except WebSocketDisconnect:
                    logger.info(f'chat {hello.component_name} disconnected gracefully.')
                    break  # Exit the loop on graceful disconnect
                except Exception as err:
                    await send_message_to_console(websocket, Message(sender="parser", text=err))
        finally:
            if websocket in self.chat_connections:
                self.chat_connections.remove(websocket)
                logger.info(f'chat {hello.component_name} removed from connections.')


async def publish_on_chat(message: Message) -> None:
    """Publishes a message to the RabbitMQ chat exchange."""
    await publish(RABBIT_CHAT_EXCHANGE, message.model_dump_json())


async def publish_text_on_chat(sender: str, text: str | Exception, error: int | None = None) -> None:
    await publish_on_chat(
        Message(
            sender=sender,
            text=text,
            error=error or 0,
        )
    )


async def send_message_to_console(ws: WebSocket, message: Message) -> None:
    try:
        await ws.send_text(message.model_dump_json())
    except Exception as err:
        print(err)
