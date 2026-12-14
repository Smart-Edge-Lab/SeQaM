from edpapi_fh_dortmund_project_emulate.common.signoz_table_names import distributed_signoz_index

from edpapi_fh_dortmund_project_emulate.application.ApplicationService import ApplicationService
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService


class ApplicationServiceSignoz(ApplicationService):
    def __init__(self, db_service: DbService):
        self.db_service = db_service

    def get_apps(self) -> list[str]:
        sql = f'''
            SELECT distinct serviceName as app 
            FROM {distributed_signoz_index}
            WHERE app != '' 
                AND timestamp > now() - INTERVAL 30 DAY
        '''
        return self.db_service.get_str_list(sql)
