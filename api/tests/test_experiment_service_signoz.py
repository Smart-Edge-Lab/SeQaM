import json
import os
from typing import Any
from unittest.mock import MagicMock, patch

from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from seqam_data_fh_dortmund_project_emulate.experiment import ExperimentStatistics
from edpapi_fh_dortmund_project_emulate.experiment.experiment_service import ExperimentService
from edpapi_fh_dortmund_project_emulate.experiment.experiment_service_signoz import ExperimentServiceSignoz
from edpapi_fh_dortmund_project_emulate.metric.MetricService import MetricService
from edpapi_fh_dortmund_project_emulate.metric.metric_service_own import MetricServiceOwn
from edpapi_fh_dortmund_project_emulate.metric.net_spy_service import NetSpyService
from edpapi_fh_dortmund_project_emulate.metric.router_service import RouterService
from edpapi_fh_dortmund_project_emulate.metric.router_service_snmp import RouterServiceSnmp
from edpapi_fh_dortmund_project_emulate.span.SpanService import SpanService
from edpapi_fh_dortmund_project_emulate.span.SpanServiceSignoz import SpanServiceSignoz
from tests.db_service_mock import DbServiceMockTest

from seqam_5g_spy_fh_dortmund_project_emulate.ue_rtt_service import UeRttService
from seqam_5g_spy_fh_dortmund_project_emulate.ue_status_service import UeStatusService

TEST_DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "data"))


def read_test_data(json_filename: str) -> Any | None:
    with open(os.path.join(TEST_DATA, json_filename), 'r') as fd:
        expected = json.load(fd)
    return expected


class ExperimentServiceTest(DbServiceMockTest):
    @patch('edpapi_fh_dortmund_project_emulate.experiment.experiment_service.JsonReader')
    def setUp(self, json_reader_mock: Any) -> None:
        super().setUp()
        json_reader_mock.return_value.readFile.return_value = {}
        self.maxDiff = None
        self.db_service = DbService()
        self.span_service: SpanService = SpanServiceSignoz(self.db_service)
        self.metric_service: MetricService = MetricServiceOwn(self.db_service)
        self.router_service: RouterService = RouterServiceSnmp(self.metric_service, MagicMock(), self.db_service)
        self.net_spy_service: NetSpyService = NetSpyService(self.db_service)
        self.experiment_service: ExperimentService = ExperimentServiceSignoz(
            self.span_service, self.db_service, self.metric_service, self.router_service,
            self.net_spy_service, UeStatusService(self.db_service), UeRttService(self.db_service),
            MagicMock(), MagicMock()
        )

    def test_return_durations_in_ms(self) -> None:
        result = self.experiment_service.get_experiment_statistics_for_app(
            exp_name='pigovsky-2024-10-07T11:38',
            app_name='mysql',
            extra_statistics=True,
            raw_data=True,
            minimal_segment_duration=0,
        )
        expected = read_test_data('test_experiment_service_durations_ms.json')
        self.assertEqual(expected, [self.model_dump(r) for r in result])

    def model_dump(self, r: ExperimentStatistics) -> dict[str, Any]:
        dump = r.model_dump()
        dump.pop('start_time_human_readable', None)
        dump.pop('end_time_human_readable', None)
        dump.pop('mqtt_messages', None)
        return dump

    def test_return_durations_in_nanos(self) -> None:
        result = self.experiment_service.get_experiment_statistics_for_app(
            exp_name='pigovsky-2024-10-07T11:38',
            app_name='mysql',
            extra_statistics=True,
            raw_data=True,
            nanos=True,
            minimal_segment_duration=0,
        )
        expected = read_test_data('test_experiment_service_durations_nanos.json')
        self.assertEqual(expected, [self.model_dump(r) for r in result])
