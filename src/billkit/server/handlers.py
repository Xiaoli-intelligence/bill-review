# -*- coding: utf-8 -*-
"""server.handlers — 业务处理（纯函数，返回 (payload, status) 或 payload）。

Handler（router）只做 HTTP 解析与写出；数据逻辑集中在此，便于单测与复用。
"""
import json
import os

from . import store
from .config import KNOWLEDGE_PATH


def health(db, acct):
    if acct:
        return {'ok': True, 'service': 'billkit', 'rows': len(store.bootstrap(db, acct)['rows'])}
    return {'ok': True, 'service': 'billkit'}


def bootstrap(db, acct):
    return store.bootstrap(db, acct)


def reconcile(db, acct):
    from ..reconcile import reconcile as _reconcile
    return _reconcile(store.bootstrap(db, acct).get('rows', []))


def budget_get(db, acct):
    return {'value': store.get_budget(db, acct)}


def budget_set(db, acct, body):
    return {'ok': True, 'value': store.set_budget(db, body.get('value'), acct)}


def knowledge_get():
    return json.load(open(KNOWLEDGE_PATH, encoding='utf-8')) if os.path.exists(KNOWLEDGE_PATH) else {}


def knowledge_set(body):
    os.makedirs(os.path.dirname(KNOWLEDGE_PATH), exist_ok=True)
    with open(KNOWLEDGE_PATH, 'w', encoding='utf-8') as f:
        json.dump(body, f, ensure_ascii=False, indent=1)
    return {'ok': True}


def rows_add(db, acct, body):
    return {'ok': True, 'row': store.add_row(db, body, acct)}


def rows_update(db, acct, rid, body):
    r = store.update_row(db, rid, body, acct)
    if r is None:
        return {'ok': False, 'error': 'row not found'}, 404
    return {'ok': True, 'row': r}, 200


def rows_bulk(db, acct, body):
    ids = body.get('ids')
    patch = body.get('patch')
    if not ids or not patch:
        return {'ok': False, 'error': 'empty'}, 400
    return {'ok': True, 'updated': store.bulk_update(db, ids, patch, acct)}, 200
