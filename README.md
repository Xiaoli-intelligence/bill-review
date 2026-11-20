# billkit · 中文个人账单批量 ETL

把微信 / 支付宝 / 招行 / 工商银行 等导出的**脏账单**，批量化清洗成**分好类、可复核、可多目标导入**的干净账本。离线、纯本地、可开源。

> 在线演示（需创业OS 登录；`sample/` 合成数据，不含真实账单）：<https://billkit.finlaw.cloud>

## 能力
- 多源账单接入：微信(xlsx) / 支付宝(CSV·GBK) / 工商银行(xlsx) / 招商银行(xlsx) 原始导出**自动识别**；其他来源可用列映射适配器或规范化 CSV（适配器插件化）
- 跨渠道去重（可选）
- 四级用途分类（交易类型映射 + 商户规则 + 同商户先验 + **知识库叠加** + 待人工）
- 本地复核界面（按对手方批量打分类）+ 可视化看板
- **个人版创业OS 工作台**（`web/workbench.html`，单文件离线、双击即开）：六个空间（工作台 / 导入 / 交易 / 分类库 / 报表 / 导出）+ 系统；交易空间是字段类型化的多维表（视图 + 筛选组 + 排序 + 分组）。由 `scripts/make_workbench.py` 把分类结果内嵌生成
- **商户知识库**：复核结果沉淀为可移植 JSON，下一批自动率上升
- **批次（batch）**：每次导入生成清单，支持幂等、增量、diff
- 一键导出：木木记账模板 / Firefly III CSV / beancount（`--targets` 可选）

## 安装与快速开始
```bash
pip install -e .                                # 安装 billkit 命令（导出 xlsx 用 pip install -e '.[xlsx]'）
billkit all --input sample/ledger.sample.csv --out build/
# 免安装等价：PYTHONPATH=src python3 -m billkit all --input sample/ledger.sample.csv --out build/
# 复核：浏览器打开 web/review.html，选 build/classified.csv
# 看板：浏览器打开 web/dashboard.html，选 build/classified.csv
```

## 常用命令
```bash
billkit detect  --input sample/raw/wechat.raw.csv            # 识别来源格式
billkit all     --input data/账单.csv --out build/ --knowledge build/knowledge.json
billkit export  --classified build/classified.csv --out build/ --targets firefly,beancount
billkit learn   --from classified_corrected.csv --knowledge build/knowledge.json
billkit ai      --provider openai --classified build/classified.csv --out build/classified.csv
billkit diff    build/older/batch.json build/batch.json
# 生成可双击打开的本地复核台（含收支概览 / 待复核 / 红包）
python3 scripts/make_review.py --input 微信.xlsx 支付宝.csv --out build/review_live.html --open
# 生成个人版创业OS 工作台（数据内嵌、双击打开）
python3 scripts/make_workbench.py --input sample/ledger.sample.csv --out build/workbench.html
```

## 目录（canonical layout）
```text
bill-review/
├── src/billkit/  核心包（core / adapters / exporters / batch / knowledge / workbench / CLI）
├── web/          本地前端（workbench 主入口 / review / dashboard，纯前端零依赖）
├── sample/       合成示例（ledger.sample.csv + raw/ 原始导出样本）
├── tests/        测试
├── scripts/      校验与编排（含 make_workbench.py 工作台生成器）
├── docs/         文档中心（编号分区）
├── pyproject.toml
└── README.md
```
目录与所有权见 [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md)；全部文档入口见 [docs/README.md](docs/README.md)；项目记忆见 [AGENTS.md](AGENTS.md)。

## 预览
看板：

![看板](docs/preview-dashboard.png)

复核（按对手方批量打分类）：

![复核](docs/preview-review.png)

## 隐私
所有处理在本机进行，不联网、不上传。真实账单绝不入库：`.gitignore` 排除 `data/`、`build/`、`*.real.csv`，仓库只带 `sample/` 的合成示例。

## License
MIT
