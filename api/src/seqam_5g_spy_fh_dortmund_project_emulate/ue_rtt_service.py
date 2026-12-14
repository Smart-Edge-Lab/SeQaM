from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, limit_clause, time_range_clause
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeRtt, ParsedUeStatus
from seqam_5g_spy_data_fh_dortmund_project_emulate.ue_status import UeStatus
from seqam_5g_spy_data_fh_dortmund_project_emulate.utils import split_value_and_unit, to_float


class UeRttService:
    def __init__(self, db_service: DbService) -> None:
        self.db_service = db_service

    def save_ue_rtt(self, ue_name: str, ue_rtt: ParsedUeRtt) -> None:
        self.db_service.ainsert_dict(
            f'{DB_NAME}.ue_rtt',
            dict(
                ue_name=ue_name,
                time=ue_rtt.time,
                min_=ue_rtt.min,
                min_unit=ue_rtt.min_unit,
                avg_=ue_rtt.avg,
                avg_unit=ue_rtt.avg_unit,
                max_=ue_rtt.max,
                max_unit=ue_rtt.max_unit,
            )
        )

    def get_ue_rtt(
        self,
        ue_name: str | None,
        start_time: int | None,
        end_time: int | None,
        limit: int | None
    ) -> list[ParsedUeRtt]:
        res = self.db_service.query(
            f'''
            SELECT 
                time,
                min_,
                min_unit,
                avg_,
                avg_unit,
                max_,
                max_unit
             FROM {DB_NAME}.ue_rtt
             WHERE
                {'ue_name = {ue_name:String}' if ue_name else 'TRUE'} 
                {
                    f'AND {time_range_clause(start_time, end_time)}' 
                    if start_time and end_time else ''
                }
                {limit_clause(limit)}
            ''',
            dict(
                ue_name=ue_name,
            )
        )
        return [
            ParsedUeRtt(
                time=row[0],
                min=row[1],
                min_unit=row[2],
                avg=row[3],
                avg_unit=row[4],
                max=row[5],
                max_unit=row[6],
            ) for row in res.result_rows
        ] if res else []
