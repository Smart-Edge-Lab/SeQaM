fix

```text
  File "/app/edpapi_fh_dortmund_project_emulate/app.py", line 426, in submit_host_state
    return await metric_service.submit_host_metrics(system_state)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/edpapi_fh_dortmund_project_emulate/metric/metric_service_own.py", line 195, in submit_host_metrics
    await self.instant_metrics_for_host.set_pydantic(host, system_state)
  File "/app/edpapi_fh_dortmund_project_emulate/cache/cache_service.py", line 72, in set_pydantic
    await self.set(key, value.model_dump_json())
  File "/app/edpapi_fh_dortmund_project_emulate/cache/cache_service.py", line 146, in set
    await self.get_redis_client().set(self.format_key(key), value, ex=self.ttl)
  File "/usr/local/lib/python3.12/site-packages/redis/asyncio/client.py", line 612, in execute_command
    return await conn.retry.call_with_retry(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/site-packages/redis/asyncio/retry.py", line 59, in call_with_retry
    return await do()
           ^^^^^^^^^^
  File "/usr/local/lib/python3.12/site-packages/redis/asyncio/client.py", line 586, in _send_command_parse_response
    return await self.parse_response(conn, command_name, **options)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/site-packages/redis/asyncio/client.py", line 633, in parse_response
    response = await connection.read_response()
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/site-packages/redis/asyncio/connection.py", line 569, in read_response
    raise response from None
redis.exceptions.ReadOnlyError: You can't write against a read only replica.
```

while running the `edpapi` app using @bare-composes/templates/seqam-central.template.yaml
It seems like this error does not show up when the app is deployed using @bare-composes/templates/seqam-central.k8s.template.yaml
