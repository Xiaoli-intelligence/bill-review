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
    url = os.environ.get('FIREFLY_URL', '').rstrip('/')
    token = os.environ.get('FIREFLY_TOKEN', '')
    if not url or not token:
        return None, '未配置 FIREFLY_URL/FIREFLY_TOKEN，跳过实机导入'
    import csv as _csv
    with open(csv_path, encoding='utf-8-sig') as f:
        rows = list(_csv.DictReader(f))
    ok = 0
    for r in rows:
        body = {'transactions': [{
            'type': r['type'], 'date': r['date'], 'amount': str(r['amount']),
            'description': r.get('description') or '',
            'category_name': r.get('category') or None,
        }]}
        req = urllib.request.Request(url + '/api/v1/transactions',
                                     data=json.dumps(body).encode('utf-8'),
                                     headers={'Content-Type': 'application/json',
                                              'Authorization': 'Bearer ' + token,
                                              'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                if 200 <= resp.status < 300:
                    ok += 1
        except Exception as e:
            return ok, '导入第%d条失败: %s' % (ok + 1, e)
    # 读回总数
    try:
        req = urllib.request.Request(url + '/api/v1/transactions?limit=1',
                                     headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            meta = json.load(resp).get('meta', {}).get('pagination', {})
        total = meta.get('total')
    except Exception:
        total = None
    return ok, '已导入 %d 条；服务端交易总数=%s' % (ok, total)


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
