
CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.energy_consumption (
    device_name String,
    time DateTime,
    Voltage Float32,
    Current Float32,
    Active_Power Float32,
    Apparent_Power Float32,
    Power_Factor Float32,
    Total_Energy Float32
) ENGINE = MergeTree PRIMARY KEY (device_name, time)
ORDER BY (device_name, time)
TTL time + INTERVAL 1 MONTH DELETE;
