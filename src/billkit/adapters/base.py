# -*- coding: utf-8 -*-
"""解析适配器共享工具。"""
import json
import re


def clean(v):
    """转字符串并压掉换行/多余空白。"""
    if v is None:
        return ''
    return ' '.join(str(v).replace('\u3000', ' ').split())


def norm_dt(s):
    s = clean(s).replace('/', '-')
    if not s:
        return ''
    if len(s) == 10:
        s += ' 00:00:00'
    # Excel 序列号（纯数字）
    try:
        if s.replace('.', '', 1).isdigit() and float(s) > 20000:
            from datetime import datetime, timedelta
            return (datetime(1899, 12, 30) + timedelta(days=float(s))).strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        pass
    return s[:19]


def parse_amount(s):
    """取绝对值金额。"""
    if s is None:
        return 0.0
    t = str(s)
    for ch in ('¥', '￥', ',', ' ', '元', 'CNY', 'RMB', '+'):
        t = t.replace(ch, '')
    try:
        return abs(float(t.strip()))
    except Exception:
        return 0.0


def parse_signed(s):
    """保留符号的金额（负数=支出）。"""
    if s is None:
        return 0.0
    t = str(s).strip()
    neg = t.startswith('-') or t.startswith('−')
    for ch in ('¥', '￥', ',', ' ', '元', 'CNY', 'RMB', '+', '−'):
        t = t.replace(ch, '')
    try:
        v = float(t.strip() or 0)
    except Exception:
        v = 0.0
    return -abs(v) if neg else abs(v)


def valid_dt(s):
    return bool(re.match(r'^\d{4}-\d{2}-\d{2}', s or ''))


def looks_number(s):
    t = str(s or '')
    for ch in ('¥', '￥', ',', ' ', '元', 'CNY', 'RMB', '+'):
        t = t.replace(ch, '')
    t = t.strip()
    if t in ('', '-', '.', '−'):
        return False
    try:
        float(t)
        return True
    except Exception:
        return False


def map_type(s):
    s = clean(s)
    if s in ('收入', 'deposit', 'in'):
        return 'income'
    if s in ('支出', 'expense', 'out'):
        return 'expense'
    return 'neutral'


def original(r):
    try:
        return json.dumps(r, ensure_ascii=False)
    except Exception:
        return '{}'
