-- billkit 初始库结构（Flyway V1）
CREATE TABLE IF NOT EXISTS rows (
    id   TEXT PRIMARY KEY,
    dt   TEXT,
    json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rows_dt ON rows (dt);

CREATE TABLE IF NOT EXISTS kv (
    k TEXT PRIMARY KEY,
    v TEXT NOT NULL
);
