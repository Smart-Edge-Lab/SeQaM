CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.mqtt_messages
(
    id UUID DEFAULT generateUUIDv4(),
    broker_host String,
    topic String,
    payload String,
    ts Float64
)
ENGINE = MergeTree
ORDER BY (broker_host, topic, ts);
