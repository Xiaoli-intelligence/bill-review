# 路线图

> 状态：Planned · 最后核验：2026-11-20

## 已完成
1. ~~复核界面：一键套用同商户上次分类、批量勾选套用。~~ ✅ 2026-11-20
2. ~~接 AI：对「待分类/新商户」批量打标 + 置信度。~~ ✅ 2026-11-20
3. ~~打包为 `pip install` CLI，补单元测试。~~ ✅ 2026-11-20（`src/billkit` + `pyproject` + 9 项单测）
4. ~~批次一等公民：batch.json / 幂等 / 增量 / diff。~~ ✅ 2026-11-20
5. ~~解析适配器插件化：wechat / alipay / generic。~~ ✅ 2026-11-20
6. ~~商户知识库：复核沉淀、下批自动率上升。~~ ✅ 2026-11-20
7. ~~导出器插件化：review / mumu / firefly / beancount + `--targets`。~~ ✅ 2026-11-20

## 待办
1. Firefly Data Importer 端到端联调。
2. 招行 / 工行**原始导出**解析适配器（配脱敏样本 + golden 测试）。
3. 复核界面「一键导出知识库 JSON」，与 `billkit learn` 打通。
4. 更多出口与非账单 profile（发票 / 对账单，同一引擎换 schema）。
