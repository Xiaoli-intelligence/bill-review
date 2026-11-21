# 前后端架构（工作台）

> ⚠️ 2026-11-21 更新：在线形态已升级为**托管工程化 React SPA**（`web/dist-app` + `/api/v1` JSON API + SPA fallback），离线单文件保留。完整方案见 [前后端一体化架构](fullstack-architecture.md)。本文以下「原生 JS 单页」描述仅指**离线单文件**的历史实现。


> 状态：Active · 最后核验：2026-11-20
> 定位：个人账单批处理的**本地全栈应用**——后端拥有数据与持久化，前端是可离线单文件也可在线服务的同一套源码。

## 分层

| 层 | 位置 | 职责 |
| --- | --- | --- |
| 后端 HTTP 服务 | `src/billkit/server/app.py`（标准库 `http.server`） | 服务端渲染首页、静态资源 `/src`、REST API |
| 持久化 | `src/billkit/server/store.py`（SQLite） | 行数据、数据集元信息、预算等，落 `build/billkit.db` |
| 数据库迁移 | `src/billkit/server/migrate.py` + `migrations/` + `flyway.conf` | 用 **Flyway** 按版本执行 SQL 迁移，见 [数据库迁移](database-migrations.md) |
| 前端源码 | `web/workbench.template.html` + `web/src/css/workbench.css` + `web/src/js/app.js` | 原生 JS 单页应用（路由 / 视图 / 多维表 / 看板） |
| 装配 | `src/billkit/webuild.py` | 把模板+CSS+JS 装成 HTML（内联单文件 或 外链静态） |
| 数据契约 | `src/billkit/workbench.py` | 把分类结果装成 fields/views/rows/stats |

## 运行

```bash
pip install -e .
billkit migrate --db build/billkit.db                       # Flyway 迁移（首次/升级）
billkit serve --input 账单1.xlsx 账单2.csv --port 8787 --open # 起后端（导入→分类→入库→服务）
# 纯离线单文件（无需后端）：数据内嵌，双击即开
python3 scripts/make_workbench.py --input 账单... --out build/workbench.html --open
```

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 服务端渲染首页（注入当页数据 + 外链 `/src` 静态） |
| GET | `/api/health` | 健康检查（含行数） |
| GET | `/api/bootstrap` | 全量数据集（fields/views/rows/stats/meta） |
| GET/POST | `/api/budget` | 读/写月度预算（持久化） |
| POST | `/api/rows/{id}` | 更新单行（复核改分类等，持久化） |
| POST | `/api/rows` | 新增一行（单笔补录） |
| GET | `/api/export?target=firefly` | 按目标导出台账文件 |
| GET | `/src/*` | 静态资源（CSS/JS） |

## 构建产物与源码的关系

- **单一事实源**：`web/workbench.template.html` + `web/src/`（CSS/JS）。
- `web/workbench.html`：由 `scripts/build_web.py` 生成的离线外壳（数据为空走 DEMO），**勿手改**。
- `build/workbench.html`：由 `scripts/make_workbench.py` 带真实数据构建的单文件。
- 在线服务：`billkit serve` 每次请求用 `webuild.assemble(embedded=False)` 渲染，数据来自 SQLite。

## 验收

- `bash scripts/verify.sh`：含 `test_webuild`（装配）、`test_server_health`（起服务+改行+预算持久化）、`test_flyway_migrations`（迁移+幂等）。
