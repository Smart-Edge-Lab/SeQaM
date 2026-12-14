CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.spans (
    app_name LowCardinality(String),
    trace_id String,
    parent_span_id Nullable(String),
    span_id String,
    name Nullable(String),
    timestamp Int64,
    duration Int64,
    tags Map(String, String)
) ENGINE = MergeTree()
ORDER BY (app_name, timestamp);
