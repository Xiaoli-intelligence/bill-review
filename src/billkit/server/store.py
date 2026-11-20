# -*- coding: utf-8 -*-
"""server.store — SQLite 持久化：按账号隔离的行数据、数据集元信息、预算等。

每个账号（= SSOS 登录邮箱）拥有独立数据分区：
- rows 表按 account 列过滤（主键 id 用 "<account>::<原始id>" 避免跨账号撞键）；
- kv 用 "<account>|<key>" 作用域化键。
默认账号 'local' 供本地单机 / 测试使用。
"""
import json, os, sqlite3

from . import migrate

DEFAULT_ACCOUNT = 'local'


def _conn(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or '.', exist_ok=True)
    migrate.ensure(path)  # Flyway 迁移：确保库结构就绪（进程内仅跑一次）
    return sqlite3.connect(path, timeout=10)


def _pk(account, rid):
    return '%s::%s' % (account, rid)


def _kv_key(account, k):
    return '%s|%s' % (account, k)


def ingest(path, dataset, account=DEFAULT_ACCOUNT):
    account = account or DEFAULT_ACCOUNT
    c = _conn(path)
    with c:
        c.execute('DELETE FROM rows WHERE account=?', (account,))
        for r in dataset.get('rows', []):
            rid = str(r.get('_id') or r.get('transaction_id') or '')
            if not rid:
                rid = 'r%d' % (abs(hash(json.dumps(r, sort_keys=True))) % 10 ** 9)
            c.execute('INSERT OR REPLACE INTO rows(id,account,dt,json) VALUES(?,?,?,?)',
                      (_pk(account, rid), account, (r.get('datetime') or ''),
                       json.dumps(r, ensure_ascii=False)))
        meta = {k: v for k, v in dataset.items() if k != 'rows'}
        c.execute('INSERT OR REPLACE INTO kv(k,v) VALUES(?,?)',
                  (_kv_key(account, 'dataset'), json.dumps(meta, ensure_ascii=False)))
    c.close()


def bootstrap(path, account=DEFAULT_ACCOUNT):
    account = account or DEFAULT_ACCOUNT
    c = _conn(path)
    m = c.execute('SELECT v FROM kv WHERE k=?', (_kv_key(account, 'dataset'),)).fetchone()
    meta = json.loads(m[0]) if m else {'schema': 'billkit.workbench/1', 'meta': {}, 'fields': [],
                                       'views': [], 'taxonomy': [], 'stats': {}, 'sources': [], 'batch': None}
    rows = [json.loads(x[0]) for x in c.execute(
        'SELECT json FROM rows WHERE account=? ORDER BY dt DESC', (account,))]
    c.close()
    out = dict(meta)
    out['rows'] = rows
    return out


def update_row(path, rid, patch, account=DEFAULT_ACCOUNT):
    account = account or DEFAULT_ACCOUNT
    c = _conn(path)
    cur = c.execute('SELECT json FROM rows WHERE id=? AND account=?', (_pk(account, rid), account)).fetchone()
    if not cur:
        c.close()
        return None
    r = json.loads(cur[0])
    r.update(patch)
    with c:
        c.execute('UPDATE rows SET json=?, dt=? WHERE id=? AND account=?',
                  (json.dumps(r, ensure_ascii=False), r.get('datetime') or '', _pk(account, rid), account))
    c.close()
    return r


# bulk_update 允许合并的字段白名单（其余键一律忽略，防止误改 id/datetime 等）
_BULK_PATCH_KEYS = ('purpose_l1', 'purpose_l2', 'needs_review')


def bulk_update(path, ids, patch, account=DEFAULT_ACCOUNT):
    """批量归类：对 ids 中每个 id 按其 rows.json 合并 patch，返回实际更新条数。

    - 只允许 purpose_l1/purpose_l2/needs_review 三个键，其它键忽略；
    - 按 (id=_pk(account,id) AND account=account) 定位，跨账号不可写；
    - 不存在的 id 跳过，不报错。
    """
    account = account or DEFAULT_ACCOUNT
    p = {k: patch[k] for k in _BULK_PATCH_KEYS if isinstance(patch, dict) and k in patch}
    if not ids or not p:
        return 0
    c = _conn(path)
    n = 0
    with c:
        for rid in ids:
            cur = c.execute('SELECT json FROM rows WHERE id=? AND account=?',
                            (_pk(account, rid), account)).fetchone()
            if not cur:
                continue
            r = json.loads(cur[0])
            r.update(p)
            c.execute('UPDATE rows SET json=?, dt=? WHERE id=? AND account=?',
                      (json.dumps(r, ensure_ascii=False), r.get('datetime') or '',
                       _pk(account, rid), account))
            n += 1
    c.close()
    return n


def add_row(path, row, account=DEFAULT_ACCOUNT):
    import time
    account = account or DEFAULT_ACCOUNT
    r = dict(row)
    rid = str(r.get('_id') or r.get('transaction_id') or 'm_%d' % int(time.time() * 1000))
    r['_id'] = rid
    c = _conn(path)
    with c:
        c.execute('INSERT OR REPLACE INTO rows(id,account,dt,json) VALUES(?,?,?,?)',
                  (_pk(account, rid), account, r.get('datetime') or '', json.dumps(r, ensure_ascii=False)))
    c.close()
    return r


def get_kv(path, k, default=None, account=DEFAULT_ACCOUNT):
    account = account or DEFAULT_ACCOUNT
    c = _conn(path)
    row = c.execute('SELECT v FROM kv WHERE k=?', (_kv_key(account, k),)).fetchone()
    c.close()
    return json.loads(row[0]) if row else default


def set_kv(path, k, v, account=DEFAULT_ACCOUNT):
    account = account or DEFAULT_ACCOUNT
    c = _conn(path)
    with c:
        c.execute('INSERT OR REPLACE INTO kv(k,v) VALUES(?,?)',
                  (_kv_key(account, k), json.dumps(v, ensure_ascii=False)))
    c.close()
    return v


def get_budget(path, account=DEFAULT_ACCOUNT):
    return get_kv(path, 'budget', 0, account=account) or 0


def set_budget(path, v, account=DEFAULT_ACCOUNT):
    return set_kv(path, 'budget', float(v or 0), account=account)
