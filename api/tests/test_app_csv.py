import json
import os
import unittest
from typing import Any

from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics
from edpapi_fh_dortmund_project_emulate.experiment.csv_export_service import export_experiment_to_csv


def read_test_data(filename: str) -> Any:
    with open(filename, 'r') as f:
        return json.load(f)


class AppCsvTest(unittest.TestCase):
    def setUp(self) -> None:
        self.data_path = os.path.join(os.path.dirname(__file__), "..", "..", "tickets", "response_1776348466233.json")
        with open(self.data_path, 'r') as f:
            raw_data = json.load(f)
            self.data = [ExperimentStatistics(**item) for item in raw_data]

    def test_csv_generation_non_empty(self) -> None:
        span_name = 'e2e_span'
        minimal_segment_duration = 1000.0
        
        export_data = export_experiment_to_csv(self.data, span_name, minimal_segment_duration)

        print(export_data)

        rows = export_data.split('\n')

        self.assertGreater(len(rows), 1, "CSV should have more than just the header")
        print(f"Generated {len(rows)-1} rows of data")

if __name__ == '__main__':
    unittest.main()
