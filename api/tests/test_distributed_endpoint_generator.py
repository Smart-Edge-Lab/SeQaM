import os
import unittest

from Utilities.JsonReader import JsonReader
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import FileDistributedEndpointGenerator

dir_path = os.path.dirname(os.path.realpath(__file__))


class DistributedEndpointGeneratorMock(FileDistributedEndpointGenerator):
    def __init__(self) -> None:
        # we do not call super intentionally
        self._component_data_ = JsonReader(
            os.path.join(dir_path, '../../src/main/Central/Configuration/ScenarioConfig.json')
        ).readFile()


class DistributedEndpointGeneratorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.maxDiff = None
        self.distributed_endpoint_generator = DistributedEndpointGeneratorMock()

    async def test_get_dist_component_name_by_host(self) -> None:
        for ip, expected_component_name in {
            '192.168.122.44': 'ip-192.168.122.44',
            '192.168.122.38': 'ip-192.168.122.38'
        }.items():
            resolved_name = await self.distributed_endpoint_generator.get_device_name_by_host(
                ip
            )
            self.assertEqual(expected_component_name, resolved_name)
