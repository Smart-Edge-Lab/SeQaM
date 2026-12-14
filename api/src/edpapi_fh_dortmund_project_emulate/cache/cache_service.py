import abc
import json
import os
from abc import ABCMeta
from enum import Enum

import redis.asyncio as redis
from typing import Any, Type, TypeVar, Generic, cast, Optional

from pydantic import BaseModel

DEFAULT_TTL = 24 * 60 * 60

T = TypeVar("T", bound=BaseModel)


class CacheService(Generic[T], metaclass=ABCMeta):
    def __init__(self, model_class: Type[T], ttl: int) -> None:
        self.model_class: Type[T] = model_class
        self.ttl: int = ttl

    @abc.abstractmethod
    async def get(self, key: str) -> str | None:
        """
        Get a value from the cache

        :param key:
        :return:
        """

    async def get_json(self, key: str) -> Any:
        """
        Get a json value from the cache

        :param key:
        :return:
        """
        val_str = await self.get(key)
        return json.loads(val_str) if val_str else None

    async def get_pydantic(self, key: str) -> T | None:
        """
        Get a pydantic model from the cache

        :param key:
        :param model_class: The pydantic model class to parse the json into
        :return:
        """
        json_val = await self.get_json(key)
        return self.model_class(**json_val) if json_val else None

    @abc.abstractmethod
    async def set(self, key: str, value: str) -> None:
        """
        Set a value in the cache
        :param key:
        :param value:
        :return:
        """

    async def set_json(self, key: str, value: Any) -> None:
        await self.set(key, json.dumps(value))

    async def set_pydantic(self, key: str, value: BaseModel) -> None:
        """
        Set a model value in the cache

        :param key:
        :param value:
        :return:
        """
        await self.set(key, value.model_dump_json())

    @abc.abstractmethod
    async def delete(self, key: str) -> bool:
        """
        Delete a value from the cache

        :param key:
        :return:
        """

    @abc.abstractmethod
    async def values(self) -> list[T]:
        """
        Get all values from the cache

        :return:
        """

    @abc.abstractmethod
    async def keys(self, strip_prefix: bool = True) -> list[str]:
        """
        Get all keys from the cache
        """


class CacheServiceInRedis(CacheService[T]):
    _redis: redis.Redis | None = None

    def __init__(self, prefix: str, model_class: Type[T], ttl: int) -> None:
        super().__init__(model_class, ttl)
        self.prefix = prefix

    @classmethod
    def get_redis_client(cls) -> redis.Redis:
        if not cls._redis:
            cls._redis = redis.Redis(
                host=os.environ.get("REDIS_HOST", "localhost"),
                port=int(os.environ.get("REDIS_PORT", "6379")),
                db=0,
                decode_responses=True
            )
        return cls._redis

    @classmethod
    async def get_and_set_bool(cls, key: str, value: bool) -> bool | None:
        # returns the old value
        result = await cls.get_redis_client().set(key, 1 if value else 0, ex=DEFAULT_TTL, get=True)
        if result is None:
            return None
        return str(result) == '1'

    @classmethod
    async def inc(cls, key: str) -> int:
        return int(await cls.get_redis_client().incrby(key))

    @classmethod
    async def get_int(cls, key: str) -> int | None:
        val = await cls.get_redis_client().incrby(key, 0)
        if val is None:
            return None
        return int(val)

    @classmethod
    async def set_int(cls, key: str, value: int) -> None:
        await cls.get_redis_client().set(key, value)

    def format_key(self, key: str) -> str:
        return f"{self.prefix}_{key}"

    async def get(self, key: str) -> str | None:
        return cast(Optional[str], await self.get_redis_client().get(self.format_key(key)))

    async def set(self, key: str, value: str) -> None:
        await self.get_redis_client().set(self.format_key(key), value, ex=self.ttl)

    async def delete(self, key: str) -> bool:
        result = await self.get_redis_client().delete(self.format_key(key))
        return bool(result > 0)

    @classmethod
    async def delete_all(cls) -> bool:
        redis_client = cls.get_redis_client()
        keys = await redis_client.keys('*')
        if not keys:
            return True
        # fire and forget
        result = await redis_client.delete(*keys)
        return bool(result > 0)

    async def values(self) -> list[T]:
        keys = await self.keys(strip_prefix=False)
        if not keys:
            return []
        values = await self.get_redis_client().mget(keys)
        return [self.model_class(**json.loads(v)) for v in values if v]

    async def keys(self, strip_prefix: bool = True) -> list[str]:
        prefix = f'{self.prefix}_'
        keys = await self.get_redis_client().keys(f"{prefix}*")
        return [
            k[len(prefix):] if strip_prefix else k for k in keys
        ]


