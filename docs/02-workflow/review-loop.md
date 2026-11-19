# 复核闭环（分类 → 人工 → 导出）

> 状态：Active · 最后核验：2026-11-20

1. 生成：`billkit all --input data/xxx.csv --out build/`（免安装：`PYTHONPATH=src python3 -m billkit ...`）
2. 复核：浏览器打开 `web/review.html`，选 `build/classified.csv`；左栏按对手方批量打分类，右表微调；点「导出已复核 CSV」得 `classified_corrected.csv`。
3. 重导出：`billkit export --classified classified_corrected.csv --out build/`
4. 沉淀知识库（可选）：复核界面点「导出知识库」得 `knowledge.json`；或 `billkit learn --from classified_corrected.csv --knowledge build/knowledge.json`。下次 `all --knowledge build/knowledge.json` 自动率上升。
5. 看板：`web/dashboard.html` 选 `build/classified.csv`。
6. 导账：`build/mumu_import.xlsx` / `build/firefly.csv` / `build/beancount.bean`。

复核只处理 `needs_review=1` 的行；按对手方批量套用把上千行压到几十个对象。
