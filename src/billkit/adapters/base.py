# -*- coding: utf-8 -*-
"""解析适配器共享工具。"""
import json


def norm_dt(s):
    s = (s or '').strip().replace('/', '-')
    if not s:
        return ''
    if len(s) == 10:
        s += ' 00:00:00'
    return s[:19]


def parse_amount(s):
    if s is None:
        return 0.0
    t = str(s)
    for ch in ('¥', '￥', ',', ' ', '元', 'CNY', 'RMB'):
        t = t.replace(ch, '')
    t = t.strip()
    if not t:
        return 0.0
    try:
        return abs(float(t))
    except Exception:
        return 0.0


def map_type(s):
    s = (s or '').strip()
    if s in ('收入', '收入', 'deposit', 'in'):
        return 'income'
    if s in ('支出', 'expense', 'out'):
        return 'expense'
    if s in ('不计收支', '其他', 'transfer', 'neutral', ''):
        return 'neutral'
    return 'neutral'


def original(r):
    try:
        return json.dumps(r, ensure_ascii=False)
    except Exception:
        return '{}'
