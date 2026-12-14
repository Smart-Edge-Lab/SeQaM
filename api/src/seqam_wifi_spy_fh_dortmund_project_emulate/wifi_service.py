from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, limit_clause, time_range_clause
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.wifi import WiFiMetrics, WiFiInterfaceMetrics


class WiFiService:
    def __init__(self, db_service: DbService) -> None:
        self.db_service = db_service

    def save_wifi_metrics(self, device_name: str, wifi_metrics: WiFiMetrics) -> None:
        self.db_service.ainsert_dicts(
            f'{DB_NAME}.wifi_metrics',
            [
                dict(
                    device_name=device_name,
                    ts=wifi_metrics.ts,
                    iface=iface.iface,
                    connected=int(iface.connected) if iface.connected is not None else None,
                    ssid=iface.ssid,
                    bssid=iface.bssid,
                    freq_mhz=iface.freq_mhz,
                    rssi_dbm=iface.rssi_dbm,
                    tx_bitrate_mbps=iface.tx_bitrate_mbps,
                    error=iface.error,
                    detail=iface.detail,
                )
                for iface in wifi_metrics.wifi
            ]
        )

    def get_wifi_metrics(
        self,
        device_name: str | None,
        start_time: float | None,
        end_time: float | None,
        limit: int | None
    ) -> list[WiFiMetrics]:
        # Note: start_time and end_time are likely in milliseconds in this codebase
        # whereas ts in WiFiMetrics is in seconds.
        # But looking at other services, they might use different units.
        
        where_clauses = []
        if device_name:
            where_clauses.append('device_name = {device_name:String}')
        if start_time and end_time:
            # converting ms to s if they are in ms
            # But wait, other services use time_range_clause(start_time, end_time)
            # which might assume a certain column name.
            # UeRttService uses `time` column. My table uses `ts`.
            where_clauses.append(f'ts >= {start_time / 1000.0} AND ts <= {end_time / 1000.0}')
        
        where_stmt = ' AND '.join(where_clauses) if where_clauses else 'TRUE'

        query = f'''
            SELECT 
                ts,
                iface,
                connected,
                ssid,
                bssid,
                freq_mhz,
                rssi_dbm,
                tx_bitrate_mbps,
                error,
                detail
            FROM {DB_NAME}.wifi_metrics
            WHERE {where_stmt}
              AND ts IN (
                  SELECT DISTINCT ts
                  FROM {DB_NAME}.wifi_metrics
                  WHERE {where_stmt}
                  ORDER BY ts DESC
                  LIMIT {limit}
              )
            ORDER BY ts DESC, iface
        '''
        
        res = self.db_service.query(
            query,
            dict(
                device_name=device_name,
            )
        )
        
        if not res or not res.result_rows:
            return []
            
        # Group by ts to return list[WiFiMetrics]
        metrics_by_ts: dict[float, list[WiFiInterfaceMetrics]] = {}
        for row in res.result_rows:
            ts, iface, connected, ssid, bssid, freq_mhz, rssi_dbm, tx_bitrate_mbps, error, detail = row
            if ts not in metrics_by_ts:
                metrics_by_ts[ts] = []
            metrics_by_ts[ts].append(WiFiInterfaceMetrics(
                iface=iface,
                connected=bool(connected) if connected is not None else None,
                ssid=ssid,
                bssid=bssid,
                freq_mhz=freq_mhz,
                rssi_dbm=rssi_dbm,
                tx_bitrate_mbps=tx_bitrate_mbps,
                error=error,
                detail=detail
            ))
            
        return [
            WiFiMetrics(ts=ts, wifi=ifaces) 
            for ts, ifaces in metrics_by_ts.items()
        ]
