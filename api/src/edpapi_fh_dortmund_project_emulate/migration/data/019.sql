-- Convert cache table to ReplacingMergeTree to avoid mutations on updates
CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.cache_v2
(
    prefix String,
    key String,
    value String
)
ENGINE = ReplacingMergeTree
PRIMARY KEY (prefix, key)
ORDER BY (prefix, key);

INSERT INTO seqam_fh_dortmund_project_emulate.cache_v2 SELECT * FROM seqam_fh_dortmund_project_emulate.cache;

-- Convert scenario_config table to ReplacingMergeTree
CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.scenario_config_v2
(
    id UUID DEFAULT generateUUIDv4(),
    device_type String,
    device_name String,
    component_type String,
    component_name Nullable(String),
    component_host String,
    component_port Int32,
    co2_rank Nullable(Float32),
    proxy_url Nullable(String),
    k8s_cluster_id Nullable(String)
)
ENGINE = ReplacingMergeTree
ORDER BY (device_type, device_name, component_type);

INSERT INTO seqam_fh_dortmund_project_emulate.scenario_config_v2 
SELECT id, device_type, device_name, component_type, component_name, component_host, component_port, co2_rank, proxy_url, k8s_cluster_id 
FROM seqam_fh_dortmund_project_emulate.scenario_config;

-- Swap tables
RENAME TABLE seqam_fh_dortmund_project_emulate.cache TO seqam_fh_dortmund_project_emulate.cache_old,
             seqam_fh_dortmund_project_emulate.cache_v2 TO seqam_fh_dortmund_project_emulate.cache,
             seqam_fh_dortmund_project_emulate.scenario_config TO seqam_fh_dortmund_project_emulate.scenario_config_old,
             seqam_fh_dortmund_project_emulate.scenario_config_v2 TO seqam_fh_dortmund_project_emulate.scenario_config;

-- Cleanup
DROP TABLE IF EXISTS seqam_fh_dortmund_project_emulate.cache_old;
DROP TABLE IF EXISTS seqam_fh_dortmund_project_emulate.scenario_config_old;
