# -*- coding: utf-8 -*-
"""server.config — 运行配置与路径常量（集中一处，便于部署与测试覆盖）。"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
WEB = os.path.join(ROOT, 'web')
DIST_APP = os.path.join(WEB, 'dist-app')          # 在线 SPA 产物
DEFAULT_DB = os.path.join(ROOT, 'build', 'billkit.db')
KNOWLEDGE_PATH = os.path.join(ROOT, 'data', 'knowledge.json')


def env(name, default=''):
    """读取并去除首尾空白的字符串环境变量。"""
    return os.environ.get(name, default).strip()
