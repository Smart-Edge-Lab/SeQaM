from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, limit_clause
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.mqtt import MqttMessage
from seqam_data_fh_dortmund_project_emulate import ms_to_sec

class MqttService:
    def __init__(self, db_service: DbService) -> None:
        self.db_service = db_service

    def get_mqtt_messages(
        self,
        broker_host: str | None,
        topic: str | None,
        start_time: float | None,
        end_time: float | None,
        limit: int | None
    ) -> list[MqttMessage]:
        res = self.db_service.query(
            f'''
            SELECT 
                broker_host,
                topic,
                payload,
                ts
             FROM {DB_NAME}.mqtt_messages
             WHERE
                {'broker_host = {broker_host:String}' if broker_host else 'TRUE'} 
                {'AND topic = {topic:String}' if topic else ''}
                {
                    f'AND ts >= {ms_to_sec(int(start_time))} AND ts <= {ms_to_sec(int(end_time))}' 
                    if start_time and end_time else ''
                }
                ORDER BY ts DESC
                {f'LIMIT {limit}' if limit else ''}
            ''',
            dict(
                broker_host=broker_host,
                topic=topic,
            )
        )
        return [
            MqttMessage(
                broker_host=row[0],
                topic=row[1],
                payload=row[2],
                ts=row[3],
            ) for row in res.result_rows
        ] if res else []
