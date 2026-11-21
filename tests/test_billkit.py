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
ICBC_RAW = os.path.join(ROOT, 'sample', 'raw', 'icbc.raw.csv')
CMB_RAW = os.path.join(ROOT, 'sample', 'raw', 'cmb.raw.csv')
STATEMENT_RAW = os.path.join(ROOT, 'sample', 'raw', 'statement.raw.csv')
STATEMENT_MAPPING = os.path.join(ROOT, 'profiles', 'statement.mapping.json')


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


def test_icbc_adapter_csv():
    source, rows = adapters.load_file(ICBC_RAW)
    assert source == 'icbc', source
    assert len(rows) == 3, len(rows)
    assert rows[0]['type'] == 'expense' and rows[0]['amount'] == '12.10', rows[0]
    assert rows[1]['type'] == 'income' and rows[1]['amount'] == '4560.00', rows[1]
    assert rows[2]['amount'] == '49.78'


def test_cmb_adapter_csv():
    source, rows = adapters.load_file(CMB_RAW)
    assert source == 'cmb', source
    assert len(rows) == 3, len(rows)   # 中英双表头：英文表头行被跳过
    assert rows[0]['type'] == 'income' and rows[0]['amount'] == '100.00', rows[0]
    assert rows[1]['type'] == 'expense' and rows[1]['amount'] == '25.50', rows[1]
    assert rows[2]['amount'] == '2000.00'


def test_excel_roundtrip():
    import openpyxl
    d = tempfile.mkdtemp(prefix='billkit_xlsx_')
    p = os.path.join(d, 'icbc.xlsx')
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(['中国工商银行借记账户历史明细（电子版）'])
    ws.append(['交易日期', '账号', '储种', '序号', '币种', '钞汇', '摘要', '地区', '', '收入/支出金额', '余额', '对方户名', '对方账号', '', '渠道'])
    ws.append(['2025-06-04 13:29:32', 'x', '活期', '0', '人民币', '钞', '消费', '200', '', '-8.80', '100.0', '某商户', '1', '', '快捷支付'])
    ws.append(['2025-06-05 09:00:00', 'x', '活期', '0', '人民币', '钞', '他行汇入', '200', '', '1000.0', '1100.0', '某公司', '2', '', '其他'])
    wb.save(p)
    source, rows = adapters.load_file(p)
    assert source == 'icbc', source
    assert len(rows) == 2, len(rows)
    assert rows[0]['type'] == 'expense' and rows[0]['amount'] == '8.80', rows[0]
    assert rows[1]['type'] == 'income' and rows[1]['amount'] == '1000.00', rows[1]


def test_gbk_alipay():
    d = tempfile.mkdtemp(prefix='billkit_gbk_')
    p = os.path.join(d, 'ali.csv')
    text = ('导出信息：\n共2笔记录\n'
            '交易时间,交易分类,交易对方,对方账号,商品说明,收/支,金额,收/付款方式,交易状态,交易订单号,商家订单号,备注,\n'
            '2025-06-03 10:00:00,餐饮美食,星巴克,x,拿铁,支出,32.00,余额宝,交易成功,A1,B1,\n'
            '2025-06-04 11:00:00,收入,某公司,x,工资,收入,8000.00,余额,交易成功,A2,B2,\n')
    with open(p, 'wb') as f:
        f.write(text.encode('gbk'))
    source, rows = adapters.load_file(p)
    assert source == 'alipay', source
    assert len(rows) == 2, len(rows)
    assert rows[1]['type'] == 'income' and rows[1]['amount'] == '8000.00', rows[1]


def test_mapping_adapter():
    with open(STATEMENT_MAPPING, encoding='utf-8') as f:
        mapping = json.load(f)
    source, rows = adapters.load_file(STATEMENT_RAW, mapping=mapping)
    assert source == 'mapping', source
    assert len(rows) == 3, len(rows)
    assert rows[0]['type'] == 'income' and rows[0]['amount'] == '120.00', rows[0]
    assert rows[1]['type'] == 'expense' and rows[1]['amount'] == '45.60', rows[1]
    assert rows[0]['source'] == 'statement'


