# -*- coding: utf-8 -*-
"""配置驱动的列映射适配器：把任意表头的数据（发票 / 对账单 / 其他 CSV）映射到规范化字段。

供非账单 profile 复用同一引擎。mapping 结构：
{
  "header_row": 0,                     # 可选；缺省取第一非空行
  "columns": {"date":"交易日期","amount":"金额","type":null,
               "counterparty":"对方","category":"摘要","note":"备注","account":"账号"},
  "amount_mode": "signed" | "separate", # signed=带符号单列；separate=金额列+类型列
  "type_map": {"收入":"income","支出":"expense"},  # separate 时用
  "defaults": {"source":"statement"}
}
"""
from .base import norm_dt, parse_signed, map_type, clean, original, valid_dt


def parse_with_mapping(rows, mapping):
    mapping = mapping or {}
    cols = mapping.get('columns') or {}
    header_idx = mapping.get('header_row')
    if header_idx is None:
        header_idx = 0
        for i, row in enumerate(rows):
            if any(str(c).strip() for c in row):
                header_idx = i
                break
    headers = [str(c).strip() for c in rows[header_idx]]
    mode = mapping.get('amount_mode', 'signed')
    defaults = mapping.get('defaults') or {}
    tmap = mapping.get('type_map') or {}
    out = []
    for row in rows[header_idx + 1:]:
        if not any(str(c).strip() for c in row):
            continue
        rec = {headers[k]: (row[k] if k < len(row) else '') for k in range(len(headers)) if headers[k]}

        def g(field):
            col = cols.get(field)
            return clean(rec.get(col, '')) if col else ''

        dt = norm_dt(g('date'))
        if not valid_dt(dt):
            continue
        if mode == 'separate':
            amt = abs(parse_signed(g('amount')))
            tv = g('type')
            typ = tmap.get(tv) or (map_type(tv) if tv else 'expense')
            if typ == 'neutral' and not tmap:
                typ = 'expense'
        else:
            s = parse_signed(g('amount'))
            amt = abs(s)
            typ = 'income' if s >= 0 else 'expense'
        out.append({
            'transaction_id': '',
            'source': defaults.get('source', 'statement'),
            'account': g('account'),
            'datetime': dt,
            'amount': '%.2f' % amt,
            'type': typ,
            'counterparty': g('counterparty'),
            'category': g('category'),
            'payment_method': '',
            'payment_channel': '',
            'note': g('note'),
            'original_record': original(rec),
        })
    return out
