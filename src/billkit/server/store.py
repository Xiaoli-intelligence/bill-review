# -*- coding: utf-8 -*-
"""server.store — SQLite 持久化：行数据、数据集元信息、预算等。"""
import json, os, sqlite3

from . import migrate


def _conn(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or '.', exist_ok=True)
    migrate.ensure(path)  # Flyway 迁移：确保库结构就绪
    return sqlite3.connect(path)


def ingest(path, dataset):
    c = _conn(path)
    with c:
        c.execute('DELETE FROM rows')
        for r in dataset.get('rows', []):
            rid = str(r.get('_id') or r.get('transaction_id') or '')
            if not rid:
                rid = 'r%d' % abs(hash(json.dumps(r, sort_keys=True))) % 10 ** 9
            c.execute('INSERT OR REPLACE INTO rows(id,dt,json) VALUES(?,?,?)',
                      (rid, (r.get('datetime') or ''), json.dumps(r, ensure_ascii=False)))
        meta = {k: v for k, v in dataset.items() if k != 'rows'}
        c.execute('INSERT OR REPLACE INTO kv(k,v) VALUES(?,?)', ('dataset', json.dumps(meta, ensure_ascii=False)))
    c.close()


def bootstrap(path):
    c = _conn(path)
    m = c.execute("SELECT v FROM kv WHERE k='dataset'").fetchone()
    meta = json.loads(m[0]) if m else {'schema': 'billkit.workbench/1', 'meta': {}, 'fields': [],
                                       'views': [], 'taxonomy': [], 'stats': {}, 'sources': [], 'batch': None}
    rows = [json.loads(x[0]) for x in c.execute('SELECT json FROM rows ORDER BY dt DESC')]
    c.close()
    out = dict(meta)
    out['rows'] = rows
    return out


def update_row(path, rid, patch):
    c = _conn(path)
    cur = c.execute('SELECT json FROM rows WHERE id=?', (rid,)).fetchone()
    if not cur:
        c.close()
        return None
    r = json.loads(cur[0])
    r.update(patch)
    with c:
        c.execute('UPDATE rows SET json=?, dt=? WHERE id=?',
                  (json.dumps(r, ensure_ascii=False), r.get('datetime') or '', rid))
    c.close()
    return r


def add_row(path, row):
    import time
    r = dict(row)
    rid = str(r.get('_id') or r.get('transaction_id') or 'm_%d' % int(time.time() * 1000))
    r['_id'] = rid
    c = _conn(path)
    with c:
        c.execute('INSERT OR REPLACE INTO rows(id,dt,json) VALUES(?,?,?)',
                  (rid, r.get('datetime') or '', json.dumps(r, ensure_ascii=False)))
    c.close()
    return r


def get_kv(path, k, default=None):
    c = _conn(path)
    row = c.execute('SELECT v FROM kv WHERE k=?', (k,)).fetchone()
    c.close()
    return json.loads(row[0]) if row else default


def set_kv(path, k, v):
    c = _conn(path)
    with c:
        c.execute('INSERT OR REPLACE INTO kv(k,v) VALUES(?,?)', (k, json.dumps(v, ensure_ascii=False)))
    c.close()
    return v


def get_budget(path):
    return get_kv(path, 'budget', 0) or 0


def set_budget(path, v):
    return set_kv(path, 'budget', float(v or 0))
