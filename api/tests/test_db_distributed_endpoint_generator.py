
import unittest
from typing import Any
from unittest.mock import patch, AsyncMock, MagicMock

from ModuleManagement.DataModels.event import DeviceType
from edpapi_fh_dortmund_project_emulate.event.endpoint_generator import DbDistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_data_fh_dortmund_project_emulate.config import DeviceConfig


class MockAsyncResult:
    def __init__(self, result_rows: list[tuple[str, str, int, float | None, str | None, str | None]]) -> None:
        self.result_rows = result_rows


class TestDbDistributedEndpointGenerator(unittest.IsolatedAsyncioTestCase):

    @patch('edpapi_fh_dortmund_project_emulate.common.DbService.DbService')
    async def test_register_component(self, MockDbService: MagicMock) -> None:
        # Arrange
        mock_db_service_instance = MockDbService.return_value
        mock_db_service_instance.ainsert_dict = MagicMock()
        mock_db_service_instance.aquery = AsyncMock()

        generator = DbDistributedEndpointGenerator()
        generator.db_service = mock_db_service_instance

        component_hello = Hello(
            device_type=DeviceType.server,
            device_name='server1',
            component_type=ComponentType.distributed_event_manager,
            component_name='some1',
            component_host='192.168.1.1',
            component_port=9011,
            proxy_url='proxy',
            k8s_cluster_id='wfw-cluster',
        )

        # Act
        await generator.register_component(component_hello)

        # Assert
        mock_db_service_instance.ainsert_dict.assert_called_once_with(
            'seqam_fh_dortmund_project_emulate.scenario_config',
            {
                'device_type': 'server',
                'device_name': 'server1',
                'component_type': 'distributed_event_manager',
                'component_name': 'some1',
                'component_host': '192.168.1.1',
                'component_port': 9011,
                'co2_rank': None,
                'proxy_url': 'proxy',
                'k8s_cluster_id': 'wfw-cluster',
            }
        )

    @patch('edpapi_fh_dortmund_project_emulate.common.DbService.DbService')
    async def test_get_dist_component_info(self, MockDbService: MagicMock) -> None:
        # Arrange
        mock_db_service_instance = MockDbService.return_value
        
        async def mock_aquery(query: str, parameters: dict[str, Any]) -> MockAsyncResult:
            return MockAsyncResult([
                ('distributed_event_manager', '192.168.1.1', 9011, .8, 'proxy', 'wfw-cluster'),
                ('network_event_manager', '192.168.1.1', 9012, None, 'proxy', 'wfw-cluster'),
            ])
        
        mock_db_service_instance.aquery = mock_aquery

        generator = DbDistributedEndpointGenerator()
        generator.db_service = mock_db_service_instance

        # Act
        result = await generator.get_dist_component_info(DeviceType.server, 'server1')

        # Assert
        expected_result = DeviceConfig(**{  # type: ignore
            "name": "server1",
            "component_type": ["distributed_event_manager", "network_event_manager"],
            "host": "192.168.1.1",
            "proxy_url": "proxy",
            'k8s_cluster_id': 'wfw-cluster',
            "port": [9011, 9012],
            "co2_rank": 0.8,
            "paths": [
                {
                    "event": {
                        "endpoint": "/event/"
                    },
                    "cpu_load": {
                        "endpoint": "/event/stress/cpu_load"
                    },
                    "memory_load": {
                        "endpoint": "/event/stress/memory_load"
                    },
                    "watch_device": {
                        "endpoint": "/event/watch"
                    },
                    'stop_watch': {'endpoint': '/event/stop_watch'},
                    'health': {'endpoint': '/health'},
                    'experiment': {'endpoint': '/experiment'},
                },
                {
                    "network_load": {
                        "endpoint": "/event/network/load"
                    },
                    'health': {'endpoint': '/health'},
                    'experiment': {'endpoint': '/experiment'},
                }
            ]
        })
        self.assertEqual(result, expected_result)

if __name__ == '__main__':
    unittest.main()
