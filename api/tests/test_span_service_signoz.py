from typing import Any

from edpapi_fh_dortmund_project_emulate.common.DbService import DbService
from tests.db_service_mock import DbServiceMockTest
from seqam_data_fh_dortmund_project_emulate.span import Span
from edpapi_fh_dortmund_project_emulate.span.SpanServiceSignoz import SpanServiceSignoz, rows_to_span


class SpanServiceSignozTest(DbServiceMockTest):
    def test_get_spans_for_starting_time_and_duration(self) -> None:
        span_service = SpanServiceSignoz(DbService())
        result = span_service.get_spans(
            'image_processing',
            'aruco_detection',
            None,
            1721900595500,
            1000
        )
        self.assertEqual([
            Span(
                name='nit',
                trace_id='tid',
                span_id='sid',
                tags={'some': 'thing'},
                timestamp=1721900595500,
                duration=6
            )
        ], result)

    def test_get_spans_includes_bool_number_and_string_attributes(self) -> None:
        span_service = SpanServiceSignoz(DbService())
        result = span_service.get_spans('yolo-parallel-gateway', 'e2e_span', 1)
        self.assertEqual(1, len(result))
        tags = result[0].tags
        self.assertEqual(
            {'dual_path.legs', 'network.provider', 'client.warning', 'client.ok'},
            set(tags.keys()),
        )
        self.assertEqual(1.0, tags['dual_path.legs'])
        self.assertEqual('telekom', tags['network.provider'])
        self.assertIs(True, tags['client.warning'])
        self.assertIs(False, tags['client.ok'])

    def test_rows_to_span_does_not_mutate_input(self) -> None:
        number: dict[str, Any] = {'dual_path.legs': 1.0}
        string: dict[str, Any] = {'network.provider': 'telekom'}
        boolean: dict[str, Any] = {'client.warning': True}
        row = (1763476381000, 250000000, 'tid', 'sid', 'name', number, string, boolean)
        span = rows_to_span(False, row)
        self.assertEqual({'dual_path.legs': 1.0}, number)
        self.assertEqual({'network.provider': 'telekom'}, string)
        self.assertEqual({'client.warning': True}, boolean)
        self.assertEqual(
            {'dual_path.legs': 1.0, 'network.provider': 'telekom', 'client.warning': True},
            span.tags,
        )

    def test_get_child_spans_includes_bool_attributes(self) -> None:
        span_service = SpanServiceSignoz(DbService())
        result = span_service.get_child_spans(
            'yolo-parallel-gateway',
            'e1138f2bb59cacd83a8a6d45cc2a1014',
            '8bf80e8c918f8c4d',
        )
        self.assertEqual(1, len(result))
        self.assertIs(True, result[0].tags['client.warning'])
        self.assertEqual('telekom', result[0].tags['network.provider'])
