add migration @api/src/edpapi_fh_dortmund_project_emulate/migration/data/010.sql altering the 
`seqam_fh_dortmund_project_emulate.scenario_config` clickhouse table adding `co2_rank: float | None` field.

Save the `co2_rank` value from the `Hello` object to the db using 
`edpapi_fh_dortmund_project_emulate.event.endpoint_generator.DbDistributedEndpointGenerator.register_component`  

Retrieve the `co2_rank` value from the db in 
`edpapi_fh_dortmund_project_emulate.event.endpoint_generator.DbDistributedEndpointGenerator.get_dist_component_info` 
and `edpapi_fh_dortmund_project_emulate.event.endpoint_generator.DbDistributedEndpointGenerator.get_config`

# Testing

Download and unzip the latest seqam.
Ensure `~/.seqam_fh_dortmund_project_emulate/env` is configured with correct central IP.
Update `~/.seqam_fh_dortmund_project_emulate/ScenarioConfig.json` with the following components

```json
{
  "distributed": {
    "ue": [
      {
        "name": "client",
        "component_type": [
          "distributed_event_manager",
          "network_event_manager",
          "benchmark_client"
        ],
        "port": [
          8001,
          8011,
          8021
        ]
      }
    ],
    "server": [
      {
        "name": "server1",
        "component_type": [
          "distributed_event_manager",
          "network_event_manager",
          "benchmark_agent"
        ],
        "port": [
          9001,
          9011,
          9021
        ],
        "co2_rank": 0.0
      },
      {
        "name": "server2",
        "component_type": [
          "distributed_event_manager",
          "network_event_manager",
          "benchmark_agent"
        ],
        "port": [
          9002,
          9012,
          9022
        ],
        "co2_rank": 0.6
      },
      {
        "name": "server3",
        "component_type": [
          "distributed_event_manager",
          "network_event_manager",
          "benchmark_agent"
        ],
        "port": [
          9003,
          9013,
          9023
        ]
      }
    ]
  }
}
```

Execute `./bare-composes/generate-docker-composes.sh`

If the last line of the output is
```text
docker_compose_tree_generator-1 exited with code 0
```
then it succeeded.


Go to `bare-composes/seqam-central/` and do `docker compose up -d`

Ensure seqam api is running opening `${SEQAM_CENTRAL_HOST}:8000` in your web browser.

Type `hello` in the chat and if it replies with

```text
10/31/2025, 11:08:30 AM http://seqam-command-translator:8001/translate/ >>> <Response [200]>
10/31/2025, 11:08:30 AM EventOrchestratorModuleREST >>> Guten Tag!
10/31/2025, 11:08:30 AM http://seqam-event-orchestrator:8002/event/ >>> <Response [200]>
```
then the step succeeds.


Check the `GET /config/ScenarioConfig.json` in seqam api. 
If you run the seqam on the current clickhouse instance the very first time, then it should
output

```json
{
  "distributed": {}
}
```

Run all components in `bare-composes/seqam-docker-compose-tree/` one by one with `docker compose up` checking the 
`GET /config/ScenarioConfig.json` after every run.

docker composes should output something like

