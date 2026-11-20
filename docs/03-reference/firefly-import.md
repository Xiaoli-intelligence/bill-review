# Firefly III 导入与联调

> 状态：Active · 最后核验：2026-11-20 · 权威实现：`src/billkit/exporters/firefly.py` · `scripts/verify_firefly.py`

`billkit export --targets firefly` 产出 `firefly.csv`，列为：

`date,amount,description,category,source_account,destination_account,type`

约定：`amount` 为正数；`type` ∈ `withdrawal` / `deposit` / `transfer`；`date` 为 `YYYY-MM-DD`。

## 契约校验（无需 Firefly 实例）
```bash
python3 scripts/verify_firefly.py --csv build/firefly.csv
```
已并入 `scripts/verify.sh`：sample 全流程后自动校验。

## 实机联调（可选，需要 Firefly 实例）
```bash
FIREFLY_URL=http://127.0.0.1:8080 FIREFLY_TOKEN=xxxxxx \
  python3 scripts/verify_firefly.py --csv build/firefly.csv --import
```
脚本逐条 `POST /api/v1/transactions`，再读回交易总数核对；未配置实例时只做契约校验并以 0 退出。

> 导入路径已用本地 HTTP 桩做端到端测试（`tests/test_billkit.py::test_firefly_live_import_stub`）；真实实例只需给 `FIREFLY_URL`/`FIREFLY_TOKEN`。

## Data Importer 图形界面映射
若用 Firefly III Data Importer：把 `date→Date`、`amount→Amount`、`description→Description`、`category→Category`、`type→Type`（withdrawal/deposit/transfer）对应即可；账户列按你的资产账户名调整。
