import json
import sys
from datetime import datetime, timezone

from fastapi import HTTPException
from clickhouse_connect.driver.exceptions import DatabaseError

from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory
from edpapi_fh_dortmund_project_emulate.metric.utils import enrich_net_states_with_bps, save_to_router_load
from seqam_data_fh_dortmund_project_emulate.memory import MemoryState
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, time_range_clause
from edpapi_fh_dortmund_project_emulate.metric.Cpu import CpuService
from seqam_data_fh_dortmund_project_emulate.cpu import Cpu, CpuLoad
from edpapi_fh_dortmund_project_emulate.metric.MetricService import MetricService, build_cpu_usage
from edpapi_fh_dortmund_project_emulate.metric.Ram import Ram
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME


def _get_cpu_idle_times(db_service: DbService, host: str, t: float | None = None) -> tuple[float, dict[int, float]]:
    """
    Gets latest cpu idle times observation, but not newest as at time t,
    i.e. before time t. If no time t is given, then the newest available
    observation is returned.

    :param host: host name of IP address
    :param t: time, before what we are looking for the newest observation
    :return: actual time of the found observation and observation itself as a tuple
    """
    system_state = get_system_state_at(db_service, host, t)
    if not system_state:
        raise HTTPException(status_code=500, detail=f'Cannot get system {host} state at {t}')
    return system_state_to_cpu_idle_times(system_state)


def system_state_to_cpu_idle_times(system_state: SystemState) -> tuple[float, dict[int, float]]:
    return system_state.time, {
        core: idletime.idle for core, idletime in
        enumerate(
            system_state.cpu_state.core_times if system_state.cpu_state and system_state.cpu_state.core_times else []
        ) if idletime.idle is not None
    }


def get_system_state_at(db_service: DbService, host: str, t: float | None = None) -> SystemState:
    """
    Return latest system state before time t.
    If no time t is supplied, then return the newest available system state observation.

    :param host: host name of IP address for what the system states were collected
    :param t: time before what we are looking for the newest system state observation
    :return: the latest system state before time t, if it was found
    """
    time_clause = f'AND time < {t}' if t else ''
    sql = f'''
    SELECT state
    FROM {DB_NAME}.metrics
    WHERE host = '{host}'
    {time_clause}
    ORDER BY time DESC
    LIMIT 1
    '''
    res = db_service.query(sql)
    if not res or not res.result_rows:
        raise HTTPException(status_code=500, detail=f'Cannot get system {host} state at {t}')
    row = next(iter(res.result_rows))
    return SystemState(**json.loads(row[0]))


def get_metrics_in_range(db_service: DbService, host_name: str | None, start_time: int, end_time: int) -> list[SystemState]:
    host_clause = f"AND host = '{host_name}'" if host_name else ''
    sql = f'''
        SELECT state
        FROM {DB_NAME}.metrics
        WHERE
            {time_range_clause(start_time, end_time)}
            {host_clause}
        ORDER BY time
    '''
    res = db_service.query(sql)
    if not res:
        raise HTTPException(
            status_code=500,
            detail=f'Cannot get system {host_name} states at {start_time}..{end_time}'
        )
    return [
        SystemState(**json.loads(row[0]))
        for row in res.result_rows
    ]


