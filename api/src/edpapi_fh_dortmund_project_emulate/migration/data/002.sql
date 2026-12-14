CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.memory_load (
    host String,
    time DateTime,
    available UInt64,
    total UInt64
) ENGINE = MergeTree PRIMARY KEY (host, time)
ORDER BY (host, time)
TTL time + INTERVAL 1 MONTH DELETE
