# -*- coding: utf-8 -*-
"""解析适配器注册表。

新增一个来源：在 adapters/ 下加一个模块，暴露 SOURCE / detect(headers) / parse(rows)，
再登记到 ADAPTERS。detect 用表头指纹判断；generic 兜底。
"""
import csv, os

from . import wechat, alipay, generic

# 顺序即优先级；generic 必须最后（兜底）
ADAPTERS = {
    'wechat': wechat,
    'alipay': alipay,
    'generic': generic,
}
ORDER = ['wechat', 'alipay', 'generic']


def detect_source(headers):
    for name in ORDER:
        try:
            if ADAPTERS[name].detect(headers):
                return name
        except Exception:
            continue
    return None


def _header_at(lines, idx):
    return next(csv.reader([lines[idx]]))


def load_file(path):
    """读入任意支持格式的账单文件，返回 (source, normalized_rows)。"""
    with open(path, encoding='utf-8-sig') as f:
        text = f.read()
    lines = text.splitlines()
    if not lines:
        raise ValueError('空文件: %s' % path)
    # 跳过导出说明的前导行：在前 60 行里找能识别的表头（优先非 generic）
    chosen = None
    for i, ln in enumerate(lines[:60]):
        if not ln.strip():
            continue
        try:
            hdr = _header_at(lines, i)
        except Exception:
            continue
        src = detect_source(hdr)
        if src and src != 'generic':
            chosen = (i, src)
            break
    if chosen is None:
        for i, ln in enumerate(lines):
            if not ln.strip():
                continue
            try:
                hdr = _header_at(lines, i)
            except Exception:
                continue
            if detect_source(hdr):
                chosen = (i, detect_source(hdr))
                break
    if chosen is None:
        raise ValueError('无法识别账单格式，可用字段请见 docs/03-reference/schema.md')
    start, source = chosen
    reader = csv.DictReader(lines[start:])
    rows = list(reader)
    return source, ADAPTERS[source].parse(rows)
