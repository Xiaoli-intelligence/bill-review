# -*- coding: utf-8 -*-
"""中国工商银行「借记账户历史明细」解析（xlsx / 同表头 CSV）。

表头（第 3 行左右）：交易日期,账号,储种,序号,币种,钞汇,摘要,地区,,收入/支出金额,余额,对方户名,对方账号,,渠道
收入/支出金额为带符号数字：负=支出、正=收入。
"""
from .base import norm_dt, parse_signed, clean, original, valid_dt, looks_number

SOURCE = 'icbc'


def detect(headers):
    hs = set((h or '').strip() for h in headers)
    return '交易日期' in hs and '摘要' in hs and ('收入/支出金额' in hs or '对方户名' in hs)


def parse(rows):
    out = []
    for r in rows:
        dt = norm_dt(r.get('交易日期'))
        raw_amt = clean(r.get('收入/支出金额'))
        if not valid_dt(dt) or not looks_number(raw_amt):
            continue
        amt = parse_signed(raw_amt)
        summary = clean(r.get('摘要'))
        cp = clean(r.get('对方户名'))
        note_bits = []
        if clean(r.get('余额')):
            note_bits.append('余额:' + clean(r.get('余额')))
        if clean(r.get('地区')):
            note_bits.append('地区:' + clean(r.get('地区')))
        if clean(r.get('渠道')):
            note_bits.append('渠道:' + clean(r.get('渠道')))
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
            'payment_channel': clean(r.get('渠道')),
            'note': ' | '.join(note_bits),
            'original_record': original(r),
        })
    return out
