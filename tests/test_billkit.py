#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""billkit 自检：单元 + 适配器 + 批次 + 知识库 + 导出 + CLI 退出码。

直接 `python3 tests/test_billkit.py` 运行；内部把 src 加入 sys.path。
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
sys.path.insert(0, SRC)

from billkit import core, adapters, knowledge, batch, exporters, cli  # noqa: E402

SAMPLE = os.path.join(ROOT, 'sample', 'ledger.sample.csv')
WECHAT_RAW = os.path.join(ROOT, 'sample', 'raw', 'wechat.raw.csv')
ALIPAY_RAW = os.path.join(ROOT, 'sample', 'raw', 'alipay.raw.csv')


def _run_cli(args):
    env = dict(os.environ, PYTHONPATH=SRC)
    return subprocess.run([sys.executable, '-m', 'billkit'] + args,
                          capture_output=True, text=True, env=env)


def test_sample_all():
    out = tempfile.mkdtemp(prefix='billkit_all_')
    r = _run_cli(['all', '--input', SAMPLE, '--out', out, '--json'])
    assert r.returncode == 0, r.stderr
    stats = json.load(open(os.path.join(out, 'stats.json'), encoding='utf-8'))
    assert stats['total'] > 0
    assert stats['auto'] + stats['review'] == stats['total']
    assert stats['auto_pct'] + stats['review_pct'] == 100.0 or abs(stats['auto_pct'] + stats['review_pct'] - 100.0) < 0.2
    for f in ['classified.csv', 'review_queue.csv', 'beancount.bean', 'firefly.csv', 'stats.json', 'batch.json']:
        assert os.path.exists(os.path.join(out, f)), 'missing ' + f
    mf = json.load(open(os.path.join(out, 'batch.json'), encoding='utf-8'))
    assert mf['schema'] == 'billkit.batch/1'
    assert mf['input']['rows'] == stats['total']
    return stats


def test_generic_adapter():
    source, rows = adapters.load_file(SAMPLE)
    assert source == 'generic', source
    assert len(rows) == 51, len(rows)
    assert set(['datetime', 'amount', 'type', 'counterparty', 'source']).issubset(rows[0].keys())


def test_wechat_adapter():
    source, rows = adapters.load_file(WECHAT_RAW)
    assert source == 'wechat', source
    assert len(rows) == 3, len(rows)
    r0 = rows[0]
    assert r0['datetime'] == '2025-01-05 08:12:00', r0['datetime']
    assert r0['amount'] == '38.50', r0['amount']
    assert r0['type'] == 'expense', r0['type']
    assert r0['counterparty'] == '美团外卖'
    # 不计收支 -> neutral
    assert rows[1]['type'] == 'neutral', rows[1]['type']


def test_alipay_adapter():
    source, rows = adapters.load_file(ALIPAY_RAW)
    assert source == 'alipay', source
    assert len(rows) == 3, len(rows)
    assert rows[0]['amount'] == '32.00'
    assert rows[0]['category'] == '餐饮美食'
    inc = [r for r in rows if r['type'] == 'income']
    assert len(inc) == 1 and inc[0]['amount'] == '8000.00', inc


def test_knowledge_compounding():
    base = [{
        'transaction_id': 'T1', 'source': 'alipay', 'account': '', 'datetime': '2025-02-01 10:00:00',
        'amount': '99.00', 'type': 'expense', 'counterparty': '测试商户', 'category': '商户消费',
        'payment_method': '', 'payment_channel': '', 'note': '', 'original_record': '{}',
    }]
    before = core.classify_rows(base, knowledge={})
    assert before[0]['needs_review'] == '1', before[0]
    kb = knowledge.learn_from_rows([{
        'counterparty': '测试商户', 'purpose_l1': '餐饮', 'purpose_l2': '正餐', 'needs_review': '0',
    }])
    assert '测试商户' in kb and kb['测试商户']['l1'] == '餐饮'
    after = core.classify_rows(base, knowledge=kb)
    assert after[0]['needs_review'] == '0', after[0]
    assert after[0]['classify_by'] == 'knowledge', after[0]


