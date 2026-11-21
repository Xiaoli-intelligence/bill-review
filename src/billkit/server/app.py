# -*- coding: utf-8 -*-
"""server.app — 后端 HTTP 服务（Python 标准库，无第三方依赖）。按 SSOS 账号隔离数据。

- 服务端渲染首页（注入当前账号的数据）+ 静态资源 /src；
- REST API：/api/bootstrap、/api/health、/api/budget、/api/rows/{id}、/api/rows、/api/rows/bulk、/api/export；
- 账号解析：
  * 设 BILLKIT_DEV_ACCOUNT → 强制该账号（本地联调）；
  * 未设 BILLKIT_AUTH_BASE → 本地单机模式，账号取 BILLKIT_LOCAL_ACCOUNT（默认 local）；
  * 设了 BILLKIT_AUTH_BASE → 生产模式，用浏览器 Cookie 调 SSOS /api/auth/session 换出邮箱作为账号，未登录则 /api/* 401。
"""
import hashlib, json, mimetypes, os, tempfile, time, urllib.parse, urllib.request, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from .. import adapters, core, workbench, webuild
from ..knowledge import load_knowledge
from . import store

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DIST_APP = os.path.join(ROOT, 'web', 'dist-app')
_AUTH_CACHE = {}  # cookie-hash -> (email, expiry_ts)


def _load_rows(inputs=None, classified=None, knowledge=None):
    kb = load_knowledge(knowledge)
    if inputs:
        rows = []
        for p in inputs:
            _src, r = adapters.load_file(p)
            rows.extend(core.classify_rows(r, knowledge=kb))
        rows, _ = core.dedupe_rows(rows)
        rows, _ = core.cross_source_dedupe(rows)
        return rows
    if classified:
        rows = core.read_csv(classified)
        rows, _ = core.dedupe_rows(rows)
        rows, _ = core.cross_source_dedupe(rows)
        return rows
    return None


