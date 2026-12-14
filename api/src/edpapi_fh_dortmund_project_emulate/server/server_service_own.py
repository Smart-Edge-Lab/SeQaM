from itertools import chain

from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from edpapi_fh_dortmund_project_emulate.common.utils import abort
from edpapi_fh_dortmund_project_emulate.migration.migrator import DB_NAME
from edpapi_fh_dortmund_project_emulate.server.ServerService import DeviceService


class DeviceServiceOwn(DeviceService):
    def __init__(self, db_service: DbService):
        self.db_service = db_service

    def get_devices(self, app: str | None = None) -> list[str]:
        try:
            r = self.db_service.query(f'''
            SELECT DISTINCT host FROM {DB_NAME}.metrics
            ''')
        except Exception as err:
            abort(500, str(err))
            r = None
        return list(
            chain.from_iterable(r.result_rows)
        ) if r and r.result_rows else []
