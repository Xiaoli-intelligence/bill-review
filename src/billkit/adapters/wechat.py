# -*- coding: utf-8 -*-
"""微信支付账单明细解析。

真实导出：文件顶部有多行说明，表头行含「交易时间」「交易对方」「收/支」等，
列名近似：交易时间,交易类型,交易对方,商品,收/支,金额(元),支付方式,当前状态,交易单号,商户单号,备注。
"""
from .base import norm_dt, parse_amount, map_type, original, valid_dt

SOURCE = 'wechat'


def detect(headers):
    hs = set(h or '' for h in headers)
    has_core = ('交易时间' in hs and '交易对方' in hs and ('收/支' in hs or '收支' in hs))
    if not has_core:
        return False
    # 微信特征列，与支付宝区分
    return ('交易类型' in hs or '商户单号' in hs or '当前状态' in hs or '商品' in hs)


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
        cat = _pick(r, '交易类型', '类型')
        cp = _pick(r, '交易对方', '对方')
        note = _pick(r, '商品', '商品说明', '备注')
        pm = _pick(r, '支付方式', '收/付款方式')
        tid = _pick(r, '交易单号', '交易订单号')
        out.append({
            'transaction_id': tid,
            'source': SOURCE,
            'account': '',
            'datetime': dt,
            'amount': '%.2f' % parse_amount(_pick(r, '金额(元)', '金额')),
            'type': map_type(tb),
            'counterparty': cp,
            'category': cat,
            'payment_method': pm,
            'payment_channel': '',
            'note': note,
            'original_record': original(r),
        })
    return out
