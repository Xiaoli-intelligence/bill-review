#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_firefly — Firefly III 导入 CSV 契约校验 + 可选实机导入联调。

用法：
  # 1) 只做契约校验（无需 Firefly 实例）
  python3 scripts/verify_firefly.py --csv build/firefly.csv
  # 2) 现场生成再校验
  python3 scripts/verify_firefly.py --input sample/ledger.sample.csv --out build/
  # 3) 实机联调（提供 Firefly 实例；会真实写入）
  FIREFLY_URL=http://127.0.0.1:8080 FIREFLY_TOKEN=xxx python3 scripts/verify_firefly.py --csv build/firefly.csv --import

退出码：0=通过；1=契约不满足或导入失败。
"""
import argparse, json, os, subprocess, sys, tempfile, urllib.request


def gen(input_path, outdir):
    env = dict(os.environ, PYTHONPATH=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
    r = subprocess.run([sys.executable, '-m', 'billkit', 'all', '--input', input_path,
                        '--out', outdir, '--targets', 'firefly', '--json'],
                       capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise SystemExit('生成 firefly.csv 失败: ' + r.stderr)
    return os.path.join(outdir, 'firefly.csv')


def live_import(csv_path):
    import os as _os
    sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'src'))
    from billkit.exporters import firefly
    url = _os.environ.get('FIREFLY_URL', '')
    token = _os.environ.get('FIREFLY_TOKEN', '')
    return firefly.live_import(csv_path, url, token)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default='build/firefly.csv')
    ap.add_argument('--input', default=None)
    ap.add_argument('--out', default=None)
    ap.add_argument('--import', dest='do_import', action='store_true')
    ns = ap.parse_args()

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))
    from billkit.exporters import firefly

    csv_path = ns.csv
    if ns.input:
        outdir = ns.out or tempfile.mkdtemp(prefix='billkit_ff_')
        csv_path = gen(ns.input, outdir)
    if not os.path.exists(csv_path):
        print('找不到 CSV: %s（先 billkit all --targets firefly，或 --input）' % csv_path, file=sys.stderr)
        return 1

    fields, rows, issues = firefly.validate_csv(csv_path)
    print('CSV: %s' % csv_path)
    print('列: %s' % ','.join(fields))
    print('行数: %d' % len(rows))
    if issues:
        print('❌ 契约不满足（%d 项）:' % len(issues))
        for it in issues[:20]:
            print('  - ' + it)
        return 1
    print('✅ Firefly 导入契约通过')

    if ns.do_import:
        ok, msg = live_import(csv_path)
        print(('实机导入: ' + (msg or '')) if ok is not None else ('跳过实机: ' + msg))
        if ok is not None and ok != len(rows):
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
