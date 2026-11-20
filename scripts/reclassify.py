#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reclassify —— 对已入库/已分类数据做「收入漏记 + 跨源重复支出」两项修复，并输出对账报告。

背景（口径）：
  * 「他行汇入 / 汇入汇款」此类语义上一定是入账的流水，过去一律按「中性/账户互转」处理，
    导致 HR 代发工资、公司回款等真收入被漏记为中性。现按对手方重判：外部付款方→收入。
  * 微信/支付宝的支付若用银行卡扣款，会在银行卡流水中再记一笔（财付通/支付宝（中国）等通道），
    两份账单都导入时同一笔消费被算两次；此前跨源去重只覆盖招行，未覆盖工行。

用法：
  python3 scripts/reclassify.py                 # 只出报告 + 写 build/classified.fixed.csv（不动库）
  python3 scripts/reclassify.py --write         # 备份后把修复结果写回 build/billkit.db
  python3 scripts/reclassify.py --db X --outdir Y
"""
import argparse, json, os, shutil, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from billkit import core  # noqa: E402


def _amt(r):
    try:
        return abs(float(r.get('amount') or 0))
    except Exception:
        return 0.0


def load_rows(db):
    con = sqlite3.connect(db)
    rows, ids = [], []
    for rid, js in con.execute("SELECT id, json FROM rows ORDER BY dt, id"):
        d = json.loads(js)
        d['_rowid'] = rid
        rows.append(d)
        ids.append(rid)
    con.close()
    return rows, ids


def totals(rows):
    inc = sum(_amt(r) for r in rows if r.get('type') == 'income')
    exp = sum(_amt(r) for r in rows if r.get('type') == 'expense')
    neu = sum(_amt(r) for r in rows if r.get('type') == 'neutral')
    return inc, exp, neu


def report(tag, rows):
    inc, exp, neu = totals(rows)
    print(f"  [{tag}] 收入 {inc:>12,.2f} | 支出 {exp:>12,.2f} | 净(i-e) {inc-exp:>+12,.2f} | 中性 {neu:>12,.2f}")
    return inc, exp


def write_db(db, rows):
    bak = db + '.bak'
    shutil.copy2(db, bak)
    con = sqlite3.connect(db)
    try:
        con.execute("BEGIN")
        con.execute("DELETE FROM rows")
        for r in rows:
            rid = r.get('_rowid')
            if not rid:
                continue
            d = {k: v for k, v in r.items() if k != '_rowid'}
            dt = (d.get('datetime') or '')[:10]
            con.execute("INSERT INTO rows(id,dt,json,account) VALUES(?,?,?,?)",
                        (rid, dt, json.dumps(d, ensure_ascii=False), 'local'))
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return bak


def main():
    ap = argparse.ArgumentParser(description='修复收入漏记/跨源重复并出对账报告')
    ap.add_argument('--db', default=os.path.join(ROOT, 'build', 'billkit.db'))
    ap.add_argument('--outdir', default=os.path.join(ROOT, 'build'))
    ap.add_argument('--write', action='store_true', help='备份后写回数据库')
    ns = ap.parse_args()

    rows, _ids = load_rows(ns.db)
    print(f"读入 {len(rows)} 行：{ns.db}")
    print("== 修复前 =="); bi, be = report('原', rows)

    rows, fixed = core.repair_classification(rows)
    print(f"\n① 收入重判（他行汇入/汇入汇款 → 按对手方）：{fixed} 条改为收入")
    # 列出新增收入项
    added = [r for r in rows if r.get('classify_by') == 'income-source']
    for r in sorted(added, key=lambda x: -_amt(x)):
        print(f"    + {_amt(r):>10,.2f}  {r.get('datetime','')[:10]}  {r.get('counterparty','')[:34]}  → {r.get('purpose_l2')}")
    print("   新增收入合计：%.2f" % sum(_amt(r) for r in added))

    rows, dup = core.dedupe_rows(rows)
    rows, cross = core.cross_source_dedupe(rows)
    print(f"\n② 跨源去重（工行+招行 vs 微信/支付宝，同额同日）：内部去重 {dup} 条，跨源 {cross} 条")

    print("\n== 修复后 =="); inc2, exp2 = report('修', rows)
    print(f"\n净流出：{bi-be:+,.2f} → {inc2-exp2:+,.2f}（跨约 4.5 年）")

    os.makedirs(ns.outdir, exist_ok=True)
    csv_rows = [{k: v for k, v in r.items() if k != '_rowid'} for r in rows]
    core.write_classified(csv_rows, ns.outdir)
    print("已写修复后 classified.csv ->", os.path.join(ns.outdir, 'classified.csv'))

    if ns.write:
        bak = write_db(ns.db, rows)
        print("已写回数据库（备份：%s），现 %d 行" % (bak, len(rows)))
    else:
        print("（未写回数据库；需要时加 --write）")
    return 0


if __name__ == '__main__':
    sys.exit(main())
