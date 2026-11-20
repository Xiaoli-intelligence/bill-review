# 数据库迁移（Flyway）

> 状态：Active · 最后核验：2026-11-20
> 工具：**Flyway OSS 12.11**（`brew install flyway`；Java 24）。数据库：SQLite（`jdbc:sqlite:`）。

## 约定

- 迁移脚本放 `migrations/`，命名 **`V<版本>__<描述>.sql`**（如 `V1__init.sql`、`V2__add_tags.sql`）。
- Flyway 按版本升序执行，进度写入 `flyway_schema_history` 表（`installed_rank/version/description/checksum/success…`）。
- 改已应用的脚本会导致校验和不一致，Flyway 会报错——历史脚本不改，新增用新版本号。
- 配置见仓库根 `flyway.conf`（`url=jdbc:sqlite:build/billkit.db`、`locations=filesystem:./migrations`、`baselineOnMigrate=true`）。

## 执行

```bash
billkit migrate --db build/billkit.db          # 封装：调用 flyway migrate
# 或直接：
flyway -configFiles=flyway.conf migrate
flyway -configFiles=flyway.conf info
```

后端启动（`billkit serve`）时会先跑一次迁移，确保库结构就绪；`store` 首次连接也会 `migrate.ensure()`。

## 新增一版

1. 写 `migrations/V2__xxx.sql`（`ALTER TABLE …` / `CREATE INDEX …` 等）。
2. `billkit migrate --db build/billkit.db`。
3. `flyway info` 应显示 v2 success；`test_flyway_migrations` 覆盖“空库应用 + 幂等”。

## 迁移到其它数据库

脚本是标准 SQL（SQLite 方言）。若改用 PostgreSQL/MySQL，把 `flyway.conf` 的 `url` 换成对应 JDBC，同一套 `migrations/` 由 Flyway 原样执行。
