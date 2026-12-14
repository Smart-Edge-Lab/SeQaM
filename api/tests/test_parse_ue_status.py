import json
import os
import unittest
from datetime import datetime
from pathlib import Path

from seqam_5g_spy_data_fh_dortmund_project_emulate.ue_status import UeStatus, CellInfo

DATA_DIR = os.path.join(
    os.path.abspath(os.path.dirname(__file__)), "data", '5g'
)


class UeStatusTestCase(unittest.TestCase):
    def test_ue_status_can_be_parsed(self) -> None:
        raw = json.loads(
            Path(os.path.join(DATA_DIR, 'ue-status.json')).read_text()
        )
        actual = UeStatus(**raw)
        self.assertEqual(
            UeStatus(
                status='Mode: normal',
                ip='10.20.175.133',
                cell_info=CellInfo(
                    PCI='NA',
                    RSRP='0.0 dBm',
                    RSRQ='0.0 dB',
                    SNR='0.0 dB',
                    LATITUDE='None',
                    LONGITUDE='None',
                    Timestamp=datetime(2025, 4, 7, 12, 2, 58, 924000)
                )
            ),
            actual
        )
