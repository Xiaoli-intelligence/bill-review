#!/usr/bin/env bash
# 本地自检：文档结构 + 记忆体系 + 单元测试 + sample 全流程 + beancount 校验
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
echo "== 文档结构 =="; python3 scripts/verify_docs.py
echo "== 记忆体系 =="; python3 scripts/verify_memory.py
echo "== 单元测试 =="; python3 tests/test_billkit.py
echo "== sample 全流程 =="; OUT=$(mktemp -d); python3 -m billkit all --input sample/ledger.sample.csv --out "$OUT" >/dev/null
echo "== web 源码装配 =="; python3 scripts/build_web.py >/dev/null; grep -q "viewReportsShare" web/workbench.html && ! grep -q "<!--__STYLE__-->" web/workbench.html && echo "web shell ok"
echo "== web 构建 =="; python3 scripts/make_workbench.py --input sample/ledger.sample.csv --out "$OUT/workbench.html" >/dev/null
python3 - "$OUT/workbench.html" <<'PY2'
import sys
h=open(sys.argv[1],encoding='utf-8').read()
assert '<style>' in h and 'viewReportsShare' in h and 'window.__WORKBENCH__=' in h and 'viewMapping' in h
assert '<!--__STYLE__-->' not in h and '<!--__SCRIPT__-->' not in h
print('web ok bytes', len(h))
PY2
echo "== firefly 契约 =="; python3 scripts/verify_firefly.py --csv "$OUT/firefly.csv"
echo "== beancount 校验 =="
python3 - "$OUT/beancount.bean" <<'PY'
import sys
from beancount import loader
e, err, _ = loader.load_file(sys.argv[1])
print('beancount errors:', len(err)); assert len(err) == 0
PY
echo "== workbench 生成 =="
WB=$(mktemp -d); python3 scripts/make_workbench.py --input sample/ledger.sample.csv --out "$WB/workbench.html" >/dev/null
python3 - "$WB/workbench.html" <<'PY'
import sys
h = open(sys.argv[1], encoding='utf-8').read()
assert 'window.__WORKBENCH__=' in h and 'purpose_l1' in h and 'viewMapping' in h and len(h) > 1000, 'workbench html invalid'
print('workbench ok', len(h), 'bytes')
PY
echo "ALL GREEN"
