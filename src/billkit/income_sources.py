# -*- coding: utf-8 -*-
"""收入来源规则：数据驱动的「谁打钱进来算收入」判定。

为什么不写死在代码里：收入来源（雇主/客户/公司）是**会变的业务事实**，
应放配置（profiles/income_sources.json），不写死成代码分支。本模块负责：
  * 归一化对手方文本（去空格、全半角括号/符号统一）；
  * 按规则顺序做子串匹配，返回收入二级分类（如 工资 / 经营收入）；
  * 给出「未收录机构入账」的处置策略（review：进复核，而非静默当中性）。

查找顺序：显式 path > 环境变量 BILLKIT_INCOME_SOURCES > 仓库 profiles/income_sources.json > 内置默认。
"""
import json
import os
import re

_DEFAULT = {
    "unknown_org_policy": "review",
    "rules": [
        {"contains": ["北京双高志信", "人力资源"], "kind": "工资"},
        {"contains": ["晓黎创意"], "kind": "经营收入"},
        {"contains": ["梦溪创坛"], "kind": "经营收入"},
    ],
}

_PUNCT = str.maketrans({'（': '(', '）': ')', '【': '[', '】': ']', '，': ',', '　': ' '})


def normalize(text):
    """去掉空白、统一全半角括号，便于稳健子串匹配（对手方里常混入空格/括号）。"""
    s = (text or '').translate(_PUNCT)
    s = re.sub(r'\s+', '', s)
    return s


def _repo_profiles_path():
    # src/billkit/income_sources.py -> repo/profiles/income_sources.json
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(here))
    return os.path.join(root, 'profiles', 'income_sources.json')


def load_income_sources(path=None):
    """加载规则；找不到就用内置默认。返回 {'rules':[...], 'unknown_org_policy':...}。"""
    candidates = []
    if path:
        candidates.append(path)
    env = os.environ.get('BILLKIT_INCOME_SOURCES')
    if env:
        candidates.append(env)
    candidates.append(_repo_profiles_path())
    for p in candidates:
        try:
            with open(p, encoding='utf-8') as f:
                data = json.load(f)
            rules = []
            for r in (data.get('rules') or []):
                toks = [normalize(t) for t in (r.get('contains') or []) if (t or '').strip()]
                if toks and r.get('kind'):
                    rules.append({'contains': toks, 'kind': r['kind'], 'note': r.get('note', '')})
            return {'rules': rules or [dict(x) for x in _DEFAULT['rules']],
                    'unknown_org_policy': data.get('unknown_org_policy', 'review')}
        except FileNotFoundError:
            continue
        except Exception:
            continue
    return {'rules': [dict(x) for x in _DEFAULT['rules']], 'unknown_org_policy': 'review'}


def match_income_source(cp, sources=None):
    """按规则匹配对手方，命中返回 {'kind':..., 'note':...}，否则 None。"""
    sources = sources or load_income_sources()
    s = normalize(cp)
    if not s:
        return None
    for rule in sources.get('rules', []):
        if all(tok in s for tok in rule['contains']):
            return {'kind': rule['kind'], 'note': rule.get('note', '')}
    return None
