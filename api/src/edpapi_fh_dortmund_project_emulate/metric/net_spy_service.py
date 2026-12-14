from edpapi_fh_dortmund_project_emulate.cache.cache_service import CacheServiceFactory, CacheService
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, time_range_clause, limit_clause
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.net_spy import NetSpyData, NetSpyMetrics


class NetSpyService:
    def __init__(self, db_service: DbService):
        self.db_service = db_service
        self._cache: CacheService[NetSpyMetrics] = CacheServiceFactory.get('NetSpyService', NetSpyMetrics)

    async def get_cached(self, name: str) -> NetSpyMetrics | None:
        return await self._cache.get_pydantic(name)

    def get_spy_names(self) -> list[str]:
        res = self.db_service.query(
            f'''
            SELECT
                DISTINCT name
            FROM {DB_NAME}.net_spy
            ORDER BY name
            '''
        )
        return [
            r[0] for r in res.result_rows
        ] if res else []

    def get(
        self,
        name: str | None,
        start_time: int | None,
        end_time: int | None,
        limit: int | None,
    ) -> list[NetSpyMetrics]:
        """
        Get net spy metrics with given name
        in a given time range

        :param name:
        :param start_time:
        :param end_time:
        :param limit:
        :return:
        """
        res = self.db_service.query(
            f'''
            SELECT
                name,
                time,
                up_data_size_mb,
                up_avg_packet_size,
                up_avg_packet_rate,
                up_packet_count,
                up_throughput,
                up_utilization,
                dn_data_size_mb,
                dn_avg_packet_size,
                dn_avg_packet_rate,
                dn_packet_count,
                dn_throughput,
                dn_utilization
            FROM {DB_NAME}.net_spy
            WHERE {
                time_range_clause(start_time, end_time) 
                if start_time and end_time else 'TRUE'
            }
            {'AND name = {name:String}' if name else ''}
            {limit_clause(limit)}
            ''',
            dict(name=name)
        )
        return [
            NetSpyMetrics(
                name=r[0],
                time=r[1],
                up=NetSpyData(
                    data_size_mb=r[2],
                    avg_packet_size=r[3],
                    avg_packet_rate=r[4],
                    packet_count=r[5],
                    throughput=r[6],
                    utilization=r[7],
                ),
                dn=NetSpyData(
                    data_size_mb=r[8],
                    avg_packet_size=r[9],
                    avg_packet_rate=r[10],
                    packet_count=r[11],
                    throughput=r[12],
                    utilization=r[13],
                )
            )
            for r in res.result_rows
        ] if res else []

    async def save(self, net_spy_metrics: NetSpyMetrics) -> None:
        await self._cache.set_pydantic(
            net_spy_metrics.name or '',
            net_spy_metrics
        )
        self.db_service.query(
            f'''
            INSERT INTO {DB_NAME}.net_spy (
                name,
                time,
                up_data_size_mb,
                up_avg_packet_size,
                up_avg_packet_rate,
                up_packet_count,
                up_throughput,
                up_utilization,
                dn_data_size_mb,
                dn_avg_packet_size,
                dn_avg_packet_rate,
                dn_packet_count,
                dn_throughput,
                dn_utilization
            ) VALUES (
                %(name)s,
                %(time)s,
                %(up_data_size_mb)s,
                %(up_avg_packet_size)s,
                %(up_avg_packet_rate)s,
                %(up_packet_count)s,
                %(up_throughput)s,
                %(up_utilization)s,
                %(dn_data_size_mb)s,
                %(dn_avg_packet_size)s,
                %(dn_avg_packet_rate)s,
                %(dn_packet_count)s,
                %(dn_throughput)s,
                %(dn_utilization)s
            )
            ''',
            dict(
                name=net_spy_metrics.name,
                time=net_spy_metrics.time,
                up_data_size_mb=net_spy_metrics.up.data_size_mb,
                up_avg_packet_size=net_spy_metrics.up.avg_packet_size,
                up_avg_packet_rate=net_spy_metrics.up.avg_packet_rate,
                up_packet_count=net_spy_metrics.up.packet_count,
                up_throughput=net_spy_metrics.up.throughput,
                up_utilization=net_spy_metrics.up.utilization,
                dn_data_size_mb=net_spy_metrics.dn.data_size_mb,
                dn_avg_packet_size=net_spy_metrics.dn.avg_packet_size,
                dn_avg_packet_rate=net_spy_metrics.dn.avg_packet_rate,
                dn_packet_count=net_spy_metrics.dn.packet_count,
                dn_throughput=net_spy_metrics.dn.throughput,
                dn_utilization=net_spy_metrics.dn.utilization
            )
        )
