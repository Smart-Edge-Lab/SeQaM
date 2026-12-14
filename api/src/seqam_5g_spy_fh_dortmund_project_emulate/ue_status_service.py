from edpapi_fh_dortmund_project_emulate.common.DbService import DbService, limit_clause, time_range_clause
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeStatus


class UeStatusService:
    def __init__(self, db_service: DbService) -> None:
        self.db_service = db_service

    def save_ue_status(self, ue_name: str, ue_status: ParsedUeStatus) -> None:
        self.db_service.ainsert_dict(
            f'{DB_NAME}.ue_status',
            dict(
                request_started_at=ue_status.request_started_at,
                request_ended_at=ue_status.request_ended_at,
                ue_name=ue_name,
                time=ue_status.time,
                status=ue_status.status,
                ip=ue_status.ip,
                cell_info_PCI=ue_status.PCI,
                cell_info_RSRP=ue_status.RSRP,
                cell_info_RSRP_unit=ue_status.RSRP_unit,
                cell_info_RSRQ=ue_status.RSRQ,
                cell_info_RSRQ_unit=ue_status.RSRQ_unit,
                cell_info_SNR=ue_status.SNR,
                cell_info_SNR_unit=ue_status.SNR_unit,
                cell_info_strength=ue_status.strength,
                cell_info_LATITUDE=ue_status.LATITUDE,
                cell_info_LONGITUDE=ue_status.LONGITUDE,
                cell_info_Timestamp=ue_status.Timestamp
            )
        )

    def get_ue_status(
        self,
        ue_name: str | None,
        start_time: int | None,
        end_time: int | None,
        limit: int | None
    ) -> list[ParsedUeStatus]:
        res = self.db_service.query(
            f'''
            SELECT 
                time,
                status,
                ip,
                cell_info_PCI,
                cell_info_RSRP,
                cell_info_RSRP_unit,
                cell_info_RSRQ,
                cell_info_RSRQ_unit,
                cell_info_SNR,
                cell_info_SNR_unit,
                cell_info_strength,
                cell_info_LATITUDE,
                cell_info_LONGITUDE,
                cell_info_Timestamp,
                request_started_at,
                request_ended_at,
                ue_name
             FROM {DB_NAME}.ue_status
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
            ParsedUeStatus(
                time=row[0],
                status=row[1],
                ip=row[2],
                PCI=row[3],
                RSRP=row[4],
                RSRP_unit=row[5],
                RSRQ=row[6],
                RSRQ_unit=row[7],
                SNR=row[8],
                SNR_unit=row[9],
                strength=row[10],
                LATITUDE=row[11],
                LONGITUDE=row[12],
                Timestamp=row[13],
                request_started_at=row[14],
                request_ended_at=row[15],
                ue_name=row[16],
            ) for row in res.result_rows
        ] if res else []
