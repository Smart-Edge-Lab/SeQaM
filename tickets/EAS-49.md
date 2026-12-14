# EAS-49

add a migration @api/src/edpapi_fh_dortmund_project_emulate/migration/data/008.sql creating a clickhouse 
table `seqam_fh_dortmund_project_emulate.scenario_config` with the following fields:

```
id: int
device_type: str
device_name: str
component_type: str
component_name: str | None
component_host: str
component_port: int
```

add an implementation for `Utilities.EndpointGenerator.DbDistributedEndpointGenerator`.
Use `edpapi_fh_dortmund_project_emulate.common.DbService.DbService.ainsert_dict` 
while implementing `register_component` method to insert new components into the
`seqam_fh_dortmund_project_emulate.scenario_config` table.

The `get_dist_component_info` shall read the data from the 
`seqam_fh_dortmund_project_emulate.scenario_config` table 
using `edpapi_fh_dortmund_project_emulate.common.DbService.DbService.aquery`
and output a dictionary like 

```json
{
    "name": "client",
    "component_type": ["distributed_event_manager", "network_event_manager"],
    "host": "192.168.1.1",
    "port": [9011, 9012],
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
            "network_load": {
                "endpoint": "/event/network/load"
            }
        }
    ]
}
```

while the `seqam_fh_dortmund_project_emulate.scenario_config` table contains the following rows:

```csv
device_type, device_name, component_type,            component_name, component_host, component_port
server,      server1,     distributed_event_manager, some1,          192.168.1.1,    9011
server,      server1,     network_event_manager,     some2,          192.168.1.1,    9012
```

=====================

Make `edpapi_fh_dortmund_project_emulate.cache.cache_service.CacheService` 
in @api/src/edpapi_fh_dortmund_project_emulate/cache/cache_service.py generic.
Add a generic method `get_pydantic` that takes `key` as input, 
reads a json using `edpapi_fh_dortmund_project_emulate.cache.cache_service.CacheService.get_json`
and returns a parsed instance of the required pydantic class.


=============

Add a migration @api/src/edpapi_fh_dortmund_project_emulate/migration/data/009.sql
creating a clickhouse table `seqam_fh_dortmund_project_emulate.cache` with the following fields:

```
prefix: str
key: str
value: str
```

Create a `CacheServiceInDb` implementation of the `CacheService` 
declared in @api/src/edpapi_fh_dortmund_project_emulate/cache/cache_service.py
It shall use `edpapi_fh_dortmund_project_emulate.common.DbService.DbService` for writing and reading data.


===========

please implement `get_config` method for `DbDistributedEndpointGenerator` in @api/src/edpapi_fh_dortmund_project_emulate/event/endpoint_generator.py


===============

CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.router_load (
    host String,
    time DateTime,
    nic String,
    bytes_sent UInt64,
    bytes_recv UInt64,
    cum_bytes_sent UInt64,
    cum_bytes_recv UInt64,
    time_diff Float32
) ENGINE = MergeTree PRIMARY KEY (host, time)
ORDER BY (host, time)
TTL time + INTERVAL 1 MONTH DELETE


insert [
    ('host', 'load-client.ue'), 
    ('time', datetime.datetime(2025, 10, 10, 9, 29, 59, 233595)), 
    ('nic', 'veth7ff8513'), 
    ('bytes_sent', 2207049.8772862046), 
    ('bytes_recv', 268941.2200741106), 
    ('cum_bytes_sent', 1010050676), 
    ('cum_bytes_recv', 122944203), 
    ('time_diff', 1.1178650856018066)
] into seqam_fh_dortmund_project_emulate.router_load raised 
Unable to create Python array.  This is usually caused by trying to insert None values into a ClickHouse column that is not Nullable


=======================

Add redis cache service to @bare-composes/templates/seqam-central.template.yaml
Add redis dependency to @api/requirements.txt
Add a `CacheService[T]` implementation `CacheServiceInRedis` to @api/src/edpapi_fh_dortmund_project_emulate/cache/cache_service.py
It shall use the redis cache service to store and retrieve data
