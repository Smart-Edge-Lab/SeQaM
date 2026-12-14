import json
import os
import unittest
from pathlib import Path

from seqam_5g_spy_data_fh_dortmund_project_emulate.ue_rtt import UeRtt, Rtt, parse
from seqam_data_fh_dortmund_project_emulate.five_g import ParsedUeRtt

DATA_DIR = os.path.join(
    os.path.abspath(os.path.dirname(__file__)), "data", '5g'
)


class UeRttTestCase(unittest.TestCase):
    def test_ue_status_can_be_parsed(self) -> None:
        raw = json.loads(
            Path(os.path.join(DATA_DIR, 'ue-rtt.json')).read_text()
        )
        ue_rtt = UeRtt(**raw)
        self.assertEqual(
            UeRtt(
                RTT=Rtt(
                    min='11 ms',
                    avg='11 ms',
                    max='12 ms',
                )
            ), ue_rtt
        )
        actual = parse(ue_rtt)
        self.assertEqual(
            ParsedUeRtt(
                time=actual.time,
                min=11,
                min_unit='ms',
                avg=11,
                avg_unit='ms',
                max=12,
                max_unit='ms',
            ),
            actual
        )
