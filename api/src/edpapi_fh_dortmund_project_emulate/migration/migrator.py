import logging
import os
import sys
from pathlib import Path

from clickhouse_connect.driver.exceptions import DatabaseError
from edpapi_fh_dortmund_project_emulate.common.DbService import DbService


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s;%(levelname)s;%(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

static_root_absolute = os.getenv('SEQAM_HTTP_STATIC_ROOT')
DATA_DIR = os.path.join(
    static_root_absolute or
    os.path.abspath(os.path.dirname(__file__)),
    "data"
)

DB_NAME = 'seqam_fh_dortmund_project_emulate'


def migrate(db_service: DbService, last_iter: int | None = None) -> bool:
    def do(sql: str) -> None:
        logger.info(sql)
        db_service.do(sql)

    if os.getenv('SEQAM_SKIP_MIGRATIONS', '').lower() == 'true':
        logger.info('\n********************** Skipping migrations *******************\n')
        return True

    if last_iter is None:
        try:
            res = db_service.query(f"SELECT max(iter) FROM {DB_NAME}._migrations")
        except DatabaseError as err:
            logger.error(f'************************** {err.__class__} {err}')
            res = None
            do(f'''CREATE DATABASE IF NOT EXISTS {DB_NAME}''')
            do(f'''
            CREATE TABLE IF NOT EXISTS {DB_NAME}._migrations (
                iter UInt32,
                time DateTime
            ) ENGINE = MergeTree PRIMARY KEY (iter)
            ''')
        last_iter = res.result_rows[0][0] if res and res.result_rows else -1

    current_iter = last_iter + 1
    file_name = os.path.join(DATA_DIR, f'{current_iter:03}.sql')
    if not os.path.isfile(file_name):
        logger.info(f'\n********************** There is no migration {file_name}. So stop migrating *******************\n')
        return True
    try:
        ddl_content = Path(file_name).read_text()
        logger.info(f'\n********************** Migrate {file_name} *******************\n')
        # Split by semicolon and filter out empty statements
        for statement in ddl_content.split(';'):
            trimmed = statement.strip()
            if trimmed:
                do(trimmed)
        db_service.query(f'''
            INSERT INTO {DB_NAME}._migrations (iter, time) VALUES ({current_iter}, NOW())
        ''')
        return migrate(db_service, current_iter)
    except Exception as err:
        logger.error(f'**************************** {err.__class__} {err}')
        return False