def test_cli_mapping():
    out = tempfile.mkdtemp(prefix='billkit_mapcli_')
    r = _run_cli(['all', '--input', STATEMENT_RAW, '--out', out, '--mapping', STATEMENT_MAPPING,
                  '--targets', 'firefly', '--json'])
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d['source'] == 'mapping' and d['rows'] == 3, d


def test_firefly_conformance():
    from billkit.exporters import firefly
    out = tempfile.mkdtemp(prefix='billkit_ff_')
    r = _run_cli(['all', '--input', SAMPLE, '--out', out, '--targets', 'firefly', '--json'])
    assert r.returncode == 0, r.stderr
    fields, rows, issues = firefly.validate_csv(os.path.join(out, 'firefly.csv'))
    assert not issues, issues
    assert len(rows) > 0 and 'date' in fields, fields


def test_firefly_live_import_stub():
    """用本地 HTTP 桩验证 Firefly REST 导入路径端到端可用（无需真实实例）。"""
    import threading, http.server, socketserver, csv as _csv
    from billkit.exporters import firefly
    posted = []

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            n = int(self.headers.get('Content-Length', 0))
            posted.append(self.rfile.read(n))
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers()
            self.wfile.write(b'{"data":{}}')

        def do_GET(self):
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers()
            self.wfile.write(('{"meta":{"pagination":{"total":%d}}}' % len(posted)).encode())

    srv = socketserver.TCPServer(('127.0.0.1', 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    out = tempfile.mkdtemp(prefix='billkit_ffstub_')
    csvp = os.path.join(out, 'ff.csv')
    with open(csvp, 'w', newline='', encoding='utf-8') as f:
        w = _csv.writer(f)
        w.writerow(['date', 'amount', 'description', 'category', 'source_account', 'destination_account', 'type'])
        w.writerow(['2025-06-01', '10.00', '测试', '餐饮', '', '', 'withdrawal'])
        w.writerow(['2025-06-02', '20.00', '测试2', '交通出行', '', '', 'withdrawal'])
    try:
        ok, msg = firefly.live_import(csvp, 'http://127.0.0.1:%d' % port, 'tok')
    finally:
        srv.shutdown()
    assert ok == 2, (ok, msg)
    assert '总数=2' in msg, msg


def test_hongbao_refund():
    rows = [{'transaction_id': 'H1', 'source': 'wechat', 'account': '', 'datetime': '2025-06-01 00:00:00',
             'amount': '5.00', 'type': 'expense', 'counterparty': '某好友', 'category': '微信红包-退款',
             'payment_method': '', 'payment_channel': '', 'note': '', 'original_record': '{}'}]
    out = core.classify_rows(rows, knowledge={})
    assert out[0]['purpose_l1'] == '退款/冲正' and out[0]['purpose_l2'] == '红包退款', out[0]


def test_make_review():
    out = os.path.join(tempfile.mkdtemp(prefix='billkit_mkrev_'), 'r.html')
    env = dict(os.environ, PYTHONPATH=SRC)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'make_review.py'),
                        '--input', SAMPLE, '--out', out], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    html = open(out, encoding='utf-8').read()
    assert '__EMBED_DATA__' in html and 'purpose_l1' in html
    assert os.path.getsize(out) > 1000


def test_workbench_dataset():
    from billkit import workbench
    rows = core.classify_rows(core.read_csv(SAMPLE))
    ds = workbench.build_dataset(rows)
    assert ds['schema'] == 'billkit.workbench/1'
    assert any(f['key'] == 'counterparty' and f.get('primary') for f in ds['fields'])
    assert any(v['id'] == 'all' for v in ds['views'])
    assert isinstance(ds['rows'][0]['needs_review'], bool)
    assert ds['stats']['total'] == len(ds['rows'])
    assert len(ds['taxonomy']) >= 10


def test_make_workbench():
    out = os.path.join(tempfile.mkdtemp(prefix='billkit_mkwb_'), 'w.html')
    env = dict(os.environ, PYTHONPATH=SRC)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'make_workbench.py'),
                        '--input', SAMPLE, '--out', out], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    html = open(out, encoding='utf-8').read()
    assert 'window.__WORKBENCH__=' in html and 'purpose_l1' in html
    assert os.path.getsize(out) > 1000


