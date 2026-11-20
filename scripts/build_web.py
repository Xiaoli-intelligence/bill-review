#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_web — 从源码（模板+CSS+JS）构建 web/workbench.html 离线外壳（数据为空走 DEMO）。

真正带数据的工作台由 scripts/make_workbench.py 构建到 build/；
本脚本只保证仓库里的 web/workbench.html 与 web/src 源码一致（别手改产物）。
"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from billkit import webuild  # noqa: E402


def main():
    html = webuild.assemble_embedded(None)
    out = os.path.join(ROOT, 'web', 'workbench.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('built %s (%d bytes)' % (out, len(html)))


if __name__ == '__main__':
    main()
