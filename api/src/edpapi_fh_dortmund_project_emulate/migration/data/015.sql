CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.wifi_metrics
(
    id UUID DEFAULT generateUUIDv4(),
    device_name String,
    ts Float64,
    iface String,
    connected Nullable(UInt8),
    ssid Nullable(String),
    bssid Nullable(String),
    freq_mhz Nullable(Int32),
    rssi_dbm Nullable(Int32),
    tx_bitrate_mbps Nullable(Float64),
    error Nullable(String),
    detail Nullable(String)
)
ENGINE = MergeTree
ORDER BY (device_name, ts);
