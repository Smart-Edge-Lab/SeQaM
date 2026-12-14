import abc
import asyncio
import json
import logging
import os
from abc import ABCMeta
from typing import Any, TypeVar, Generic, Type

import aio_pika
from aio_pika.abc import AbstractRobustConnection, AbstractQueue
from pydantic import BaseModel


RABBITMQ_URL = os.getenv('RABBITMQ_URL')


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Listener(metaclass=ABCMeta):
    @abc.abstractmethod
    def get_queue_name(self) -> str:
        """
        get queue name
        """

    @abc.abstractmethod
    async def on_message(self, message: str) -> None:
        """
        handles incomming message
        """

    async def listen(self) -> None:
        while True:
            try:
                await self._listen()
            except Exception as e:
                logger.error(f'Failed to start {self.get_queue_name()} rabbit mq consumer: {e}. Retrying after 5 seconds...')
                await asyncio.sleep(5)

    async def _listen(self) -> None:
        """Listens for messages from RabbitMQ"""
        connection = await get_rabbitmq_connection()
        async with connection:
            queue_name = self.get_queue_name()
            queue = await get_rabbit_mq_message_queue(connection, queue_name)

            logger.info(f"RabbitMQ consumer is waiting for {queue_name} messages.")
            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    async with message.process():
                        await self.on_message(message.body.decode())


class JsonListener(Listener):

    async def on_message(self, message: str) -> None:
        await self.on_json_message(json.loads(message))

    @abc.abstractmethod
    async def on_json_message(self, message: dict[str, Any]) -> None:
        """
        triggered when a message is received from RabbitMQ
        """



T = TypeVar("T", bound=BaseModel)


class ModelListener(JsonListener, Generic[T]):
    def __init__(self, model: Type[T]):
        self.model = model

    async def on_json_message(self, message: dict[str, Any]) -> None:
        await self.on_model_message(self.model(**message))

    @abc.abstractmethod
    async def on_model_message(self, message: T) -> None:
        """
        triggered when a message is received from RabbitMQ
        """


async def get_rabbitmq_connection() -> AbstractRobustConnection:
    return await aio_pika.connect_robust(RABBITMQ_URL)


async def get_rabbit_mq_message_queue(connection: AbstractRobustConnection, exchange_name: str) -> AbstractQueue:
    channel = await connection.channel()
    # Declare a fanout exchange (broadcasts to all queues)
    exchange = await channel.declare_exchange(exchange_name, aio_pika.ExchangeType.FANOUT)
    # Declare an exclusive queue for this worker (gets deleted when worker stops)
    queue = await channel.declare_queue(exclusive=True)
    # Bind the queue to the exchange to receive messages
    await queue.bind(exchange)
    return queue


async def publish(queue_name: str, message: str) -> None:
    """Publishes a message to the RabbitMQ chat exchange."""
    connection = await get_rabbitmq_connection()
    async with connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(queue_name, aio_pika.ExchangeType.FANOUT)
        # Publish the message to the exchange
        await exchange.publish(
            aio_pika.Message(body=message.encode()),
            routing_key=""  # Not used for fanout exchanges
        )
    logger.info(f"Published message to the {queue_name} RabbitMQ: {message}")
