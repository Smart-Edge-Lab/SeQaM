compute and populate fields of `SystemState` only if their names are present in `metrics` parameter of the
`get_system_state` function declared in @src/main/Distributed/Modules/metrics/cpu_metrics_collector.py

The field names can be simple like `memory_state`, `cpu_state`, or nested 
like `memory_state.temperature`, `cpu_state.core_temperatures`, `cpu_state.core_times`

if no metrics specified, do not collect them.

if no nested field like `memory_state.temperature`, `cpu_state.core_temperatures`, `cpu_state.core_times` specified 
do not collect them.
