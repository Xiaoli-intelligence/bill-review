# -*- coding: utf-8 -*-
"""server.app — 后端 HTTP 服务（Python 标准库，无第三方依赖）。

- 服务端渲染首页（同日注入数据）+ 静态资源 /src；
- REST API：/api/bootstrap、/api/health、/api/budget、/api/rows/{id}、/api/rows、/api/export；
- 数据落 SQLite（build/billkit.db），复核/预算等改动持久化。
"""
import json, mimetypes, os, tempfile, urllib.parse, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from .. import adapters, core, workbench, webuild
from ..knowledge import load_knowledge
from . import store

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _load_rows(inputs=None, classified=None, knowledge=None):
    kb = load_knowledge(knowledge)
    if inputs:
        rows = []
        for p in inputs:
            _src, r = adapters.load_file(p)
            rows.extend(core.classify_rows(r, knowledge=kb))
        rows, _ = core.dedupe_rows(rows)
        return rows
    if classified:
        rows = core.read_csv(classified)
        rows, _ = core.dedupe_rows(rows)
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
        self.send_header('Content-Type', ctype or (mimetypes.guess_type(path)[0] or 'application/octet-stream'))
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path = u.path
        q = urllib.parse.parse_qs(u.query)
        if path in ('/', '/index.html'):
            ds = store.bootstrap(self.DB)
            html = webuild.assemble(ds, embedded=False, budget=store.get_budget(self.DB))
            b = html.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if path.startswith('/src/'):
            rel = path[len('/src/'):]
            full = os.path.normpath(os.path.join(ROOT, 'web', 'src', rel))
            if not full.startswith(os.path.join(ROOT, 'web', 'src') + os.sep):
                self._json({'ok': False, 'error': 'forbidden'}, 403); return
            return self._file(full)
        if path == '/api/health':
            return self._json({'ok': True, 'service': 'billkit', 'rows': len(store.bootstrap(self.DB)['rows'])})
        if path == '/api/bootstrap':
            return self._json(store.bootstrap(self.DB))
        if path == '/api/budget':
            return self._json({'value': store.get_budget(self.DB)})
        if path == '/api/export':
            return self._export(q.get('target', ['firefly'])[0])
        self._json({'ok': False, 'error': 'not found'}, 404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        n = int(self.headers.get('Content-Length', 0) or 0)
        try:
            body = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
        except Exception:
            body = {}
        if u.path == '/api/budget':
            return self._json({'ok': True, 'value': store.set_budget(self.DB, body.get('value'))})
        if u.path == '/api/rows':
            return self._json({'ok': True, 'row': store.add_row(self.DB, body)})
        if u.path.startswith('/api/rows/'):
            rid = urllib.parse.unquote(u.path[len('/api/rows/'):])
            r = store.update_row(self.DB, rid, body)
            if r is None:
                return self._json({'ok': False, 'error': 'row not found'}, 404)
            return self._json({'ok': True, 'row': r})
        self._json({'ok': False, 'error': 'not found'}, 404)

    def _export(self, target):
        from ..exporters import run_exporters, EXPORTERS
        ds = store.bootstrap(self.DB)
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
    rows = _load_rows(inputs, classified, knowledge)
    if rows is not None:
        manifest = None
        if batch and os.path.exists(batch):
            from ..batch import read_manifest
            manifest = read_manifest(batch)
        ds = workbench.build_dataset(rows, batch=manifest)
        store.ingest(db, ds)
        print('已导入 %d 行到 %s' % (len(rows), db))
    elif not os.path.exists(db):
        raise SystemExit('数据库不存在且未提供 --input/--classified：%s' % db)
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
