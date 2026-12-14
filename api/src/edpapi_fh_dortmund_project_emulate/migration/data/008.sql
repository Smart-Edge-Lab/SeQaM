CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.scenario_config
(
    id UUID DEFAULT generateUUIDv4(),
    device_type String,
    device_name String,
    component_type String,
    component_name Nullable(String),
    component_host String,
    component_port Int32
)
ENGINE = MergeTree
ORDER BY (id);
