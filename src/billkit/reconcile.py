# -*- coding: utf-8 -*-
"""资金体检 / 对账（reconcile）：把「账不平」的原因量化并给出可执行提示。

这是把本次两个口径错误固化成**产品能力**：导入/分类之后跑一次体检，产品自己告诉你
  * 有没有「疑似漏记收入」——中性流水里其实是外部付款方的入账；
  * 有没有「疑似重复支出」——银行通道扣款与钱包账单同额同日、同一笔算了两遍；
  * 净流出是否异常偏大（相对收入）。
从而杜绝「收入 51 万、支出 71 万、却查不出哪来 20 万」这种情况再次静默发生。

用法（行级，不依赖数据库）：
    from billkit.reconcile import reconcile
    rep = reconcile(rows)          # rows: 已分类行（尽量带 original_record 以恢复方向）
    rep['healthy'] / rep['checks'] / rep['totals']
"""
import json

from .core import REMITTANCE_CATS, is_income_payer, looks_invest_or_interest, resolve_duplicates


def _amt(r):
    try:
        return abs(float(r.get('amount') or 0))
    except Exception:
        return 0.0


def _direction(r):
    """恢复资金方向：优先用已分类 type；中性行从 original_record 兜底。"""
    t = r.get('type')
    if t in ('income', 'expense'):
        return t
    cat = (r.get('category') or '').strip()
    if cat in ('他行汇入', '汇入汇款'):
        return 'income'
    try:
        o = json.loads(r.get('original_record') or '{}')
    except Exception:
        o = {}
    src = r.get('source')
    if src in ('icbc', 'cmb'):
        k = '收入/支出金额' if src == 'icbc' else '交易金额'
        v = o.get(k)
        if v is None:
            return None
        s = str(v).replace(',', '').replace(' ', '').strip()
        return 'expense' if (s.startswith('-') or s.startswith('−')) else 'income'
    if src in ('wechat', 'alipay'):
        sb = (o.get('收/支') or '').strip()
        return 'income' if sb == '收入' else ('expense' if sb == '支出' else None)
    return None


