# Improve Benchmark API naming and clarity

Some of the Benchmark API endpoints have similar or unclear naming, which can make them confusing to use.
This proposal suggests clearer endpoint names and better alignment between their functionality and documentation.

## 1. `GET /benchmarks`

```bash
curl -X 'GET' 'http://10.20.174.146:8000/benchmarks' -H 'accept: application/json'
```

* Returns metrics from all benchmark pods across all benchmark clients.

* Response size = benchmark_clients * benchmark_pods.

* Each item includes fields like client_host and client_name.

**Issue:**

* The endpoint name doesn’t reflect that it provides metrics from all benchmark pods for all clients.


## 2. `GET /benchmarks/{client_host}`


```bash
curl -X 'GET' 'http://10.20.174.146:8000/benchmarks/{client_host}' -H 'accept: application/json'
```

* Returns benchmark pod metrics for a specific benchmark client.

* Structure is similar to /benchmarks, but filtered by a single client.

**Issue:**

* The purpose and relationship to /benchmarks may not be immediately clear.

* Naming doesn’t explicitly indicate that it provides metrics per benchmark client.


## 3. `GET /benchmark-client-names`

```bash
 curl -X 'GET' 'http://10.20.174.146:8000/benchmark-client-names' -H 'accept: application/json'
 ```


* Returns the names of available benchmark clients.

* Works well for identifying the number and names of clients.

##  4. `GET /benchmark-clients`



```bash
curl -X 'GET' 'http://10.20.174.146:8000/benchmark-clients' -H 'accept: application/json'
```

**Example response:**

```json

[
  "753acae6-2a0d-4933-8dfa-dbbdbd947772_energy-project-worker1",
  "753acae6-2a0d-4933-8dfa-dbbdbd947772",
  "753acae6-2a0d-4933-8dfa-dbbdbd947772_energy-project-worker3"
]
```

**Issues:**

* The response is unclear and inconsistent:

* Some items use only UUIDs.

* Others include suffixes like _worker1 or _worker3, which seem to indicate worker node hosts.

* The naming convention and purpose of this endpoint are ambiguous.

* Revisit the purpose of this API and make it consistent with /benchmark-client-names.