CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.ue_rtt (
    ue_name String,
    time DateTime,
    min_ Float32,
    min_unit String,
    avg_ Float32,
    avg_unit String,
    max_ Float32,
    max_unit String
) ENGINE = MergeTree PRIMARY KEY (ue_name, time)
ORDER BY (ue_name, time)
TTL time + INTERVAL 1 MONTH DELETE
