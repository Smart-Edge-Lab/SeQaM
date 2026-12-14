import os.path
import unittest
from pathlib import Path
from unittest.mock import patch

from util.psi_parser import parse_pressure
from seqam_data_fh_dortmund_project_emulate.cpu import Pressure


DATA_DIR = os.path.join(os.path.abspath(os.path.dirname(__file__)), "data")


class PressureParserTest(unittest.TestCase):
    def setUp(self):
        super().setUp()
        self._proc_pressure_memory = Path(os.path.join(DATA_DIR, '_proc_pressure_memory')).read_text()
        self._proc_pressure_cpu = Path(os.path.join(DATA_DIR, '_proc_pressure_cpu')).read_text()

    @patch('pathlib.Path.read_text')
    def test_parse_memory_pressure(self, mock_read_text):
        mock_read_text.return_value = self._proc_pressure_memory
        res = parse_pressure('memory')
        self.assertEqual({
            'pressure_full': Pressure(avg10=0.0, avg60=0.0, avg300=0.0, total=260739),
            'pressure_some': Pressure(avg10=0.0, avg60=0.0, avg300=0.0, total=273793)
        }, res)

    @patch('pathlib.Path.read_text')
    def test_parse_cpu_pressure(self, mock_read_text):
        mock_read_text.return_value = self._proc_pressure_cpu
        res = parse_pressure('cpu')
        self.assertEqual({
            'pressure_full': Pressure(avg10=0.0, avg60=0.0, avg300=0.0, total=0),
            'pressure_some': Pressure(avg10=0.0, avg60=0.06, avg300=0.1, total=141727916)
        }, res)


if __name__ == '__main__':
    unittest.main()
