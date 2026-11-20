#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_review — 生成可双击打开的本地复核台（数据内嵌，无需服务器）。

用法：
  python3 scripts/make_review.py --input raw1.xlsx raw2.csv ... --out build/review_live.html
  python3 scripts/make_review.py --classified build/classified.csv --out build/review_live.html
  # 加 --open 生成后直接用系统默认浏览器打开
"""
import argparse, json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))

from billkit import adapters, core  # noqa: E402
from billkit.knowledge import load_knowledge  # noqa: E402


def _classify_inputs(inputs, knowledge):
    allrows = []
    sources = {}
    for p in inputs:
        src, rows = adapters.load_file(p)
        out = core.classify_rows(rows, knowledge=knowledge)
        sources[os.path.basename(p)] = (src, len(out))
        allrows.extend(out)
    # 跨文件去重（同时间/金额/类型/对手方保留首现）
    allrows, removed = core.dedupe_rows(allrows)
    return allrows, sources, removed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', nargs='+', default=None, help='原始账单文件（可多个）')
    ap.add_argument('--classified', default=None, help='已有 classified.csv')
    ap.add_argument('--knowledge', default=None)
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'review_live.html'))
    ap.add_argument('--open', action='store_true')
    ns = ap.parse_args()

    kb = load_knowledge(ns.knowledge)
    sources = {}
    if ns.classified:
        rows = core.read_csv(ns.classified)
        rows, removed = core.dedupe_rows(rows)
    elif ns.input:
        rows, sources, removed = _classify_inputs(ns.input, kb)
    else:
        print('需要 --input 或 --classified', file=sys.stderr)
        return 2

    tmpdir = tempfile.mkdtemp(prefix='billkit_review_')
    csvpath = core.write_classified(rows, tmpdir)
    csv_text = open(csvpath, encoding='utf-8-sig').read()

    template = open(os.path.join(ROOT, 'web', 'review.html'), encoding='utf-8').read()
    embed = 'window.__EMBED_DATA__=' + json.dumps(csv_text, ensure_ascii=False) + ';'
    html = template.replace('/*__EMBED__*/', embed)

    os.makedirs(os.path.dirname(os.path.abspath(ns.out)) or '.', exist_ok=True)
    with open(ns.out, 'w', encoding='utf-8') as f:
        f.write(html)

    st = core.compute_stats(rows)
    hb = sum(1 for r in rows if '红包' in ((r.get('category') or '') + (r.get('counterparty') or '') + (r.get('note') or '')))
    print(json.dumps({
        'out': ns.out, 'rows': st['total'], 'auto_pct': st['auto_pct'],
        'review': st['review'], 'hongbao': hb, 'dedupe_removed': removed,
        'sources': sources,
    }, ensure_ascii=False, indent=2))
    if ns.open:
        try:
            import webbrowser
            webbrowser.open('file://' + os.path.abspath(ns.out))
        except Exception as e:
            print('打开失败，请手动打开: %s (%s)' % (ns.out, e), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
