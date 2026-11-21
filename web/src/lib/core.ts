/* ==========================================================================
 * billkit workbench · 核心逻辑层（engine，无 DOM）
 * 从原 web/src/js/app.js 忠实移植为 TypeScript 模块：数据、筛选引擎、
 * 视图管理、字段/值映射规则引擎、导出、格式化、会话状态。
 * 视图组件只读取本模块并调用 refresh()。
 * ========================================================================== */

export type AnyObj = Record<string, any>;

/* ---------- 数据 ---------- */
const DEMO: AnyObj = {
  schema: 'billkit.workbench/demo',
  taxonomy: ['餐饮', '交通出行', '购物日用', '居住', '生活服务', '娱乐休闲', '医疗健康', '教育学习', '旅游住宿', '人情往来', '金融保险', '投资理财', '转账还款', '收入', '退款/冲正', '其他'],
  fields: [
    { key: 'counterparty', label: '对手方', type: 'text', primary: true, width: 160 },
    { key: 'datetime', label: '时间', type: 'date', sortable: true },
    { key: 'amount', label: '金额', type: 'number', precision: 2, sortable: true },
    { key: 'type', label: '收支', type: 'select', options: [{ value: 'expense', label: '支出', tone: 'expense', order: 1 }, { value: 'income', label: '收入', tone: 'income', order: 2 }, { value: 'neutral', label: '中性', tone: 'neutral', order: 3 }] },
    { key: 'purpose_l1', label: '用途一级', type: 'select', options: ['餐饮', '交通出行', '购物日用', '收入', '其他'].map((t, i) => ({ value: t, label: t, order: i })) },
    { key: 'purpose_l2', label: '用途二级', type: 'text' }, { key: 'confidence', label: '置信', type: 'number', precision: 2, sortable: true },
    { key: 'classify_by', label: '判定来源', type: 'select' }, { key: 'needs_review', label: '待复核', type: 'checkbox' },
    { key: 'source', label: '来源', type: 'select' }, { key: 'account', label: '账户', type: 'text' }, { key: 'note', label: '备注', type: 'longtext' },
  ],
  views: [{ id: 'all', name: '全部', form: 'grid', conjunction: 'and', filters: [], sorts: [{ fieldKey: 'datetime', direction: 'desc' }], groupings: [], hiddenFields: [], fieldOrder: [], widths: {} }],
  rows: [
    { _id: 'd1', counterparty: '美团外卖', datetime: '2025-01-03 12:00:00', amount: '38.50', type: 'expense', purpose_l1: '餐饮', purpose_l2: '外卖', confidence: '0.70', classify_by: 'rule', needs_review: false, source: 'wechat', account: '微信零钱', note: '午餐' },
    { _id: 'd2', counterparty: '瑞幸咖啡', datetime: '2025-01-05 09:10:00', amount: '15.00', type: 'expense', purpose_l1: '餐饮', purpose_l2: '咖啡奶茶', confidence: '0.70', classify_by: 'rule', needs_review: false, source: 'alipay', account: '支付宝', note: '' },
    { _id: 'd3', counterparty: '某未知商户', datetime: '2025-01-08 18:20:00', amount: '520.00', type: 'expense', purpose_l1: '其他', purpose_l2: '待分类', confidence: '0.20', classify_by: 'none', needs_review: true, source: 'wechat', account: '微信零钱', note: '' },
  ],
  batch: null, stats: { total: 3, auto: 2, review: 1, auto_pct: 66.7, review_pct: 33.3 },
};

export const WB: AnyObj = (window as any).__WORKBENCH__ || DEMO;
export const TAX: string[] = WB.taxonomy || [];
export const FIELDS: AnyObj[] = WB.fields || [];
export const FMAP: Record<string, AnyObj> = {};
FIELDS.forEach((f) => (FMAP[f.key] = f));
export const PROD_HOST = /(^|\.)finlaw\.cloud$/.test(location.hostname);
export let WB_USER: AnyObj | null = null;
export function setUser(u: AnyObj | null) { WB_USER = u; }

/** 可变行集合（组件通过 db.rows 读写，避免跨模块 let 重绑定问题） */
export const db: { rows: AnyObj[] } = { rows: (WB.rows || []).map((r: AnyObj) => ({ ...r })) };

