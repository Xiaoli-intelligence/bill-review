# -*- coding: utf-8 -*-
"""Firefly III CSV。"""
import csv, os

NAME = 'firefly'
OUTPUT = 'firefly.csv'


def run(rows, outdir):
    with open(os.path.join(outdir, OUTPUT), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['date','amount','description','category','source_account','destination_account','type'])
        for r in rows:
            mt = {'income':'deposit','expense':'withdrawal'}.get((r.get('type') or '').strip(), 'transfer')
            w.writerow([(r.get('datetime') or '')[:10], '%.2f' % float(r.get('amount') or 0),
                        r.get('counterparty') or r.get('purpose_l2') or '', r.get('purpose_l1'), r.get('account'), '', mt])
    return OUTPUT


VALID_TYPES = {'withdrawal', 'deposit', 'transfer'}
REQUIRED_COLS = ['date', 'amount', 'description', 'type']


def validate_csv(path):
    """校验 Firefly III 导入 CSV 契约，返回 (fieldnames, issues)。"""
    import csv as _csv
    import re as _re
    with open(path, encoding='utf-8-sig') as f:
        reader = _csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)
    issues = []
    for c in REQUIRED_COLS:
        if c not in fields:
            issues.append('缺列: ' + c)
    for i, r in enumerate(rows, 1):
        if not _re.match(r'^\d{4}-\d{2}-\d{2}$', (r.get('date') or '').strip()):
            issues.append('第%d行日期非法: %r' % (i, r.get('date')))
        try:
            float(r.get('amount') or '')
        except Exception:
            issues.append('第%d行金额非法: %r' % (i, r.get('amount')))
        if (r.get('type') or '') not in VALID_TYPES:
            issues.append('第%d行类型非法: %r' % (i, r.get('type')))
    return fields, rows, issues


def live_import(csv_path, url, token, timeout=30):
    """把 firefly.csv 通过 Firefly III REST API 写入并读回总数。

    返回 (ok_count_or_None, message)。url/token 为空时返回 (None, '未配置')。
    """
    import json as _json
    import urllib.request as _u
    import csv as _csv
    url = (url or '').rstrip('/')
    if not url or not token:
        return None, '未配置 FIREFLY_URL/FIREFLY_TOKEN'
    with open(csv_path, encoding='utf-8-sig') as f:
        rows = list(_csv.DictReader(f))
    ok = 0
    for r in rows:
        body = {'transactions': [{
            'type': r['type'], 'date': r['date'], 'amount': str(r['amount']),
            'description': r.get('description') or '',
            'category_name': r.get('category') or None,
        }]}
        req = _u.Request(url + '/api/v1/transactions', data=_json.dumps(body).encode('utf-8'),
                         headers={'Content-Type': 'application/json',
                                  'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
        try:
            with _u.urlopen(req, timeout=timeout) as resp:
                if 200 <= resp.status < 300:
                    ok += 1
        except Exception as e:
            return ok, '导入第%d条失败: %s' % (ok + 1, e)
    total = None
    try:
        req = _u.Request(url + '/api/v1/transactions?limit=1',
                         headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
        with _u.urlopen(req, timeout=timeout) as resp:
            meta = _json.load(resp).get('meta', {}).get('pagination', {})
        total = meta.get('total')
    except Exception:
        pass
    return ok, '已导入 %d 条；服务端交易总数=%s' % (ok, total)
