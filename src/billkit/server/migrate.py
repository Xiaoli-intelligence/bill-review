# -*- coding: utf-8 -*-
"""server.migrate — 用 Flyway CLI 管理数据库迁移（SQLite）。

约定与 Flyway 一致：migrations/V<版本>__<描述>.sql 由 Flyway 按版本顺序执行，
进度记录在 flyway_schema_history 表。本模块只是把 flyway CLI 封装成一个调用，
后端启动 / billkit migrate 都会先跑它。
"""
import os, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MIGRATIONS = os.path.join(ROOT, 'migrations')
_done = set()


def flyway_url(db):
    return 'jdbc:sqlite:' + os.path.abspath(db)


def migrate(db, locations=None, quiet=True):
    exe = shutil.which('flyway')
    if not exe:
        raise RuntimeError('未找到 flyway CLI，请先安装 Flyway（brew install flyway）并确保 java 可用')
    os.makedirs(os.path.dirname(os.path.abspath(db)) or '.', exist_ok=True)
    cmd = [exe, '-url=' + flyway_url(db),
           '-locations=filesystem:' + (locations or MIGRATIONS),
           '-baselineOnMigrate=true', 'migrate']
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError('flyway migrate 失败:\n' + (p.stdout or '') + '\n' + (p.stderr or ''))
    return p.stdout


def ensure(db):
    key = os.path.abspath(db)
    if key in _done:
        return
    migrate(db)
    _done.add(key)
