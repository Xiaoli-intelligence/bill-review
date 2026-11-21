# -*- coding: utf-8 -*-
"""billkit 命令行入口。

子命令：
  detect    识别输入账单的来源格式并预览规范化结果
  classify  读入账单（自动识别来源/已是标准 CSV）→ 分类 → classified.csv
  export    读取 classified.csv → 生成多目标导出
  all       一站式：读入 → 分类 → 导出 → 写批次清单
  ai        AI 预分类（Ollama / OpenAI 兼容网关）
  learn     把复核后的 classified_corrected.csv 沉淀进商户知识库
  diff      对比两个批次的 batch.json

约定：--json 输出机器可读结果；退出码 0=成功，2=输入/参数错误，1=运行错误。
"""
import argparse, json, os, sys

from . import __version__
from .core import (classify_rows, read_csv, write_classified, compute_stats, dedupe_rows,
                   cross_source_dedupe, repair_classification, resolve_duplicates)
from . import adapters, exporters, classify_ai
from .knowledge import load_knowledge, save_knowledge, learn_from_rows
from . import batch as batchmod


def _emit_json_or_human(obj, human_lines):
    if obj.get('_json'):
        obj = {k: v for k, v in obj.items() if k != '_json'}
        print(json.dumps(obj, ensure_ascii=False, indent=2))
    else:
        for line in human_lines:
            print(line)


def _load_input(path, mapping=None):
    """返回 (source, normalized_rows)。自动识别来源，或用 mapping 配置走列映射适配器。"""
    return adapters.load_file(path, mapping=mapping)


def _mapping(ns):
    mp = getattr(ns, 'mapping', None)
    if not mp:
        return None
    with open(mp, encoding='utf-8') as f:
        return json.load(f)


def _load_db_rows(db):
    """从 SQLite 库读取所有行（json 列）。"""
    import sqlite3
    db = db or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'build', 'billkit.db')
    con = sqlite3.connect(db)
    try:
        return [json.loads(r[0]) for r in con.execute("SELECT json FROM rows ORDER BY dt")]
    finally:
        con.close()


def _write_db_rows(db, rows):
    """备份后把行写回库（重建 rows + kv 元信息）。"""
    import shutil
    from . import workbench
    from .server import store
    db = db or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'build', 'billkit.db')
    shutil.copy2(db, db + '.bak')
    clean = [{k: v for k, v in r.items() if not k.startswith('_dup')} for r in rows]
    store.ingest(db, workbench.build_dataset(clean), account='local')


