# -*- coding: utf-8 -*-
"""server.app — 后端装配入口（router + run），Python 标准库、无第三方依赖。

分层：
- config / auth / static / handlers：见同目录各模块；
- 本文件保留 HTTP 层（Handler 作为 router）与进程入口 run()。

在线：托管 web/dist-app 的 SPA（SPA fallback + 注入初始数据），并提供 /api/v1/* JSON API。
离线：由 scripts/make_workbench.py 生成单文件，不经本服务。
"""
import json
import mimetypes
import os
import tempfile
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .. import adapters, core, webuild, workbench
from ..knowledge import load_knowledge
from . import auth, handlers, static, store
from .config import DEFAULT_DB, ROOT

__all__ = ['Handler', 'run']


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

    # ---- 输出 helpers ----
    def _cors(self):
        origin = self.headers.get('Origin')
        if origin:
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Access-Control-Allow-Credentials', 'true')
            self.send_header('Vary', 'Origin')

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

    def _send_html(self, html):
        b = html.encode('utf-8')
        self.send_response(200)
        self._cors()
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _account(self):
        return auth.resolve_account(self.headers)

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

    # ---- 路由 ----
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path = u.path
        if path.startswith('/api/v1/'):
            path = '/api' + path[len('/api/v1'):]
        q = urllib.parse.parse_qs(u.query)
        if path in ('/', '/index.html'):
            return self._send_html(static.spa_html(self.DB, self._account()))
        if path.startswith('/assets/'):
            full = static.asset_path(path[len('/assets/'):])
            return self._file(full) if full else self._json({'ok': False, 'error': 'forbidden'}, 403)
        if path.startswith('/src/'):
            full = static.src_path(path[len('/src/'):])
            return self._file(full) if full else self._json({'ok': False, 'error': 'forbidden'}, 403)
        if path == '/api/health':
            return self._json(handlers.health(self.DB, self._account()))
        acct = self._account()
        if not acct:
            return self._json({'ok': False, 'error': 'unauthorized'}, 401)
        if path == '/api/bootstrap':
            return self._json(handlers.bootstrap(self.DB, acct))
        if path == '/api/reconcile':
            return self._json(handlers.reconcile(self.DB, acct))
        if path == '/api/budget':
            return self._json(handlers.budget_get(self.DB, acct))
        if path == '/api/knowledge':
            return self._json(handlers.knowledge_get())
        if path == '/api/export':
            return self._export(q.get('target', ['firefly'])[0], acct)
        if not path.startswith('/api/'):
            return self._send_html(static.spa_html(self.DB, acct))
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
            return self._json(handlers.knowledge_set(body))
        if u.path == '/api/budget':
            return self._json(handlers.budget_set(self.DB, acct, body))
        if u.path == '/api/rows/bulk':
            payload, status = handlers.rows_bulk(self.DB, acct, body)
            return self._json(payload, status)
        if u.path == '/api/rows':
            return self._json(handlers.rows_add(self.DB, acct, body))
        if u.path.startswith('/api/rows/'):
            rid = urllib.parse.unquote(u.path[len('/api/rows/'):])
            payload, status = handlers.rows_update(self.DB, acct, rid, body)
            return self._json(payload, status)
        self._json({'ok': False, 'error': 'not found'}, 404)

    def _export(self, target, account):
        from ..exporters import EXPORTERS, run_exporters
        rows = store.bootstrap(self.DB, account)['rows']
        tmp = tempfile.mkdtemp(prefix='billkit_export_')
        produced = run_exporters(rows, tmp, [target] if target in EXPORTERS else None)
        for fn, ok in produced.items():
            if ok:
                return self._file(os.path.join(tmp, fn), 'text/csv; charset=utf-8' if fn.endswith('.csv') else None)
        return self._json({'ok': False, 'error': 'export failed'}, 500)


def run(inputs=None, classified=None, db=None, host='127.0.0.1', port=8787,
        knowledge=None, batch=None, open_browser=False):
    db = db or DEFAULT_DB
    if knowledge is None:
        cand = os.path.join(ROOT, 'data', 'knowledge.json')
        knowledge = cand if os.path.exists(cand) else None
    rows = _load_rows(inputs, classified, knowledge)
    account = (os.environ.get('BILLKIT_DEV_ACCOUNT', '').strip()
               or os.environ.get('BILLKIT_LOCAL_ACCOUNT', 'local'))
    if rows is not None:
        manifest = None
        if batch and os.path.exists(batch):
            from ..batch import read_manifest
            manifest = read_manifest(batch)
        ds = workbench.build_dataset(rows, batch=manifest)
        store.ingest(db, ds, account=account)
        print('已导入 %d 行到 %s（账号 %s）' % (len(rows), db, account))
    elif not os.path.exists(db):
        # 在线首启：数据库不存在则建空数据集，保证服务可启动（之后可 CLI 导入）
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
