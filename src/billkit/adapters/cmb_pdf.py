# -*- coding: utf-8 -*-
"""招商银行 PDF 流水适配器（依赖 pdftotext -layout）。"""
import re, subprocess

DATE = re.compile(r'^\s*(\d{4}-\d{2}-\d{2})\s+CNY\s+(-?[\d,]+\.\d{2})\s+(-?[\d,]+\.\d{2})\s+(\S+)\s*(.*)$')
SKIP_START = ('记账日期', 'Date', '招商银行交易流水', 'Account', 'Sub Branch', 'Name', '申请时间', '账户类型')


def parse(path):
    txt = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True).stdout
    rows = []
    last = None
    for line in txt.splitlines():
        m = DATE.match(line)
        if m:
            d, amt, bal, cat, tail = m.groups()
            a = float(amt.replace(',', ''))
            row = {
                'source': 'cmb', 'datetime': d, 'amount': '%.2f' % abs(a),
                'type': 'income' if a > 0 else ('expense' if a < 0 else 'neutral'),
                'category': cat.strip(), 'counterparty': tail.strip(), 'note': '',
                'payment_method': '', 'payment_channel': '', 'original_record': '{}',
            }
            rows.append(row)
            last = row
        else:
            s = line.strip()
            if not s or s.startswith(SKIP_START) or 'Transaction' in s or '合计' in s or '小计' in s:
                continue
            if last is not None and len(s) < 90 and not s.replace(',', '').replace('.', '').isdigit():
                last['counterparty'] = (last['counterparty'] + ' ' + s).strip()
    return rows