def test_batch_idempotent_and_diff():
    out1 = tempfile.mkdtemp(prefix='billkit_b1_')
    out2 = tempfile.mkdtemp(prefix='billkit_b2_')
    assert _run_cli(['all', '--input', SAMPLE, '--out', out1]).returncode == 0
    assert _run_cli(['all', '--input', SAMPLE, '--out', out2]).returncode == 0
    m1 = json.load(open(os.path.join(out1, 'batch.json'), encoding='utf-8'))
    m2 = json.load(open(os.path.join(out2, 'batch.json'), encoding='utf-8'))
    assert m1['input']['sha256'] == m2['input']['sha256']
    assert m1['stats'] == m2['stats']  # 同输入 -> 幂等
    d = batch.diff_manifests(m1, m2)
    assert d['rows_delta'] == 0
    assert d['changed_stats'] == {}


def test_incremental_filter():
    rows = [{'datetime': '2025-01-01 00:00:00'}, {'datetime': '2025-01-05 00:00:00'},
            {'datetime': '2025-01-10 00:00:00'}]
    kept, info = batch.filter_incremental(rows, {'window': {'max': '2025-01-05 00:00:00'}})
    assert len(kept) == 1 and kept[0]['datetime'].startswith('2025-01-10'), kept
    assert info['dropped'] == 2 and info['since'] == '2025-01-05 00:00:00'


def test_dedupe():
    rows = [
        {'datetime': '2025-01-01 00:00:00', 'amount': '10.00', 'type': 'expense', 'counterparty': 'A'},
        {'datetime': '2025-01-01 00:00:00', 'amount': '10.0', 'type': 'expense', 'counterparty': 'A'},
        {'datetime': '2025-01-02 00:00:00', 'amount': '10.00', 'type': 'expense', 'counterparty': 'A'},
    ]
    kept, removed = core.dedupe_rows(rows)
    assert len(kept) == 2 and removed == 1, (len(kept), removed)


def test_export_targets():
    out = tempfile.mkdtemp(prefix='billkit_exp_')
    assert _run_cli(['all', '--input', SAMPLE, '--out', out, '--targets', 'firefly', '--json']).returncode == 0
    produced = exporters.run_exporters(core.read_csv(os.path.join(out, 'classified.csv')), out, ['firefly'])
    assert set(produced.keys()) == {'firefly.csv'}, produced
    assert os.path.exists(os.path.join(out, 'firefly.csv'))
    assert not os.path.exists(os.path.join(out, 'beancount.bean'))


def test_profile_targets():
    out = tempfile.mkdtemp(prefix='billkit_prof_')
    prof = os.path.join(out, 'p.json')
    with open(prof, 'w', encoding='utf-8') as f:
        json.dump({'targets': ['firefly']}, f)
    r = _run_cli(['all', '--input', SAMPLE, '--out', out, '--profile', prof, '--json'])
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert set([k for k, v in d['outputs'].items() if v]) == {'firefly.csv'}, d['outputs']
    assert os.path.exists(os.path.join(out, 'firefly.csv'))
    assert not os.path.exists(os.path.join(out, 'beancount.bean'))


def test_cli_exit_codes():
    r = _run_cli(['detect', '--input', '/nonexistent/bill.csv'])
    assert r.returncode == 2, (r.returncode, r.stderr)
    out = tempfile.mkdtemp(prefix='billkit_badtgt_')
    r2 = _run_cli(['all', '--input', SAMPLE, '--out', out, '--targets', 'bogus'])
    assert r2.returncode == 2, (r2.returncode, r2.stderr)


def main():
    tests = [test_sample_all, test_generic_adapter, test_wechat_adapter, test_alipay_adapter,
             test_knowledge_compounding, test_batch_idempotent_and_diff, test_incremental_filter,
             test_dedupe, test_export_targets, test_profile_targets, test_cli_exit_codes]
    passed = 0
    for t in tests:
        t()
        passed += 1
        print('  ok - %s' % t.__name__)
    print('OK %d/%d tests passed' % (passed, len(tests)))


if __name__ == '__main__':
    main()