def reconcile(rows):
    """对一组已分类行做资金体检，返回结构化报告（不修改 rows）。"""
    rows = list(rows or [])
    inc = sum(_amt(r) for r in rows if r.get('type') == 'income')
    exp = sum(_amt(r) for r in rows if r.get('type') == 'expense')
    neu = sum(_amt(r) for r in rows if r.get('type') == 'neutral')
    net = inc - exp

    # 1) 疑似漏记收入：仍在中性、但方向是入账、且对手方是外部付款方
    hidden = []
    for r in rows:
        if r.get('type') != 'neutral':
            continue
        cat = (r.get('category') or '').strip()
        if cat not in REMITTANCE_CATS:
            continue
        cp = (r.get('counterparty') or '').strip()
        if _direction(r) == 'income' and is_income_payer(cp) and not looks_invest_or_interest(r.get('note'), cat):
            hidden.append(r)
    hidden_sum = sum(_amt(r) for r in hidden)

    # 2) 待确认收入（已判为收入但未收录来源，需人工确认）
    pending = [r for r in rows if (r.get('purpose_l2') == '待确认收入')]
    pending_sum = sum(_amt(r) for r in pending)

    # 3) 疑似重复支出：可自动消除的高置信重复 + 需人工的模糊重叠
    _kept, duprep = resolve_duplicates(rows)
    dup_exp = [r for r in duprep['removed'] if r.get('type') == 'expense']
    dup_sum = sum(_amt(r) for r in dup_exp)
    amb_exp = [r for r in duprep['ambiguous'] if r.get('type') == 'expense']
    amb_sum = sum(_amt(r) for r in amb_exp)

    checks = []
    if hidden_sum > 0:
        checks.append({'level': 'warn', 'code': 'income_hidden',
                       'title': '疑似漏记收入', 'amount': round(hidden_sum, 2), 'count': len(hidden),
                       'hint': '这些是「汇入/入账」类的外部付款方来款，却被当中性；应判为收入。',
                       'items': [{'datetime': r.get('datetime'), 'counterparty': r.get('counterparty'),
                                  'amount': _amt(r)} for r in sorted(hidden, key=lambda x: -_amt(x))[:20]]})
    if dup_sum > 0:
        checks.append({'level': 'warn', 'code': 'expense_duplicated',
                       'title': '疑似重复支出（可自动消除）', 'amount': round(dup_sum, 2), 'count': len(dup_exp),
                       'hint': '银行卡通道扣款与微信/支付宝账单同额同日，同一笔被算两次；可自动去重。',
                       'items': [{'datetime': r.get('datetime'), 'counterparty': r.get('counterparty'),
                                  'amount': _amt(r), 'dup_of': r.get('_dup_of'), 'tier': r.get('_dup_tier')}
                                 for r in sorted(dup_exp, key=lambda x: -_amt(x))[:20]]})
    if amb_sum > 0:
        checks.append({'level': 'info', 'code': 'expense_duplicate_ambiguous',
                       'title': '疑似重复支出（需人工确认）', 'amount': round(amb_sum, 2), 'count': len(amb_exp),
                       'hint': '同额同日但对手方对不上，可能是巧合，也可能是同类消费；不自动删，请复核。',
                       'items': [{'datetime': r.get('datetime'), 'counterparty': r.get('counterparty'),
                                  'amount': _amt(r), 'dup_of': r.get('_dup_of')}
                                 for r in sorted(amb_exp, key=lambda x: -_amt(x))[:20]]})
    if pending_sum > 0:
        checks.append({'level': 'info', 'code': 'income_pending',
                       'title': '待确认收入', 'amount': round(pending_sum, 2), 'count': len(pending),
                       'hint': '已判为收入但来源未收录，请在复核队列确认为工资/经营/其他。',
                       'items': [{'datetime': r.get('datetime'), 'counterparty': r.get('counterparty'),
                                  'amount': _amt(r)} for r in sorted(pending, key=lambda x: -_amt(x))[:20]]})
    if inc > 0 and net < -0.10 * inc:
        checks.append({'level': 'warn', 'code': 'net_outflow_high',
                       'title': '净流出偏大', 'amount': round(net, 2), 'count': 1,
                       'hint': '累计净流出超过收入的 10%，建议核查是否漏记收入或有未纳入的账户。',
                       'items': []})

    healthy = not any(c['level'] == 'warn' for c in checks)
    return {
        'totals': {'income': round(inc, 2), 'expense': round(exp, 2),
                   'neutral': round(neu, 2), 'net': round(net, 2), 'rows': len(rows)},
        'healthy': healthy,
        'checks': checks,
        'auto_fixable': {'duplicates': len(dup_exp), 'amount': round(dup_sum, 2)},
    }


def format_report(rep, title='资金体检'):
    """把 reconcile 结果渲染成可读文本。"""
    t = rep['totals']
    lines = [f"== {title} ==",
             f"  收入 {t['income']:,.2f} | 支出 {t['expense']:,.2f} | 净 {t['net']:+,.2f} | 中性 {t['neutral']:,.2f} | {t['rows']} 行"]
    if rep['healthy']:
        lines.append("  结论：✅ 未发现会扭曲收支的口径问题")
    else:
        lines.append("  结论：⚠️ 发现需要处理的口径问题")
    for c in rep['checks']:
        mark = {'warn': '⚠️', 'info': 'ℹ️'}.get(c['level'], '•')
        lines.append(f"  {mark} [{c['title']}] {c['count']} 笔 / {c['amount']:,.2f} 元 —— {c['hint']}")
        for it in c.get('items', [])[:8]:
            lines.append(f"       · {str(it.get('datetime'))[:10]} {str(it.get('counterparty'))[:28]} {it.get('amount'):,.2f}")
    return "\n".join(lines)