def build_parser():
    ap = argparse.ArgumentParser(prog='billkit', description='中文个人账单批量 ETL：清洗/分类/复核/多目标导出')
    ap.add_argument('--version', action='version', version='billkit ' + __version__)
    sub = ap.add_subparsers(dest='cmd', required=True)

    d = sub.add_parser('detect', help='识别输入格式并预览规范化结果')
    d.add_argument('--input', required=True)
    d.add_argument('--mapping', default=None, help='列映射配置 json（非账单数据）')
    d.add_argument('--json', action='store_true')

    c = sub.add_parser('classify', help='分类并输出 classified.csv')
    c.add_argument('--input', required=True)
    c.add_argument('--out', required=True)
    c.add_argument('--knowledge', default=None)
    c.add_argument('--profile', default=None, help='运行配置包 json（提供默认 targets/knowledge）')
    c.add_argument('--dedupe', action='store_true', help='跨渠道去重（同时间/金额/类型/对手方保留首现）')
    c.add_argument('--mapping', default=None, help='列映射配置 json（非账单数据）')
    c.add_argument('--json', action='store_true')

    e = sub.add_parser('export', help='从 classified.csv 生成多目标导出')
    e.add_argument('--classified', required=True)
    e.add_argument('--out', required=True)
    e.add_argument('--targets', default=None, help='逗号分隔：review,mumu,firefly,beancount')
    e.add_argument('--profile', default=None, help='运行配置包 json（提供默认 targets）')
    e.add_argument('--json', action='store_true')

    a = sub.add_parser('all', help='一站式：分类 + 导出 + 批次清单')
    a.add_argument('--input', required=True)
    a.add_argument('--out', required=True)
    a.add_argument('--knowledge', default=None)
    a.add_argument('--profile', default=None, help='运行配置包 json（提供默认 targets/knowledge）')
    a.add_argument('--dedupe', action='store_true', help='跨渠道去重（同时间/金额/类型/对手方保留首现）')
    a.add_argument('--mapping', default=None, help='列映射配置 json（非账单数据）')
    a.add_argument('--targets', default=None)
    a.add_argument('--incremental', default=None, help='上一批 batch.json，仅处理其窗口之后的新数据')
    a.add_argument('--no-batch', action='store_true', help='不写 batch.json 清单')
    a.add_argument('--json', action='store_true')

    ai = sub.add_parser('ai', help='AI 预分类，降低人工复核率')
    classify_ai.add_arguments(ai)

    rp = sub.add_parser('repair', help='修复历史数据的收入/中性误判并做跨源去重')
    rp.add_argument('--classified', required=True)
    rp.add_argument('--out', required=True)
    rp.add_argument('--json', action='store_true')

    rc = sub.add_parser('reconcile', help='资金体检：检测漏记收入/重复支出/净流出异动')
    rc.add_argument('--db', default=None, help='SQLite 库（默认 build/billkit.db）')
    rc.add_argument('--classified', default=None, help='已分类 CSV')
    rc.add_argument('--input', nargs='+', default=None, help='原始账单文件')
    rc.add_argument('--fix', action='store_true', help='自动去重高置信重复（仅 --db 时写回，先备份）')
    rc.add_argument('--json', action='store_true')

    lr = sub.add_parser('learn', help='把复核结果沉淀进商户知识库')
    lr.add_argument('--from', dest='src', required=True, help='复核后的 classified CSV（如 classified_corrected.csv）')
    lr.add_argument('--knowledge', required=True, help='知识库 json 路径（不存在则创建）')
    lr.add_argument('--json', action='store_true')

    mg = sub.add_parser('migrate', help='用 Flyway 执行数据库迁移')
    mg.add_argument('--db', default=None, help='SQLite 路径（默认 build/billkit.db）')
    mg.add_argument('--locations', default=None, help='迁移目录（默认 migrations/）')

    sv = sub.add_parser('serve', help='启动本地前后端服务（HTTP API + 页面）')
    sv.add_argument('--input', nargs='+', default=None, help='原始账单文件（可多个，导入到库）')
    sv.add_argument('--classified', default=None, help='已有 classified.csv（导入到库）')
    sv.add_argument('--db', default=None, help='SQLite 路径（默认 build/billkit.db）')
    sv.add_argument('--host', default='127.0.0.1')
    sv.add_argument('--port', type=int, default=8787)
    sv.add_argument('--knowledge', default=None)
    sv.add_argument('--batch', default=None)
    sv.add_argument('--open', action='store_true')

    df = sub.add_parser('diff', help='对比两个批次清单')
    df.add_argument('a', help='batch.json A')
    df.add_argument('b', help='batch.json B')
    df.add_argument('--json', action='store_true')
    return ap


def _targets(ns):
    if not getattr(ns, 'targets', None):
        return None
    return [t.strip() for t in ns.targets.split(',') if t.strip()]


def _apply_profile(ns):
    """用运行配置包补默认 targets / knowledge（显式命令行参数优先）。"""
    p = getattr(ns, 'profile', None)
    if not p:
        return
    with open(p, encoding='utf-8') as f:
        prof = json.load(f)
    if not getattr(ns, 'targets', None) and prof.get('targets'):
        t = prof['targets']
        ns.targets = ','.join(t) if isinstance(t, list) else str(t)
    if not getattr(ns, 'knowledge', None) and prof.get('knowledge'):
        ns.knowledge = prof['knowledge']
    if not getattr(ns, 'mapping', None) and prof.get('mapping'):
        ns.mapping = prof['mapping']


