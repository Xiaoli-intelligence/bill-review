# 架构总览

> 状态：Active · 最后核验：2026-11-20

billkit 是一条**离线、可复现的个人账单批量 ETL 流水线**，以「批次（batch）」为一等公民：

```
接入(adapters) → 规范化 → 分类(core+knowledge) → 人工复核 → 多目标导出(exporters) → 批次归档(batch.json) → 增量
```

- [流水线架构](pipeline.md)：组件、插件点、批次不变量、上游入口现状
- [信息架构规范](information-architecture.md)：分层、命名、单一事实源、文档生命周期
- [分类设计](classification.md)：四级分类与置信度
- [AI 预分类](ai-classification.md)：本地 Ollama / PP 网关批量打标
