import unittest

from edpapi_fh_dortmund_project_emulate.benchmark.latency_benchmarker import to_dict_by_cluster_and_node
from seqam_data_fh_dortmund_project_emulate.system_state import SystemState


class LatencyBenchmarkerTestCase(unittest.TestCase):
    def test_to_dict_by_cluster_and_node(self) -> None:

        c1w1 = SystemState(host="c1w1", cluster_id="c1", time=0, cpu_state=None, memory_state=None, io_state=None,
                            gpu_state=None, net_state=None, processes=None, gps_coordinates=None, )
        c1w2 = SystemState(host="c1w2", cluster_id="c1", time=0, cpu_state=None, memory_state=None, io_state=None,
                            gpu_state=None, net_state=None, processes=None, gps_coordinates=None, )
        c2w1 = SystemState(host="c2w1", cluster_id="c2", time=0, cpu_state=None, memory_state=None, io_state=None,
                            gpu_state=None, net_state=None, processes=None, gps_coordinates=None, )
        c2w2 = SystemState(host="c2w2", cluster_id="c2", time=0, cpu_state=None, memory_state=None, io_state=None,
                            gpu_state=None, net_state=None, processes=None, gps_coordinates=None, )
        self.assertEqual(
            to_dict_by_cluster_and_node([
                c1w1, c1w2, c2w1, c2w2,
            ]),
            {
                'c1': {'c1w1': c1w1, 'c1w2': c1w2,},
                'c2': {'c2w1': c2w1, 'c2w2': c2w2,},
            }
        )  # add assertion here


if __name__ == '__main__':
    unittest.main()
