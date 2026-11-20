# -*- coding: utf-8 -*-
"""webuild — 把前端源码（模板 + CSS + JS）装配成 HTML。

两种模式：
- embedded=True  → 单文件离线（CSS/JS 内联，数据内嵌），用于 build/workbench.html；
- embedded=False → 服务端渲染（CSS/JS 走 /src 静态，数据内嵌当页），用于后端 serve。
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TPL = os.path.join(ROOT, 'web', 'workbench.template.html')
CSS = os.path.join(ROOT, 'web', 'src', 'css', 'workbench.css')
JS = os.path.join(ROOT, 'web', 'src', 'js', 'app.js')


def _read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def assemble(dataset, embedded=True, budget=None):
    tpl = _read(TPL)
    css = _read(CSS)
    js = _read(JS)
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
