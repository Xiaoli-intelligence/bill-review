# 术语表

> 状态：Active · 最后核验：2026-11-20

| 术语 | 含义 |
| --- | --- |
| 批次（batch） | 一次导入；流水线的一等公民，对应一份 `batch.json` 清单 |
| 规范化（normalized） | 统一字段的账单行：`source/datetime/amount/type/counterparty/category/payment_method/...` |
| 适配器（adapter） | 把某来源原始导出解析成规范化行的插件，`src/billkit/adapters/` |
| 导出器（exporter） | 把分类结果写成某账本目标格式的插件，`src/billkit/exporters/` |
| 知识库（knowledge） | 商户→分类的可移植 JSON 先验，复核沉淀，`src/billkit/knowledge.py` |
| `needs_review` | 1=需人工复核（`classify_by=none` 或置信度低于阈值） |
| `classify_by` | 该行的分类来源：type/cat/refund/transfer/invest/rule/knowledge/prior/ai:<provider> |
| 增量（incremental） | 只处理上一批时间窗口之后的新数据 |