def _row(cp, cat, typ, note='', amt='3.80', src='wechat'):
    return {'transaction_id': '', 'source': src, 'account': '', 'datetime': '2025-06-01 00:00:00',
            'amount': amt, 'type': typ, 'counterparty': cp, 'category': cat,
            'payment_method': '', 'payment_channel': '', 'note': note, 'original_record': '{}'}


def test_education_false_positive():
    out = core.classify_rows([_row('新发地果蔬社区便民店林业大学店', '商户消费', 'expense', '新发地果蔬社区便民店林业大学店（林业大学')], knowledge={})
    assert out[0]['purpose_l1'] == '购物日用', out[0]
    out2 = core.classify_rows([_row('京冀7-ELEVEN', '商户消费', 'expense', '林业大学北路店')], knowledge={})
    assert out2[0]['purpose_l1'] == '购物日用', out2[0]
    out3 = core.classify_rows([_row('某书店', '商户消费', 'expense', '购买教材')], knowledge={})
    assert out3[0]['purpose_l1'] == '教育学习', out3[0]


def test_income_scholarship():
    a = core.classify_rows([_row('北京林业大学', '奖助学金', 'income', amt='315.00', src='icbc')], knowledge={})[0]
    assert a['purpose_l1'] == '收入' and a['purpose_l2'] == '奖助学金', a
    b = core.classify_rows([_row('北京林业大学', '助学金', 'income', amt='60.00', src='icbc')], knowledge={})[0]
    assert b['purpose_l2'] == '奖助学金', b
    c = core.classify_rows([_row('北京林业大学', '2507070455 (0102005)', 'income', amt='200.00', src='icbc')], knowledge={})[0]
    assert c['purpose_l1'] == '收入' and '奖助' in c['purpose_l2'], c
    d = core.classify_rows([_row('北京林业大学', '北京林业大学-退款', 'income', amt='40.00')], knowledge={})[0]
    assert d['purpose_l1'] == '退款/冲正', d


def test_campus_rules():
    a = core.classify_rows([_row('北京林业大学', '商户消费', 'expense', '微信校园卡充值')], knowledge={})[0]
    assert a['purpose_l1'] == '餐饮' and a['purpose_l2'] == '食堂', a
    b = core.classify_rows([_row('多拉打印', '商户消费', 'expense', '多拉订单31964219')], knowledge={})[0]
    assert b['purpose_l2'] == '打印复印', b
    c = core.classify_rows([_row('北京林业大学直饮水服务点', '商户消费', 'expense', '微信扫一扫充值20元')], knowledge={})[0]
    assert c['purpose_l2'] == '饮用水', c
    d = core.classify_rows([_row('某食堂', '商户消费', 'expense', '午餐')], knowledge={})[0]
    assert d['purpose_l1'] == '餐饮' and d['purpose_l2'] == '食堂', d
    e = core.classify_rows([_row('校医院', '商户消费', 'expense', '挂号')], knowledge={})[0]
    assert e['purpose_l1'] == '医疗健康', e
    f = core.classify_rows([_row('广州某公司', '转账红包', 'income', '批量付款-北京林业大学第二届wteam邓湘雷资助金', '10000.00', 'alipay')], knowledge={})[0]
    assert f['purpose_l1'] == '收入' and f['purpose_l2'] == '奖助学金', f
    g = core.classify_rows([_row('北京林业大学', '商户消费', 'expense', '羽毛球馆预约', '40.00')], knowledge={})[0]
    assert g['purpose_l1'] == '娱乐休闲' and g['purpose_l2'] == '运动', g
    h = core.classify_rows([_row('北京林业大学', '商户消费', 'expense', '220401604-平台缴费', '5900.00')], knowledge={})[0]
    assert h['purpose_l1'] == '教育学习' and h['purpose_l2'] == '学费', h
    i = core.classify_rows([_row('北京林业大学', '商户消费', 'expense', '暂无商品简介', '40.00')], knowledge={})[0]
    assert i['purpose_l1'] == '餐饮' and i['purpose_l2'] == '食堂', i
    j = core.classify_rows([_row('北京林业大学', '商户消费', 'expense', '澡堂淋浴 洗澡消费', '3.00')], knowledge={})[0]
    assert j['purpose_l1'] == '生活服务' and j['purpose_l2'] == '洗浴', j
    k = core.classify_rows([_row('北京林业大学', '商户消费', 'expense', '校园卡补卡工本费 25元', '25.00')], knowledge={})[0]
    assert k['purpose_l1'] == '生活服务' and k['purpose_l2'] == '校园卡工本费', k


