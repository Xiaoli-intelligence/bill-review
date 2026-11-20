# 2026-11-20 银行原始导出适配器 + Firefly 联调 + 非账单映射

> 状态：Active · 最后核验：2026-11-20

## 已实现
- **工行 / 招行原始导出适配器**：`src/billkit/adapters/icbc.py`、`cmb.py`，按表头指纹识别 xlsx 或 CSV，金额带符号判收支；`sample/raw/icbc.raw.csv`、`cmb.raw.csv` 提供脱敏样本 + golden 测试。
- **适配器层升级**：CSV 自动 UTF-8/GBK；xlsx/xls 读入（openpyxl/xlrd）；表头行前导说明自动跳过；日期/金额合法性校验。
- **Firefly 导入联调**：`firefly.validate_csv` 契约校验 + `scripts/verify_firefly.py`（可选 `--import` 实机 REST 写入并读回核对），已并入 `scripts/verify.sh`。
- **非账单 profile**：列映射适配器 `adapters/mapping.py` + `--mapping`；`profiles/statement.example.json` / `statement.mapping.json` + `sample/raw/statement.raw.csv` 示范任意表头复用同一引擎。

## 验收（可复跑）
- `bash scripts/verify.sh` 全绿：19 项单测（含 icbc/cmb/excel/gbk/mapping/firefly，以及 Firefly REST 导入的本地 HTTP 桩端到端测试）+ sample 全流程 + firefly 契约 + beancount 0 错误。
- 真实原始导出直跑（本地、不入库）：微信 xlsx 2238 条自动 91.0%；支付宝 GBK 1031 条自动 99.7%；工行 xlsx 512 条自动 77.5%；招行 xlsx 333 条自动 81.1%；均产出 firefly.csv + beancount.bean。

## 说明
- Firefly 实机端到端需一台可访问实例；脚本已就绪（`FIREFLY_URL` + `FIREFLY_TOKEN` + `--import`）。
- 银行 PDF 不在解析范围，用官方 xlsx/CSV 导出。
