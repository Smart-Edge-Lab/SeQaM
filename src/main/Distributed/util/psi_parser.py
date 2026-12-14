import logging
import os.path
from pathlib import Path

from seqam_data_fh_dortmund_project_emulate.cpu import Pressure


logger = logging.getLogger(__name__)


def parse_pressure(psi_type: str) -> dict[str, Pressure]:
    try:
        return _parse_pressure(psi_type)
    except Exception as e:
        logger.error(f'Error parsing {psi_type}: {e}')
        return {}


def _parse_pressure(psi_type: str) -> dict[str, Pressure]:
    PROCFS_PATH = os.getenv('PROCFS_PATH') or '/proc'
    contents = Path(os.path.join(PROCFS_PATH, 'pressure', psi_type)).read_text()
    lines = contents.splitlines()
    res = {}
    for line in lines:
        tokens = line.split()
        values = dict([
            token.split('=')
            for token in tokens[1:]
        ])
        pressure = Pressure(
            avg10=float(values.get('avg10', 0.0)),
            avg60=float(values.get('avg60', 0.0)),
            avg300=float(values.get('avg300', 0.0)),
            total=int(values.get('total', 0))
        )
        res[f'pressure_{tokens[0]}'] = pressure
    return res