def test_own_account_transfer_neutral():
    a = core.classify_rows([_row('某', '个人结汇', 'income', '', '1000000.00')], knowledge={})[0]
    assert a['type'] == 'neutral' and a['purpose_l1'] == '转账还款' and a['needs_review'] == '0', a
    b = core.classify_rows([_row('某', '理财', 'expense', '', '5000.00')], knowledge={})[0]
    assert b['type'] == 'neutral' and b['purpose_l1'] == '投资理财', b
    c = core.classify_rows([_row('某', '还款', 'expense', '', '800.00')], knowledge={})[0]
    assert c['type'] == 'neutral' and c['purpose_l1'] == '转账还款', c
    d = core.classify_rows([_row('某', '转账', 'expense', '', '100.00')], knowledge={})[0]
    assert d['type'] == 'expense' and d['purpose_l1'] == '人情往来', d  # 人对人转账算支出
    e = core.classify_rows([_row('某', '群收款', 'expense', '', '50.00')], knowledge={})[0]
    assert e['type'] == 'expense' and e['purpose_l1'] == '人情往来', e


def test_webuild():
    from billkit import workbench, webuild
    _src, rows = adapters.load_file(SAMPLE)
    rows = core.classify_rows(rows)
    ds = workbench.build_dataset(rows)
    html = webuild.assemble_embedded(ds)
    assert '<style>' in html and '__WB_BUILD__' in html and 'window.__WORKBENCH__=' in html
    assert '<!--__STYLE__-->' not in html and '<!--__SCRIPT__-->' not in html and '<!--__DATA__-->' not in html
    assert 'id="root"' in html


