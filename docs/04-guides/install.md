# 安装

> 状态：Active · 最后核验：2026-11-20

- Python 3.9+
- 核心零第三方依赖；解析银行 **xlsx**、导出木木 **xlsx** 需 `openpyxl`（`pip install -e '.[xlsx]'`）
- 前端零依赖，直接浏览器打开 `web/*.html`

```bash
git clone https://github.com/Xaiver03/bill-review && cd bill-review
pip install -e .              # 安装 billkit 命令
pip install -e '.[xlsx]'      # 需要导出木木 xlsx 时
```

免安装运行（不写入口脚本）：

```bash
PYTHONPATH=src python3 -m billkit all --input sample/ledger.sample.csv --out build/
```

运行指南见 [运行](run.md)。
