CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.router_load (
    host String,
    time DateTime,
    nic String,
    bytes_sent UInt64,
    bytes_recv UInt64,
    cum_bytes_sent UInt64,
    cum_bytes_recv UInt64,
    time_diff Float32
) ENGINE = MergeTree PRIMARY KEY (host, time)
ORDER BY (host, time)
TTL time + INTERVAL 1 MONTH DELETE