def test_server_health():
    import json, threading, tempfile, urllib.request, urllib.parse
    from http.server import ThreadingHTTPServer
    from billkit import workbench
    from billkit.server import app as sapp, store as sstore
    db = os.path.join(tempfile.mkdtemp(prefix='billkit_db_'), 'b.db')
    _src, rows = adapters.load_file(SAMPLE)
    rows = core.classify_rows(rows)
    sstore.ingest(db, workbench.build_dataset(rows))
    sapp.Handler.DB = db
    httpd = ThreadingHTTPServer(('127.0.0.1', 0), sapp.Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % port
    try:
        j = json.load(urllib.request.urlopen(base + '/api/health', timeout=5))
        assert j['ok'] and j['rows'] > 0, j
        b = json.load(urllib.request.urlopen(base + '/api/bootstrap', timeout=5))
        assert b['rows'], b
        req = urllib.request.Request(base + '/api/budget', data=b'{"value":5000}',
                                     headers={'Content-Type': 'application/json'}, method='POST')
        urllib.request.urlopen(req, timeout=5)
        assert json.load(urllib.request.urlopen(base + '/api/budget', timeout=5))['value'] == 5000
        rid = b['rows'][0]['_id']
        req = urllib.request.Request(base + '/api/rows/' + urllib.parse.quote(rid),
                                     data=json.dumps({'purpose_l2': '测试X'}).encode(),
                                     headers={'Content-Type': 'application/json'}, method='POST')
        resp = json.load(urllib.request.urlopen(req, timeout=5))
        assert resp['ok'] and resp['row']['purpose_l2'] == '测试X', resp
        h = urllib.request.urlopen(base + '/', timeout=5).read().decode('utf-8')
        assert '__WORKBENCH__=' in h and ('id="root"' in h or 'workbench.css' in h)
        bv = json.load(urllib.request.urlopen(base + '/api/v1/bootstrap', timeout=5))
        assert bv['rows'], bv
        import re as _re
        _m = _re.search(r'/assets/[A-Za-z0-9_.-]+\.js', h)
        if _m:
            assert urllib.request.urlopen(base + _m.group(0), timeout=5).status == 200
    finally:
        httpd.shutdown()


def test_flyway_migrations():
    import tempfile, sqlite3
    from billkit.server import migrate
    db = os.path.join(tempfile.mkdtemp(prefix='billkit_mig_'), 'm.db')
    migrate.migrate(db)
    con = sqlite3.connect(db)
    tabs = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {'rows', 'kv', 'flyway_schema_history'} <= tabs, tabs
    hist = list(con.execute("SELECT version, success FROM flyway_schema_history WHERE version='1'"))
    assert hist and hist[0][1] == 1, hist
    con.close()
    migrate.migrate(db)  # 幂等：重复执行不报错
    con = sqlite3.connect(db)
    assert len(list(con.execute("SELECT 1 FROM flyway_schema_history WHERE version='1'"))) == 1
    con.close()


def test_merchant_dict_rules():
    def cl(cp, cat='商户消费'):
        return core.classify_rows([{'source': 'wechat', 'category': cat, 'counterparty': cp, 'note': '',
                                    'type': 'expense', 'amount': '10', 'datetime': '2026-06-01',
                                    'payment_method': ''}], knowledge={})[0]
    a = cl('云快充'); assert (a['purpose_l1'], a['purpose_l2'], a['needs_review']) == ('交通出行', '充电', '0'), a
    b = cl('中国石油'); assert b['purpose_l1'] == '交通出行' and b['purpose_l2'] == '加油', b
    assert cl('新时沏')['purpose_l1'] == '餐饮'
    assert cl('奥拉电竞')['purpose_l1'] == '娱乐休闲'
    assert cl('盛大智印')['purpose_l2'] == '打印'
    assert cl('中国邮政速递物流')['purpose_l2'] == '快递'


def test_cross_source_dedupe():
    rows = [
        {'source': 'wechat', 'amount': '100.00', 'datetime': '2026-06-01 12:00:00', 'type': 'expense'},
        {'source': 'cmb', 'amount': '100.00', 'datetime': '2026-06-02', 'type': 'expense',
         'counterparty': '财付通支付科技有限公司'},
        {'source': 'cmb', 'amount': '200.00', 'datetime': '2026-06-02', 'type': 'expense'},
    ]
    kept, dropped = core.cross_source_dedupe(rows)
    assert dropped == 1 and len(kept) == 2, (dropped, len(kept))
    assert not any(r['source'] == 'cmb' and r['amount'] == '100.00' for r in kept)
    # 非银行卡不受影响
    assert any(r['source'] == 'wechat' for r in kept)


def test_merchant_dict_new_batch():
    from billkit.merchant_dict import merchant_lookup
    assert merchant_lookup('湖南证照H5 身份证') == ('生活服务', '证照办理')
    assert merchant_lookup('火山引擎订单') == ('生活服务', '云服务')
    assert merchant_lookup('佰荟达 同城外送订单') == ('餐饮', '外卖')
    assert merchant_lookup('米村拌饭') == ('餐饮', '正餐')
    assert merchant_lookup('红姐 扫二维码付款 收款方备注:二维码收款') == ('人情往来', '转账')


def test_income_from_company_remittance():
    # HR 代发工资：他行汇入 + 公司对手方 → 收入/工资
    a = core.classify_rows([_row('北京双高志信人力资源有限公司', '他行汇入', 'income', amt='8524.08', src='icbc')], knowledge={})[0]
    assert a['type'] == 'income' and a['purpose_l1'] == '收入' and a['purpose_l2'] == '工资', a
    # 公司汇入：汇入汇款 + 公司对手方 → 收入/经营收入
    b = core.classify_rows([_row('晓黎创意文化产业发展(北京)有 限公司 110963153910001', '汇入汇款', 'income', amt='30300.00', src='cmb')], knowledge={})[0]
    assert b['type'] == 'income' and b['purpose_l1'] == '收入' and b['purpose_l2'] == '经营收入', b
    # 个人汇入 → 中性（往来款），不臆测为收入
    c = core.classify_rows([_row('周瑞涵', '他行汇入', 'income', amt='19200.00', src='icbc')], knowledge={})[0]
    assert c['type'] == 'neutral' and c['purpose_l1'] == '转账还款', c
    # 同名本人 → 中性（账户互转）
    d = core.classify_rows([_row('邓湘雷 6222030200021297829', '汇入汇款', 'income', amt='20000.00', src='cmb')], knowledge={})[0]
    assert d['type'] == 'neutral', d
    # 支付平台入账 → 中性
    e = core.classify_rows([_row('支付宝（中国）网络技术有限公司', '他行汇入', 'income', amt='10000.00', src='icbc')], knowledge={})[0]
    assert e['type'] == 'neutral', e


def test_cross_source_dedupe_icbc():
    # 工行卡扣款的微信/支付宝消费，与钱包账单同额同日 → 丢工行、留钱包
    rows = [
        {'source': 'alipay', 'amount': '22999.00', 'datetime': '2026-05-06 10:00:00', 'type': 'expense'},
        {'source': 'icbc', 'amount': '22999.00', 'datetime': '2026-05-06 10:00:05', 'type': 'expense',
         'counterparty': '支付宝（中国）网络技术有限公司'},
        {'source': 'icbc', 'amount': '500.00', 'datetime': '2026-05-06 11:00:00', 'type': 'expense'},
    ]
    kept, dropped = core.cross_source_dedupe(rows)
    assert dropped == 1 and len(kept) == 2, (dropped, len(kept))
    assert not any(r['source'] == 'icbc' and r['amount'] == '22999.00' for r in kept)
    assert any(r['source'] == 'icbc' and r['amount'] == '500.00' for r in kept)


def test_resolve_duplicates_tiers():
    rows = [
        # 同源同交易单号重复（相邻两期导出重叠）
        {'source': 'wechat', 'transaction_id': 'T1', 'amount': '50', 'datetime': '2025-01-01', 'type': 'expense', 'counterparty': 'A'},
        {'source': 'wechat', 'transaction_id': 'T1', 'amount': '50', 'datetime': '2025-01-01', 'type': 'expense', 'counterparty': 'A'},
        # 跨源通道重复
        {'source': 'alipay', 'amount': '88', 'datetime': '2025-02-01', 'type': 'expense', 'counterparty': '某店'},
        {'source': 'icbc', 'amount': '88', 'datetime': '2025-02-01', 'type': 'expense', 'counterparty': '支付宝（中国）网络技术有限公司'},
        # 模糊（同额同日但对手对不上）→ 保留
        {'source': 'wechat', 'amount': '66', 'datetime': '2025-03-01', 'type': 'expense', 'counterparty': '甲'},
        {'source': 'icbc', 'amount': '66', 'datetime': '2025-03-01', 'type': 'expense', 'counterparty': '乙'},
    ]
    kept, rep = core.resolve_duplicates(rows)
    st = rep['stats']
    assert st['by_tier'].get('same_source', 0) == 1, st
    assert st['by_tier'].get('cross_channel', 0) == 1, st
    assert st['ambiguous_count'] == 1 and len(kept) == 4, (st, len(kept))


def test_repair_classification():
    rows = [
        # 历史上被错误强制成 neutral 的工资入账
        {'source': 'icbc', 'category': '他行汇入', 'counterparty': '北京双高志信人力资源有限公司',
         'type': 'neutral', 'purpose_l1': '转账还款', 'purpose_l2': '他行汇入', 'amount': '6000.00'},
        # 个人汇入保持中性
        {'source': 'icbc', 'category': '他行汇入', 'counterparty': '周瑞涵',
         'type': 'neutral', 'purpose_l1': '转账还款', 'purpose_l2': '他行汇入', 'amount': '800.00'},
        # 非汇入类不动
        {'source': 'icbc', 'category': '个人购汇', 'counterparty': '邓湘雷',
         'type': 'neutral', 'purpose_l1': '转账还款', 'purpose_l2': '购汇', 'amount': '600000.00'},
    ]
    out, changed = core.repair_classification(rows)
    assert changed == 1, changed
    assert out[0]['type'] == 'income' and out[0]['purpose_l2'] == '工资', out[0]
    assert out[1]['type'] == 'neutral', out[1]
    assert out[2]['type'] == 'neutral' and out[2]['purpose_l2'] == '购汇', out[2]
    # 幂等
    out2, changed2 = core.repair_classification(out)
    assert changed2 == 0, changed2


def test_income_sources_config():
    from billkit import income_sources
    src = income_sources.load_income_sources()
    assert income_sources.match_income_source('北京双高志信人力资源有限公司', src)['kind'] == '工资'
    assert income_sources.match_income_source('晓黎创意文化产业发展（北京）有限公司', src)['kind'] == '经营收入'
    # 招行导出对手名被截断为纯账号时，仍能按账号识别
    assert income_sources.match_income_source('限公司 110963153910001', src)['kind'] == '经营收入'
    assert income_sources.match_income_source('某个陌生人', src) is None


def test_unknown_org_inflow_to_review():
    o = core.classify_rows([_row('某某新科技有限公司', '汇入汇款', 'income', amt='8888.00', src='icbc')], knowledge={})[0]
    assert o['type'] == 'income' and o['purpose_l2'] == '待确认收入' and o['needs_review'] == '1', o


def test_remittance_direction_aware():
    o = core.classify_rows([_row('北京北林科技园有限公司', '转账汇款', 'expense', amt='10000.00', src='cmb')], knowledge={})[0]
    assert o['type'] == 'neutral', o  # 出账到公司→中性
    o2 = core.classify_rows([_row('某朋友', '网转', 'income', amt='500.00', src='icbc')], knowledge={})[0]
    assert o2['type'] == 'neutral', o2  # 个人入账→中性


def test_reconcile_detects():
    from billkit.reconcile import reconcile
    rows = [
        {'source': 'icbc', 'category': '他行汇入', 'counterparty': '北京双高志信人力资源有限公司',
         'type': 'neutral', 'amount': '6000', 'datetime': '2025-06-13', 'purpose_l2': '他行汇入'},
        {'source': 'wechat', 'category': '商户消费', 'counterparty': '某店', 'type': 'expense',
         'amount': '100', 'datetime': '2025-06-01'},
        {'source': 'icbc', 'category': '消费', 'counterparty': '财付通支付科技有限公司', 'type': 'expense',
         'amount': '100', 'datetime': '2025-06-01'},
    ]
    rep = reconcile(rows)
    codes = {c['code'] for c in rep['checks']}
    assert 'income_hidden' in codes and 'expense_duplicated' in codes, rep
    assert rep['healthy'] is False


def test_reconcile_clean():
    from billkit.reconcile import reconcile
    rows = [
        {'source': 'wechat', 'category': '商户消费', 'counterparty': '某店', 'type': 'expense',
         'amount': '100', 'datetime': '2025-06-01', 'purpose_l1': '餐饮'},
        {'source': 'icbc', 'category': '他行汇入', 'counterparty': '北京双高志信人力资源有限公司',
         'type': 'income', 'purpose_l2': '工资', 'amount': '6000', 'datetime': '2025-06-13'},
    ]
    assert reconcile(rows)['healthy'] is True


def main():
    tests = [test_sample_all, test_generic_adapter, test_wechat_adapter, test_alipay_adapter,
             test_knowledge_compounding, test_batch_idempotent_and_diff, test_incremental_filter,
             test_dedupe, test_export_targets, test_profile_targets, test_cli_exit_codes,
             test_icbc_adapter_csv, test_cmb_adapter_csv, test_excel_roundtrip, test_gbk_alipay,
             test_mapping_adapter, test_cli_mapping, test_firefly_conformance, test_firefly_live_import_stub, test_hongbao_refund, test_make_review, test_workbench_dataset, test_make_workbench, test_education_false_positive, test_income_scholarship, test_campus_rules, test_own_account_transfer_neutral, test_webuild, test_server_health, test_flyway_migrations, test_merchant_dict_rules, test_cross_source_dedupe, test_merchant_dict_new_batch, test_income_from_company_remittance, test_cross_source_dedupe_icbc, test_repair_classification, test_resolve_duplicates_tiers, test_income_sources_config, test_unknown_org_inflow_to_review, test_remittance_direction_aware, test_reconcile_detects, test_reconcile_clean]
    passed = 0
    for t in tests:
        t()
        passed += 1
        print('  ok - %s' % t.__name__)
    print('OK %d/%d tests passed' % (passed, len(tests)))


if __name__ == '__main__':
    main()