```text
small_benchmarking_client_fh_dortmund_project_emulate-1  | 2025-10-31 11:29:13;INFO;Starting benchmarking client v1.3.0-20251031-uat on client
seqam-network-event-manager-client-ue                    | ['iperf3', '-s', '-D']
seqam-network-event-manager-client-ue                    |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-network-event-manager-client-ue                    |  * Debug mode: off
seqam-network-event-manager-client-ue                    | WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-network-event-manager-client-ue                    |  * Running on all addresses (0.0.0.0)
seqam-network-event-manager-client-ue                    |  * Running on http://127.0.0.1:8011
seqam-network-event-manager-client-ue                    |  * Running on http://172.26.0.3:8011
seqam-network-event-manager-client-ue                    | Press CTRL+C to quit
seqam-distributed-event-manager-client-ue                | ERROR:Modules.metrics.cpu_metrics_collector:Error while importing pynvml: NVML Shared Library Not Found
seqam-distributed-event-manager-client-ue                |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-distributed-event-manager-client-ue                |  * Debug mode: off
seqam-distributed-event-manager-client-ue                | INFO:werkzeug:WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-distributed-event-manager-client-ue                |  * Running on all addresses (0.0.0.0)
seqam-distributed-event-manager-client-ue                |  * Running on http://127.0.0.1:8001
seqam-distributed-event-manager-client-ue                |  * Running on http://10.20.230.44:8001
seqam-distributed-event-manager-client-ue                | INFO:werkzeug:Press CTRL+C to quit


small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  | /app/small_benchmarking_pod_fh_dortmund_project_emulate/app.py:35: DeprecationWarning: 
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  |         on_event is deprecated, use lifespan event handlers instead.
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  | 
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  |         Read more about it in the
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  |         [FastAPI docs for Lifespan Events](https://fastapi.tiangolo.com/advanced/events/).
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  |         
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  |   @app.on_event("startup")
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  | INFO:     Started server process [1]
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  | INFO:     Waiting for application startup.
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  | INFO:     Application startup complete.
small_benchmarking_pod_fh_dortmund_project_emulate_server1_server-1  | INFO:     Uvicorn running on http://0.0.0.0:9021 (Press CTRL+C to quit)
seqam-network-event-manager-server1-server                           | ['iperf3', '-s', '-D']
seqam-network-event-manager-server1-server                           |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-network-event-manager-server1-server                           |  * Debug mode: off
seqam-network-event-manager-server1-server                           | WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-network-event-manager-server1-server                           |  * Running on all addresses (0.0.0.0)
seqam-network-event-manager-server1-server                           |  * Running on http://127.0.0.1:9011
seqam-network-event-manager-server1-server                           |  * Running on http://172.27.0.3:9011
seqam-network-event-manager-server1-server                           | Press CTRL+C to quit
seqam-distributed-event-manager-server1-server                       | ERROR:Modules.metrics.cpu_metrics_collector:Error while importing pynvml: NVML Shared Library Not Found
seqam-distributed-event-manager-server1-server                       |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-distributed-event-manager-server1-server                       |  * Debug mode: off
seqam-distributed-event-manager-server1-server                       | INFO:werkzeug:WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-distributed-event-manager-server1-server                       |  * Running on all addresses (0.0.0.0)
seqam-distributed-event-manager-server1-server                       |  * Running on http://127.0.0.1:9001
seqam-distributed-event-manager-server1-server                       |  * Running on http://10.20.230.44:9001
seqam-distributed-event-manager-server1-server                       | INFO:werkzeug:Press CTRL+C to quit


small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  | /app/small_benchmarking_pod_fh_dortmund_project_emulate/app.py:35: DeprecationWarning: 
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  |         on_event is deprecated, use lifespan event handlers instead.
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  | 
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  |         Read more about it in the
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  |         [FastAPI docs for Lifespan Events](https://fastapi.tiangolo.com/advanced/events/).
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  |         
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  |   @app.on_event("startup")
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  | INFO:     Started server process [1]
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  | INFO:     Waiting for application startup.
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  | INFO:     Application startup complete.
small_benchmarking_pod_fh_dortmund_project_emulate_server2_server-1  | INFO:     Uvicorn running on http://0.0.0.0:9022 (Press CTRL+C to quit)
seqam-network-event-manager-server2-server                           | ['iperf3', '-s', '-D']
seqam-network-event-manager-server2-server                           |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-network-event-manager-server2-server                           |  * Debug mode: off
seqam-network-event-manager-server2-server                           | WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-network-event-manager-server2-server                           |  * Running on all addresses (0.0.0.0)
seqam-network-event-manager-server2-server                           |  * Running on http://127.0.0.1:9012
seqam-network-event-manager-server2-server                           |  * Running on http://172.28.0.3:9012
seqam-network-event-manager-server2-server                           | Press CTRL+C to quit
seqam-distributed-event-manager-server2-server                       | ERROR:Modules.metrics.cpu_metrics_collector:Error while importing pynvml: NVML Shared Library Not Found
seqam-distributed-event-manager-server2-server                       |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-distributed-event-manager-server2-server                       |  * Debug mode: off
seqam-distributed-event-manager-server2-server                       | INFO:werkzeug:WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-distributed-event-manager-server2-server                       |  * Running on all addresses (0.0.0.0)
seqam-distributed-event-manager-server2-server                       |  * Running on http://127.0.0.1:9002
seqam-distributed-event-manager-server2-server                       |  * Running on http://10.20.230.44:9002
seqam-distributed-event-manager-server2-server                       | INFO:werkzeug:Press CTRL+C to quit


small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  | /app/small_benchmarking_pod_fh_dortmund_project_emulate/app.py:35: DeprecationWarning: 
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  |         on_event is deprecated, use lifespan event handlers instead.
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  | 
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  |         Read more about it in the
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  |         [FastAPI docs for Lifespan Events](https://fastapi.tiangolo.com/advanced/events/).
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  |         
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  |   @app.on_event("startup")
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  | INFO:     Started server process [1]
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  | INFO:     Waiting for application startup.
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  | INFO:     Application startup complete.
small_benchmarking_pod_fh_dortmund_project_emulate_server3_server-1  | INFO:     Uvicorn running on http://0.0.0.0:9023 (Press CTRL+C to quit)
seqam-network-event-manager-server3-server                           | ['iperf3', '-s', '-D']
seqam-network-event-manager-server3-server                           |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-network-event-manager-server3-server                           |  * Debug mode: off
seqam-network-event-manager-server3-server                           | WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-network-event-manager-server3-server                           |  * Running on all addresses (0.0.0.0)
seqam-network-event-manager-server3-server                           |  * Running on http://127.0.0.1:9013
seqam-network-event-manager-server3-server                           |  * Running on http://172.29.0.2:9013
seqam-network-event-manager-server3-server                           | Press CTRL+C to quit
seqam-distributed-event-manager-server3-server                       | ERROR:Modules.metrics.cpu_metrics_collector:Error while importing pynvml: NVML Shared Library Not Found
seqam-distributed-event-manager-server3-server                       |  * Serving Flask app 'ModuleManagement.RestFactory'
seqam-distributed-event-manager-server3-server                       |  * Debug mode: off
seqam-distributed-event-manager-server3-server                       | INFO:werkzeug:WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
seqam-distributed-event-manager-server3-server                       |  * Running on all addresses (0.0.0.0)
seqam-distributed-event-manager-server3-server                       |  * Running on http://127.0.0.1:9003
seqam-distributed-event-manager-server3-server                       |  * Running on http://10.20.230.44:9003
seqam-distributed-event-manager-server3-server                       | INFO:werkzeug:Press CTRL+C to quit
```


