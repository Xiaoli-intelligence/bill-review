# AGENTS.md — billkit 项目记忆总入口

> 本文件是 billkit 对所有 AI 协作者的唯一记忆入口。任何会话开始先读这里，再按索引读取细分记忆。
> 细分正文：`docs/06-memory/`（可提交的公共长期记忆）+ `.local/`（私有易变笔记，不入库）。

## 许愿式编程

在目标内自主决定实现，按批次核对去重、分类和导出的一致性。提交前 `bash scripts/verify.sh` 必须通过，给出验证依据。只用样例，严禁提交真实账单、卡号、证件或令牌。禁止伪造数据或结论。删除、强推须本次授权且目标已合并、工作区干净。

## 1. 项目定位（口径）

- billkit = 中文个人账单的**批量 ETL 台**：微信/支付宝/招行/工行脏账单 → 清洗、去重、分类、复核 → 导出到木木 / Firefly III / beancount。
- **"批量处理"是能力，不是定位。** 用户为"省下的时间 + 能直接用的干净账本"停留，不为"又一个记账 app"。
- 与记账软件是**上游、出口中立**关系：给账簿喂数据，不替代账簿；出口可插拔，进口（多来源脏格式适配）才是护城河。
- 主对象是**批次（batch）**，不是单笔交易。原则：**批量默认，单条例外。**
- 详见 [产品原则](docs/06-memory/02-product-principles.md)。

## 2. 关键事实与口径（附取数方式）

| 事实 | 值 | 取数命令 |
| --- | --- | --- |
| 自检门禁 | 全绿 | `bash scripts/verify.sh` |
| 示例规模 | 51 条合成 | `wc -l sample/ledger.sample.csv` |
| 分类不变量 | auto + review = total | 跑 sample 看 `build/stats.json` |
| 真实账单归属 | 只在 `data/`，绝不入库 | `.gitignore` 排除 `data/` `build/` `*.real.csv` |

> 易变的真实数据规模不写死在此，运行时看 `build/stats.json` 或 `.local/` 笔记。
>
> 真实原始导出已跑通（数据仅本地、不入库）：微信 xlsx 2238 条 / 支付宝 GBK CSV 1031 / 工行 xlsx 512（单文件）/ 招行 xlsx 333；复跑见 `.local/handoff.md`。

## 3. 单一事实源 / 文件地图

| 关心 | 权威源 |
| --- | --- |
| 核心包（分类/适配器/导出/批次/知识库） | `src/billkit/`（入口 `cli.py`；兼容 shim `src/ai_classify.py`） |
| 后端服务（HTTP API + 持久化） | `src/billkit/server/`（`app.py` 路由 / `store.py` SQLite / `migrate.py` Flyway）；启动 `billkit serve` |
| 前端源码（工作台） | `web/workbench.template.html` + `web/src/css/workbench.css` + `web/src/js/app.js`；装配 `src/billkit/webuild.py`；产物 `web/workbench.html`/`build/workbench.html` |
| 数据库迁移 | `migrations/V*__*.sql` + `flyway.conf`；命令 `billkit migrate`；见 `docs/01-architecture/database-migrations.md` |
| 复核 / 看板界面（轻量兼容视图） | `web/review.html` / `web/dashboard.html` |
| 字段与导出契约 | `docs/03-reference/` |
| 表格在线处理 / 组件选型参考 | `docs/03-reference/ui-table-component.md` |
| 文档入口 | `docs/README.md` |
| 项目记忆 | 本文件 → `docs/06-memory/`（公共）+ `.local/`（私有） |

> 运行：`pip install -e .` 后用 `billkit`；或 `PYTHONPATH=src python3 -m billkit`。
> 全栈：`billkit migrate --db build/billkit.db` 后 `billkit serve --input 账单... --port 8787 --open`。
> 自检 `bash scripts/verify.sh`。

## 4. 记忆体系与维护

- **分层**：本文件 = 索引与红线；`docs/06-memory/` = 公共长期记忆（工作原则 / 产品原则 / 决策 / 术语）；`.local/` = 私有易变记忆（会话笔记、handoff、临时结论，不入库）；`docs/05-project/` = 按日期的公开项目记录。
- **可校验**：`python3 scripts/verify_memory.py` 检查本索引与记忆文件一致，已并入 `scripts/verify.sh`。
- **公共文档不写失败叙事**：教训、作废版本只进 `.local/`。
- 记忆索引：[docs/06-memory/README.md](docs/06-memory/README.md)。

<!-- ctx:agents-map:begin -->
查模块入口和引用时看[仓库地图](docs/agents/repo-map.md)，按当前源码复核。
<!-- ctx:agents-map:end -->