/* ---------- 持久化 ---------- */
export function loadJSON(k: string, d: any) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
export function saveJSON(k: string, v: any) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* ignore */ } }

export const PKEY = 'billkit_wb_prefs_v1';
export const VKEY = 'billkit_wb_views_v1:' + ((WB.meta && WB.meta.generated_at) || 'demo');
export const RULE_KEY = 'billkit_wb_rules_v1:' + ((WB.meta && WB.meta.generated_at) || 'demo');
export const TAX_L1_CUSTOM_KEY = 'billkit_wb_tax_l1_custom';
export const TAX_L2_KEY = 'billkit_wb_tax_l2';

export const PREFS: AnyObj = loadJSON(PKEY, {});
export let SAVED_VIEWS: AnyObj[] = loadJSON(VKEY, []);
export function saveViews() { saveJSON(VKEY, SAVED_VIEWS); }
export let MAPPING_RULES: AnyObj[] = loadJSON(RULE_KEY, []);
export function saveRules() { saveJSON(RULE_KEY, MAPPING_RULES); }
export function setMappingRules(v: AnyObj[]) { MAPPING_RULES = v; }

/* ---------- 分类：基础 TAX ∪ 自定义 ---------- */
export function taxCustomL1(): string[] { const a = loadJSON(TAX_L1_CUSTOM_KEY, []); return Array.isArray(a) ? a : []; }
export function saveCustomL1(a: string[]) { saveJSON(TAX_L1_CUSTOM_KEY, a || []); }
export function taxL1(): string[] {
  const seen = new Set<string>(); const out: string[] = [];
  (TAX || []).concat(taxCustomL1()).forEach((t) => { const s = (t == null ? '' : String(t)).trim(); if (s && !seen.has(s)) { seen.add(s); out.push(s); } });
  return out;
}
export function addCustomL1(name: string) { name = (name == null ? '' : String(name)).trim(); if (!name) return ''; const arr = taxCustomL1(); if (taxL1().indexOf(name) < 0) { arr.push(name); saveCustomL1(arr); } return name; }
export function delCustomL1(name: string) { saveCustomL1(taxCustomL1().filter((x) => x !== name)); }
export function isCustomL1(name: string) { return taxCustomL1().indexOf(name) >= 0; }
export function baseL2(l1: string) { const s = new Set<string>(); db.rows.forEach((r) => { if (r.purpose_l1 === l1 && r.purpose_l2) s.add(String(r.purpose_l2).trim()); }); return [...s].filter(Boolean); }
export function taxL2(): Record<string, string[]> { const m = loadJSON(TAX_L2_KEY, {}); return m && typeof m === 'object' ? m : {}; }
export function taxL2All(l1: string) { const custom = (loadJSON(TAX_L2_KEY, {})[l1]) || []; const seen = new Set<string>(); const out: string[] = []; baseL2(l1).concat(custom).forEach((t) => { const s = (t == null ? '' : String(t)).trim(); if (s && !seen.has(s)) { seen.add(s); out.push(s); } }); return out; }
export function mergedFieldOptions(f: AnyObj) { if (f && f.key === 'purpose_l1') return taxL1().map((t, i) => ({ value: t, label: t, order: i })); return (f && f.options) || []; }

