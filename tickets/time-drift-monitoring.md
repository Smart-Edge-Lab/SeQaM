Update @bare-composes/templates/seqam-distributed-event-manager.k8s.template.yaml
deploying `node-exporter` on every worker node.

Deploy `prometheus` in @bare-composes/templates/seqam-central.k8s.template.yaml

Create a pydantic model `ClockDrift` with fields `time`, `host` and `offset_seconds`
in @common/src/seqam_data_fh_dortmund_project_emulate/system_state.py

Add a field `clock_drifts: list[ClockDrift]` into `ExperimentStatistics` @common/src/seqam_data_fh_dortmund_project_emulate/experiment.py

Populate the `ExperimentStatistics.clock_drifts` field with clock drifts `node_timex_offset_seconds` for every worker node 
(`host`) from `prometheus` in edpapi_fh_dortmund_project_emulate.experiment.experiment_service_signoz.ExperimentServiceSignoz.get_experiment_statistics_for_app
@api/src/edpapi_fh_dortmund_project_emulate/experiment/experiment_service_signoz.py



