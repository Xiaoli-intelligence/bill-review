# -*- coding: utf-8 -*-
"""招商银行「交易流水」解析（xlsx / 同表头 CSV）。

表头（中英双行）：记账日期,货币,交易金额,联机余额,交易摘要,,对手信息
交易金额为带符号数字：负=支出、正=收入。
"""
from .base import norm_dt, parse_signed, clean, original, valid_dt, looks_number

SOURCE = 'cmb'


def detect(headers):
    hs = set((h or '').strip() for h in headers)
    return '记账日期' in hs and '交易金额' in hs and '联机余额' in hs


def parse(rows):
    out = []
    for r in rows:
        dt = norm_dt(r.get('记账日期'))
        raw_amt = clean(r.get('交易金额'))
        if not valid_dt(dt) or not looks_number(raw_amt):
            continue
        amt = parse_signed(raw_amt)
        summary = clean(r.get('交易摘要'))
        cp = clean(r.get('对手信息'))
        note = '余额:' + clean(r.get('联机余额')) if clean(r.get('联机余额')) else ''
        out.append({
            'transaction_id': '',
            'source': SOURCE,
            'account': '',
            'datetime': dt,
            'amount': '%.2f' % abs(amt),
            'type': 'income' if amt >= 0 else 'expense',
            'counterparty': cp,
            'category': summary,
            'payment_method': '',
            'payment_channel': '',
            'note': note,
            'original_record': original(r),
        })
    return out
