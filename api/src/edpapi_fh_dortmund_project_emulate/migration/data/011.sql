ALTER TABLE seqam_fh_dortmund_project_emulate.ue_status
ADD COLUMN request_started_at Nullable(Float64) DEFAULT NULL,
ADD COLUMN request_ended_at Nullable(Float64) DEFAULT NULL;