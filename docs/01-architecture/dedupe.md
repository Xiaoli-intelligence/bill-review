# 去重（同源精确 + 跨源银行卡）

> 状态：Active · 最后核验：2026-11-20

账单来自多处：微信/支付宝是**支付渠道**，招商/工商是**银行卡**。同一笔消费常同时出现在渠道流水与银行卡流水（渠道从卡里扣款），所以要做两级去重。

## 两级

1. **同源精确去重** `core.dedupe_rows`：同一来源跨文件重复（同日期+金额+对手方/交易号）。
2. **跨源去重** `core.cross_source_dedupe`：银行卡流水 vs 微信/支付宝。
   - 规则：银行卡某行的金额绝对值与某条微信/支付宝行**相同**、日期相差 **≤1 天**，则丢弃银行卡行、保留微信/支付宝行（后者有商户与分类明细）。
   - 默认 `bank=('cmb',)`（招行），可扩展到其它银行卡。
   - 内置在 `billkit serve` 导入与 `scripts/make_workbench.py` 生成流程里。

## 取数

生成工作台时会打印 `dedupe_removed`（同源）与 `cross_source_removed`（跨源）。实测：12 个导出原始 10949 行 → 同源去重 −594 → 跨源 −318 → 10037 行。

## 入口

- `billkit serve --input ...`（导入时去重）
- `python3 scripts/make_workbench.py --input ... --out build/workbench.html`
