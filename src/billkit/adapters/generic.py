# -*- coding: utf-8 -*-
"""通用/已规范化 CSV：直接透传。

适用于已按 billkit 标准字段导出的账本（含 transaction_id/source/datetime/amount/type/counterparty 等），
也用于工行/招行等银行把账目整理成标准 CSV 后的入口。
"""
from .base import norm_dt, parse_amount, map_type

SOURCE = 'generic'

NORMALIZED = {'source', 'datetime', 'amount', 'type', 'counterparty'}


def detect(headers):
    return NORMALIZED.issubset(set(h or '' for h in headers))


def parse(rows):
    out = []
    for r in rows:
        dt = norm_dt(r.get('datetime'))
        if not dt:
            continue
        out.append({
            'transaction_id': r.get('transaction_id', ''),
            'source': (r.get('source') or 'generic').strip(),
            'account': r.get('account', ''),
            'datetime': dt,
            'amount': '%.2f' % parse_amount(r.get('amount')),
            'type': (r.get('type') or map_type('')).strip(),
            'counterparty': r.get('counterparty', ''),
            'category': r.get('category', ''),
            'payment_method': r.get('payment_method', ''),
            'payment_channel': r.get('payment_channel', ''),
            'note': r.get('note', ''),
            'original_record': r.get('original_record', '{}'),
        })
    return out
