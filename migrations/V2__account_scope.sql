-- 按账号隔离（方案：账单归属 SSOS 账号）
-- 在 account 列上建索引，行查询按账号过滤。
ALTER TABLE rows ADD COLUMN account TEXT NOT NULL DEFAULT '';
CREATE INDEX IF NOT EXISTS idx_rows_account ON rows(account);
