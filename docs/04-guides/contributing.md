# 参与贡献

> 状态：Active · 最后核验：2026-11-20

## 扩充分类
在 `src/billkit/core.py` 的 `KW` / `PRECISE` 加规则，往 `sample/` 补合成用例。

## 新增账单来源（适配器）
已有：`icbc` / `cmb` / `wechat` / `alipay` / `generic` / `mapping`。新增时在 `src/billkit/adapters/` 下加一个模块，暴露：

```python
SOURCE = 'xxx'                      # 来源标识
def detect(headers): ...            # 表头指纹，返回 bool
def parse(rows): ...                # 原始行 -> 规范化行（见 docs/03-reference/schema.md）
```

登记到 `adapters/__init__.py` 的 `ADAPTERS` / `ORDER`，并在 `sample/raw/` 放一份脱敏合成样本、在 `tests/` 补 golden 测试。

## 新增导出目标
在 `src/billkit/exporters/` 下加模块，暴露 `NAME / OUTPUT / run(rows, outdir)`，登记到 `exporters/__init__.py` 的 `EXPORTERS` / `ORDER`，并在 `docs/03-reference/export-targets.md` 记映射。

## 提交前
`bash scripts/verify.sh` 绿灯；不提交真实账单与产物（`data/`、`build/`、`*.real.csv`）。
