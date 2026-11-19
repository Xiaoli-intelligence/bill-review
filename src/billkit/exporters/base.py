# -*- coding: utf-8 -*-
"""导出器共享：汇总统计。"""
from ..core import compute_stats  # noqa: F401


def stats_for(rows):
    return compute_stats(rows)