def dispatch(ns):
    if ns.cmd in ('classify', 'export', 'all'):
        _apply_profile(ns)
    if ns.cmd == 'version':
        print('billkit ' + __version__); return 0
    if ns.cmd == 'detect':
        source, rows = _load_input(ns.input, _mapping(ns))
        obj = {'_json': ns.json, 'ok': True, 'source': source, 'rows': len(rows),
               'sample': rows[:3]}
        _emit_json_or_human(obj, ['来源: %s' % source, '条数: %d' % len(rows),
                                  '示例: ' + json.dumps(rows[:1], ensure_ascii=False)])
        return 0
    if ns.cmd == 'classify':
        source, rows = _load_input(ns.input, _mapping(ns))
        dup = 0
        if getattr(ns, 'dedupe', False):
            rows, dup = dedupe_rows(rows)
        rows, _cross = cross_source_dedupe(rows)  # 跨源重复永远清理（同一笔卡扣+钱包）
        dup += _cross
        kb = load_knowledge(ns.knowledge)
        out = classify_rows(rows, knowledge=kb)
        os.makedirs(ns.out, exist_ok=True)
        p = write_classified(out, ns.out)
        st = compute_stats(out)
        obj = {'_json': ns.json, 'ok': True, 'source': source, 'rows': len(out),
               'dedupe_removed': dup, 'stats': st, 'classified': p}
        lines = ['来源: %s' % source, '已分类: %d 条' % len(out)]
        if dup:
            lines.append('去重移除: %d 条' % dup)
        lines.append('自动 %.1f%% / 待复核 %d (%s%%)' % (st['auto_pct'], st['review'], st['review_pct']))
        lines.append('输出: ' + p)
        _emit_json_or_human(obj, lines)
        return 0
    if ns.cmd == 'export':
        rows = read_csv(ns.classified)
        os.makedirs(ns.out, exist_ok=True)
        produced = exporters.run_exporters(rows, ns.out, _targets(ns))
        st = exporters.write_stats(rows, ns.out)
        obj = {'_json': ns.json, 'ok': True, 'outputs': produced, 'stats': st}
        _emit_json_or_human(obj, ['导出: ' + ', '.join(k for k, v in produced.items() if v),
                                  '自动 %.1f%% / 待复核 %d' % (st['auto_pct'], st['review'])])
        return 0
    if ns.cmd == 'all':
        return _cmd_all(ns)
    if ns.cmd == 'ai':
        summary = classify_ai.run(ns)
        if getattr(ns, 'json', False):
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(summary, ensure_ascii=False))
        return 0
    if ns.cmd == 'reconcile':
        from .reconcile import reconcile, format_report
        from_db = not ns.classified and not ns.input
        if ns.classified:
            rows = read_csv(ns.classified)
        elif ns.input:
            rows = []
            for p in ns.input:
                _s, r = adapters.load_file(p)
                rows.extend(classify_rows(r))
        else:
            rows = _load_db_rows(ns.db)
        if ns.fix:
            kept, duprep = resolve_duplicates(rows)
            st = duprep['stats']
            rows = kept
            if from_db:
                _write_db_rows(ns.db, rows)
            print("已自动去重：%d 笔 / %.2f 元（同源 %d、通道 %d、同品牌 %d；模糊保留 %d 笔待复核）%s" % (
                st['auto_count'], st['auto_amount'],
                st['by_tier'].get('same_source', 0), st['by_tier'].get('cross_channel', 0),
                st['by_tier'].get('cross_merchant', 0), st['ambiguous_count'],
                '（已写回库）' if from_db else ''))
        rep = reconcile(rows)
        if ns.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            print(format_report(rep))
        return 0
    if ns.cmd == 'repair':
        rows = read_csv(ns.classified)
        rows, fixed = repair_classification(rows)
        rows, dup = dedupe_rows(rows)
        rows, cross = cross_source_dedupe(rows)
        os.makedirs(ns.out, exist_ok=True)
        p = write_classified(rows, ns.out)
        st = compute_stats(rows)
        obj = {'_json': ns.json, 'ok': True, 'repaired': fixed,
               'dedupe_removed': dup + cross, 'rows': len(rows), 'stats': st, 'classified': p}
        _emit_json_or_human(obj, ['修复收入判定: %d 条' % fixed,
                                  '去重移除: %d 条' % (dup + cross),
                                  '已分类: %d 条  输出: %s' % (len(rows), p)])
        return 0
    if ns.cmd == 'learn':
        rows = read_csv(ns.src)
        existing = load_knowledge(ns.knowledge)
        merged = learn_from_rows(rows, existing)
        save_knowledge(merged, ns.knowledge)
        obj = {'_json': ns.json, 'ok': True, 'merchants': len(merged), 'knowledge': ns.knowledge}
        _emit_json_or_human(obj, ['知识库商户数: %d' % len(merged), '写入: ' + ns.knowledge])
        return 0
    if ns.cmd == 'migrate':
        from .server import migrate as migmod
        db = ns.db or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'build', 'billkit.db')
        out = migmod.migrate(db, locations=ns.locations)
        print(out.strip().splitlines()[-1] if out.strip() else 'migrate done')
        return 0
    if ns.cmd == 'serve':
        from .server.app import run as serve_run
        return serve_run(inputs=ns.input, classified=ns.classified, db=ns.db, host=ns.host,
                         port=ns.port, knowledge=ns.knowledge, batch=ns.batch, open_browser=ns.open)
    if ns.cmd == 'diff':
        obj = batchmod.diff_manifests(batchmod.read_manifest(ns.a), batchmod.read_manifest(ns.b))
        obj['_json'] = ns.json
        obj['ok'] = True
        if ns.json:
            print(json.dumps({k: v for k, v in obj.items() if k != '_json'}, ensure_ascii=False, indent=2))
        else:
            print('A: %s -> %s' % (obj['a']['window'], obj['a']['input']))
            print('B: %s -> %s' % (obj['b']['window'], obj['b']['input']))
            print('行数变化: %+d' % obj['rows_delta'])
            for k, v in obj['changed_stats'].items():
                print('  %s: %s -> %s' % (k, v['a'], v['b']))
        return 0
    raise ValueError('未知子命令: %s' % ns.cmd)


