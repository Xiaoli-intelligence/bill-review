# -*- coding: utf-8 -*-
"""server.auth — 账号解析（SSOS Cookie / 联调账号 / 本地单机）。

- BILLKIT_DEV_ACCOUNT  → 强制该账号（本地联调）；
- 未设 BILLKIT_AUTH_BASE → 本地单机模式，账号取 BILLKIT_LOCAL_ACCOUNT（默认 local）；
- 设了 BILLKIT_AUTH_BASE → 生产模式，用浏览器 Cookie 调 SSOS /api/auth/session 换邮箱；未登录返回 None。
"""
import hashlib
import json
import time
import urllib.request

from .config import env

_CACHE = {}  # cookie-hash -> (email, expiry_ts)


def resolve_account(headers):
    dev = env('BILLKIT_DEV_ACCOUNT')
    if dev:
        return dev
    base = env('BILLKIT_AUTH_BASE')
    if not base:
        return env('BILLKIT_LOCAL_ACCOUNT') or 'local'
    cookie = headers.get('Cookie')
    if not cookie:
        return None
    key = hashlib.sha1(cookie.encode('utf-8')).hexdigest()
    now = time.time()
    hit = _CACHE.get(key)
    if hit and hit[1] > now:
        return hit[0]
    try:
        req = urllib.request.Request(base.rstrip('/') + '/api/auth/session', headers={'Cookie': cookie})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        email = ((data.get('user') or {}).get('email') or '').strip()
        if email:
            _CACHE[key] = (email, now + 60)
            return email
    except Exception:
        return None
    return None
