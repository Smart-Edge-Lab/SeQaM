import asyncio
import logging
from datetime import datetime
from typing import Any

import paho.mqtt.client as mqtt
from ModuleManagement.DataModels.event import WatchDeviceEvent
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME

logger = logging.getLogger(__name__)


class MqttSpy:
    def __init__(self, db_service: DbService):
        self.db_service = db_service
        self._clients: dict[tuple[str, str], mqtt.Client] = {}

    async def spy_mqtt(self, event: WatchDeviceEvent, broker_host: str) -> None:
        topic = event.metrics or "#"
        key = (broker_host, topic)
        if key not in self._clients:
            try:
                client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)  # type: ignore

                def on_message(client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage) -> None:
                    try:
                        payload = msg.payload.decode('utf-8', errors='ignore')
                        logger.debug(f"Received MQTT message on {msg.topic}: {payload}")
                        self.db_service.insert(
                            f"{DB_NAME}.mqtt_messages",
                            [[broker_host, msg.topic, payload, datetime.now().timestamp()]],
                            ["broker_host", "topic", "payload", "ts"]
                        )
                    except Exception as e:
                        logger.error(f"Error handling MQTT message: {e}")

                client.on_message = on_message
                await asyncio.to_thread(client.connect, broker_host, 1883, 60)
                await asyncio.to_thread(client.subscribe, topic)
                client.loop_start()
                self._clients[key] = client
                logger.info(f"Started MQTT subscription for {broker_host} on topic '{topic}'")
            except Exception as e:
                logger.error(f"Failed to start MQTT subscription for {broker_host} on topic '{topic}': {e}")

    async def stop_watching(self, event: WatchDeviceEvent, broker_host: str) -> None:
        topic = event.metrics or "#"
        key = (broker_host, topic)
        client = self._clients.pop(key, None)
        if client:
            try:
                await asyncio.to_thread(client.loop_stop)
                await asyncio.to_thread(client.disconnect)
                logger.info(f"Stopped MQTT subscription for {broker_host} on topic '{topic}'")
            except Exception as e:
                logger.error(f"Error stopping MQTT subscription for {broker_host} on topic '{topic}': {e}")
