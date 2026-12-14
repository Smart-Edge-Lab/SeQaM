import unittest

from src.benchmark_ue_client_fh_dortmund_project_emulate.app import resolve_benchmarking_pod_urls

scenario_config = {
    "distributed": {
        "ue": [
            {
                "name": "client",
                "component_type": "distributed_event_manager",
                "host": "10.20.232.37",
                "port": [
                    9011
                ],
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
                        }
                    }
                ],
                "description": "client"
            },
            {
                "name": "load-client1",
                "component_type": "network_event_manager",
                "host": "10.20.232.19",
                "port": [
                    9012
                ],
                "paths": [
                    {
                        "network_load": {
                            "endpoint": "/event/network/load"
                        }
                    }
                ],
                "description": "load-client1"
            },
            {
                "name": "load-client2",
                "component_type": "network_event_manager",
                "host": "10.20.232.35",
                "port": [
                    9012,
                    8887
                ],
                "paths": [
                    {
                        "network_load": {
                            "endpoint": "/event/network/load"
                        }
                    }
                ],
                "description": "load-client2"
            },
            {
                "name": "load-client3",
                "component_type": "network_event_manager",
                "host": "10.20.232.51",
                "port": [
                    9012
                ],
                "paths": [
                    {
                        "network_load": {
                            "endpoint": "/event/network/load"
                        }
                    }
                ],
                "description": "load-client3"
            }
        ],
        "server": [
            {
                "name": "server1",
                "component_type": "distributed_event_manager",
                "host": "10.20.232.18",
                "port": [
                    9001,
                    8081
                ],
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
                        }
                    },
                    {
                        "benchmark": {
                            "endpoint": "/benchmark"
                        }
                    }
                ],
                "description": "server1"
            },
            {
                "name": "load-server1",
                "component_type": "network_event_manager",
                "host": "10.20.232.20",
                "port": [
                    9003
                ],
                "paths": [
                    {
                        "network_load": {
                            "endpoint": "/event/network/load"
                        }
                    }
                ],
                "description": "load-server1"
            },
            {
                "name": "server2",
                "component_type": "distributed_event_manager",
                "host": "10.20.232.34",
                "port": [
                    9001,
                    8081
                ],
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
                        }
                    },
                    {
                        "benchmark": {
                            "endpoint": "/benchmark"
                        }
                    }
                ],
                "description": "server2"
            },
            {
                "name": "load-server2",
                "component_type": "network_event_manager",
                "host": "10.20.232.36",
                "port": [
                    9003
                ],
                "paths": [
                    {
                        "network_load": {
                            "endpoint": "/event/network/load"
                        }
                    }
                ],
                "description": "load-server2"
            },
            {
                "name": "server3",
                "component_type": "distributed_event_manager",
                "host": "10.20.232.50",
                "port": [
                    9001,
                    8081
                ],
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
                        }
                    },
                    {
                        "benchmark": {
                            "endpoint": "/benchmark"
                        }
                    }
                ],
                "description": "server3"
            },
            {
                "name": "load-server3",
                "component_type": "network_event_manager",
                "host": "10.20.232.52",
                "port": [
                    9003
                ],
                "paths": [
                    {
                        "network_load": {
                            "endpoint": "/event/network/load"
                        }
                    }
                ],
                "description": "load-server3"
            },
            {
                "name": "s1",
                "description": "s1",
                "host": "10.20.229.133",
                "port": [
                    8081
                ],
                "paths": [
                    {
                        "benchmark": {
                            "endpoint": "/benchmark"
                        }
                    }
                ]
            }
        ],
        "router": [
            {
                "name": "router1",
                "description": "A Cisco router",
                "host": "10.20.228.111",
                "vendor": "cisco",
                "sampling_interval": 1000,
                "emulate": True,
                "interface_oids": {
                    "bytes_recv": "1.3.6.1.2.1.2.2.1.10.",
                    "bytes_sent": "1.3.6.1.2.1.2.2.1.16.",
                    "bandwidth": "1.3.6.1.2.1.2.2.1.5.",
                    "packets_recv": "1.3.6.1.2.1.2.2.1.11.",
                    "packets_sent": "1.3.6.1.2.1.2.2.1.17."
                },
                "extends": "common",
                "cpus_oid": "1.3.6.1.4.1.9.9.109.1.1.1.1.5",
                "memory_oids": {
                    "available": "1.3.6.1.4.1.9.9.48.1.1.1.5.1",
                    "used": "1.3.6.1.4.1.9.9.48.1.1.1.6.1"
                },
                "base_oids": {
                    "processor_memory_pull": {
                        "free": "1.3.6.1.4.1.9.9.48.1.1.1.5.1",
                        "used": "1.3.6.1.4.1.9.9.48.1.1.1.6.1"
                    },
                    "io_memory_pull": {
                        "free": "1.3.6.1.4.1.9.9.48.1.1.1.5.2",
                        "used": "1.3.6.1.4.1.9.9.48.1.1.1.6.2"
                    },
                    "cpu": {
                        "last_5_seconds": "1.3.6.1.4.1.9.2.1.56.0"
                    }
                }
            },
            {
                "name": "demo",
                "description": "Another vendor router",
                "host": "10.0.0.1",
                "vendor": "mikrotik",
                "emulate": True,
                "interface_oids": {
                    "bytes_recv": "1.3.6.1.2.1.2.2.1.10.",
                    "bytes_sent": "1.3.6.1.2.1.2.2.1.16.",
                    "bandwidth": "1.3.6.1.2.1.2.2.1.5."
                },
                "extends": "common",
                "cpus_oid": "1.3.6.1.2.1.25.3.3.1.2",
                "memory_oids": {
                    "used": "1.3.6.1.2.1.25.2.3.1.6.65536",
                    "total": "1.3.6.1.2.1.25.2.3.1.5.65536"
                },
                "base_oids": {
                    "cpu": {
                        "frequency": "1.3.6.1.4.1.14988.1.1.3.14.0"
                    }
                }
            }
        ]
    }
}


class ResolvePodUrlTestCase(unittest.TestCase):
    def test_app_resolves_correct_urls_for_benchmarking_pods(self):
        xx = resolve_benchmarking_pod_urls(scenario_config)
        self.assertEqual(
            {
                's1': 'http://10.20.229.133:8081/benchmark',
                'server1': 'http://10.20.232.18:8081/benchmark',
                'server2': 'http://10.20.232.34:8081/benchmark',
                'server3': 'http://10.20.232.50:8081/benchmark'
            }, xx
        )


if __name__ == '__main__':
    unittest.main()
