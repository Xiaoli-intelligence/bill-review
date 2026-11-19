# -*- coding: utf-8 -*-
"""复核队列：只含 needs_review=1 的行，供人工复核。"""
import csv, os

NAME = 'review'
OUTPUT = 'review_queue.csv'
from ..core import CLS_EXTRA


def run(rows, outdir):
    rq = [r for r in rows if r.get('needs_review') == '1']
    cols = []
    for r in rows:
        for k in r.keys():
            if k not in cols: cols.append(k)
    for e in CLS_EXTRA:
        if e not in cols: cols.append(e)
    with open(os.path.join(outdir, 'review_queue.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in rq: w.writerow(r)
    return OUTPUT
