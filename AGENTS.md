# AGENTS.md — billkit 项目记忆总入口

> 本文件是 billkit 对所有 AI 协作者的唯一记忆入口。任何会话开始先读这里，再按索引读取细分记忆。
> 细分正文：`docs/06-memory/`（可提交的公共长期记忆）+ `.local/`（私有易变笔记，不入库）。

## 0. 最高工作原则：许愿式编程（全权代理）

本项目由单人推进，授权 AI 全权代理开发：用户以"许愿"方式给出目标后即可离开。

- **不询问、不确认、不请求拍板。** 技术选型、命名、结构、优先级、取舍，全部由 AI 自行拍板并执行。
- **交付零待决策。** 用户回来看到的应是已经完成、可直接运行/使用的产品化成果，而不是一堆待办选项。
- **先证伪再交付。** 每个改动 `bash scripts/verify.sh` 全绿再提交；声称"完成"必须能被命令验证。
- **改完立刻提交**（哪怕在分支）。未提交的改动是最脆弱的形态。
- **安全红线（硬约束，不是"询问"）**：不提交真实账单/卡号/证件/Token；未确认 merged 且 dirty>0 的 git 目标禁止删除或强推；不伪造数据与结论。
- **诚实标注**：已验证 → 给出命令；推测 → 明确说是推测；不知道 → 说不知道。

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
