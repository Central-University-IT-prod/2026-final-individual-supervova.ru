CREATE TABLE IF NOT EXISTS metric_log (
    experiment_id UUID,
    variant_id Nullable(UUID),
    metric_id UUID,
    value Nullable(Decimal(18, 6)),
    computed_at DateTime64(3)
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(computed_at)
ORDER BY (experiment_id, metric_id, computed_at);
