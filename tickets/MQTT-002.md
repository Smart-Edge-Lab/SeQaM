I deployed the latest version of the platform on a k8s cluster mastered by 203.0.113.10.

I am going to test @tickets/MQTT-000.md

I started @src/main/Test/mqtt-publisher/docker-compose.yaml and it publishes messages

```text
mqtt-publisher-1  | Published to test/measures: {'Latency': 96.66893420163689, 'Handovers': 1, 'Retransmissions': 6, 'number_of_connected_users': 47, 'RSRP': -77.81015289671919, 'SINR': 8.647283620637051, 'RSRQ': -13.351069159489661}
mqtt-publisher-1  | Published to test/measures: {'Latency': 88.8505834403837, 'Handovers': 5, 'Retransmissions': 14, 'number_of_connected_users': 16, 'RSRP': -71.16898088536317, 'SINR': -9.852414890705795, 'RSRQ': -12.178578346498744}
mqtt-publisher-1  | Published to test/measures: {'Latency': 82.71692743857614, 'Handovers': 5, 'Retransmissions': 12, 'number_of_connected_users': 24, 'RSRP': -116.54297337917262, 'SINR': 4.543833645899117, 'RSRQ': -13.048215760845455}
```

i executed

```bash
curl -X 'POST' \
  'http://203.0.113.10:8000/config/ScenarioConfig.json' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "component_type": "chat",
  "component_name": "203.0.113.10",
  "component_host": "203.0.113.10",
  "component_port": 1883,
  "device_type": "mqtt_broker",
  "device_name": "203.0.113.10",
  "co2_rank": 0,
  "k8s_cluster_id": "string"
}'

curl -X 'POST' \
  'http://203.0.113.10:8000/config/ExperimentConfig.json' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "experiment_name": "mqtt-test",
  "start_timestamp": 0,
  "end_timestamp": 0,
  "eventList": [
    {
      "command": "watch_device src_device_type:mqtt_broker src_device_name:203.0.113.10 interval:5000 metrics:/outdoornw/,test/new",
      "executionTime": 0
    },
    {
      "command": "nop time:600m",
      "executionTime": 0
    },
    {
      "command": "stop_watch src_device_type:mqtt_broker src_device_name:203.0.113.10",
      "executionTime": 36000000
    }
  ],
  "experiment_context": {
    "additionalProp1": "string",
    "additionalProp2": "string",
    "additionalProp3": "string"
  },
  "execute_immediately": true
}'
```

and it showed me

```text
dispatcher
Starting experiment dispatch...
dispatcher
All components healthy. Dispatching experiment...
dispatcher
nop time:1m
dispatcher
Experiment string-16.06.2026T13:24:34 finished successfully.
```

in the browser "chat" window at http://203.0.113.10:8000/ .

But 

```bash
curl -X 'GET' \
  'http://203.0.113.10:8000/experiments/string-16.06.2026T13%3A24%3A34/apps/x?extra_statistics=false&raw_data=false&all=false&nanos=false&include=mqtt_messages&minimal_segment_duration=1000' \
  -H 'accept: application/json'
```

returns me nothing under the `mqtt_messages`:

```json
[
  {
    "commands": [
      "nop time:1m"
    ],
    "indexes": [
      0
    ],
    "start_time": 1781616280007,
    "end_time": 1781616340006,
    "span_statistics": [],
    "metrics": [],
    "clock_drifts": [],
    "router_metrics": [],
    "net_spy_metrics": [],
    "five_g_ue_status": [],
    "five_g_ue_rtt": [],
    "wifi_metrics": [],
    "energy_consumption": [],
    "mqtt_messages": [],
    "start_time_human_readable": "2026-06-16T13:24:40.007000Z",
    "end_time_human_readable": "2026-06-16T13:25:40.006000Z",
    "duration": 59999
  }
]
```

There is no log message with the "MQTT" string.

```bash
ssh AWS-SeQaM sudo kubectl logs -n seqam edpapi-5c96d98675-6bqqb | grep MQTT
```

outputs nothing.

I expect to see something in the `mqtt_messages` field.

Fix and /commit
