# -*- coding: utf-8 -*-
"""解析适配器注册表。

支持 CSV（utf-8/GBK）与 Excel（xlsx / xls）。按表头指纹自动识别来源：
icbc（工行）/ cmb（招行）/ wechat（微信）/ alipay（支付宝）/ generic（已规范化 CSV）。
非账单数据可用 ``mapping`` 配置走列映射适配器。

新增来源：在 adapters/ 下加模块，暴露 SOURCE / detect(headers) / parse(rows)，
登记到 ADAPTERS 与 ORDER。
"""
import csv, io, os

from . import wechat, alipay, icbc, cmb, generic

# 顺序即优先级；generic 必须最后（兜底）
ADAPTERS = {
    'icbc': icbc,
    'cmb': cmb,
    'wechat': wechat,
    'alipay': alipay,
    'generic': generic,
}
ORDER = ['icbc', 'cmb', 'wechat', 'alipay', 'generic']


def detect_source(headers):
    for name in ORDER:
        try:
            if ADAPTERS[name].detect(headers):
                return name
        except Exception:
            continue
    return None


def _read_text(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'gbk', 'gb18030', 'utf-8'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')


def _rows_from_csv(path):
    return list(csv.reader(io.StringIO(_read_text(path))))


def _rows_from_excel(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = [['' if v is None else str(v) for v in row] for row in ws.iter_rows(values_only=True)]
    wb.close()
    return rows


def _rows_from_xls(path):
    import xlrd
    wb = xlrd.open_workbook(path)
    sh = wb.sheet_by_index(0)
    return [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)]


def _locate(rows):
    """在前 80 行里按表头指纹找表头行（优先非 generic），退回整表搜索 generic。"""
    def hdr(row):
        return [str(c).strip() for c in row]

    for i, row in enumerate(rows[:80]):
        h = hdr(row)
        if not any(h):
            continue
        src = detect_source(h)
        if src and src != 'generic':
            return i, src, h
    for i, row in enumerate(rows):
        h = hdr(row)
        if not any(h):
            continue
        src = detect_source(h)
        if src:
            return i, src, h
    return None


def _to_dicts(rows, start, headers):
    out = []
    for row in rows[start + 1:]:
        if not any(str(c).strip() for c in row):
            continue
        d = {}
        for k, name in enumerate(headers):
            if not name:
                continue
            d[name] = row[k] if k < len(row) else ''
        out.append(d)
    return out


def load_file(path, mapping=None):
    """读入任意支持格式的账单文件，返回 (source, normalized_rows)。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.pdf':
        from .cmb_pdf import parse as _pdf_cmb
        return 'cmb', _pdf_cmb(path)
    if ext in ('.xlsx', '.xlsm'):
        rows = _rows_from_excel(path)
    elif ext == '.xls':
        rows = _rows_from_xls(path)
    else:
        rows = _rows_from_csv(path)

    if mapping:
        from .mapping import parse_with_mapping
        return 'mapping', parse_with_mapping(rows, mapping)

    loc = _locate(rows)
    if not loc:
        raise ValueError('无法识别账单格式，可用字段见 docs/03-reference/schema.md')
    start, source, headers = loc
    return source, ADAPTERS[source].parse(_to_dicts(rows, start, headers))