/* ---------- 格式化（全站唯一口径：金额 2 位小数） ---------- */
export function money(n: any) { return '¥' + (Number(n) || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
export function money0(n: any) { return '¥' + (Number(n) || 0).toLocaleString('zh-CN', { maximumFractionDigits: 0 }); }
export function stamp(s: any) { if (!s) return '—'; const d = new Date(s); if (isNaN(+d)) return String(s); const p = (n: number) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`; }
export function monthLabel(ym: string) { if (!ym || ym.length < 7) return ym || '—'; return `${ym.slice(0, 4)} 年 ${Number(ym.slice(5, 7))} 月`; }
export function pct(v: number, t: number) { return t ? ((v / t) * 100).toFixed(1) + '%' : '0%'; }
export function isReview(r: AnyObj) { return r.needs_review === true || r.needs_review === '1' || r.needs_review === 1; }

/* 交易表默认隐藏的从属字段（走列显隐/角标，不成默认列） */
export const DEFAULT_HIDDEN = ['confidence','classify_by','needs_review','account','note','payment_method'];

/* ---------- 会话状态（可变，组件刷新用） ---------- */
export const S: AnyObj = {
  route: 'dashboard', viewId: 'all',
  groups: [{ conjunction: 'and', filters: [] }] as AnyObj[],
  conjunction: 'and', search: '', sorts: [] as AnyObj[], groupBy: '', hidden: new Set<string>(DEFAULT_HIDDEN),
  selected: new Set<string>(), page: 0, pageSize: 60, panel: false, adding: false,
  dateFrom: '', dateTo: '',
  ledL1: '', ledType: '', ledSource: '', ledSearch: '', ledMonth: null as string | null,
};

let version = 0;
const listeners = new Set<() => void>();
export function subscribe(fn: () => void) { listeners.add(fn); return () => { listeners.delete(fn); }; }
export function getVersion() { return version; }
export function refresh() { version++; listeners.forEach((f) => f()); }

export function scopedRows() { const f = S.dateFrom, t = S.dateTo; if (!f && !t) return db.rows; return db.rows.filter((r) => { const d = (r.datetime || '').slice(0, 10); if (f && d < f) return false; if (t && d > t) return false; return true; }); }

/* ---------- 字段值/比较 ---------- */
export function optLabel(f: AnyObj, v: any) { const o = ((f && f.options) || []).find((x: AnyObj) => x.value === v); return o ? o.label : (v || ''); }
export function optOrder(f: AnyObj, v: any) { const i = ((f && f.options) || []).findIndex((x: AnyObj) => x.value === v); return i < 0 ? 999 : i; }
export function numeric(v: any) { const n = parseFloat(v); return isNaN(n) ? null : n; }
export function cmpVals(a: any, b: any, type: string, f: AnyObj) {
  const ea = a == null || a === '', eb = b == null || b === '';
  if (ea && eb) return 0; if (ea) return 1; if (eb) return -1;
  if (type === 'number') { const x = numeric(a), y = numeric(b); return (x == null ? 0 : x) - (y == null ? 0 : y); }
  if (type === 'date') { return a < b ? -1 : a > b ? 1 : 0; }
  if (type === 'select') { const oa = optOrder(f, a), ob = optOrder(f, b); if (oa !== ob) return oa - ob; }
  return String(a).localeCompare(String(b), 'zh-Hans-CN');
}

/* ---------- 运算符矩阵 ---------- */
export const OPS: Record<string, [string, string][]> = {
  text: [['is', '等于'], ['isNot', '不等于'], ['contains', '包含'], ['notContains', '不包含'], ['startsWith', '开头是'], ['endsWith', '结尾是'], ['isEmpty', '为空'], ['isNotEmpty', '不为空']],
  longtext: [['contains', '包含'], ['notContains', '不包含'], ['isEmpty', '为空'], ['isNotEmpty', '不为空']],
  number: [['is', '等于'], ['isNot', '不等于'], ['gt', '大于'], ['gte', '大于等于'], ['lt', '小于'], ['lte', '小于等于'], ['between', '在范围内'], ['isEmpty', '为空'], ['isNotEmpty', '不为空']],
  select: [['is', '等于'], ['isNot', '不等于'], ['containsAny', '包含'], ['notContains', '不包含'], ['isEmpty', '为空'], ['isNotEmpty', '不为空']],
  date: [['is', '等于'], ['gt', '晚于'], ['lt', '早于'], ['between', '在范围内'], ['lastNDays', '最近 N 天'], ['isEmpty', '为空'], ['isNotEmpty', '不为空']],
  checkbox: [['is', '等于'], ['isNot', '不等于']],
};
export function opsFor(type: string) { return OPS[type] || OPS.text; }
export const MULTI_OPS: Record<string, number> = { containsAny: 1, containsAll: 1, notContains: 1 };
export const NO_VALUE: Record<string, number> = { isEmpty: 1, isNotEmpty: 1 };

export function matchFilter(row: AnyObj, f: AnyObj): boolean {
  const fld = FMAP[f.fieldKey]; if (!fld) return true;
  const op = f.operator, v = row[f.fieldKey];
  const hasVal = (f.values && f.values.length) || (f.value !== undefined && f.value !== '' && f.value !== null) || f.value2;
  if (!NO_VALUE[op] && !hasVal) return true;
  const sv = v == null ? '' : String(v);
  switch (op) {
    case 'isEmpty': return sv === '';
    case 'isNotEmpty': return sv !== '';
    case 'is': return String(v) === String(f.value);
    case 'isNot': return String(v) !== String(f.value);
    case 'contains': return sv.includes(f.value || '');
    case 'notContains': return !sv.includes(f.value || '');
    case 'startsWith': return sv.startsWith(f.value || '');
    case 'endsWith': return sv.endsWith(f.value || '');
    case 'containsAny': { const vs = f.values || []; return vs.length ? vs.includes(String(v)) : true; }
    case 'containsAll': { const vs = f.values || []; return vs.length ? vs.includes(String(v)) : true; }
    default: break;
  }
  if (fld.type === 'number') {
    const n = numeric(v) as number;
    if (op === 'gt') return n > (numeric(f.value) as number);
    if (op === 'gte') return n >= (numeric(f.value) as number);
    if (op === 'lt') return n < (numeric(f.value) as number);
    if (op === 'lte') return n <= (numeric(f.value) as number);
    if (op === 'between') return n >= (numeric(f.value) as number) && n <= (numeric(f.value2) as number);
  }
  if (fld.type === 'date') {
    if (op === 'gt') return sv > f.value;
    if (op === 'lt') return sv < f.value;
    if (op === 'between') return sv >= f.value && sv <= f.value2;
    if (op === 'lastNDays') { const d = new Date(); d.setDate(d.getDate() - (parseInt(f.value) || 7)); return new Date(sv) >= d; }
  }
  return true;
}
export function isActiveFilter(f: AnyObj) { if (!f) return false; if (NO_VALUE[f.operator]) return true; if (f.values && f.values.length) return true; const v = f.value, v2 = f.value2; return (v !== undefined && v !== '' && v != null) || (v2 !== undefined && v2 !== '' && v2 != null); }
export function evalFilters(row: AnyObj) {
  const groups = S.groups.map((g: AnyObj) => ({ conjunction: g.conjunction, filters: g.filters.filter(isActiveFilter) })).filter((g: AnyObj) => g.filters.length);
  if (!groups.length) return true;
  const gRes = groups.map((g: AnyObj) => (g.conjunction === 'or' ? g.filters.some((f: AnyObj) => matchFilter(row, f)) : g.filters.every((f: AnyObj) => matchFilter(row, f))));
  return S.conjunction === 'or' ? gRes.some(Boolean) : gRes.every(Boolean);
}
export function applyView() {
  let xs = db.rows.filter(evalFilters);
  if (S.search) { const q = S.search.toLowerCase(); xs = xs.filter((r) => ((r.counterparty || '') + (r.note || '') + (r.purpose_l1 || '') + (r.account || '')).toLowerCase().includes(q)); }
  const sorts = S.sorts.length ? S.sorts : [{ fieldKey: 'datetime', direction: 'desc' }];
  xs.sort((a, b) => { for (const s of sorts) { const f = FMAP[s.fieldKey]; if (!f) continue; const c = cmpVals(a[s.fieldKey], b[s.fieldKey], f.type, f); if (c) return s.direction === 'desc' ? -c : c; } return 0; });
  return xs;
}

/* ---------- 视图管理 ---------- */
export function allViews(): AnyObj[] { return (WB.views || []).concat(SAVED_VIEWS); }
export function currentViewObj() {
  return { id: S.viewId, name: (allViews().find((x) => x.id === S.viewId) || {}).name || '视图', form: 'grid', conjunction: S.conjunction, filters: S.groups.flatMap((g: AnyObj) => g.filters), sorts: S.sorts, groupings: S.groupBy ? [{ fieldKey: S.groupBy, direction: 'asc' }] : [], hiddenFields: [...S.hidden], fieldOrder: [], widths: {} };
}
export function loadView(id: string) {
  S.viewId = id;
  const v = allViews().find((x) => x.id === id) || (WB.views || [])[0];
  if (!v) return;
  S.groups = JSON.parse(JSON.stringify(v.filters && v.filters.length ? [{ conjunction: v.conjunction || 'and', filters: v.filters }] : [{ conjunction: 'and', filters: [] }]));
  S.conjunction = v.conjunction || 'and';
  S.sorts = JSON.parse(JSON.stringify(v.sorts || []));
  S.groupBy = (v.groupings && v.groupings[0] && v.groupings[0].fieldKey) || '';
  S.hidden = new Set((v.hiddenFields && v.hiddenFields.length) ? v.hiddenFields : DEFAULT_HIDDEN);
  S.page = 0; S.selected.clear();
}
export function saveAsView(name: string) { const v = currentViewObj(); v.id = 'u_' + Date.now(); v.name = name || '我的视图'; SAVED_VIEWS.push(v); saveViews(); S.viewId = v.id; }
export function curView() { return allViews().find((x) => x.id === S.viewId) || null; }
export function isUserView(id: string) { return String(id || '').indexOf('u_') === 0; }
export function renameView(nm: string) { const v = curView(); if (!v || !nm) return; if (isUserView(v.id)) { v.name = nm; saveViews(); } else { const nv = currentViewObj(); nv.id = 'u_' + Date.now(); nv.name = nm; SAVED_VIEWS.push(nv); saveViews(); S.viewId = nv.id; } }
export function overwriteView() { const v = curView(); if (!v) return; const cur = currentViewObj(); if (isUserView(v.id)) { Object.assign(v, { filters: cur.filters, sorts: cur.sorts, groupings: cur.groupings, hiddenFields: cur.hiddenFields, conjunction: cur.conjunction }); saveViews(); } else { cur.id = 'u_' + Date.now(); cur.name = (v.name || '视图') + '（副本）'; SAVED_VIEWS.push(cur); saveViews(); S.viewId = cur.id; } }
export function deleteView() { const v = curView(); if (!v || !isUserView(v.id)) return false; SAVED_VIEWS = SAVED_VIEWS.filter((x) => x.id !== v.id); saveViews(); S.viewId = 'all'; return true; }
export function setDefaultView() { PREFS.defaultView = S.viewId; saveJSON(PKEY, PREFS); }
export function exportViews() { download('billkit_views.json', JSON.stringify({ version: 1, views: SAVED_VIEWS }, null, 1), 'application/json'); }
export function importViewsPayload(o: any) { const vs = Array.isArray(o) ? o : (o.views || []); let n = 0; vs.forEach((v: AnyObj) => { if (!v) return; v.id = 'u_' + String(v.id || Date.now()).replace(/^u_/, ''); if (!SAVED_VIEWS.some((x) => x.id === v.id)) { SAVED_VIEWS.push(v); n++; } }); saveViews(); return n; }
export function activeFilterCount() { return S.groups.reduce((n: number, g: AnyObj) => n + g.filters.filter((f: AnyObj) => { if (NO_VALUE[f.operator]) return true; return (f.values && f.values.length) || (f.value !== undefined && f.value !== '' && f.value != null) || f.value2; }).length, 0); }

/* ---------- 字段/值映射规则引擎 ---------- */
export function newRule() { return { id: 'r_' + Date.now() + Math.floor(Math.random() * 1000), enabled: true, when: { fieldKey: 'purpose_l1', operator: 'is', value: '' }, set: { fieldKey: 'purpose_l1', value: '' } }; }
export function ruleActive(r: AnyObj) { return !!(r && r.enabled !== false && r.when && r.set && r.set.fieldKey && isActiveFilter(r.when)); }
export function ruleMatches(row: AnyObj, r: AnyObj) { return matchFilter(row, { fieldKey: r.when.fieldKey, operator: r.when.operator, value: r.when.value, value2: r.when.value2, values: r.when.values }); }
export function computeMapping() {
  const active = MAPPING_RULES.filter(ruleActive);
  const rows = scopedRows();
  const perRule: Record<string, number> = {}; MAPPING_RULES.forEach((r) => (perRule[r.id] = 0));
  const changed: AnyObj[] = []; const unmatchedRows: AnyObj[] = []; const samples: AnyObj[] = [];
  rows.forEach((row) => {
    let hit: AnyObj | null = null;
    for (let i = 0; i < active.length; i++) { if (ruleMatches(row, active[i])) { hit = active[i]; break; } }
    if (!hit) { unmatchedRows.push(row); return; }
    perRule[hit.id] = (perRule[hit.id] || 0) + 1;
    const before = row[hit.set.fieldKey];
    if (String(before) === String(hit.set.value)) return;
    changed.push({ row, rule: hit, before, after: hit.set.value });
    if (samples.length < 8) samples.push({ id: row._id, cp: row.counterparty, field: (FMAP[hit.set.fieldKey] || {}).label || hit.set.fieldKey, before, after: hit.set.value });
  });
  const hitTotal = Object.keys(perRule).reduce((a, k) => a + (perRule[k] || 0), 0);
  return { active, rows, perRule, changed, unmatchedRows, samples, hitTotal };
}
export let MAP_UNDO: AnyObj[] | null = null;
export function mapApply() {
  const m = computeMapping();
  if (!m.changed.length) return 0;
  MAP_UNDO = db.rows.map((r) => ({ ...r }));
  m.changed.forEach((x) => { const row = db.rows.find((r) => r._id === x.row._id); if (!row) return; row[x.rule.set.fieldKey] = x.rule.set.value; row.classify_by = 'rule'; apiPost('/api/rows/' + encodeURIComponent(row._id), { [x.rule.set.fieldKey]: x.rule.set.value, classify_by: 'rule' }); });
  return m.changed.length;
}
export function mapUndo() { if (!MAP_UNDO) return false; db.rows = MAP_UNDO.map((r) => ({ ...r })); MAP_UNDO = null; return true; }
export function mapExport() { download('billkit_mapping_rules.json', JSON.stringify({ version: 1, rules: MAPPING_RULES }, null, 1), 'application/json'); }
export function mapImportPayload(o: any) { const rs = Array.isArray(o) ? o : (o.rules || []); let n = 0; rs.forEach((r: AnyObj) => { if (r && r.when && r.set) { r.id = r.id || ('r_' + Date.now() + Math.floor(Math.random() * 1000)); MAPPING_RULES.push(r); n++; } }); saveRules(); return n; }

/* ---------- 导出 ---------- */
export function download(name: string, text: string, type?: string) { const b = new Blob([text], { type: type || 'text/csv' }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; a.click(); }
export function exportCsv() {
  const keys = ['counterparty', 'datetime', 'amount', 'type', 'purpose_l1', 'purpose_l2', 'confidence', 'classify_by', 'needs_review', 'source', 'account', 'note'];
  const cell = (v: any) => { v = v == null ? '' : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  const lines = [keys.join(',')];
  db.rows.forEach((r) => { lines.push(keys.map((k) => cell(k === 'needs_review' ? (isReview(r) ? '1' : '0') : r[k])).join(',')); });
  download('classified_corrected.csv', lines.join('\r\n'), 'text/csv');
}
export function exportKb() {
  const m: Record<string, number> = {}; db.rows.forEach((r) => { const c = (r.counterparty || '').trim(); if (!c) return; const k = c + '\u0001' + (r.purpose_l1 || '') + '\u0001' + (r.purpose_l2 || ''); m[k] = (m[k] || 0) + 1; });
  const merchants: Record<string, AnyObj> = {}; Object.keys(m).forEach((k) => { const p = k.split('\u0001'); const cp = p[0]; if (!merchants[cp] || m[k] > merchants[cp]._n) { merchants[cp] = { l1: p[1], l2: p[2], count: m[k], _n: m[k] }; } });
  Object.values(merchants).forEach((x) => delete x._n);
  const payload = { version: 1, merchants }; download('knowledge.json', JSON.stringify(payload, null, 1), 'application/json'); apiPost('/api/knowledge', payload);
}
export async function apiPost(path: string, body: any) { try { const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) }); return r.ok ? await r.json().catch(() => ({})) : { ok: false }; } catch (e) { return { ok: false, offline: true }; } }

/* ---------- 聚合辅助 ---------- */
export function sum(rows: AnyObj[]) { return rows.reduce((s, r) => s + (+r.amount || 0), 0); }
export function agg(rows: AnyObj[], f: (r: AnyObj) => string): [string, number][] { const o: Record<string, number> = {}; rows.forEach((r) => { const k = f(r) || '其他'; o[k] = (o[k] || 0) + (+r.amount || 0); }); return Object.entries(o).sort((a, b) => b[1] - a[1]); }
export function aggCount(rows: AnyObj[], f: (r: AnyObj) => string): [string, number][] { const o: Record<string, number> = {}; rows.forEach((r) => { const k = f(r) || '其他'; o[k] = (o[k] || 0) + 1; }); return Object.entries(o).sort((a, b) => b[1] - a[1]); }
export function span() { const ds = scopedRows().map((r) => (r.datetime || '').slice(0, 10)).filter((x) => x.length === 10).sort(); if (!ds.length) return { days: 0, min: '—', max: '—' }; const a = new Date(ds[0]).getTime(), b = new Date(ds[ds.length - 1]).getTime(); return { days: Math.round((b - a) / 86400000) + 1, min: ds[0], max: ds[ds.length - 1] }; }
export function kpi() { const total = scopedRows().length, expR = scopedRows().filter((r) => r.type === 'expense'), incR = scopedRows().filter((r) => r.type === 'income'), neuR = scopedRows().filter((r) => r.type === 'neutral'); const inc = sum(incR), exp = sum(expR), neu = sum(neuR); const rev = scopedRows().filter(isReview).length; const auto = total ? (((total - rev) * 100) / total).toFixed(1) : '0'; return { total, inc, exp, neu, rev, auto, net: inc - exp, sp: span() }; }

/* ---------- 导航 IA（工程化后：6 空间 / 12 项） ---------- */
export const NAV: { group: string; items: [string, string, string][] }[] = [
  { group: '概览', items: [['dashboard', '经营总览', 'overview'], ['inbox', '待办提醒', 'inbox']] },
  { group: '接入', items: [['ingest', '数据导入', 'ingest'], ['batches', '批次管理', 'batches'], ['sources', '来源映射', 'sources']] },
  { group: '交易', items: [['transactions', '交易明细', 'transactions']] },
  { group: '分类', items: [['taxonomy', '分类体系', 'taxonomy'], ['rules', '商户规则', 'rules'], ['mapping', '字段/值映射', 'rules']] },
  { group: '报表', items: [['reports', '报表', 'reports']] },
  { group: '导出', items: [['export', '台账导出', 'export']] },
  { group: '设置', items: [['settings', '偏好设置', 'settings'], ['data', '数据隐私', 'data']] },
];
export const REPORTS_TABS: [string, string][] = [['reports', '收支总览'], ['reports-structure', '结构占比'], ['reports-trend', '趋势与现金流'], ['reports-accounts', '账户'], ['reports-quality', '数据质量'], ['reports-budget', '预算']];

export function navActive(route: string) { return String(route || '').indexOf('reports') === 0 ? 'reports' : route; }


/* ---------- P3：全局 toast（轻量、无依赖） ---------- */
type Toast = { id: string; msg: string };
let toasts: Toast[] = [];
let toastVer = 0;
const toastListeners = new Set<() => void>();
export function toast(msg: string) {
  const id = Math.random().toString(36).slice(2);
  toasts = [...toasts, { id, msg }];
  toastVer++; toastListeners.forEach((f) => f());
  setTimeout(() => { toasts = toasts.filter((t) => t.id !== id); toastVer++; toastListeners.forEach((f) => f()); }, 2600);
}
export function subscribeToasts(fn: () => void) { toastListeners.add(fn); return () => { toastListeners.delete(fn); }; }
export function getToasts() { return toasts; }
export function getToastVersion() { return toastVer; }

/* ---------- P3：导出历史（本机） ---------- */
export const EXPORT_HISTORY_KEY = 'billkit_wb_export_history_v1';
export function loadExportHistory(): AnyObj[] { const h = loadJSON(EXPORT_HISTORY_KEY, []); return Array.isArray(h) ? h : []; }
export function addExportRecord(rec: AnyObj) {
  const h = loadExportHistory();
  h.unshift({ ...rec, time: Date.now() });
  const h2 = h.slice(0, 50);
  saveJSON(EXPORT_HISTORY_KEY, h2);
  return h2;
}

/* ---------- P3：批量操作一次性撤销 ---------- */
export let BULK_UNDO: AnyObj[] | null = null;
export function snapshotForBulk() { BULK_UNDO = db.rows.map((r) => ({ ...r })); }
export function undoBulk() { if (!BULK_UNDO) return false; db.rows = BULK_UNDO.map((r) => ({ ...r })); BULK_UNDO = null; return true; }
export function clearBulkUndo() { BULK_UNDO = null; }

/* ---------- 导出目标元数据 ---------- */
export const EXPORT_TARGETS: [string, string][] = [['mumu', '木木记账'], ['firefly', 'Firefly III'], ['beancount', 'Beancount'], ['review', '复核 CSV']];