The final output of `GET /config/ScenarioConfig.json` should look like

```json
{
  "distributed": {
    "server": [
      {
        "name": "server1",
        "component_type": [
          "benchmark_agent",
          "network_event_manager",
          "distributed_event_manager"
        ],
        "host": "172.19.0.1",
        "port": [
          9021,
          9011,
          9001
        ],
        "paths": [
          {
            "benchmark": {
              "endpoint": "/benchmark"
            }
          },
          {
            "network_load": {
              "endpoint": "/event/network/load"
            }
          },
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
        "description": null,
        "vendor": null,
        "co2_rank": 0,
        "ssh_port": null,
        "ssh_user": null,
        "extends": null,
        "base_oids": null,
        "interface_oids": null,
        "memory_oids": null,
        "cpus_oid": null,
        "emulate": null
      },
      {
        "name": "server3",
        "component_type": [
          "network_event_manager",
          "benchmark_agent",
          "distributed_event_manager"
        ],
        "host": "172.19.0.1",
        "port": [
          9013,
          9023,
          9003
        ],
        "paths": [
          {
            "network_load": {
              "endpoint": "/event/network/load"
            }
          },
          {
            "benchmark": {
              "endpoint": "/benchmark"
            }
          },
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
        "description": null,
        "vendor": null,
        "co2_rank": null,
        "ssh_port": null,
        "ssh_user": null,
        "extends": null,
        "base_oids": null,
        "interface_oids": null,
        "memory_oids": null,
        "cpus_oid": null,
        "emulate": null
      },
      {
        "name": "server2",
        "component_type": [
          "distributed_event_manager",
          "benchmark_agent",
          "network_event_manager"
        ],
        "host": "10.20.230.44",
        "port": [
          9002,
          9022,
          9012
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
          },
          {
            "network_load": {
              "endpoint": "/event/network/load"
            }
          }
        ],
        "description": null,
        "vendor": null,
        "co2_rank": 0.6000000238418579,
        "ssh_port": null,
        "ssh_user": null,
        "extends": null,
        "base_oids": null,
        "interface_oids": null,
        "memory_oids": null,
        "cpus_oid": null,
        "emulate": null
      }
    ],
    "ue": [
      {
        "name": "client",
        "component_type": [
          "network_event_manager",
          "distributed_event_manager"
        ],
        "host": "172.19.0.1",
        "port": [
          8011,
          8001
        ],
        "paths": [
          {
            "network_load": {
              "endpoint": "/event/network/load"
            }
          },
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
        "description": null,
        "vendor": null,
        "co2_rank": null,
        "ssh_port": null,
        "ssh_user": null,
        "extends": null,
        "base_oids": null,
        "interface_oids": null,
        "memory_oids": null,
        "cpus_oid": null,
        "emulate": null
      }
    ],
    "router": []
  }
}
```

Update `ExperimentConfig.json` using seqam api `POST /config/ExperimentConfig.json` with the following content:

