# -*- coding: utf-8 -*-
"""server.static — 静态资源与在线 SPA 首页（含初始数据注入、路径穿越防护）。"""
import json
import os

from .. import webuild, workbench
from . import store
from .config import DIST_APP, WEB


def spa_html(db, acct):
    """返回在线 SPA 的 index.html，并把初始数据注入 <head>；dist-app 缺失时回退旧装配。"""
    ds = store.bootstrap(db, acct) if acct else workbench.build_dataset([])
    budget = store.get_budget(db, acct) if acct else 0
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


def asset_path(rel):
    """dist-app/assets 下的安全路径，越界返回 None。"""
    base = os.path.join(DIST_APP, 'assets')
    full = os.path.normpath(os.path.join(base, rel))
    return full if full.startswith(base + os.sep) else None


def src_path(rel):
    """web/src 下的安全路径（开发兼容），越界返回 None。"""
    base = os.path.join(WEB, 'src')
    full = os.path.normpath(os.path.join(base, rel))
    return full if full.startswith(base + os.sep) else None
