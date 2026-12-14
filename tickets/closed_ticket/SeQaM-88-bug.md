# bug-SeQaM-88 API overwrites previously registrated ports and paths

1. Run distributed event manager on a machine.
2. Check the output of `/config/ScenarioConfig.json`

```json
 {
        "name": "local-laptop-wn",
        "description": "local-laptop-wn",
        "host": "10.20.229.137",
        "port": 9000,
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
        ]
 }
```

3. Run a small benchmarking pod on the same machine.
4. Check the output of `/config/ScenarioConfig.json`

```json
 {
        "name": "local-laptop-wn",
        "description": "local-laptop-wn",
        "host": "10.20.229.137",
        "port": 8082,
        "paths": [
          {
            "benchmark": {
              "endpoint": "/benchmark"
            }
          }
        ]
 }
```

AR: the `paths` and `port` are overwritten.
ER:

```json
{
        "name": "local-laptop-wn",
        "description": "local-laptop-wn",
        "host": "10.20.229.137",
        "port": [9000, 8082],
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
        ]
}
```