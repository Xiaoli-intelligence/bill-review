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