class MetricServiceOwn(MetricService):

    def __init__(self, db_service: DbService):
        self.db_service = db_service
        self.instant_metrics_for_host = CacheServiceFactory.get("metric_service", SystemState)

    def get_ram_series(self, server_name: str, start_time: int, end_time: int) -> list[Ram]:
        res = get_metrics_in_range(self.db_service, server_name, start_time, end_time)
        def system_state_to_ram(system_state: SystemState) -> Ram:
            return Ram(
                free=system_state.memory_state.available if system_state.memory_state else 0,
                total=system_state.memory_state.total if system_state.memory_state else 0,
                t=system_state.time,
                t_datetime=datetime.fromtimestamp(system_state.time),
            )
        return [
            system_state_to_ram(ss)
            for ss in res
        ]

    def get_cpu_series(self, host_name: str, start_time: int, end_time: int) -> list[Cpu]:
        res = get_metrics_in_range(self.db_service, host_name, start_time, end_time)
        idle_time_seria = [
            system_state_to_cpu_idle_times(ss)
            for ss in res
        ]
        return [
            build_cpu_usage(
                idle_time_seria[i][0],
                idle_time_seria[i+1][0],
                idle_time_seria[i][1],
                idle_time_seria[i+1][1]
            )
            for i in range(len(idle_time_seria)-1)
        ]

    def get_cpu(self, server_name: str, duration: int) -> Cpu:
        t1, idle_times_at_t1 = _get_cpu_idle_times(self.db_service, server_name)
        t0, idle_times_at_t0 = _get_cpu_idle_times(self.db_service, server_name, t1 - duration / 1000.0)
        return build_cpu_usage(t0, t1, idle_times_at_t0, idle_times_at_t1)

    def get_ram(self, server_name: str, duration: int) -> Ram:
        current_state = get_system_state_at(self.db_service, server_name)
        last_state = get_system_state_at(self.db_service, server_name, current_state.time - duration / 1000.0)
        return Ram(
            free=(current_state.memory_state.available + last_state.memory_state.available) / 2.0
            if current_state.memory_state and last_state.memory_state else 0,
            total=(current_state.memory_state.total + last_state.memory_state.total) / 2.0
            if current_state.memory_state and last_state.memory_state else 0,
        )

    async def get_host_metrics(self, host: str | None, limit: int) -> list[SystemState]:
        if limit == 1:
            if host is None:
                return await self.instant_metrics_for_host.values()
            metrics = await self.instant_metrics_for_host.get_pydantic(host)
            return [metrics] if metrics else []
        host_clause = f"WHERE host = '{host}'" if host else ''
        res = self.db_service.query(f'''
            SELECT state from {DB_NAME}.metrics
            {host_clause}
            ORDER BY time DESC
            LIMIT {limit}
        ''')
        if not res or not res.result_rows:
            raise HTTPException(500, f'Cannot get host metrics for {host}',)
        return [
            SystemState(**json.loads(row[0]))
            for row in res.result_rows
        ]

    def get_host_metrics_in_time_range(self, host: str | None, start_time: int, end_time: int) -> list[SystemState]:
        return get_metrics_in_range(
            db_service=self.db_service,
            host_name=host,
            start_time=start_time,
            end_time=end_time,
        )

    async def submit_host_metrics(self, system_state: SystemState) -> SystemState:
        try:
            host = system_state.host or ''
            prev_instant_metrics_for_host = await self.instant_metrics_for_host.get_pydantic(host)
            if prev_instant_metrics_for_host and prev_instant_metrics_for_host.net_state and system_state.net_state:
                enrich_net_states_with_bps(
                    system_state.net_state,
                    prev_instant_metrics_for_host.net_state,
                    system_state.time,
                    prev_instant_metrics_for_host.time,
                )
            time = system_state.time
            if system_state.cpu_state:
                if not system_state.cpu_state.cpu:
                    t1, idle_times_at_t1 = system_state_to_cpu_idle_times(system_state)
                    last_cpu_idle_times = await CpuService().get_last_idle_times(host) if host else None
                    if last_cpu_idle_times:
                        t0, idle_times_at_t0 = last_cpu_idle_times.time, last_cpu_idle_times.idle_times
                        cpu_usage = build_cpu_usage(t0, t1, idle_times_at_t0, idle_times_at_t1)
                        system_state.cpu_state.cpu = cpu_usage
                    if host:
                        await CpuService().set_last_idle_times(host, t1, idle_times_at_t1)
                if system_state.cpu_state.cpu:
                    self.save_cpu_load(host, time, system_state.cpu_state.cpu.cpu_load)
            await self.instant_metrics_for_host.set_pydantic(host, system_state)
            if system_state.memory_state:
                self.save_memory_load(host, time, system_state.memory_state)
            if system_state.net_state:
                save_to_router_load(
                    time,
                    system_state.net_state,
                    host,
                    prev_instant_metrics_for_host.time if prev_instant_metrics_for_host else time
                )
            self.db_service.ainsert(
                f"{DB_NAME}.metrics",
                [[host, datetime.fromtimestamp(time, tz=timezone.utc), system_state.model_dump_json()]],
                ['host', 'time', 'state']
            )
        except DatabaseError as err:
            sys.stderr.write(f'{err.__class__} {err}')
        return system_state

    def save_cpu_load(self, host: str, time: float, cpu_loads: list[CpuLoad]) -> None:
        self.db_service.ainsert_dicts(f'{DB_NAME}.cpu_load',
            [
                dict(
                    host=host,
                    time=datetime.fromtimestamp(time),
                    core=cu.core,
                    load=cu.percentage,
                )
                for cu in cpu_loads
            ]
        )

    def save_memory_load(self, host: str, time: float, memory_state: MemoryState) -> None:
        self.db_service.ainsert_dict(f'{DB_NAME}.memory_load',
            dict(
                host=host,
                time=datetime.fromtimestamp(time),
                available=memory_state.available,
                total=memory_state.total,
            )
        )
