# -*- coding: utf-8 -*-
"""个人版创业OS 工作台的数据契约与装配。

把一次分类结果装配成工作台可直接渲染的数据集：**字段定义（fields，数据不是 JSX）+ 预置视图（views）
+ 行（rows）+ 批次（batch）+ 统计（stats）**。字段/视图/筛选条件语义参照 SSOS 多维表规范
（`ssos/docs/01-core/datagrid-base-standard.md`、`filter-component.md`），与 `docs/plans/personal-os-ia.md` 一致。

本模块只做纯数据装配，不渲染、不依赖浏览器；生成器 `scripts/make_workbench.py` 把它内嵌进单文件 HTML。
"""
from datetime import datetime, timezone

from . import __version__
from .core import TAXONOMY, compute_stats

SCHEMA = 'billkit.workbench/1'

TYPE_LABELS = {'expense': '支出', 'income': '收入', 'neutral': '中性'}
CLASSIFY_LABELS = {
    'type': '收支类型', 'cat': '交易分类', 'refund': '退款', 'transfer': '转账',
    'invest': '投资理财', 'rule': '关键词规则', 'prior': '同商户先验',
    'knowledge': '知识库', 'campus': '校园规则', 'ai': 'AI', 'none': '待分类',
}
KNOWN_SOURCES = ['wechat', 'alipay', 'icbc', 'cmb', 'generic', 'mapping', 'statement']


def field_defs(source_values=None):
    """交易记录的字段定义。所有视图共用这一份（字段是数据，不是 JSX）。"""
    sources = list(dict.fromkeys((source_values or []) + KNOWN_SOURCES))
    return [
        {'key': 'counterparty', 'label': '对手方', 'type': 'text', 'primary': True, 'width': 160},
        {'key': 'datetime', 'label': '时间', 'type': 'date', 'sortable': True, 'width': 150},
        {'key': 'amount', 'label': '金额', 'type': 'number', 'precision': 2, 'sortable': True, 'width': 100},
        {'key': 'type', 'label': '收支', 'type': 'select', 'options': [
            {'value': 'expense', 'label': '支出', 'tone': 'expense', 'order': 1},
            {'value': 'income', 'label': '收入', 'tone': 'income', 'order': 2},
            {'value': 'neutral', 'label': '中性', 'tone': 'neutral', 'order': 3},
        ]},
        {'key': 'purpose_l1', 'label': '用途一级', 'type': 'select',
         'options': [{'value': t, 'label': t, 'order': i + 1} for i, t in enumerate(TAXONOMY)]},
        {'key': 'purpose_l2', 'label': '用途二级', 'type': 'text'},
        {'key': 'confidence', 'label': '置信', 'type': 'number', 'precision': 2, 'sortable': True, 'width': 80},
        {'key': 'classify_by', 'label': '判定来源', 'type': 'select',
         'options': [{'value': k, 'label': v, 'order': i + 1} for i, (k, v) in enumerate(CLASSIFY_LABELS.items())]},
        {'key': 'needs_review', 'label': '待复核', 'type': 'checkbox', 'width': 80},
        {'key': 'source', 'label': '来源', 'type': 'select',
         'options': [{'value': s, 'label': s, 'order': i + 1} for i, s in enumerate(sources)]},
        {'key': 'account', 'label': '账户', 'type': 'text'},
        {'key': 'note', 'label': '备注', 'type': 'longtext'},
        {'key': 'payment_method', 'label': '支付方式', 'type': 'text', 'hiddenByDefault': True},
    ]


def _nzr(row):
    """needs_review 归一化为布尔（输入可能是 '1'/'0' 或 True/False）。"""
    v = row.get('needs_review', 0)
    return v in (True, 1, '1', 'true', 'True', 'yes')


def default_views():
    """预置视图：视图是容器，保存筛选+排序+分组+列显隐+列宽，不只是筛选。"""
    return [
        {'id': 'all', 'name': '全部', 'form': 'grid', 'conjunction': 'and',
         'filters': [], 'sorts': [{'fieldKey': 'datetime', 'direction': 'desc'}],
         'groupings': [], 'hiddenFields': [], 'fieldOrder': [], 'widths': {}},
        {'id': 'review', 'name': '待复核', 'form': 'grid', 'conjunction': 'and',
         'filters': [{'id': 'f1', 'fieldKey': 'needs_review', 'operator': 'is', 'value': 'true'}],
         'sorts': [{'fieldKey': 'amount', 'direction': 'desc'}],
         'groupings': [], 'hiddenFields': [], 'fieldOrder': [], 'widths': {}},
        {'id': 'big', 'name': '异常与大额', 'form': 'grid', 'conjunction': 'and',
         'filters': [{'id': 'f1', 'fieldKey': 'amount', 'operator': 'isGreaterEqual', 'value': '1000'}],
         'sorts': [{'fieldKey': 'amount', 'direction': 'desc'}],
         'groupings': [], 'hiddenFields': [], 'fieldOrder': [], 'widths': {}},
        {'id': 'by_type', 'name': '按收支分组', 'form': 'grid', 'conjunction': 'and',
         'filters': [], 'sorts': [{'fieldKey': 'datetime', 'direction': 'desc'}],
         'groupings': [{'fieldKey': 'type', 'direction': 'asc'}],
         'hiddenFields': [], 'fieldOrder': [], 'widths': {}},
    ]


def build_dataset(rows, batch=None, sources=None, generated_at=None):
    """装配工作台数据集。rows 为已分类行（classify_rows 的输出）。"""
    rows = list(rows or [])
    src_vals = sorted({(r.get('source') or '').strip() for r in rows if (r.get('source') or '').strip()})
    out_rows = []
    seen = set()
    for i, r in enumerate(rows):
        rr = dict(r)
        rid = str(r.get('transaction_id') or '')
        if not rid or rid in seen:
            rid = 'r%d' % i
        seen.add(rid)
        rr['_id'] = rid
        # 归一化布尔供前端直接读
        rr['needs_review'] = _nzr(r)
        out_rows.append(rr)
    return {
        'schema': SCHEMA,
        'meta': {
            'generated_at': generated_at or datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'billkit_version': __version__,
            'row_count': len(out_rows),
        },
        'taxonomy': list(TAXONOMY),
        'fields': field_defs(src_vals),
        'views': default_views(),
        'rows': out_rows,
        'batch': batch,
        'sources': src_vals or list(sources or []),
        'stats': compute_stats(rows),
    }