class Handler(BaseHTTPRequestHandler):
    DB = None
    server_version = 'billkit/1'

    def log_message(self, *a):
        pass

    # ---- helpers ----
    def _json(self, obj, status=200):
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self._cors()
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _file(self, path, ctype=None):
        try:
            with open(path, 'rb') as f:
                b = f.read()
        except FileNotFoundError:
            self._json({'ok': False, 'error': 'not found'}, 404)
            return
        self.send_response(200)
        self._cors()
        self.send_header('Content-Type', ctype or (mimetypes.guess_type(path)[0] or 'application/octet-stream'))
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _account(self):
        dev = os.environ.get('BILLKIT_DEV_ACCOUNT', '').strip()
        if dev:
            return dev
        base = os.environ.get('BILLKIT_AUTH_BASE', '').strip()
        if not base:
            return os.environ.get('BILLKIT_LOCAL_ACCOUNT', 'local')
        cookie = self.headers.get('Cookie')
        if not cookie:
            return None
        key = hashlib.sha1(cookie.encode('utf-8')).hexdigest()
        now = time.time()
        hit = _AUTH_CACHE.get(key)
        if hit and hit[1] > now:
            return hit[0]
        try:
            req = urllib.request.Request(base.rstrip('/') + '/api/auth/session', headers={'Cookie': cookie})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            email = ((data.get('user') or {}).get('email') or '').strip()
            if email:
                _AUTH_CACHE[key] = (email, now + 60)
                return email
        except Exception:
            return None
        return None

    def _cors(self):
        origin = self.headers.get('Origin')
        if origin:
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Access-Control-Allow-Credentials', 'true')
            self.send_header('Vary', 'Origin')

    def do_OPTIONS(self):
        self.send_response(204)
        origin = self.headers.get('Origin')
        if origin:
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Access-Control-Allow-Credentials', 'true')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Max-Age', '600')
        self.end_headers()

    def _spa_html(self, acct):
        """托管在线 SPA：读取 dist-app/index.html 并注入初始数据；缺失时回退旧的装配。"""
        ds = store.bootstrap(self.DB, acct) if acct else workbench.build_dataset([])
        budget = store.get_budget(self.DB, acct) if acct else 0
        idx = os.path.join(DIST_APP, 'index.html')
        if os.path.exists(idx):
            html = open(idx, encoding='utf-8').read()
            auth = 'ok' if acct else 'required'
            data = ('<script>window.__WORKBENCH__=' + json.dumps(ds, ensure_ascii=False)
                    + ';window.__BUDGET__=' + json.dumps(budget)
                    + ';window.__WB_AUTH__=' + json.dumps(auth) + ';</script>')
            if '</head>' in html:
                html = html.replace('</head>', data + '\n</head>', 1)
            else:
                html = data + html
            return html
        return webuild.assemble(ds, embedded=False, budget=budget)

    def _send_html(self, html):
        b = html.encode('utf-8')
        self.send_response(200)
        self._cors()
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path = u.path
        if path.startswith('/api/v1/'):
            path = '/api' + path[len('/api/v1'):]
        q = urllib.parse.parse_qs(u.query)
        if path in ('/', '/index.html'):
            return self._send_html(self._spa_html(self._account()))
        if path.startswith('/assets/'):
            rel = path[len('/assets/'):]
            base = os.path.join(DIST_APP, 'assets')
            full = os.path.normpath(os.path.join(base, rel))
            if not full.startswith(base + os.sep):
                return self._json({'ok': False, 'error': 'forbidden'}, 403)
            return self._file(full)
        if path.startswith('/src/'):
            rel = path[len('/src/'):]
            full = os.path.normpath(os.path.join(ROOT, 'web', 'src', rel))
            if not full.startswith(os.path.join(ROOT, 'web', 'src') + os.sep):
                self._json({'ok': False, 'error': 'forbidden'}, 403)
                return
            return self._file(full)
        if path == '/api/health':
            acct = self._account()
            if acct:
                return self._json({'ok': True, 'service': 'billkit', 'rows': len(store.bootstrap(self.DB, acct)['rows'])})
            return self._json({'ok': True, 'service': 'billkit'})
        acct = self._account()
        if not acct:
            return self._json({'ok': False, 'error': 'unauthorized'}, 401)
        if path == '/api/bootstrap':
            return self._json(store.bootstrap(self.DB, acct))
        if path == '/api/reconcile':
            from ..reconcile import reconcile
            ds = store.bootstrap(self.DB, acct)
            return self._json(reconcile(ds.get('rows', [])))
        if path == '/api/budget':
            return self._json({'value': store.get_budget(self.DB, acct)})
        if path == '/api/knowledge':
            kp = os.path.join(ROOT, 'data', 'knowledge.json')
            return self._json(json.load(open(kp, encoding='utf-8')) if os.path.exists(kp) else {})
        if path == '/api/export':
            return self._export(q.get('target', ['firefly'])[0], acct)
        if not path.startswith('/api/'):
            return self._send_html(self._spa_html(acct))
        self._json({'ok': False, 'error': 'not found'}, 404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith('/api/v1/'):
            u = u._replace(path='/api' + u.path[len('/api/v1'):])
        n = int(self.headers.get('Content-Length', 0) or 0)
        try:
            body = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
        except Exception:
            body = {}
        acct = self._account()
        if not acct:
            return self._json({'ok': False, 'error': 'unauthorized'}, 401)
        if u.path == '/api/knowledge':
            os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
            with open(os.path.join(ROOT, 'data', 'knowledge.json'), 'w', encoding='utf-8') as f:
                json.dump(body, f, ensure_ascii=False, indent=1)
            return self._json({'ok': True})
        if u.path == '/api/budget':
            return self._json({'ok': True, 'value': store.set_budget(self.DB, body.get('value'), acct)})
        if u.path == '/api/rows/bulk':
            ids = body.get('ids')
            patch = body.get('patch')
            if not ids or not patch:
                return self._json({'ok': False, 'error': 'empty'}, 400)
            n = store.bulk_update(self.DB, ids, patch, acct)
            return self._json({'ok': True, 'updated': n})
        if u.path == '/api/rows':
            return self._json({'ok': True, 'row': store.add_row(self.DB, body, acct)})
        if u.path.startswith('/api/rows/'):
            rid = urllib.parse.unquote(u.path[len('/api/rows/'):])
            r = store.update_row(self.DB, rid, body, acct)
            if r is None:
                return self._json({'ok': False, 'error': 'row not found'}, 404)
            return self._json({'ok': True, 'row': r})
        self._json({'ok': False, 'error': 'not found'}, 404)

    def _export(self, target, account):
        from ..exporters import run_exporters, EXPORTERS
        ds = store.bootstrap(self.DB, account)
        rows = ds['rows']
        tmp = tempfile.mkdtemp(prefix='billkit_export_')
        produced = run_exporters(rows, tmp, [target] if target in EXPORTERS else None)
        for fn, ok in produced.items():
            if ok:
                return self._file(os.path.join(tmp, fn), 'text/csv; charset=utf-8' if fn.endswith('.csv') else None)
        return self._json({'ok': False, 'error': 'export failed'}, 500)


def run(inputs=None, classified=None, db=None, host='127.0.0.1', port=8787,
        knowledge=None, batch=None, open_browser=False):
    db = db or os.path.join(ROOT, 'build', 'billkit.db')
    if knowledge is None:
        cand = os.path.join(ROOT, 'data', 'knowledge.json')
        knowledge = cand if os.path.exists(cand) else None
    rows = _load_rows(inputs, classified, knowledge)
    if rows is not None:
        account = (os.environ.get('BILLKIT_DEV_ACCOUNT', '').strip()
                   or os.environ.get('BILLKIT_LOCAL_ACCOUNT', 'local'))
        manifest = None
        if batch and os.path.exists(batch):
            from ..batch import read_manifest
            manifest = read_manifest(batch)
        ds = workbench.build_dataset(rows, batch=manifest)
        store.ingest(db, ds, account=account)
        print('已导入 %d 行到 %s（账号 %s）' % (len(rows), db, account))
    else:
        # 在线首启：数据库不存在则建空数据集，保证服务可启动（之后可 CLI 导入）
        if not os.path.exists(db):
            account = (os.environ.get('BILLKIT_DEV_ACCOUNT', '').strip()
                       or os.environ.get('BILLKIT_LOCAL_ACCOUNT', 'local'))
            store.ingest(db, workbench.build_dataset([]), account=account)
            print('已初始化空数据集：%s（账号 %s）' % (db, account))
    Handler.DB = db
    httpd = ThreadingHTTPServer((host, port), Handler)
    url = 'http://%s:%d/' % (host, port)
    print('billkit 服务已启动: %s  (Ctrl+C 结束)' % url)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n已停止')
    finally:
        httpd.server_close()
    return 0
