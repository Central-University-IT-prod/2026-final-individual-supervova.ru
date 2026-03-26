CREATE TABLE IF NOT EXISTS event_occurrences (
    occurence_id UUID,
    event_type_id UUID,
    decision_id UUID,
    subject_id UUID,
    timestamp DateTime64(3),
    metadata JSON
) ENGINE = MergeTree() PARTITION BY toYYYYMM(timestamp) ORDER BY (timestamp, occurence_id, subject_id);
