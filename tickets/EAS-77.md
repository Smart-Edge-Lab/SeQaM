# EAS-77

Update @seqam-specification.md according to the current implementation.

Add new commands to the `## 2. Event Orchestrator` section, see @src/main/Central/ModuleManagement/DataModels/event.py

Update `### Scenario Configuration File` section to document the current logic with `component_type`, `port`,
and `paths` fields, see @common/src/seqam_data_fh_dortmund_project_emulate/config.py and 
@common/src/seqam_component_vocabulary_fh_dortmund_project_emulate/endpoint_generator.py for implementation details,
@tickets/EAS-75.md for example configuration.

Update `## 5. Distributed Event Manager Agent` section describing the current granular metric collection functionality using
`WatchDeviceEvent`, see @src/main/Distributed/Modules/metrics/cpu_metrics_collector.py 

Update the `## 8. API` section describing the new APIs, see @api/src/edpapi_fh_dortmund_project_emulate/app.py
Describe how @api/src/edpapi_fh_dortmund_project_emulate/benchmark/benchmark_service.py is implemented, use LaTeX
equations while describing computations as they are supported by md file format.

Write the `## 9. Small Benchmarking Client` section describing the functionality of @small_benchmarking_client_fh_dortmund_project_emulate
and how it interacts with the @api

Write the `## 10. Small Benchmarking Pod` section describing the implementation of @small_benchmarking_pod_fh_dortmund_project_emulate
and how it interacts with the @api

Try to fill all the gaps of the specification to document the current implementation.


Enrich the @seqam-specification.md with a very detailed explanation of how "### Benchmark Service" shall normalize the
benchmarks and how "## 9. Small Benchmarking Client" and "## 10. Small Benchmarking Pod" shall interact based on the
current implementation.

Enrich the @seqam-specification.md with a very detailed description of how all APIs in "## 8. API" shall function 
in order to match the current implementation. 

Do not remove the "### Benchmark Service" subsection from the "## 8. API" section of @seqam-specification.md