```json
{
  "experiment_name": "Three servers and one client",
  "eventList": [
    {
      "command": "watch_device src_device_type:server src_device_name:server1 interval:1000 metrics:cpu_state.cpu,net_state",
      "executionTime": 0
    },
    {
      "command": "watch_device src_device_type:server src_device_name:server2 interval:1000 metrics:cpu_state.cpu,net_state",
      "executionTime": 0
    },
    {
      "command": "watch_device src_device_type:server src_device_name:server3 interval:1000 metrics:cpu_state.cpu,net_state",
      "executionTime": 0
    },
    {
      "command": "cpu_load src_device_type:server src_device_name:server1 time:60s load:1 mode:rand random_seed:1 load_min:1 load_max:99 load_step:10 time_step:5 cores:0",
      "executionTime": 0
    },
    {
      "command": "cpu_load src_device_type:server src_device_name:server2 time:60s load:1 mode:rand random_seed:2 load_min:1 load_max:99 load_step:10 time_step:5 cores:0",
      "executionTime": 0
    },
    {
      "command": "cpu_load src_device_type:server src_device_name:server3 time:60s load:1 mode:rand random_seed:3 load_min:1 load_max:99 load_step:10 time_step:5 cores:0",
      "executionTime": 0
    },
    {
      "command": "network_load src_device_type:ue src_device_name:client time:60s load:1 mode:rand random_seed:1 load_min:1 load_max:1000 load_step:100 time_step:5 dst_device_type:server dst_device_name:server1",
      "executionTime": 0
    },
    {
      "command": "network_load src_device_type:ue src_device_name:client time:60s load:1 mode:rand random_seed:2 load_min:1 load_max:1000 load_step:100 time_step:5 dst_device_type:server dst_device_name:server2",
      "executionTime": 0
    },
    {
      "command": "network_load src_device_type:ue src_device_name:client time:60s load:1 mode:rand random_seed:3 load_min:1 load_max:1000 load_step:100 time_step:5 dst_device_type:server dst_device_name:server3",
      "executionTime": 0
    },
    {
      "command": "exit",
      "executionTime": 60001
    }
  ]
}
```

Put `start_module module:experiment_dispatcher source:cache` in the seqam chat.

Plot the experiment graph using seqam api like

```bash
curl -X 'GET' \
  'http://localhost:8000/experiment-plots/Three%20servers%20and%20one%20client-05.11.2025T09%3A18%3A05/apps/x?cpu_device=server1.server&net_device=server1.server&nic=lo&net_direction=sent&span_name=e2e-latency&latency_log=false&jitter_window=5&statistics_measure=mean' \
  -H 'accept: image/png'
```

the resulting graph should be similar to the below:

![cpu and network graph](EAS-75-cpu-net.png)

Call seqam api `GET /service-probabilities?service_name=x` and observe the output:

```json
{
  "x-server3": 0.3161731053572789,
  "x-server1": 0.3137966494828684,
  "x-server2": 0.3700302451598529,
  "DESIRED_CLIENT_BENCHMARK_COUNT": 1,
  "ACTUAL_CLIENT_BENCHMARK_COUNT": 1
}
```

Call seqam api `GET /benchmarks`. The output should be like

```json
[
  {
    "timestamp": 1762337716.4590256,
    "e2e": 0.3777616024017334,
    "compute_time": 0.3570101261138916,
    "worker_node_host": "server3",
    "client_host": "c8fc5a4d-af82-4c0f-9f85-64d1bc37dfd8",
    "client_name": "c8fc5a4d-af82-4c0f-9f85-64d1bc37dfd8",
    "co2_rank": null,
    "energy_rank": 0.3280833333333333,
    "time": "2025-11-05T10:15:16.459026Z"
  },
  {
    "timestamp": 1762337716.458536,
    "e2e": 0.35003137588500977,
    "compute_time": 0.3360023498535156,
    "worker_node_host": "server1",
    "client_host": "c8fc5a4d-af82-4c0f-9f85-64d1bc37dfd8",
    "client_name": "c8fc5a4d-af82-4c0f-9f85-64d1bc37dfd8",
    "co2_rank": 0,
    "energy_rank": 0.4165000000000001,
    "time": "2025-11-05T10:15:16.458536Z"
  },
  {
    "timestamp": 1762337716.4592795,
    "e2e": 0.38144898414611816,
    "compute_time": 0.3669300079345703,
    "worker_node_host": "server2",
    "client_host": "c8fc5a4d-af82-4c0f-9f85-64d1bc37dfd8",
    "client_name": "c8fc5a4d-af82-4c0f-9f85-64d1bc37dfd8",
    "co2_rank": 0.6000000238418579,
    "energy_rank": 0.36216666666666664,
    "time": "2025-11-05T10:15:16.459280Z"
  }
]
```
