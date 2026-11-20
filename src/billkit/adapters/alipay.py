# -*- coding: utf-8 -*-
"""支付宝账单解析。

导出表头近似：交易时间,交易分类,交易对方,商品说明,收/支,金额,收/付款方式,交易状态,交易订单号,商家订单号,备注。
"""
from .base import norm_dt, parse_amount, map_type, original, valid_dt

SOURCE = 'alipay'


def detect(headers):
    hs = set(h or '' for h in headers)
    has_core = ('交易时间' in hs and '交易对方' in hs and ('收/支' in hs or '收支' in hs))
    if not has_core:
        return False
    return ('交易分类' in hs or '商品说明' in hs or '交易订单号' in hs or '收/付款方式' in hs)


def _pick(r, *keys):
    for k in keys:
        if k in r and r.get(k) not in (None, ''):
            return r.get(k)
    return ''


def parse(rows):
    out = []
    for r in rows:
        dt = norm_dt(_pick(r, '交易时间', '时间'))
        if not valid_dt(dt):
            continue
        tb = _pick(r, '收/支', '收支')
        cat = _pick(r, '交易分类', '类型')
        cp = _pick(r, '交易对方', '对方')
        note = _pick(r, '商品说明', '商品', '备注')
        pm = _pick(r, '收/付款方式', '支付方式')
        tid = _pick(r, '交易订单号', '交易单号')
        out.append({
            'transaction_id': tid,
            'source': SOURCE,
            'account': '',
            'datetime': dt,
            'amount': '%.2f' % parse_amount(_pick(r, '金额', '金额(元)')),
            'type': map_type(tb),
            'counterparty': cp,
            'category': cat,
            'payment_method': pm,
            'payment_channel': '',
            'note': note,
            'original_record': original(r),
        })
    return out
