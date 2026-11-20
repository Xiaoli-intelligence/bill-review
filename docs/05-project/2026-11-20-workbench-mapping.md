# 复核工作台：筛选视图管理 + 字段/值映射（实现记录）

> 状态：Active · 最后核验：2026-11-20 · 权威实现：`web/src/js/app.js`

## 背景
按 [表格组件与在线处理方案](../03-reference/ui-table-component.md) 与决策 D7/D8，工作台表格的在线处理在「纯前端零依赖单文件」约束下用 vanilla JS 增强，不引入 AG Grid/Univer。

## 本次落地
- **筛选视图管理**：交易页视图条新增 重命名 / 覆盖 / 删除 / 设默认 / 导出视图 / 导入视图；默认视图随 `PREFS.defaultView` 在启动时应用。
- **字段/值映射页**（侧栏「账务 · 字段/值映射」，路由 `#/mapping`）：规则表（当 字段/运算符/值 → 设为 字段=值，按顺序首条命中生效、可启停/删除）、作用范围跟随全局日期条、预览（生效规则数 / 将变更行数 / 命中但无变化 / 未命中 + 变更示例）、应用（留快照、本地生效并尽力同步后端、写入 `classify_by=rule`）、一次性撤销、未命中清单、规则导入/导出 JSON。
- 两处状态均持久化到 localStorage（`billkit_wb_views_v1:<generated_at>`、`billkit_wb_rules_v1:<generated_at>`），可导出随知识库搬运。

## 验收（可复现）
- `bash scripts/verify.sh` → ALL GREEN（36/36 单测、web 装配/构建、firefly 契约、beancount、workbench 生成）；verify 断言已含 `viewMapping`。
- 映射引擎冒烟（`node .local/smoke.js`）：无规则 3 行全未命中；加「一级=其他→二级=X」后命中 1、变更 1、未命中 2，样例 `d3 待分类→X`。

## 未覆盖（留待后续）
- 未命中清单一键转入筛选视图 / 按未命中值新建规则的联动；视图排序拖拽。见 [落地计划](../plans/workbench-table-online.md)。
