# SeQaM-90 Add $CO_2$ rank values

Please set `co2_rank` of the `benchmarks` (in `get_benchmarks_for_client` 
function, file `api/src/edpapi_fh_dortmund_project_emulate/benchmark/benchmark_service.py`)
according to the `distributed.server.[].co2_rank` field of the `src/main/Central/Configuration/ScenarioConfig.json`.

Please use `GET .../ScenarioConfig.json` API or internal service to get the scenario config.

Please base your work on top of `https://git.inf.fh-dortmund.de/01/smart-edge-lab/emulate-edge-diagnostics-platform/-/merge_requests/133/`.

-----------------------
**Resolution:**

Changes made in api/src/edpapi_fh_dortmund_project_emulate/benchmark/benchmark_service.py
Functionality changed get_benchmarks_for_client()

**Description of change:** Instead of computing co2_rank based on CPU consumption as done previously, with new change, 
using API call to ScenarioConfig.json, the co2_rank is extracted and assigned to benchmark metrics of identified servers.

**Fixed in commit **- 5a117cc34fc58e07726af27afcddfb57e19dc0c1, 262f5227d8941bf69eef888ac357ff8483772f36