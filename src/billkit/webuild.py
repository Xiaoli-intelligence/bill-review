# -*- coding: utf-8 -*-
"""webuild — 把前端源码装配成 HTML。

工程化后的装配：
- 前端源码在 web/src（Vite + TypeScript + React），构建产物在 web/dist：
  web/dist/workbench.js（IIFE）、web/dist/workbench.css。
- 本模块把构建产物内联进 web/workbench.template.html，并把数据（window.__WORKBENCH__）
  注入，生成可离线双击的单文件 workbench.html。
- 若 web/dist 缺失（例如未跑 pnpm build 的干净检出），回退到旧 vanilla 源
  （web/src/css/workbench.css + web/src/js/app.js），保证纯 Python 环境也能装配。

两种模式：
- embedded=True  → 单文件离线（CSS/JS 内联，数据内嵌），用于 build/workbench.html；
- embedded=False → 服务端渲染（CSS/JS 走 /src 静态，数据内嵌当页），用于后端 serve。
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TPL = os.path.join(ROOT, 'web', 'workbench.template.html')

DIST_CSS = os.path.join(ROOT, 'web', 'dist', 'workbench.css')
DIST_JS = os.path.join(ROOT, 'web', 'dist', 'workbench.js')
LEGACY_CSS = os.path.join(ROOT, 'web', 'src', 'css', 'workbench.css')
LEGACY_JS = os.path.join(ROOT, 'web', 'src', 'js', 'app.js')


def _read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def _assets():
    """返回 (css_path, js_path)。优先工程化 dist 产物，缺失时回退旧的 vanilla 源。"""
    if os.path.exists(DIST_CSS) and os.path.exists(DIST_JS):
        return DIST_CSS, DIST_JS
    return LEGACY_CSS, LEGACY_JS


def assemble(dataset, embedded=True, budget=None):
    tpl = _read(TPL)
    css_path, js_path = _assets()
    css = _read(css_path)
    js = _read(js_path)
    if embedded:
        style = '<style>\n' + css + '\n</style>'
        script = '<script>\n' + js + '\n</script>'
    else:
        style = '<link rel="stylesheet" href="/src/css/workbench.css">'
        script = '<script src="/src/js/app.js"></script>'
    data = ('<script>window.__WORKBENCH__=' + json.dumps(dataset, ensure_ascii=False)
            + ';window.__BUDGET__=' + json.dumps(budget) + ';</script>')
    return (tpl.replace('<!--__STYLE__-->', style)
               .replace('<!--__DATA__-->', data)
               .replace('<!--__SCRIPT__-->', script))


def assemble_embedded(dataset, budget=None):
    return assemble(dataset, embedded=True, budget=budget)