def _cmd_all(ns):
    source, rows = _load_input(ns.input, _mapping(ns))
    inc = None
    if ns.incremental:
        prior = batchmod.read_manifest(ns.incremental)
        rows, inc = batchmod.filter_incremental(rows, prior)
    dup = 0
    if getattr(ns, 'dedupe', False):
        rows, dup = dedupe_rows(rows)
    rows, _cross = cross_source_dedupe(rows)  # 跨源重复永远清理（同一笔卡扣+钱包）
    dup += _cross
    kb = load_knowledge(ns.knowledge)
    out = classify_rows(rows, knowledge=kb)
    os.makedirs(ns.out, exist_ok=True)
    write_classified(out, ns.out)
    produced = exporters.run_exporters(out, ns.out, _targets(ns))
    st = exporters.write_stats(out, ns.out)
    manifest_path = None
    if not ns.no_batch:
        params = {'targets': _targets(ns) or exporters.DEFAULT,
                  'knowledge': bool(ns.knowledge),
                  'incremental': inc,
                  'dedupe_removed': dup}
        mf = batchmod.make_manifest(ns.input, source, out, params, st,
                                   [k for k, v in produced.items() if v], __version__)
        manifest_path = batchmod.write_manifest(ns.out, mf)
    obj = {'_json': ns.json, 'ok': True, 'source': source, 'rows': len(out),
           'dedupe_removed': dup, 'stats': st, 'outputs': produced, 'incremental': inc, 'batch': manifest_path}
    lines = ['来源: %s' % source,
             '批次: %d 条  |  自动 %.1f%%  |  待复核 %d (%s%%)' % (len(out), st['auto_pct'], st['review'], st['review_pct'])]
    if inc:
        lines.append('增量: 自 %s 起，保留 %d / 丢弃 %d' % (inc.get('since'), inc.get('kept'), inc.get('dropped')))
    if dup:
        lines.append('去重移除: %d 条' % dup)
    lines.append('导出: ' + ', '.join(k for k, v in produced.items() if v))
    if manifest_path:
        lines.append('批次清单: ' + manifest_path)
    _emit_json_or_human(obj, lines)
    return 0


def _err(ns, e):
    if getattr(ns, 'json', False):
        print(json.dumps({'ok': False, 'error': str(e)}, ensure_ascii=False))
    else:
        print('error: %s' % e, file=sys.stderr)


def main(argv=None):
    ap = build_parser()
    ns = ap.parse_args(argv)
    try:
        return dispatch(ns)
    except (FileNotFoundError, ValueError) as e:
        _err(ns, e); return 2
    except SystemExit:
        raise
    except Exception as e:
        _err(ns, e); return 1


if __name__ == '__main__':
    sys.exit(main())
