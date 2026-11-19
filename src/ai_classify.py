#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""兼容入口：等价于 `python3 -m billkit ai`（或安装后的 `billkit ai`）。"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from billkit.cli import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main(['ai'] + sys.argv[1:]))
