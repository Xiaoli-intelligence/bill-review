# -*- coding: utf-8 -*-
"""木木记账模板（xlsx，14 列）。需要 openpyxl。"""
import os

NAME = 'mumu'
OUTPUT = 'mumu_import.xlsx'


def run(rows, outdir):
    try:
        import openpyxl
    except ImportError:
        import sys
        print('warn: openpyxl 缺失，跳过 mumu_import.xlsx', file=sys.stderr)
        return None
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = '记账'
    ws.append(['账单时间','类型','分类','子分类','金额','账本','账户1','账户2','备注','账单图片','报销','优惠','标签','成员'])
    for r in rows:
        mt = {'income':'收入','expense':'支出'}.get((r.get('type') or '').strip(), '转账')
        ws.append([r.get('datetime'), mt, r.get('purpose_l1'), r.get('purpose_l2'),
                   float(r.get('amount') or 0), '日常生活', r.get('account'), None,
                   (r.get('counterparty') or '') + ' ' + (r.get('note') or ''),
                   None, None, None, '需复核' if r.get('needs_review') == '1' else None, None])
    wb.save(os.path.join(outdir, OUTPUT))
    return OUTPUT
