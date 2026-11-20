# 项目上下文速览

> 状态：Active · 最后核验：2026-11-20 · 权威实现：AGENTS.md

一页速览，供任何新会话在本项目快速定位。详细内容以各权威文档为准。

## 项目定位（一句话）

billkit = 中文个人账单的**批量 ETL 台**：把微信 / 支付宝 / 招行 / 工行等来源的脏账单清洗、去重、分类、复核后，导出到木木 / Firefly III / beancount；是记账账簿的上游，出口可插拔，进口适配器是护城河。

## 技术栈与零依赖约束

- **核心**：Python 包 `src/billkit/`（pip 可装，console 入口 `billkit`；兼容 shim `src/ai_classify.py`），核心零第三方依赖，适配器与导出器均为插件注册表。
- **服务**：标准库 `http.server` 提供 HTTP API，SQLite 持久化，Flyway 管理迁移；启动 `billkit serve`。
- **前端**：纯前端原生 JS 单文件工作台，无 CDN、无需打包框架；`web/workbench.html` 是构建产物，离线双击即开。
- **表格方案**：自有表格以「筛选 + 字段/值映射」为核心，沿用 vanilla JS 引擎，不整体引入 AG Grid/Univer 等重组件（见 [决策记录](03-decisions.md) D7、D8）。
- **自检**：改完 `bash scripts/verify.sh` 全绿再提交。

## 目录与关键入口

| 关心 | 位置 |
| --- | --- |
| 记忆入口与红线 | [AGENTS.md](../../AGENTS.md) |
| 文档中心（唯一入口） | [docs/README.md](../README.md) |
| 架构与信息架构 | [docs/01-architecture/](../01-architecture/README.md) |
| 使用流程 | `docs/02-workflow/` |
| 字段与导出契约 | [docs/03-reference/schema.md](../03-reference/schema.md) |
| 操作指南 | `docs/04-guides/` |
| 项目记录（按日期） | [docs/05-project/](../05-project/README.md) |
| 项目记忆 | [docs/06-memory/](README.md) |
| 文档维护标准 | [DOCUMENTATION_STANDARD.md](../DOCUMENTATION_STANDARD.md) |

分层记忆：`AGENTS.md`（索引与红线）+ `docs/06-memory/`（公共长期记忆）+ `.local/`（私有易变笔记，不入库）+ `docs/05-project/`（按日期的公开实现记录）。

## 当前实现进度

- **CLI**：`src/billkit/cli.py`，子命令覆盖导入 → 分类 → 复核 → 导出全流程（`billkit all` / `classify` / `export` 等）。
- **服务**：`src/billkit/server/`（`app.py` 路由 / `store.py` SQLite 按账号分区 / `migrate.py` Flyway）；`migrations/V1__*.sql`、`V2__*.sql`。
- **工作台**：`web/workbench.template.html` + `web/src/css/workbench.css` + `web/src/js/app.js`；装配 `src/billkit/webuild.py`，壳构建 `scripts/build_web.py`（空数据走 DEMO）、带数据构建 `scripts/make_workbench.py`；产物 `web/workbench.html` / `build/workbench.html`。
- **多源适配器**：`src/billkit/adapters/`——`wechat`、`alipay`、`icbc`、`cmb`、`cmb_pdf`、`generic`、`mapping`（非账单列映射）。
- **导出器**：`src/billkit/exporters/`——`mumu`、`firefly`、`beancount`、`review`。
- **其他**：`knowledge.py`（商户→分类知识库）、`merchant_dict.py`（规则字典）、`batch.py`（批次）、`classify_ai.py`（AI 预分类）。

## 已知约束 / 规则

- **真实账单只在 `data/`，绝不入库**；`.gitignore` 排除 `data/` `build/` `*.real.csv`。
- **前端零依赖**：不得引入 CDN 依赖或需打包的框架；前端源码与 `web/workbench.html` 产物保持一致，不手改产物，改源码后用 `scripts/build_web.py` 重建。
- **分类不变量**：auto + review = total（跑 sample 看 `build/stats.json`）。
- **批量默认，单条例外**：默认全自动，只挑不确定 / 异常 / 新商户让人看。
- **公共文档不写失败叙事**：教训、作废版本只进 `.local/`。

## 权威文档索引

- 工作原则（许愿式编程 / 全权代理）：[01-working-principles.md](01-working-principles.md)
- 产品原则：[02-product-principles.md](02-product-principles.md)
- 决策记录（D1–D8）：[03-decisions.md](03-decisions.md)
- 术语表：[04-glossary.md](04-glossary.md)
- 项目记忆总入口：[AGENTS.md](../../AGENTS.md)
- 文档中心：[docs/README.md](../README.md)
