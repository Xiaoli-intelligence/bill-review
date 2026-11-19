# -*- coding: utf-8 -*-
"""beancount 文本账本（含 open 指令）。"""
import os

NAME = 'beancount'
OUTPUT = 'beancount.bean'

ACC = {'餐饮':'Expenses:Food','交通出行':'Expenses:Transport','购物日用':'Expenses:Shopping','居住':'Expenses:Housing',
       '生活服务':'Expenses:Services','娱乐休闲':'Expenses:Leisure','医疗健康':'Expenses:Medical','教育学习':'Expenses:Education',
       '旅游住宿':'Expenses:Travel','人情往来':'Expenses:Gifts','金融保险':'Expenses:Financial','退款/冲正':'Expenses:Refund',
       '收入':'Income:Income','投资理财':'Assets:Investment','转账还款':'Assets:Transfer'}
ASSET = {'微信零钱':'Assets:WeChat','微信零钱通':'Assets:WeChat','支付宝':'Assets:Alipay','支付宝花呗':'Liabilities:Huabei',
         '支付宝余额宝':'Assets:YuEbao','工商银行':'Assets:ICBC','招商银行':'Assets:CMB'}


def run(rows, outdir):
    esc = lambda s: (s or '').replace('"', "'")
    body = []; used = set()
    for r in rows:
        d = (r.get('datetime') or '')[:10]
        try: amt = float(r.get('amount') or 0)
        except Exception: amt = 0.0
        src = ASSET.get(r.get('account'), 'Assets:Other')
        payee = esc(r.get('counterparty')); narr = '#' + esc(r.get('purpose_l1'))
        meta = '  category: "%s/%s"' % (esc(r.get('purpose_l1')), esc(r.get('purpose_l2')))
        if (r.get('type') or '').strip() == 'income':
            a, b = src, 'Income:Income'
        elif (r.get('type') or '').strip() == 'neutral' or r.get('purpose_l1') in ('转账还款','投资理财'):
            a, b = ACC.get(r.get('purpose_l1'), 'Assets:Transfer'), src
        else:
            a, b = ACC.get(r.get('purpose_l1'), 'Expenses:Other'), src
        used.add(a); used.add(b)
        body.append('%s * "%s" "%s"\n  %s  %.2f CNY\n  %s  %.2f CNY\n%s' % (d, payee, narr, a, amt, b, -amt, meta))
    head = ['option "title" "个人账单"', 'option "operating_currency" "CNY"', '']
    head += ['2020-01-01 open %s CNY' % acct for acct in sorted(used)]
    with open(os.path.join(outdir, OUTPUT), 'w', encoding='utf-8') as f:
        f.write('\n'.join(head) + '\n\n' + '\n\n'.join(body) + '\n')
    return OUTPUT
