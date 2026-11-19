# -*- coding: utf-8 -*-
"""导出器注册表。

新增一个出口：在 exporters/ 下加一个模块，暴露 NAME / OUTPUT / run(rows, outdir)->path|None，
登记到 EXPORTERS。--targets 选择子集。
"""
import json, os

from . import review, mumu, firefly, beancount

EXPORTERS = {
    'review': review,
    'mumu': mumu,
    'firefly': firefly,
    'beancount': beancount,
}
ORDER = ['review', 'mumu', 'firefly', 'beancount']
DEFAULT = ['review', 'mumu', 'firefly', 'beancount']


def run_exporters(rows, outdir, targets=None):
    """按 targets 跑导出，返回 {输出文件名: 是否生成}。"""
    os.makedirs(outdir, exist_ok=True)
    unknown = [t for t in (targets or []) if t not in EXPORTERS]
    if unknown:
        raise ValueError('未知导出目标: %s（可选: %s）' % (','.join(unknown), ','.join(ORDER)))
    chosen = targets or DEFAULT
    produced = {}
    for name in ORDER:
        if name not in chosen:
            continue
        try:
            p = EXPORTERS[name].run(rows, outdir)
        except Exception as e:
            print('warn: 导出 %s 失败: %s' % (name, e))
            p = None
        produced[EXPORTERS[name].OUTPUT] = bool(p)
    return produced


def write_stats(rows, outdir):
    from ..core import compute_stats
    stats = compute_stats(rows)
    with open(os.path.join(outdir, 'stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    return stats