class CacheServiceInMemory(CacheService[T]):
    _cache: dict[str, str] = {}

    def __init__(self, prefix: str, model_class: Type[T], ttl: int) -> None:
        super().__init__(model_class, ttl)
        self.prefix = prefix

    def format_key(self, key: str) -> str:
        return f"{self.prefix}_{key}"

    async def get(self, key: str) -> str | None:
        return self._cache.get(self.format_key(key))

    async def set(self, key: str, value: str) -> None:
        self._cache[self.format_key(key)] = value

    async def delete(self, key: str) -> bool:
        return self._cache.pop(
            self.format_key(key), None
        ) is not None

    async def values(self) -> list[T]:
        return [self.model_class(**json.loads(v)) for v in self._cache.values()]

    async def keys(self, strip_prefix: bool = True) -> list[str]:
        return list(self._cache.keys())


from edpapi_fh_dortmund_project_emulate.common.DbService import DbService


class CacheServiceInDb(CacheService[T]):
    def __init__(self, prefix: str, model_class: Type[T], db_service: DbService, ttl: int) -> None:
        super().__init__(model_class, ttl)
        self.prefix = prefix
        self.db_service = db_service
        self.table_name = "seqam_fh_dortmund_project_emulate.cache"

    async def get(self, key: str) -> str | None:
        query = f"SELECT value FROM {self.table_name} FINAL WHERE prefix = %(prefix)s AND key = %(key)s"
        parameters = {"prefix": self.prefix, "key": key}
        result = self.db_service.query(query, parameters)
        if result and result.result_rows:
            return str(result.result_rows[0][0])
        return None

    async def set(self, key: str, value: str) -> None:
        # Since we use ReplacingMergeTree, we can just insert and ClickHouse will handle duplicates
        self.db_service.insert(
            self.table_name,
            [[self.prefix, key, value]],
            ["prefix", "key", "value"]
        )

    async def delete(self, key: str) -> bool:
        query = f"DELETE FROM {self.table_name} WHERE prefix = %(prefix)s AND key = %(key)s"
        parameters = {"prefix": self.prefix, "key": key}
        self.db_service.query(query, parameters)
        # NOTE: The DELETE mutation in ClickHouse is asynchronous.
        # This means that the key might still exist for a short period of time after this method returns.
        # The `FINAL` keyword in the `get` method helps to mitigate this issue.
        return True

    async def values(self) -> list[T]:
        query = f"SELECT value FROM {self.table_name} FINAL WHERE prefix = %(prefix)s"
        parameters = {"prefix": self.prefix}
        result = self.db_service.query(query, parameters)
        if result and result.result_rows:
            return [self.model_class(**json.loads(row[0])) for row in result.result_rows]
        return []

    async def keys(self, strip_prefix: bool = True) -> list[str]:
        query = f"SELECT key FROM {self.table_name} FINAL WHERE prefix = %(prefix)s"
        parameters = {"prefix": self.prefix}
        result = self.db_service.query(query, parameters)
        if result and result.result_rows:
            return [row[0] for row in result.result_rows]
        return []


class CacheBackend(str, Enum):
    memory = 'memory'
    db = 'db'
    redis = 'redis'


class CacheServiceFactory:
    @staticmethod
    def get(prefix: str, model_class: Type[T], cache_backend: CacheBackend = CacheBackend.redis, ttl: int = DEFAULT_TTL) -> CacheService[T]:
        if cache_backend == CacheBackend.redis and os.getenv("REDIS_HOST"):
            return CacheServiceInRedis(prefix, model_class, ttl)
        if cache_backend in (CacheBackend.db, CacheBackend.redis):
            return CacheServiceInDb(prefix, model_class, DbService(), ttl)
        return CacheServiceInMemory(prefix, model_class, ttl)
