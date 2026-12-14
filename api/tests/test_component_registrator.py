import os
import unittest

from ModuleManagement.DataModels.event import DeviceType
from Utilities.JsonReader import JsonReader
from seqam_component_vocabulary_fh_dortmund_project_emulate.endpoint_generator import FileDistributedEndpointGenerator
from seqam_component_vocabulary_fh_dortmund_project_emulate.hello import Hello, ComponentType
from seqam_data_fh_dortmund_project_emulate.config import ScenarioConfig, DeviceConfig

dir_path = os.path.dirname(os.path.realpath(__file__))


a = Hello(
    component_type=ComponentType.distributed_event_manager,
    component_name="a",
    component_host='localhost',
    component_port=5001,
    device_type=DeviceType.server,
    device_name='a',
)
b = Hello(
    component_type=ComponentType.network_event_manager,
    component_name="b",
    component_host='localhost',
    component_port=5002,
    device_type=DeviceType.server,
    device_name='a',
)
c = Hello(
    component_type=ComponentType.benchmark_agent,
    component_name="c",
    component_host='localhost',
    component_port=5003,
    device_type=DeviceType.server,
    device_name='a',
)
client_ue_a = Hello(
    component_type=ComponentType.benchmark_agent,
    component_name="a",
    component_host='localhost',
    component_port=5001,
    device_type=DeviceType.ue,
    device_name='client',
)

client_ue_b = Hello(
    component_type=ComponentType.benchmark_agent,
    component_name="b",
    component_host='localhost',
    component_port=5002,
    device_type=DeviceType.ue,
    device_name='client',
)


server1_server_sbp = Hello(
    component_type=ComponentType.benchmark_agent,
    component_name="server1",
    component_host='localhost',
    component_port=8081,
    device_type=DeviceType.server,
    device_name='server1',
)


server1_server_dem = Hello(
    component_type=ComponentType.distributed_event_manager,
    component_name="server1",
    component_host='localhost',
    component_port=9001,
    device_type=DeviceType.server,
    device_name='server1',
)


class DistributedEndpointGeneratorMock(FileDistributedEndpointGenerator):
    def __init__(self) -> None:
        # we do not call super intentionally
        self._component_data_ = ScenarioConfig(**JsonReader(
            os.path.join(dir_path, '../../src/main/Central/Configuration/ScenarioConfig.json')
        ).readFile())


class ComponentRegistratorTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_register_benchmarking_pod_when_port_is_already_specified_for_dem(self) -> None:
        deg = DistributedEndpointGeneratorMock()
        await deg.register_component(server1_server_sbp)
        await deg.register_component(server1_server_dem)
        self.assertEqual(
        DeviceConfig(**{  # type: ignore
                 'co2_rank': 0.0,
                 'component_type': ['distributed_event_manager', 'benchmark_agent'],
                 'description': 'server1',
                 'host': 'localhost',
                 'name': 'server1',
                 'paths': [
                     {'benchmark': {'endpoint': '/benchmark'}},
                     {
                         'cpu_load': {'endpoint': '/event/stress/cpu_load'},
                         'event': {'endpoint': '/event/'},
                         'memory_load': {'endpoint': '/event/stress/memory_load'},
                         'watch_device': {'endpoint': '/event/watch'},
                         'stop_watch': {'endpoint': '/event/stop_watch'},
                         'health': {'endpoint': '/health'},
                         'experiment': {'endpoint': '/experiment'},
                     },
                 ],
                 'port': [8081, 9001]
            }),
            await deg.get_dist_component_info(DeviceType.server, 'server1')
        )

    async def test_register_a_b_c_then_again_a(self) -> None:
        distributed_endpoint_generator = DistributedEndpointGeneratorMock()
        await distributed_endpoint_generator.register_component(a)
        await distributed_endpoint_generator.register_component(b)
        await distributed_endpoint_generator.register_component(c)
        await distributed_endpoint_generator.register_component(a)
        await distributed_endpoint_generator.register_component(client_ue_a)
        self.assertEqual(
            DeviceConfig(**{  # type: ignore
                'description': 'a',
                'host': 'localhost',
                'name': 'a',
                'component_type': 'distributed_event_manager',
                'paths': [
                    {
                        'cpu_load': {'endpoint': '/event/stress/cpu_load'},
                        'event': {'endpoint': '/event/'},
                        'memory_load': {'endpoint': '/event/stress/memory_load'},
                        'watch_device': {'endpoint': '/event/watch'},
                        'stop_watch': {'endpoint': '/event/stop_watch'},
                        'health': {'endpoint': '/health'},
                        'experiment': {'endpoint': '/experiment'},
                    },
                    {
                        'network_load': {'endpoint': '/event/network/load'},
                        'health': {'endpoint': '/health'},
                        'experiment': {'endpoint': '/experiment'},
                    },
                    {
                        'benchmark': {'endpoint': '/benchmark'}
                    }
                ],
                'port': [5001, 5002, 5003]
            }),
            [
                i for i in
                distributed_endpoint_generator.get_distributed()
                .get(DeviceType.server, [])
                if i.name == 'a'
            ][0]
        )
        self.assertEqual(
            'http://localhost:5001/event/stress/cpu_load',
            await distributed_endpoint_generator.generate_endpoint(
                DeviceType.server,
                device_name='a',
                component_action='cpu_load',
            )
        )
        self.assertEqual(
            'http://localhost:5002/event/network/load',
            await distributed_endpoint_generator.generate_endpoint(
                DeviceType.server,
                device_name='a',
                component_action='network_load',
            )
        )
        self.assertEqual(
            'http://localhost:5003/benchmark',
            await distributed_endpoint_generator.generate_endpoint(
                DeviceType.server,
                device_name='a',
                component_action='benchmark',
            )
        )


if __name__ == '__main__':
    unittest.main()