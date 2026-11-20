# 运行

> 状态：Active · 最后核验：2026-11-20

两种方式等价：安装后用 `billkit`，免安装用 `PYTHONPATH=src python3 -m billkit`。

```bash
# 安装（导出 xlsx 需要 openpyxl extras）
pip install -e .            # 或 pip install -e '.[xlsx]'

# 一站式：识别来源 → 分类 → 导出 → 写批次清单
billkit all --input sample/ledger.sample.csv --out build/
# 免安装等价：
PYTHONPATH=src python3 -m billkit all --input sample/ledger.sample.csv --out build/

# 只识别格式 / 只分类 / 只导出（可指定出口子集）
billkit detect  --input sample/raw/wechat.raw.csv
billkit classify --input data/账单.csv --out build/ --knowledge build/knowledge.json
billkit export  --classified build/classified.csv --out build/ --targets firefly,beancount

# 增量：只处理上一批窗口之后的新数据
billkit all --input data/账单.csv --out build/ --incremental build/older/batch.json
# 对比两批
billkit diff build/older/batch.json build/batch.json

# 运行配置包：固化默认 targets/knowledge，便于重复运行
billkit all --input data/账单.csv --out build/ --profile profiles/bill.json
# 跨渠道去重（同时间/金额/类型/对手方保留首现）
billkit all --input data/账单.csv --out build/ --dedupe
# 直接吃银行原始导出（工行/招行 xlsx，自动识别表头）
billkit all --input data/工商银行历史明细.xlsx --out build/
# 非账单：列映射配置
billkit all --input data/对账单.csv --out build/ --mapping profiles/statement.mapping.json

# 复核后沉淀知识库（下一批自动率上升）
billkit learn --from classified_corrected.csv --knowledge build/knowledge.json

# AI 预分类（可选）
# 本机 Ollama：
billkit ai --provider ollama --classified build/classified.csv --out build/classified.csv --cache build/ai_cache.json
# PP 网关（需全局变量 PP_LLM_BASE/KEY/MODEL）：
billkit ai --provider openai --classified build/classified.csv --out build/classified.csv --cache build/ai_cache_pp.json

# 自检（文档 + 记忆 + 单测 + sample 全流程 + beancount）
bash scripts/verify.sh
```

## 退出码

`0` 成功 · `2` 输入/参数错误（找不到文件、未知导出目标） · `1` 运行错误。加 `--json` 输出机器可读结果。
