#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_workbench — 生成可双击打开的个人版创业OS 工作台（数据内嵌，无需服务器、离线）。

用法：
  python3 scripts/make_workbench.py --input raw1.xlsx raw2.csv ... --out build/workbench.html
  python3 scripts/make_workbench.py --classified build/classified.csv --out build/workbench.html
  # 加 --open 生成后用系统默认浏览器打开
  # 可选 --batch build/batch.json 把批次清单一起内嵌
"""
import argparse, json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))

from billkit import adapters, core, workbench  # noqa: E402
from billkit import __version__  # noqa: E402
from billkit.knowledge import load_knowledge  # noqa: E402
from billkit import batch as batchmod  # noqa: E402


def _classify_inputs(inputs, knowledge):
    allrows, sources = [], {}
    for p in inputs:
        src, rows = adapters.load_file(p)
        out = core.classify_rows(rows, knowledge=knowledge)
        sources[os.path.basename(p)] = (src, len(out))
        allrows.extend(out)
    allrows, removed = core.dedupe_rows(allrows)
    return allrows, sources, removed


def build_html(dataset, template_path, out_path):
    template = open(template_path, encoding='utf-8').read()
    embed = 'window.__WORKBENCH__=' + json.dumps(dataset, ensure_ascii=False) + ';'
    html = template.replace('/*__EMBED__*/', embed)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or '.', exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return out_path


def main():
    ap = argparse.ArgumentParser(description='生成个人版创业OS 工作台（单文件、离线）')
    ap.add_argument('--input', nargs='+', default=None, help='原始账单文件（可多个）')
    ap.add_argument('--classified', default=None, help='已有 classified.csv')
    ap.add_argument('--knowledge', default=None)
    ap.add_argument('--batch', default=None, help='可选 batch.json 清单')
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'workbench.html'))
    ap.add_argument('--open', action='store_true')
    ns = ap.parse_args()

    kb = load_knowledge(ns.knowledge)
    sources = {}
    removed = 0
    if ns.classified:
        rows = core.read_csv(ns.classified)
        rows, removed = core.dedupe_rows(rows)
    elif ns.input:
        rows, sources, removed = _classify_inputs(ns.input, kb)
    else:
        print('需要 --input 或 --classified', file=sys.stderr)
        return 2

    manifest = None
    if ns.batch and os.path.exists(ns.batch):
        manifest = batchmod.read_manifest(ns.batch)

    dataset = workbench.build_dataset(rows, batch=manifest, sources=list(sources.keys()))
    build_html(dataset, os.path.join(ROOT, 'web', 'workbench.html'), ns.out)

    st = dataset['stats']
    print(json.dumps({
        'out': ns.out, 'rows': st['total'], 'auto_pct': st['auto_pct'],
        'review': st['review'], 'dedupe_removed': removed,
        'sources': sources, 'fields': len(dataset['fields']), 'views': len(dataset['views']),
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
