CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.scores
(
    `timestamp` DateTime64(3, 'UTC'),
    `service_name` String,
    `worker_node` String,
    `score` Float64,
    `ip` String,
    `co2_rank` Nullable(Float64)
)
ENGINE = MergeTree
ORDER BY (timestamp, service_name, worker_node);
