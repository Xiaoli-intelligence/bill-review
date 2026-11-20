# 2026-11-20 工作台报表空间（BI 看板三页）

> 状态：Active · 最后核验：2026-11-20

## 已实现
- 报表空间拆为三页：**收支总览**（8 张 KPI + 月度支出·收入双线 + 支出按用途 + 收支类型规模）、**收支结构**（支出/收入 × 按用途/按来源）、**质量与来源**（待复核按来源、判定来源分布、中性按类、红包收支、支出 Top 商户）。排版见 [仪表盘清单与排版](../plans/dashboard-inventory.md)。
- 左侧导航「报表」三项；每页一主任务；KPI 顶栏自适应栅格、大趋势全宽、结构/质量两列。

## 口径修正（据用户反馈）
- **人对人转账 / 群收款算收支**（归人情往来），**只有自己名下账户之间**的提现/互转/还款/理财申赎/外汇才记中性、不计收支。
- 并入新出的 2022–2023 微信账单后：去重 8640 笔、2022-06-10 ~ 2026-06-03、1455 天；收入 ¥472,598、支出 ¥586,873、中性/转账 ¥3,252,022。

## 产品化：前后端 + Flyway
- 后端 `src/billkit/server/`（`http.server` + SQLite）：服务端渲染首页、`/src` 静态、REST API（bootstrap/health/budget/rows/export）；改动持久化到 `build/billkit.db`。
- 前端拆成源码：`web/workbench.template.html` + `web/src/css/workbench.css` + `web/src/js/app.js`，`src/billkit/webuild.py` 装配；离线单文件与在线服务共用同一套源码。
- 数据库迁移改用 **Flyway**：`migrations/V1__init.sql` + `flyway.conf`，`billkit migrate` 执行，历史写 `flyway_schema_history`；后端启动先迁移。
- 验收：`verify.sh` 全绿，含 `test_webuild`/`test_server_health`/`test_flyway_migrations`。

## 验收
- `bash scripts/verify.sh` 全绿（27 项单测）；`make_workbench.py --input ... --open` 本地单文件离线可开。

## 补齐全部看板（第二轮）
- 报表空间扩到 9 张：收支总览、收支结构、**分类占比**（各板块收入/支出/占比）、**现金流**、**年度对比**、**账户对账**、**异常检测**、质量来源、**预算目标**。
- 新增「交易 · **明细账本**」：月份切换 + 本月收/支/净额/笔数 + 逐笔流水含累计结余（类创业OS 账本）。
- 排版：KPI 顶栏 auto-fit、趋势全宽、结构成对两列、聚合在看板/明细进账本。

