CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.net_spy (
    name String,
    time DateTime,
    up_data_size_mb Float32,
    up_avg_packet_size Float32,
    up_avg_packet_rate Float32,
    up_packet_count Float32,
    up_throughput Float32,
    up_utilization Float32,
    dn_data_size_mb Float32,
    dn_avg_packet_size Float32,
    dn_avg_packet_rate Float32,
    dn_packet_count Float32,
    dn_throughput Float32,
    dn_utilization Float32
) ENGINE = MergeTree PRIMARY KEY (name, time)
ORDER BY (name, time)
TTL time + INTERVAL 1 MONTH DELETE
