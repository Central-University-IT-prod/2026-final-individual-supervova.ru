CREATE TABLE IF NOT EXISTS decisions_log (
    decision_id UUID,
    subject_id UUID,
    flag_id UUID,
    experiment_id Nullable(UUID),
    variant_id Nullable(UUID),
    status LowCardinality(String),
    created_at DateTime64(3)
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY (created_at, decision_id, subject_id);
