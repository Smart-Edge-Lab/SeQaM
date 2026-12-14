import logging
import os
from itertools import chain
from typing import Any

from fastapi import HTTPException
import clickhouse_connect
from clickhouse_connect.driver.asyncclient import AsyncClient
from clickhouse_connect.driver.summary import QuerySummary
from clickhouse_connect.driver.query import QueryResult
from clickhouse_connect.driver.client import Client
from urllib3 import PoolManager

from edpapi_fh_dortmund_project_emulate.common.utils import abort, trim_sql
from seqam_component_vocabulary_fh_dortmund_project_emulate.utils import BackgroundAsyncWorker
from seqam_data_fh_dortmund_project_emulate import ms_to_sec

logger = logging.getLogger(__name__)


POOL_SIZE = int(os.getenv("POOL_SIZE", 100))
http_pool = PoolManager(maxsize=POOL_SIZE)


def time_range_clause(start_time: int, end_time: int) -> str:
    """
    Returns time range clause.

    :param start_time:
    :param end_time:
    :return:
    """
    return f'''
        time >= {ms_to_sec(start_time)}
        AND time <= {ms_to_sec(end_time)}
    '''


def limit_clause(limit: int | None) -> str:
    return (
        f'''
        ORDER BY time DESC
        LIMIT {limit}
        ''' if limit else ""
    )


class DbService(BackgroundAsyncWorker):
    _client: Client | None = None
    _async_client: AsyncClient | None = None

    def get_client(self) -> Client:
        if self._client:
            return self._client
        clickhouse_endpoint = os.getenv('DATABASE_ENDPOINT')
        if clickhouse_endpoint:
            self._client = clickhouse_connect.get_client(
                host=clickhouse_endpoint,
                username=os.getenv("DATABASE_USERNAME"),
                password=os.getenv("DATABASE_PASSWORD", ''),
                pool_mgr=http_pool,
                autogenerate_session_id=False,
            )
            return self._client
        else:
            raise HTTPException(
                500,
                'Please specify the DATABASE_ENDPOINT environment variable'
            )

    async def get_async_client(self) -> AsyncClient:
        if self._async_client:
            return self._async_client
        clickhouse_endpoint = os.getenv('DATABASE_ENDPOINT')
        if clickhouse_endpoint:
            self._async_client = await clickhouse_connect.get_async_client(
                host=clickhouse_endpoint,
                username=os.getenv("DATABASE_USERNAME"),
                password=os.getenv("DATABASE_PASSWORD", ''),
                pool_mgr=http_pool,
                autogenerate_session_id=False,
            )
            return self._async_client
        else:
            raise HTTPException(
                500,
                'Please specify the DATABASE_ENDPOINT environment variable'
            )

    def query(self, sql: str, parameters: dict[str, Any] | None = None) -> QueryResult | None:
        try:
            client = self.get_client()
            result = client.query(sql, parameters=parameters)
            logger.debug(f'{trim_sql(sql)} returns {result.result_rows if result else None}')
            return result
        except Exception as e:
            logger.error(f'Query {sql} failed: {e}')
            raise e

    def insert(self, table: str, data: list[list[Any]], columns: list[str]) -> QuerySummary:
        try:
            return self.get_client().insert(table, data, column_names=columns)
        except Exception as e:
            logger.error(f'insert {list(zip(columns, data[0]))} into {trim_sql(table)} raised {e}')
            raise e

    def ainsert_dict(self, table: str, data: dict[str, Any]) -> None:
        self.ainsert(table, [list(data.values())], list(data.keys()))

    def ainsert_dicts(self, table: str, data: list[dict[str, Any]]) -> None:
        if not data:
            return
        columns = list(data[0].keys())
        values = [list(d.values()) for d in data]
        self.ainsert(table, values, columns)

    async def _ainsert(self, table: str, data: list[list[Any]], columns: list[str]) -> None:
        await (await self.get_async_client()).insert(table, data, column_names=columns)

    def ainsert(self, table: str, data: list[list[Any]], columns: list[str]) -> None:
        self._run_in_background(
            self._ainsert(table, data, columns)
        )

    async def aquery(self, sql: str, parameters: dict[str, Any] | None = None) -> QueryResult | None:
        return await (await self.get_async_client()).query(sql, parameters=parameters)

    async def _ado(self, sql: str, parameters: dict[str, Any] | None = None) -> None:
        await (await self.get_async_client()).command(sql, parameters=parameters)

    def do(self, sql: str, parameters: dict[str, Any] | None = None) -> None:
        self.get_client().command(sql, parameters=parameters)

    def ado(self, sql: str, parameters: dict[str, Any] | None = None) -> None:
        self._run_in_background(self._ado(sql, parameters))

    def get_str_list(self, sql: str, parameters: dict[str, Any] | None = None) -> list[str]:
        r = self.query(sql, parameters)
        if r and isinstance(r.result_rows, list):
            return list(
                chain.from_iterable(r.result_rows)
            )
        abort(500, str(r))
        return []
