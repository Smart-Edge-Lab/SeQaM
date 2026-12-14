CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.ue_status (
    ue_name String,
    time DateTime,
    status String,
    ip String,
    cell_info_PCI String,
    cell_info_RSRP Float32,
    cell_info_RSRP_unit String,
    cell_info_RSRQ Float32,
    cell_info_RSRQ_unit String,
    cell_info_SNR Float32,
    cell_info_SNR_unit String,
    cell_info_LATITUDE Float32,
    cell_info_LONGITUDE Float32,
    cell_info_Timestamp DateTime
) ENGINE = MergeTree PRIMARY KEY (ue_name, time)
ORDER BY (ue_name, time)
TTL time + INTERVAL 1 MONTH DELETE
