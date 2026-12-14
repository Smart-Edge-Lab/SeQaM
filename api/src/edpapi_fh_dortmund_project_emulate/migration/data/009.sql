CREATE TABLE IF NOT EXISTS seqam_fh_dortmund_project_emulate.cache
(
    prefix String,
    key String,
    value String
)
ENGINE = MergeTree
PRIMARY KEY (prefix, key);
