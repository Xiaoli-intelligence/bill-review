import React, { useState } from 'react';
import * as C from './lib/core';
import { Icon, Btn, KpiGrid, Badge, Chip, EmptyState, Bars, LineChart, DataTable } from './ui';

const S = C.S;

/* ================= 通用：日期范围条 ================= */
function ScopeBar() {
  const has = S.dateFrom || S.dateTo;
  const setRange = (kind: string) => {
    const now = new Date(), p = (n: number) => String(n).padStart(2, '0');
    const fmt = (d: Date) => d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
    let f = '', t = '';
    if (kind === 'month') { f = fmt(new Date(now.getFullYear(), now.getMonth(), 1)); t = fmt(new Date(now.getFullYear(), now.getMonth() + 1, 0)); }
    else if (kind === 'lastmonth') { f = fmt(new Date(now.getFullYear(), now.getMonth() - 1, 1)); t = fmt(new Date(now.getFullYear(), now.getMonth(), 0)); }
    else if (kind === 'd30') { const a = new Date(now); a.setDate(a.getDate() - 29); f = fmt(a); t = fmt(now); }
    else if (kind === 'year') { f = fmt(new Date(now.getFullYear(), 0, 1)); t = fmt(new Date(now.getFullYear(), 11, 31)); }
    S.dateFrom = f; S.dateTo = t; S.ledMonth = null; C.refresh();
  };
  return (
    <div className="vbar scbar">
      <span className="mini">日期</span>
      <input type="date" value={S.dateFrom} onChange={(e) => { S.dateFrom = e.target.value; S.ledMonth = null; C.refresh(); }} />
      <span className="mini">~</span>
      <input type="date" value={S.dateTo} onChange={(e) => { S.dateTo = e.target.value; S.ledMonth = null; C.refresh(); }} />
      <button className="ghost" onClick={() => setRange('month')}>本月</button>
      <button className="ghost" onClick={() => setRange('lastmonth')}>上月</button>
      <button className="ghost" onClick={() => setRange('d30')}>近30天</button>
      <button className="ghost" onClick={() => setRange('year')}>今年</button>
      <button className="ghost" onClick={() => setRange('all')}>全部</button>
      <span className="mini">{has ? (S.dateFrom || '…') + ' ~ ' + (S.dateTo || '…') : '全部时间'}</span>
    </div>
  );
}

/* ================= 总览 ================= */
export function Dashboard() {
  const rev = C.db.rows.filter(C.isReview).length, total = C.db.rows.length;
  const inc = C.db.rows.filter((r) => r.type === 'income').reduce((s, r) => s + (+r.amount || 0), 0);
  const exp = C.db.rows.filter((r) => r.type === 'expense').reduce((s, r) => s + (+r.amount || 0), 0);
  const auto = total ? (((total - rev) * 100) / total).toFixed(1) : '0';
  const b = C.WB.batch;
  return (
    <div>
      <div className="mini" style={{ marginBottom: 12 }}>生成于 {C.stamp(C.WB.meta && C.WB.meta.generated_at)}</div>
      <KpiGrid items={[
        { k: '总笔数', v: total.toLocaleString() },
        { k: '收入合计', v: C.money(inc), color: 'var(--inc)' },
        { k: '支出合计', v: C.money(exp), color: 'var(--exp)' },
        { k: '自动率', v: auto + '%', color: 'var(--ok)', sub: `自动 ${total - rev} / 待复核 ${rev}` },
        { k: '待复核', v: rev, color: 'var(--warn)' },
      ]} />
      <div className="grid2">
        <div className="box"><h2>批次健康度</h2>
          <div className="brow"><div className="lab">自动率</div><div className="tr"><i style={{ width: auto + '%', background: 'var(--ok)' }} /></div><div className="val">{auto}%</div></div>
          <div className="brow"><div className="lab">待复核占比</div><div className="tr"><i style={{ width: (total ? (rev * 100 / total).toFixed(1) : 0) + '%', background: 'var(--warn)' }} /></div><div className="val">{total ? (rev * 100 / total).toFixed(1) : 0}%</div></div>
          <p className="mini" style={{ marginTop: 12 }}>复利在知识库：把人工判断沉淀为商户规则，下一批自动率应单调上升。</p>
        </div>
        <div className="box"><h2>最近批次</h2>
          {!b ? <EmptyState>本数据集未内嵌批次清单（生成时加 --batch 可显示）。</EmptyState> : (
            <table style={{ fontSize: 13 }}><tbody>
              <tr><td className="mini">来源</td><td>{b.input && b.input.source || '—'}</td></tr>
              <tr><td className="mini">条数</td><td>{(b.input && b.input.rows || 0).toLocaleString()}</td></tr>
              <tr><td className="mini">自动率</td><td>{b.stats && b.stats.auto_pct != null ? b.stats.auto_pct + '%' : '—'}</td></tr>
              <tr><td className="mini">去重移除</td><td>{(b.params && b.params.dedupe_removed) || 0}</td></tr>
              <tr><td className="mini">生成时间</td><td>{C.stamp(b.generated_at)}</td></tr>
            </tbody></table>
          )}
        </div>
      </div>
    </div>
  );
}

/* ================= 待办 ================= */
export function Inbox() {
  const rev = C.db.rows.filter(C.isReview);
  return (
    <div>
      <KpiGrid items={[
        { k: '待复核', v: rev.length, color: 'var(--warn)', sub: <a href="#/transactions?view=review">去复核 →</a> },
        { k: '低置信（<0.6）', v: C.db.rows.filter((r) => +r.confidence < 0.6).length },
        { k: '大额（≥1000）', v: C.db.rows.filter((r) => (+r.amount || 0) >= 1000).length, sub: <a href="#/transactions?view=big">查看 →</a> },
      ]} />
      <div className="box"><h2>待复核清单（前 20）</h2>
        {rev.length ? (
          <DataTable cols={['对手方', '时间', '金额', '置信']}>
            {rev.slice(0, 20).map((r) => (
              <tr key={r._id}>
                <td>{r.counterparty}</td>
                <td>{(r.datetime || '').slice(0, 16)}</td>
                <td className="num">{(+r.amount || 0).toFixed(2)}</td>
                <td><span className={'conf ' + (+r.confidence < 0.6 ? 'low' : '')}>{r.confidence || ''}</span></td>
              </tr>
            ))}
          </DataTable>
        ) : <EmptyState>没有待办，全部已处理。</EmptyState>}
      </div>
    </div>
  );
}

/* ================= 交易（多维表） ================= */
function ValueEditor({ f, fld }: { f: any; fld: any }) {
  if (C.NO_VALUE[f.operator]) return null;
  if (fld.type === 'select') {
    const opts = C.mergedFieldOptions(fld);
    if (C.MULTI_OPS[f.operator]) {
      const vals: string[] = f.values || [];
      const avail = opts.filter((o: any) => !vals.includes(o.value));
      return (
        <span className="tags">
          {vals.map((v) => <span className="tag" key={v}>{C.optLabel(fld, v)}<span className="x" onClick={() => { f.values = vals.filter((x) => x !== v); C.refresh(); }}>×</span></span>)}
          <select value="" onChange={(e) => { if (!e.target.value) return; f.values = [...vals, e.target.value]; C.refresh(); }}>
            <option value="">+ 选择</option>
            {avail.map((o: any) => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </span>
      );
    }
    return <select value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }}>
      <option value="">— 选值 —</option>
      {opts.map((o: any) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>;
  }
  if (fld.type === 'date') {
    if (f.operator === 'between') return <span><input type="date" value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }} /> <input type="date" value={f.value2 || ''} onChange={(e) => { f.value2 = e.target.value; C.refresh(); }} /></span>;
    if (f.operator === 'lastNDays') return <span><input type="number" style={{ width: 70 }} value={f.value || '7'} onChange={(e) => { f.value = e.target.value; C.refresh(); }} /> 天</span>;
    return <input type="date" value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }} />;
  }
  if (fld.type === 'number') {
    if (f.operator === 'between') return <span><input type="number" style={{ width: 90 }} value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }} /> ~ <input type="number" style={{ width: 90 }} value={f.value2 || ''} onChange={(e) => { f.value2 = e.target.value; C.refresh(); }} /></span>;
    return <input type="number" style={{ width: 110 }} value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }} />;
  }
  if (fld.type === 'checkbox') return <select value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }}><option value="true">是</option><option value="false">否</option></select>;
  return <input placeholder="值" style={{ width: 140 }} value={f.value || ''} onChange={(e) => { f.value = e.target.value; C.refresh(); }} />;
}

function FilterRow({ f, gi, fi }: { f: any; gi: number; fi: number }) {
  const fld = C.FMAP[f.fieldKey] || C.FIELDS[0];
  const ops = C.opsFor(fld.type);
  return (
    <div className="frow">
      <select value={f.fieldKey} onChange={(e) => { f.fieldKey = e.target.value; const nf = C.FMAP[e.target.value]; f.operator = C.opsFor(nf.type)[0][0]; f.value = ''; f.values = []; C.refresh(); }}>
        {C.FIELDS.map((x) => <option key={x.key} value={x.key}>{x.label}</option>)}
      </select>
      <select value={f.operator} onChange={(e) => { f.operator = e.target.value; if (C.MULTI_OPS[f.operator] && !f.values) f.values = [f.value].filter(Boolean); C.refresh(); }}>
        {ops.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
      <ValueEditor f={f} fld={fld} />
      <button className="ghost" onClick={() => { S.groups[gi].filters.splice(fi, 1); C.refresh(); }}>删除</button>
    </div>
  );
}

function FilterPanel() {
  return (
    <div className="filterPanel">
      <div className="fh"><b>设置筛选条件</b>
        <div className="seg">
          <button className={S.conjunction === 'and' ? 'on' : ''} onClick={() => { S.conjunction = 'and'; C.refresh(); }}>满足全部</button>
          <button className={S.conjunction === 'or' ? 'on' : ''} onClick={() => { S.conjunction = 'or'; C.refresh(); }}>满足任一</button>
        </div>
        <div className="grow" />
        <button className="ghost" onClick={() => { S.groups.push({ conjunction: 'and', filters: [] }); C.refresh(); }}>+ 添加条件组</button>
      </div>
      {!S.groups.some((g: any) => g.filters.length) ? <div className="mini" style={{ padding: '2px 0 8px' }}>还没有条件。点下方按钮加一条。</div> : null}
      {S.groups.map((g: any, gi: number) => (
        <div key={gi} className={S.groups.length > 1 ? 'fgroup' : ''}>
          {S.groups.length > 1 ? (
            <div className="ghead">
              <div className="seg">
                <button className={g.conjunction === 'and' ? 'on' : ''} onClick={() => { g.conjunction = 'and'; C.refresh(); }}>组内全部</button>
                <button className={g.conjunction === 'or' ? 'on' : ''} onClick={() => { g.conjunction = 'or'; C.refresh(); }}>组内任一</button>
              </div>
              <div className="grow" />
              <button className="ghost" onClick={() => { S.groups.splice(gi, 1); if (!S.groups.length) S.groups.push({ conjunction: 'and', filters: [] }); C.refresh(); }}>删组</button>
            </div>
          ) : null}
          {g.filters.map((f: any, fi: number) => <FilterRow key={fi} f={f} gi={gi} fi={fi} />)}
        </div>
      ))}
      <div style={{ marginTop: 8 }}><button className="ghost" onClick={() => { S.groups[S.groups.length - 1].filters.push({ fieldKey: 'purpose_l1', operator: 'is', value: '' }); C.refresh(); }}>+ 添加条件</button></div>
    </div>
  );
}

function Grid({ rows, cols }: { rows: any[]; cols: any[] }) {
  if (!C.db.rows.length) return <EmptyState>暂无数据</EmptyState>;
  if (!rows.length) return <EmptyState>没有符合筛选条件的行</EmptyState>;
  const start = S.page * S.pageSize;
  const pageRows = rows.slice(start, start + S.pageSize);
  const sortOf = (k: string) => S.sorts.find((s: any) => s.fieldKey === k);
  const toggleSort = (k: string) => { const cur = sortOf(k); if (!cur) S.sorts = [{ fieldKey: k, direction: 'asc' }]; else if (cur.direction === 'asc') cur.direction = 'desc'; else S.sorts = S.sorts.filter((s: any) => s.fieldKey !== k); S.page = 0; C.refresh(); };
  const cell = (f: any, r: any) => {
    const v = r[f.key];
    if (f.key === 'counterparty') {
      const alert = C.isReview(r) ? <Badge tone="b-review">待复核</Badge> : ((+r.confidence < 0.6) ? <span title={'置信 ' + r.confidence} style={{ color: 'var(--warn)', marginLeft: 6 }}>⚠</span> : null);
      return <span><span className="primary-cell" title={[r.account, (C.FMAP['classify_by'] && r.classify_by)].filter(Boolean).join(' · ')}>{v || ''}</span>{alert}</span>;
    }
    if (f.type === 'checkbox') return C.isReview(r) ? <Badge tone="b-review">待复核</Badge> : <Badge tone="b-ok">已处理</Badge>;
    if (f.type === 'select') { const o = (f.options || []).find((x: any) => x.value === v); return <Badge tone={o && o.tone ? 'b-' + o.tone : ''}>{C.optLabel(f, v) || v || ''}</Badge>; }
    if (f.type === 'number') return <span className={f.key === 'confidence' ? 'conf ' + (+v < 0.6 ? 'low' : '') : ''}>{f.key === 'amount' ? (+v || 0).toFixed(2) : (v || '')}</span>;
    if (f.type === 'date') return (v || '').slice(0, 16);
    if (f.key === 'note') return <span title={v}>{String(v || '').slice(0, 14)}</span>;
    return v || '';
  };
  const rowEls: React.ReactNode[] = [];
  if (S.groupBy) {
    const gf = C.FMAP[S.groupBy]; const buckets: Record<string, any[]> = {};
    pageRows.forEach((r) => { const k = r[S.groupBy]; const key = (k === '' || k == null) ? '未填' : k; (buckets[key] = buckets[key] || []).push(r); });
    const keys = Object.keys(buckets).filter((k) => k !== '未填').sort((a, b) => C.cmpVals(a, b, gf ? gf.type : 'text', gf));
    if (buckets['未填']) keys.push('未填');
    keys.forEach((k) => {
      rowEls.push(<tr className="grouprow" key={'g' + k}><td colSpan={cols.length + 1}>{C.optLabel(gf, k)} · {buckets[k].length} 行</td></tr>);
      buckets[k].forEach((r) => rowEls.push(rowEl(r)));
    });
  } else pageRows.forEach((r) => rowEls.push(rowEl(r)));
  function rowEl(r: any) {
    const sel = S.selected.has(r._id);
    return (
      <tr key={r._id} className={sel ? 'sel' : ''} data-r={r._id}>
        <td><input type="checkbox" checked={sel} onChange={(e) => { if (e.target.checked) S.selected.add(r._id); else S.selected.delete(r._id); C.refresh(); }} /></td>
        {cols.map((f) => {
          if (f.key === 'purpose_l1') {
            const cur = r.purpose_l1 || ''; const opts = C.taxL1().slice(); if (cur && opts.indexOf(cur) < 0) opts.unshift(cur);
            return <td key={f.key}><select value={cur} onChange={(e) => {
              const val = e.target.value;
              if (val === '__new_l1__') { const name = C.addCustomL1(prompt('新增用途一级名称') || ''); if (!name) { C.refresh(); return; } r.purpose_l1 = name; }
              else r.purpose_l1 = val;
              r.needs_review = false; C.apiPost('/api/rows/' + encodeURIComponent(r._id), { purpose_l1: r.purpose_l1, needs_review: false }); C.refresh();
            }}>{opts.map((t) => <option key={t} value={t}>{t}</option>)}<option value="__new_l1__">＋新建一级…</option></select></td>;
          }
          if (f.key === 'purpose_l2') return <td key={f.key}><input style={{ width: 96 }} value={r.purpose_l2 || ''} onChange={(e) => { r.purpose_l2 = e.target.value; C.apiPost('/api/rows/' + encodeURIComponent(r._id), { purpose_l2: e.target.value }); C.refresh(); }} /></td>;
          const isNum = f.type === 'number';
          return <td key={f.key} className={((isNum ? 'num ' : '') + (f.primary ? 'primary-cell' : '')).trim()}>{cell(f, r)}</td>;
        })}
      </tr>
    );
  }
  const allSel = pageRows.length > 0 && pageRows.every((r) => S.selected.has(r._id));
  return (
    <div className="tablewrap"><table>
      <thead><tr>
        <th style={{ width: 30 }}><input type="checkbox" checked={allSel} onChange={(e) => { pageRows.forEach((r) => { if (e.target.checked) S.selected.add(r._id); else S.selected.delete(r._id); }); C.refresh(); }} /></th>
        {cols.map((f) => { const s = sortOf(f.key); return <th key={f.key} onClick={() => toggleSort(f.key)}>{f.label}{s ? <span className="ar"> {s.direction === 'asc' ? '↑' : '↓'}</span> : null}</th>; })}
      </tr></thead>
      <tbody>{rowEls}</tbody>
    </table></div>
  );
}

function AddModal() {
  const [form, setForm] = useState<any>({ type: 'expense', l1: C.taxL1()[0] || '其他', source: ((C.WB.sources && C.WB.sources[0]) || 'wechat') });
  const set = (k: string, v: any) => setForm((p: any) => ({ ...p, [k]: v }));
  const srcs = (C.WB.sources && C.WB.sources.length) ? C.WB.sources : ['wechat', 'alipay', 'icbc', 'cmb', 'other'];
  const save = () => {
    const amt = parseFloat(form.amount || '0') || 0; const cp = form.counterparty || '';
    if (!cp && !amt) { alert('请至少填写对手方或金额'); return; }
    const row = { _id: 'm_' + Date.now(), counterparty: cp || '（手动）', datetime: (form.datetime || '').replace('T', ' ') || new Date().toISOString().slice(0, 16).replace('T', ' '), amount: amt.toFixed(2), type: form.type || 'expense', purpose_l1: form.l1 || '其他', purpose_l2: form.l2 || '', confidence: '1', classify_by: 'manual', needs_review: false, source: form.source || 'other', account: form.account || '', note: form.note || '' };
    C.db.rows.unshift(row); S.adding = false; S.page = 0; C.apiPost('/api/rows', row); C.refresh();
  };
  return (
    <div role="dialog" aria-modal="true" aria-label="单笔补录" style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,.55)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 50 }}>
      <div style={{ background: 'var(--panel)', border: '1px solid var(--line2)', borderRadius: 12, padding: 18, width: 520, maxWidth: '92vw', maxHeight: '90vh', overflow: 'auto' }}>
        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 12 }}><b>单笔补录</b><div className="grow" /><button className="ghost" onClick={() => { S.adding = false; C.refresh(); }}>取消</button></div>
        <div className="form">
          <div className="row"><div className="fitem"><label>时间</label><input autoFocus type="datetime-local" value={form.datetime || ''} onChange={(e) => set('datetime', e.target.value)} /></div><div className="fitem"><label>金额</label><input type="number" step="0.01" placeholder="0.00" value={form.amount || ''} onChange={(e) => set('amount', e.target.value)} /></div></div>
          <div className="row"><div className="fitem"><label>收支</label><select value={form.type} onChange={(e) => set('type', e.target.value)}><option value="expense">支出</option><option value="income">收入</option><option value="neutral">中性</option></select></div><div className="fitem"><label>来源</label><select value={form.source} onChange={(e) => set('source', e.target.value)}>{srcs.map((s: string) => <option key={s}>{s}</option>)}</select></div></div>
          <div className="fitem"><label>对手方</label><input placeholder="商户/对方" value={form.counterparty || ''} onChange={(e) => set('counterparty', e.target.value)} /></div>
          <div className="row"><div className="fitem"><label>用途一级</label><select value={form.l1} onChange={(e) => set('l1', e.target.value)}>{C.taxL1().map((t) => <option key={t}>{t}</option>)}</select></div><div className="fitem"><label>用途二级</label><input value={form.l2 || ''} onChange={(e) => set('l2', e.target.value)} /></div></div>
          <div className="row"><div className="fitem"><label>账户</label><input value={form.account || ''} onChange={(e) => set('account', e.target.value)} /></div><div className="fitem"><label>备注</label><input value={form.note || ''} onChange={(e) => set('note', e.target.value)} /></div></div>
        </div>
        <div style={{ marginTop: 14, textAlign: 'right' }}><button className="primary" onClick={save}>保存并加入</button></div>
      </div>
    </div>
  );
}

export function Transactions() {
  const rows = C.applyView();
  const cols = C.FIELDS.filter((f) => !S.hidden.has(f.key));
  const views = C.allViews();
  const pages = Math.max(1, Math.ceil(rows.length / S.pageSize));
  return (
    <div>
      <div className="view-toolbar">
        <span className="mini">视图</span>
        {views.map((v) => <Chip key={v.id} on={v.id === S.viewId} onClick={() => { C.loadView(v.id); C.refresh(); }}>{v.name}</Chip>)}
        <details className="mini" style={{ position: 'relative' }}>
          <summary style={{ cursor: 'pointer' }}>视图操作 ▾</summary>
          <div style={{ position: 'absolute', background: 'var(--panel)', border: '1px solid var(--line2)', borderRadius: 8, padding: 8, zIndex: 30, display: 'flex', flexDirection: 'column', gap: 4, whiteSpace: 'nowrap' }}>
            <button className="ghost" onClick={() => { const n = prompt('视图名'); if (n) C.saveAsView(n); C.refresh(); }}>另存为视图</button>
            <button className="ghost" onClick={() => { const n = prompt('新名称'); if (n) C.renameView(n); C.refresh(); }}>重命名</button>
            <button className="ghost" onClick={() => { C.overwriteView(); C.refresh(); }}>覆盖当前</button>
            <button className="ghost danger" onClick={() => { if (C.deleteView()) C.refresh(); else alert('内置视图不可删除'); }}>删除</button>
            <button className="ghost" onClick={() => { C.setDefaultView(); alert('已设为默认视图'); }}>设为默认</button>
            <button className="ghost" onClick={() => C.exportViews()}>导出视图</button>
            <button className="ghost" onClick={() => { const inp = document.createElement('input'); inp.type = 'file'; inp.accept = '.json'; inp.onchange = () => { const f = inp.files && inp.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => { try { const n = C.importViewsPayload(JSON.parse(rd.result)); alert('已导入 ' + n + ' 个视图'); C.refresh(); } catch (e) { C.toast('JSON 解析失败'); } }; rd.readAsText(f); }; inp.click(); }}>导入视图</button>
          </div>
        </details>
        <span className="sep" />
        <span className="mini">分组</span>
        <select value={S.groupBy} onChange={(e) => { S.groupBy = e.target.value; S.page = 0; C.refresh(); }}>
          <option value="">不分组</option>
          {C.FIELDS.filter((f) => f.type === 'select' || f.type === 'checkbox').map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
        </select>
        <details className="mini" style={{ position: 'relative' }}>
          <summary style={{ cursor: 'pointer' }}>列 ▾</summary>
          <div style={{ position: 'absolute', background: 'var(--panel)', border: '1px solid var(--line2)', borderRadius: 8, padding: 8, zIndex: 30 }}>
            {C.FIELDS.map((f) => <label key={f.key} style={{ display: 'block', whiteSpace: 'nowrap' }}><input type="checkbox" checked={!S.hidden.has(f.key)} onChange={(e) => { if (e.target.checked) S.hidden.delete(f.key); else S.hidden.add(f.key); C.refresh(); }} /> {f.label}</label>)}
          </div>
        </details>
        <div className="grow" />
        <button className="ghost" onClick={() => { S.panel = !S.panel; C.refresh(); }}><Icon name="filter" size={16} /> 筛选{C.activeFilterCount() ? ' · ' + C.activeFilterCount() : ''}</button>
        <input placeholder="搜索 对手方/备注/分类" style={{ width: 180 }} value={S.search} onChange={(e) => { S.search = e.target.value; S.page = 0; C.refresh(); }} />
        <details className="mini" style={{ position: 'relative' }}>
          <summary style={{ cursor: 'pointer' }}>导出 ▾</summary>
          <div style={{ position: 'absolute', background: 'var(--panel)', border: '1px solid var(--line2)', borderRadius: 8, padding: 8, zIndex: 30, display: 'flex', flexDirection: 'column', gap: 4, whiteSpace: 'nowrap' }}>
            <button className="ghost" onClick={() => C.exportCsv()}>导出已复核 CSV</button>
            <button className="ghost" onClick={() => C.exportKb()}>导出知识库</button>
          </div>
        </details>
        <button className="ghost" onClick={() => { location.hash = '#/ledger'; }}>按月账本</button>
        <button className="primary" onClick={() => { S.adding = true; C.refresh(); }}>＋ 单笔补录</button>
      </div>
      <ScopeBar />
      {S.selected.size ? (
        <div className="vbar">
          <span className="mini">已选 {S.selected.size} 行 · 批量归类</span>
          <select id="bulkSel" defaultValue=""><option value="">— 一级（不改） —</option>{C.taxL1().map((t) => <option key={t}>{t}</option>)}</select>
          <input id="bulkL2" placeholder="二级（可选）" style={{ width: 160 }} />
          <button className="primary" onClick={() => {
            const l1 = (document.getElementById('bulkSel') as HTMLSelectElement)?.value || '';
            const l2 = (document.getElementById('bulkL2') as HTMLInputElement)?.value || '';
            if (!l1 && !l2) return;
            const patch: any = { needs_review: false }; if (l1) patch.purpose_l1 = l1; if (l2) patch.purpose_l2 = l2;
            C.snapshotForBulk(); const ids = [...S.selected]; ids.forEach((id) => { const r = C.db.rows.find((x) => x._id === id); if (r) Object.assign(r, patch); }); C.toast('已批量归类 ' + ids.length + ' 行');
            fetch('/api/rows/bulk', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids, patch }) }).catch(() => {});
            S.selected.clear(); C.refresh();
          }}>应用</button>
          <button className="ghost" onClick={() => { S.selected.clear(); C.refresh(); }}>取消选择</button>
        </div>
      ) : null}
      {C.BULK_UNDO ? <div className="vbar"><span className="mini">已批量归类 · 可撤销</span><button className="ghost" onClick={() => { if (C.undoBulk()) { C.toast('已撤销批量归类'); C.refresh(); } }}>撤销</button><button className="ghost" onClick={() => { C.clearBulkUndo(); C.refresh(); }}>知道了</button></div> : null}
            {S.panel ? <FilterPanel /> : null}
      <Grid rows={rows} cols={cols} />
      <div className="pager">共 {rows.length} 行 · 第 {S.page + 1}/{pages} 页
        <button className="ghost" disabled={S.page <= 0} onClick={() => { S.page = Math.max(0, S.page - 1); C.refresh(); }}>上一页</button>
        <button className="ghost" disabled={S.page >= pages - 1} onClick={() => { S.page = Math.min(pages - 1, S.page + 1); C.refresh(); }}>下一页</button>
      </div>
      {S.adding ? <AddModal /> : null}
    </div>
  );
}

/* ================= 明细账本 ================= */
export function Ledger() {
  const base = C.scopedRows();
  let rows = base.slice();
  if (S.ledL1) rows = rows.filter((r) => r.purpose_l1 === S.ledL1);
  if (S.ledType) rows = rows.filter((r) => r.type === S.ledType);
  if (S.ledSource) rows = rows.filter((r) => r.source === S.ledSource);
  if (S.ledSearch) { const q = S.ledSearch.toLowerCase(); rows = rows.filter((r) => ((r.counterparty || '') + (r.note || '') + (r.purpose_l2 || '')).toLowerCase().includes(q)); }
  rows = rows.slice().sort((a, b) => ((a.datetime || '') < (b.datetime || '') ? -1 : 1));
  let run = 0; const runMap: Record<string, number> = {};
  rows.forEach((r) => { if (r.type === 'income') run += +r.amount || 0; else if (r.type === 'expense') run -= +r.amount || 0; runMap[r._id] = run; });
  const totInc = C.sum(rows.filter((r) => r.type === 'income')), totExp = C.sum(rows.filter((r) => r.type === 'expense'));
  const months = [...new Set(rows.map((r) => (r.datetime || '').slice(0, 7)).filter(Boolean))].sort();
  if (!S.ledMonth || months.indexOf(S.ledMonth) < 0) S.ledMonth = months.length ? months[months.length - 1] : '';
  const fr = S.ledMonth ? rows.filter((r) => (r.datetime || '').slice(0, 7) === S.ledMonth) : rows;
  const inc = C.sum(fr.filter((r) => r.type === 'income')), exp = C.sum(fr.filter((r) => r.type === 'expense'));
  const cm: Record<string, number> = {}; base.forEach((r) => { const k = r.purpose_l1 || '其他'; cm[k] = (cm[k] || 0) + 1; });
  const cats = Object.entries(cm).sort((a, b) => b[1] - a[1]);
  const sources = [...new Set(base.map((r) => r.source))].filter(Boolean) as string[];
  return (
    <div>
      <ScopeBar />
      <div className="vbar"><span className="mini">分类账本</span><Chip on={!S.ledL1} onClick={() => { S.ledL1 = ''; S.ledMonth = null; C.refresh(); }}>全部</Chip>{cats.map(([k, n]) => <Chip key={k} on={S.ledL1 === k} onClick={() => { S.ledL1 = k; S.ledMonth = null; C.refresh(); }}>{k} {n}</Chip>)}</div>
      <div className="vbar"><span className="mini">筛选</span>
        <select value={S.ledType} onChange={(e) => { S.ledType = e.target.value; C.refresh(); }}><option value="">收支：全部</option><option value="expense">支出</option><option value="income">收入</option><option value="neutral">中性</option></select>
        <select value={S.ledSource} onChange={(e) => { S.ledSource = e.target.value; C.refresh(); }}><option value="">来源：全部</option>{sources.map((x) => <option key={x} value={x}>{x}</option>)}</select>
        <input placeholder="搜索 对手方/备注" style={{ width: 160 }} value={S.ledSearch} onChange={(e) => { S.ledSearch = e.target.value; C.refresh(); }} />
        <span className="mini">月份</span>
        <select value={S.ledMonth || ''} onChange={(e) => { S.ledMonth = e.target.value; C.refresh(); }}>{months.slice().reverse().map((m) => <option key={m} value={m}>{C.monthLabel(m)}</option>)}</select>
      </div>
      <KpiGrid items={[
        { k: '范围收入', v: C.money0(totInc), color: 'var(--inc)' },
        { k: '范围支出', v: C.money0(totExp), color: 'var(--exp)' },
        { k: '范围净额', v: C.money0(totInc - totExp) },
        { k: `本月(${C.monthLabel(S.ledMonth)})笔数 / 净额`, v: fr.length + ' / ' + C.money0(inc - exp) },
      ]} />
      <div className="box"><h2>{C.monthLabel(S.ledMonth) || '全部'} 明细流水{S.ledL1 ? ' · ' + S.ledL1 : ''}（结余=本范围累计）</h2>
        <div className="tablewrap"><table><thead><tr>{['时间', '对手方', '收支', '金额', '分类', '账户', '备注', '结余'].map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{fr.length ? fr.map((r) => (
            <tr key={r._id}><td>{(r.datetime || '').slice(5, 16)}</td><td>{r.counterparty}</td><td><Badge>{r.type === 'income' ? '收入' : r.type === 'expense' ? '支出' : '中性'}</Badge></td><td className="num">{(r.type === 'income' ? '+' : r.type === 'expense' ? '-' : '')}{(+r.amount || 0).toFixed(2)}</td><td>{r.purpose_l1}/{r.purpose_l2}</td><td>{r.account || r.source || ''}</td><td>{String(r.note || '').slice(0, 18)}</td><td className="num">{(runMap[r._id] || 0).toFixed(2)}</td></tr>
          )) : <tr><td colSpan={8} className="hint">当前条件下无记录</td></tr>}</tbody></table></div>
      </div>
    </div>
  );
}

/* ================= 导入 / 批次 / 来源 / AI ================= */
export function Ingest() {
  const cmd = 'python3 scripts/make_workbench.py --input 你的账单.xlsx --out build/workbench.html --open';
  return (
    <div className="box form">
      <h2>导入流程（在本地引擎执行）</h2>
      <p className="mini">工作台是「导入结果的只读视图」；真正的导入与分类在本地命令行完成，不上传、不联网。步骤如下：</p>
      <div className="fitem"><label>① 放好原始账单</label><p className="mini">把微信 / 支付宝 / 工行 / 招行 的导出文件放到本地任意目录。</p></div>
      <div className="fitem"><label>② 运行生成命令</label><pre className="kbd" style={{ display: 'block', padding: 10, whiteSpace: 'pre-wrap' }}>{cmd}</pre><p className="mini">来源按表头指纹自动识别；日志会输出识别到的来源、条数与自动率。</p></div>
      <div className="fitem"><label>③ 打开生成的工作台</label><p className="mini">生成后自动打开（或手动双击 <code className="kbd">build/workbench.html</code>），在此复核、批量改分类、导出。</p></div>
      <p className="mini">进阶：<code className="kbd">billkit all</code> 全流程、<code className="kbd">billkit ai</code> 可选 AI 预分类、<code className="kbd">billkit migrate</code> + <code className="kbd">billkit serve</code> 起本地服务。</p>
    </div>
  );
}

export function Batches() {
  const b = C.WB.batch;
  if (!b) return <EmptyState>本数据集未内嵌批次清单。生成时加 --batch build/batch.json 可显示批次明细。</EmptyState>;
  const i = b.input || {}, st = b.stats || {};
  return (<div className="tablewrap"><table><thead><tr>{['来源', '条数', '自动率', '待复核', '去重移除', '生成时间'].map((c) => <th key={c}>{c}</th>)}</tr></thead>
    <tbody><tr><td>{i.source || '—'}</td><td className="num">{(i.rows || 0).toLocaleString()}</td><td>{st.auto_pct != null ? st.auto_pct + '%' : '—'}</td><td>{st.review != null ? st.review : '—'}</td><td>{(b.params && b.params.dedupe_removed) || 0}</td><td>{C.stamp(b.generated_at)}</td></tr></tbody></table></div>);
}

export function Sources() {
  const srcs = (C.WB.sources && C.WB.sources.length) ? C.WB.sources : [...new Set(C.db.rows.map((r) => r.source).filter(Boolean))];
  return (
    <div className="box"><h2>已识别的来源</h2>
      {srcs.length ? <div className="kpis">{srcs.map((s: string) => <div className="card" key={s}><div className="k">{s}</div><div className="v">{C.db.rows.filter((r) => r.source === s).length}</div><div className="s">条</div></div>)}</div> : <EmptyState>无来源信息</EmptyState>}
      <p className="mini">适配器按表头指纹自动识别微信/支付宝/工行/招行；其他来源用列映射 profile。新增来源只需加一个适配器模块 + 合成样本 + golden 测试。</p>
    </div>
  );
}

export function AI() {
  const byAi = C.db.rows.filter((r) => (r.classify_by || '').indexOf('ai') === 0).length;
  return (
    <div className="box"><h2>AI 预分类覆盖</h2>
      <div className="kpis">
        <div className="card"><div className="k">AI 判定</div><div className="v">{byAi}</div></div>
        <div className="card"><div className="k">规则判定</div><div className="v">{C.db.rows.filter((r) => r.classify_by && r.classify_by !== 'none' && (r.classify_by || '').indexOf('ai') !== 0).length}</div></div>
        <div className="card"><div className="k">待分类</div><div className="v">{C.db.rows.filter((r) => r.classify_by === 'none').length}</div></div>
      </div>
      <p className="mini">AI 分类是可选后端（Ollama / OpenAI 兼容网关），用命令行 <code className="kbd">billkit ai</code> 跑。工作台展示结果，不在此发起联网调用——保持纯本地。</p>
    </div>
  );
}

/* ================= 分类体系 / 商户规则 ================= */
export function Taxonomy() {
  const L1s = C.taxL1();
  const [sel, setSel] = useState<string>(L1s[0] || '');
  const [newL1, setNewL1] = useState('');
  const [l2, setL2] = useState<Record<string, string>>(() => { const m: Record<string, string> = {}; L1s.forEach((t) => (m[t] = C.taxL2All(t).join(', '))); return m; });
  const [tag, setTag] = useState('');
  const cur = sel || L1s[0] || '';
  const tags = (l2[cur] || '').split(',').map((x) => x.trim()).filter(Boolean);
  const setTags = (arr: string[]) => setL2((prev) => ({ ...prev, [cur]: arr.join(', ') }));
  const saveL2 = () => { const m = C.taxL2(); Object.keys(l2).forEach((k) => { m[k] = l2[k].split(',').map((x) => x.trim()).filter(Boolean); }); C.saveJSON(C.TAX_L2_KEY, m); C.toast('已保存到本机'); };
  return (
    <div className="box">
      <div className="view-toolbar">
        <input placeholder="新增一级名称" style={{ width: 200 }} value={newL1} onChange={(e) => setNewL1(e.target.value)} />
        <button className="primary" onClick={() => { const n = C.addCustomL1(newL1); if (!n) return; setNewL1(''); setL2((prev) => ({ ...prev, [n]: prev[n] || '' })); setSel(n); C.refresh(); }}>＋ 新增一级</button>
        <div className="grow" /><button className="primary" onClick={saveL2}>保存二级</button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '240px 1fr', gap: 16, alignItems: 'start' }}>
        <div className="tablewrap" style={{ maxHeight: 560, overflow: 'auto' }}>
          <table><tbody>{L1s.map((t, i) => (
            <tr key={t} onClick={() => setSel(t)} style={{ cursor: 'pointer', background: t === cur ? 'var(--accent-soft)' : undefined }}>
              <td style={{ fontWeight: t === cur ? 600 : 400 }}>{i + 1}. {t}{C.isCustomL1(t) ? <span className="mini"> 自定义</span> : null}</td>
            </tr>
          ))}</tbody></table>
        </div>
        <div>
          <div className="fitem"><label>{cur} · 二级分类（{tags.length}）</label>
            <div className="tags" style={{ maxWidth: '100%', minHeight: 38 }}>
              {tags.map((t) => <span className="tag" key={t}>{t}<span className="x" onClick={() => setTags(tags.filter((x) => x !== t))}>×</span></span>)}
              <input placeholder="输入后回车添加" style={{ border: 0, background: 'transparent', minWidth: 140, flex: 1 }} value={tag} onChange={(e) => setTag(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && tag.trim()) { if (!tags.includes(tag.trim())) setTags([...tags, tag.trim()]); setTag(''); } }} />
            </div>
          </div>
          {C.isCustomL1(cur) ? <button className="ghost danger" onClick={() => { if (confirm('删除一级「' + cur + '」？已使用该分类的行会保留原值。')) { C.delCustomL1(cur); setSel(L1s.find((x) => x !== cur) || ''); C.refresh(); } }}>删除该一级</button> : null}
          <p className="mini" style={{ marginTop: 10 }}>自定义分类存本机；导出知识库与复核结果仍以引擎 taxonomy 为准。</p>
        </div>
      </div>
    </div>
  );
}

export function Rules() {
  const m: Record<string, any> = {};
  C.db.rows.forEach((r) => { const cp = (r.counterparty || '').trim() || '（空）'; (m[cp] = m[cp] || { cp, n: 0, l1: {} }); m[cp].n++; const l1 = r.purpose_l1 || '其他'; m[cp].l1[l1] = (m[cp].l1[l1] || 0) + 1; });
  const arr = Object.values(m).map((x: any) => { let best = '其他', bn = 0; for (const k in x.l1) if (x.l1[k] > bn) { bn = x.l1[k]; best = k; } return { cp: x.cp, n: x.n, l1: best }; }).sort((a, b) => b.n - a.n);
  return (
    <div className="box">
      <div className="view-toolbar"><div className="grow" /><button className="ghost" onClick={() => { location.hash = '#/ai'; }}>智能分类 →</button><button onClick={() => C.exportKb()}>导出知识库</button></div>
      <h2>从复核结果聚合的商户→分类（前 300）</h2>
      <div className="tablewrap"><table><thead><tr><th>商户/对手方</th><th>条数</th><th>主分类</th><th>操作</th></tr></thead><tbody>
        {arr.slice(0, 300).map((x) => <tr key={x.cp}><td>{x.cp}</td><td className="num">{x.n}</td><td><Badge>{x.l1}</Badge></td><td><button className="ghost" onClick={() => { C.MAPPING_RULES.push({ id: 'r_' + Date.now(), enabled: true, when: { fieldKey: 'counterparty', operator: 'is', value: x.cp }, set: { fieldKey: 'purpose_l1', value: x.l1 } }); C.saveRules(); C.toast('已转为映射规则：' + x.cp + ' → ' + x.l1); }}>转为映射规则</button></td></tr>)}
        {!arr.length ? <tr><td colSpan={4} className="hint">暂无数据</td></tr> : null}
      </tbody></table></div>
      <p className="mini">「批量默认、单条例外」：把这些判断沉淀为可移植 JSON，下一批自动率单调上升。</p>
    </div>
  );
}

/* ================= 字段/值映射 ================= */
export function Mapping() {
  const m = C.computeMapping();
  const fldOpts = (sel: string) => C.FIELDS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>);
  return (
    <div>
      <div className="view-toolbar">
        <button onClick={() => { C.MAPPING_RULES.push(C.newRule()); C.saveRules(); C.refresh(); }}>＋ 新增规则</button>
        <button onClick={() => C.refresh()}>预览</button>
        <button className="primary" onClick={() => { const n = C.mapApply(); C.toast(n ? '已应用 ' + n + ' 行变更' : '没有可变更的行'); C.refresh(); }}>应用</button>
        <button onClick={() => { if (C.mapUndo()) { alert('已撤销'); C.refresh(); } else alert('没有可撤销的操作'); }}>撤销</button>
        <button onClick={() => C.mapExport()}>导出规则</button>
        <button onClick={() => { const inp = document.createElement('input'); inp.type = 'file'; inp.accept = '.json'; inp.onchange = () => { const f = inp.files && inp.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => { try { const n = C.mapImportPayload(JSON.parse(rd.result)); C.toast('已导入 ' + n + ' 条规则'); C.refresh(); } catch (e) { C.toast('JSON 解析失败'); } }; rd.readAsText(f); }; inp.click(); }}>导入规则</button>
      </div>
      <ScopeBar />
      <div className="box"><h2>映射规则（按顺序，首条命中生效；作用范围 = 上方日期范围）</h2>
        {C.MAPPING_RULES.length ? C.MAPPING_RULES.map((r: any, i: number) => {
          const wf = C.FMAP[r.when.fieldKey] || C.FIELDS[0]; const ops = C.opsFor(wf.type);
          return (
            <div className="frow" key={r.id}>
              <input type="checkbox" style={{ width: 'auto' }} checked={r.enabled !== false} onChange={(e) => { r.enabled = e.target.checked; C.saveRules(); C.refresh(); }} />
              <span className="mini">当</span>
              <select value={r.when.fieldKey} onChange={(e) => { const nf = C.FMAP[e.target.value]; r.when.fieldKey = e.target.value; r.when.operator = C.opsFor(nf.type)[0][0]; r.when.value = ''; C.saveRules(); C.refresh(); }}>{fldOpts(r.when.fieldKey)}</select>
              <select value={r.when.operator} onChange={(e) => { r.when.operator = e.target.value; C.saveRules(); C.refresh(); }}>{ops.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
              {C.NO_VALUE[r.when.operator] ? null : <input placeholder="值" style={{ width: 120 }} value={r.when.value || ''} onChange={(e) => { r.when.value = e.target.value; C.saveRules(); C.refresh(); }} />}
              <span className="mini">→ 设为</span>
              <select value={r.set.fieldKey || 'purpose_l1'} onChange={(e) => { r.set.fieldKey = e.target.value; C.saveRules(); C.refresh(); }}>{fldOpts(r.set.fieldKey)}</select>
              <input placeholder="目标值" style={{ width: 120 }} value={r.set.value || ''} onChange={(e) => { r.set.value = e.target.value; C.saveRules(); C.refresh(); }} />
              <button className="ghost danger" onClick={() => { C.MAPPING_RULES.splice(i, 1); C.saveRules(); C.refresh(); }}>删除</button>
              <span className="mini">命中 {m.perRule[r.id] || 0}</span>
            </div>
          );
        }) : <div className="mini" style={{ padding: '6px 0' }}>还没有规则。点「＋ 新增规则」。</div>}
      </div>
      <KpiGrid items={[
        { k: '生效规则', v: m.active.length },
        { k: '将变更行数', v: m.changed.length },
        { k: '命中但无变化', v: m.hitTotal - m.changed.length },
        { k: '未命中', v: m.unmatchedRows.length, color: 'var(--warn)' },
      ]} />
      <div className="box"><h2>变更示例（前 10）</h2><div className="tablewrap"><table><thead><tr>{['对手方', '字段', '变更前', '变更后'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
        {m.changed.slice(0, 10).map((x, i) => <tr key={i}><td>{x.row.counterparty}</td><td>{(C.FMAP[x.rule.set.fieldKey] || {}).label || x.rule.set.fieldKey}</td><td>{x.before || '—'}</td><td><Badge tone="b-ok">{x.after}</Badge></td></tr>)}
        {!m.changed.length ? <tr><td colSpan={4} className="hint">无</td></tr> : null}
      </tbody></table></div></div>
      <div className="box"><h2>未命中清单（前 12 · 共 {m.unmatchedRows.length}）</h2><div className="tablewrap"><table><thead><tr>{['对手方', '时间', '金额', '当前一级'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
        {m.unmatchedRows.slice(0, 12).map((r: any) => <tr key={r._id}><td>{r.counterparty}</td><td>{(r.datetime || '').slice(0, 10)}</td><td className="num">{(+r.amount || 0).toFixed(2)}</td><td>{r.purpose_l1}</td></tr>)}
        {!m.unmatchedRows.length ? <tr><td colSpan={4} className="hint">全部命中</td></tr> : null}
      </tbody></table></div>
      <p className="mini">应用前会留快照，可点「撤销」一次性回滚；映射在本地生效，有后端时尽力同步。</p></div>
    </div>
  );
}

/* ================= 报表 ================= */
export function Reports({ route }: { route: string }) {
  const tabs = C.REPORTS_TABS;
  const body = (() => {
    switch (route) {
      case 'reports-structure': return <><ReportStructure /><ReportShare /></>;
      case 'reports-trend': return <><ReportCashflow /><ReportYear /></>;
      case 'reports-accounts': return <ReportAccounts />;
      case 'reports-quality': return <><ReportQuality /><ReportAnomaly /></>;
      case 'reports-budget': return <ReportBudget />;
      default: return <ReportOverview />;
    }
  })();
  return (
    <div>
      <div className="vbar">{tabs.map(([id, name]) => <Chip key={id} on={route === id} onClick={() => { location.hash = '#/' + id; }}>{name}</Chip>)}</div>
      <ScopeBar />
      {body}
    </div>
  );
}

function ReportOverview() {
  const k = C.kpi();
  const expR = C.scopedRows().filter((r) => r.type === 'expense'), incR = C.scopedRows().filter((r) => r.type === 'income');
  const byMonE: Record<string, number> = {}, byMonI: Record<string, number> = {};
  expR.forEach((r) => { const mm = (r.datetime || '').slice(0, 7); if (mm) byMonE[mm] = (byMonE[mm] || 0) + (+r.amount || 0); });
  incR.forEach((r) => { const mm = (r.datetime || '').slice(0, 7); if (mm) byMonI[mm] = (byMonI[mm] || 0) + (+r.amount || 0); });
  const months = [...new Set([...Object.keys(byMonE), ...Object.keys(byMonI)])].sort();
  return (
    <div>
      
      <KpiGrid items={[
        { k: '总笔数', v: k.total.toLocaleString() },
        { k: '收入合计', v: C.money(k.inc), color: 'var(--inc)' },
        { k: '支出合计', v: C.money(k.exp), color: 'var(--exp)' },
        { k: '净结余', v: C.money(k.net), color: k.net >= 0 ? 'var(--inc)' : 'var(--exp)' },
        { k: '待复核', v: k.rev, color: 'var(--warn)' },
        { k: '自动率', v: k.auto + '%', color: 'var(--ok)' },
      ]} />
      <div className="box"><h2>月度趋势 · 支出 vs 收入</h2>
        <LineChart series={[{ label: '支出', color: '#b3261e', values: months.map((m) => byMonE[m] || 0) }, { label: '收入', color: '#1f7a4d', values: months.map((m) => byMonI[m] || 0) }]} xLabels={months} />
      </div>
      <div className="grid2">
        <div className="box"><h2>支出 · 按用途（前 12）</h2><Bars data={C.agg(expR, (r) => r.purpose_l1).slice(0, 12)} total={k.exp} valueFmt={C.money0} /></div>
        <div className="box"><h2>收支类型规模</h2><Bars data={[['支出', k.exp], ['收入', k.inc], ['中性', k.neu]]} total={k.exp + k.inc + k.neu} valueFmt={C.money0} /><p className="mini" style={{ marginTop: 10 }}>中性/转账为账户间资金运动（提现、互转、还款、理财申赎、外汇），不计收支。</p></div>
      </div>
    </div>
  );
}

function ReportStructure() {
  const expR = C.scopedRows().filter((r) => r.type === 'expense'), incR = C.scopedRows().filter((r) => r.type === 'income');
  const expSum = C.sum(expR), incSum = C.sum(incR);
  return (<div><div className="grid2">
    <div className="box"><h2>支出 · 按用途</h2><Bars data={C.agg(expR, (r) => r.purpose_l1)} total={expSum} valueFmt={C.money0} /></div>
    <div className="box"><h2>支出 · 按来源</h2><Bars data={C.agg(expR, (r) => r.source)} total={expSum} valueFmt={C.money0} /></div>
  </div><div className="grid2">
    <div className="box"><h2>收入 · 按用途</h2><Bars data={C.agg(incR, (r) => r.purpose_l1)} total={incSum} valueFmt={C.money0} /></div>
    <div className="box"><h2>收入 · 按来源</h2><Bars data={C.agg(incR, (r) => r.source)} total={incSum} valueFmt={C.money0} /></div>
  </div></div>);
}

function ReportShare() {
  const exp = C.sum(C.scopedRows().filter((r) => r.type === 'expense')), inc = C.sum(C.scopedRows().filter((r) => r.type === 'income'));
  const m: Record<string, any> = {}; C.scopedRows().forEach((r) => { const k = r.purpose_l1 || '其他'; (m[k] = m[k] || { l1: k, inc: 0, exp: 0, n: 0 }); m[k].n++; if (r.type === 'income') m[k].inc += +r.amount || 0; if (r.type === 'expense') m[k].exp += +r.amount || 0; });
  const L = Object.values(m).sort((a: any, b: any) => b.exp - a.exp) as any[];
  const expArr = L.filter((x) => x.exp > 0).map((x) => [x.l1, x.exp] as [string, number]).sort((a, b) => b[1] - a[1]);
  const incArr = L.filter((x) => x.inc > 0).map((x) => [x.l1, x.inc] as [string, number]).sort((a, b) => b[1] - a[1]);
  const l2 = C.agg(C.scopedRows().filter((r) => r.type === 'expense'), (r) => (r.purpose_l1 || '其他') + '·' + (r.purpose_l2 || '—')).slice(0, 20);
  return (<div><div className="grid2">
    <div className="box"><h2>支出 · 各板块占比</h2><Bars data={expArr} total={exp} valueFmt={C.money0} /></div>
    <div className="box"><h2>收入 · 各板块占比</h2><Bars data={incArr} total={inc} valueFmt={C.money0} /></div>
  </div>
    <div className="box"><h2>板块收支对比</h2><div className="tablewrap"><table><thead><tr>{['板块', '支出', '支出占比', '收入', '收入占比', '净额', '笔数'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
      {L.map((x) => <tr key={x.l1}><td>{x.l1}</td><td className="num">{C.money0(x.exp)}</td><td className="num">{C.pct(x.exp, exp)}</td><td className="num">{C.money0(x.inc)}</td><td className="num">{C.pct(x.inc, inc)}</td><td className="num" style={{ color: x.inc - x.exp >= 0 ? 'var(--inc)' : 'var(--exp)' }}>{C.money0(x.inc - x.exp)}</td><td className="num">{x.n}</td></tr>)}
    </tbody></table></div></div>
    <div className="box"><h2>支出 · 二级分类 Top 20</h2><Bars data={l2} total={exp} valueFmt={C.money0} /></div>
  </div>);
}

function ReportCashflow() {
  const by: Record<string, any> = {};
  C.scopedRows().forEach((r) => { const mm = (r.datetime || '').slice(0, 7); if (!mm) return; (by[mm] = by[mm] || { m: mm, inc: 0, exp: 0 }); if (r.type === 'income') by[mm].inc += +r.amount || 0; if (r.type === 'expense') by[mm].exp += +r.amount || 0; });
  const arr = Object.values(by).sort((a: any, b: any) => (a.m < b.m ? -1 : 1)) as any[];
  let cum = 0; arr.forEach((x) => { x.net = x.inc - x.exp; cum += x.net; x.cum = cum; });
  return (<div><div className="box"><h2>累计净额（收入−支出）</h2><LineChart series={[{ label: '累计净额', color: '#2e4eb8', values: arr.map((x) => x.cum) }]} xLabels={arr.map((x) => x.m)} signed height={240} /></div>
    <div className="box"><h2>月度净额</h2><div className="tablewrap"><table><thead><tr>{['月份', '收入', '支出', '净额', '累计'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
      {arr.map((x) => <tr key={x.m}><td>{C.monthLabel(x.m)}</td><td className="num">{C.money0(x.inc)}</td><td className="num">{C.money0(x.exp)}</td><td className="num" style={{ color: x.net >= 0 ? 'var(--inc)' : 'var(--exp)' }}>{C.money0(x.net)}</td><td className="num">{C.money0(x.cum)}</td></tr>)}
    </tbody></table></div></div></div>);
}

function ReportYear() {
  const m: Record<string, any> = {};
  C.scopedRows().forEach((r) => { const y = (r.datetime || '').slice(0, 4); if (!y) return; (m[y] = m[y] || { y, inc: 0, exp: 0, n: 0 }); m[y].n++; if (r.type === 'income') m[y].inc += +r.amount || 0; if (r.type === 'expense') m[y].exp += +r.amount || 0; });
  const L = Object.values(m).sort((a: any, b: any) => (a.y < b.y ? -1 : 1)) as any[];
  return (<div><div className="grid2">
    <div className="box"><h2>各年支出</h2><Bars data={L.map((x) => [x.y, x.exp])} valueFmt={C.money0} /></div>
    <div className="box"><h2>各年收入</h2><Bars data={L.map((x) => [x.y, x.inc])} valueFmt={C.money0} /></div>
  </div><div className="box"><h2>年度汇总</h2><div className="tablewrap"><table><thead><tr>{['年度', '收入', '支出', '净额', '笔数'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
    {L.map((x) => <tr key={x.y}><td>{x.y}</td><td className="num">{C.money0(x.inc)}</td><td className="num">{C.money0(x.exp)}</td><td className="num" style={{ color: x.inc - x.exp >= 0 ? 'var(--inc)' : 'var(--exp)' }}>{C.money0(x.inc - x.exp)}</td><td className="num">{x.n}</td></tr>)}
  </tbody></table></div></div></div>);
}

function ReportAccounts() {
  const m: Record<string, any> = {};
  C.scopedRows().forEach((r) => { const k = r.source || '未知'; (m[k] = m[k] || { s: k, inc: 0, exp: 0, neu: 0, n: 0 }); m[k].n++; if (r.type === 'income') m[k].inc += +r.amount || 0; else if (r.type === 'expense') m[k].exp += +r.amount || 0; else m[k].neu += +r.amount || 0; });
  const L = Object.values(m).sort((a: any, b: any) => (b.inc + b.exp) - (a.inc + a.exp)) as any[];
  const netArr = L.map((x) => [x.s, Math.abs(x.inc - x.exp)] as [string, number]).sort((a, b) => b[1] - a[1]);
  return (<div><div className="box"><h2>各来源 / 账户 收支与净流</h2><div className="tablewrap"><table><thead><tr>{['来源', '收入', '支出', '中性', '净流', '笔数'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
    {L.map((x) => <tr key={x.s}><td>{x.s}</td><td className="num">{C.money0(x.inc)}</td><td className="num">{C.money0(x.exp)}</td><td className="num">{C.money0(x.neu)}</td><td className="num" style={{ color: x.inc - x.exp >= 0 ? 'var(--inc)' : 'var(--exp)' }}>{C.money0(x.inc - x.exp)}</td><td className="num">{x.n}</td></tr>)}
  </tbody></table></div></div>
    <div className="box"><h2>净流规模（绝对值）</h2><Bars data={netArr} valueFmt={C.money0} /></div></div>);
}

function ReportAnomaly() {
  const big = C.scopedRows().filter((r) => (+r.amount || 0) >= 5000).sort((a, b) => (+b.amount) - (+a.amount));
  const low = C.scopedRows().filter((r) => (+r.confidence || 0) < 0.6 && r.type !== 'neutral');
  const revBig = C.scopedRows().filter((r) => C.isReview(r) && (+r.amount || 0) >= 1000).sort((a, b) => (+b.amount) - (+a.amount));
  const tbl = (arr: any[]) => (<div className="tablewrap"><table><thead><tr>{['时间', '对手方', '收支', '金额', '分类', '来源'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
    {arr.slice(0, 30).map((r) => <tr key={r._id}><td>{(r.datetime || '').slice(0, 10)}</td><td>{r.counterparty}</td><td>{r.type}</td><td className="num">{(+r.amount || 0).toFixed(2)}</td><td>{r.purpose_l1}</td><td>{r.source}</td></tr>)}
    {!arr.length ? <tr><td colSpan={6} className="hint">无</td></tr> : null}
  </tbody></table></div>);
  return (<div><KpiGrid items={[{ k: '大额(≥5000)', v: big.length }, { k: '低置信(<0.6)', v: low.length }, { k: '待复核且大额', v: revBig.length }]} />
    <div className="box"><h2>大额 Top 30</h2>{tbl(big)}</div><div className="box"><h2>待复核且大额(≥1000) Top 30</h2>{tbl(revBig)}</div></div>);
}

function ReportQuality() {
  const rev = C.scopedRows().filter(C.isReview); const neuR = C.scopedRows().filter((r) => r.type === 'neutral');
  const hb = C.scopedRows().filter((r) => (((r.category || '') + (r.counterparty || '') + (r.note || '')).indexOf('红包') >= 0));
  const hbIn = C.sum(hb.filter((r) => r.type === 'income')), hbEx = C.sum(hb.filter((r) => r.type === 'expense'));
  const merch = C.agg(C.scopedRows().filter((r) => r.type === 'expense'), (r) => (r.counterparty || '').trim() || '（空）').slice(0, 15);
  return (<div><div className="grid2">
    <div className="box"><h2>待复核 · 按来源（{rev.length} 笔）</h2><Bars data={C.aggCount(rev, (r) => r.source || '未知')} total={rev.length} valueFmt={(n) => String(n)} /><p className="mini" style={{ marginTop: 8 }}>无对手方 {rev.filter((r) => !(r.counterparty || '').trim()).length} 笔（多为银行流水，AI 也难判断）。</p></div>
    <div className="box"><h2>判定来源分布</h2><Bars data={C.aggCount(C.scopedRows(), (r) => r.classify_by || 'none')} valueFmt={(n) => String(n)} /></div>
  </div><div className="grid2">
    <div className="box"><h2>中性/转账 · 按类（不计收支）</h2><Bars data={C.agg(neuR, (r) => (r.purpose_l1 || '') + '/' + (r.purpose_l2 || '')).slice(0, 12)} total={Math.max(1, C.sum(neuR))} valueFmt={C.money0} /></div>
    <div className="box"><h2>红包</h2><Bars data={[['收到红包', hbIn], ['发出红包', hbEx]]} total={Math.max(1, hbIn + hbEx)} valueFmt={C.money0} /><p className="mini" style={{ marginTop: 8 }}>共 {hb.length} 笔；发出=人情往来/红包，收到=收入/红包，退款=退款冲正。</p></div>
  </div><div className="box"><h2>支出 · Top 15 商户</h2><Bars data={merch} total={C.sum(C.scopedRows().filter((r) => r.type === 'expense'))} valueFmt={C.money0} /></div></div>);
}

function ReportBudget() {
  const months = [...new Set(C.scopedRows().map((r) => (r.datetime || '').slice(0, 7)).filter(Boolean))];
  const expAll = C.sum(C.scopedRows().filter((r) => r.type === 'expense')); const monthly = months.length ? expAll / months.length : 0;
  const ms = [...months].sort(); const latest = ms[ms.length - 1];
  const latestExp = C.sum(C.scopedRows().filter((r) => r.type === 'expense' && (r.datetime || '').slice(0, 7) === latest));
  const m: Record<string, number> = {}; C.scopedRows().forEach((r) => { if (r.type !== 'expense') return; const k = r.purpose_l1 || '其他'; m[k] = (m[k] || 0) + (+r.amount || 0); });
  const rowsL1 = Object.entries(m).sort((a, b) => b[1] - a[1]);
  const [bud, setBud] = useState<number>(() => parseFloat(localStorage.getItem('billkit_budget') || '0') || 0);
  const budv = bud || monthly;
  return (<div><KpiGrid items={[
    { k: '月度预算', v: C.money0(budv), sub: <span><input type="number" style={{ width: 110, marginTop: 6 }} value={Math.round(budv)} onChange={(e) => { const v = parseFloat(e.target.value) || 0; setBud(v); localStorage.setItem('billkit_budget', String(v)); C.apiPost('/api/budget', { value: v }); }} /></span> },
    { k: '月均支出', v: C.money0(monthly), color: 'var(--exp)' },
    { k: `最新月支出(${latest || '—'})`, v: C.money0(latestExp) },
    { k: '预算余量(月均)', v: C.money0(budv - monthly), color: budv - monthly >= 0 ? 'var(--inc)' : 'var(--exp)' },
  ]} /><div className="box"><h2>各板块月均支出与占比</h2><div className="tablewrap"><table><thead><tr>{['板块', '月均支出', '占支出比'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
    {rowsL1.map(([k, v]) => <tr key={k}><td>{k}</td><td className="num">{C.money0(v / Math.max(1, months.length))}</td><td className="num">{C.pct(v, expAll)}</td></tr>)}
  </tbody></table></div></div></div>);
}

/* ================= 导出 / 系统 ================= */
export function ExportView() {
  const [sel, setSel] = useState<Record<string, boolean>>({ mumu: true });
  const doExport = () => {
    const targets = C.EXPORT_TARGETS.filter(([k]) => sel[k]).map(([k]) => k);
    if (!targets.length) { C.toast('请选择至少一个导出目标'); return; }
    C.exportCsv();
    C.addExportRecord({ targets, rows: C.db.rows.length, file: 'classified_corrected.csv' });
    C.toast('已生成并下载 · ' + targets.join(' / '));
    C.refresh();
  };
  return (
    <div>
      <div className="box form"><h2>选择目标（出口可插拔）</h2>
        {C.EXPORT_TARGETS.map(([k, l]) => <label key={k} style={{ display: 'flex', alignItems: 'center', gap: 8, margin: '6px 0', fontSize: 13 }}><input type="checkbox" checked={!!sel[k]} onChange={(e) => setSel((p) => ({ ...p, [k]: e.target.checked }))} style={{ width: 'auto' }} /> {l}</label>)}
        <div style={{ marginTop: 14 }}><button className="primary" onClick={doExport}>生成并下载</button></div>
        <p className="mini" style={{ marginTop: 10 }}>全部在本地生成，不上传。命令行等价：<code className="kbd">billkit export --classified build/classified.csv --out build/ --targets firefly</code></p>
      </div>
      <ExportHistoryBox />
    </div>
  );
}
export function Exports() { return <ExportHistoryBox />; }
function ExportHistoryBox() {
  const h = C.loadExportHistory();
  return (
    <div className="box"><h2>导出历史（本机）</h2>
      {h.length ? (
        <div className="tablewrap"><table><thead><tr>{['时间', '目标', '条数', '文件'].map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>
          {h.map((r: any, i: number) => <tr key={i}><td>{C.stamp(new Date(r.time).toISOString())}</td><td>{(r.targets || []).join(' / ')}</td><td className="num">{r.rows || 0}</td><td>{r.file || ''}</td></tr>)}
        </tbody></table></div>
      ) : <div className="hint">还没有导出记录。上面选择目标后生成一次即可。</div>}
      <p className="mini">记录只存在本机浏览器，不上传；清除浏览器数据会一并清除。</p>
    </div>
  );
}

export function Settings() {
  const views = C.allViews();
  return (<div className="box form">
    <div className="fitem"><label>默认视图</label><select value={C.PREFS.defaultView || 'all'} onChange={(e) => { C.PREFS.defaultView = e.target.value; C.saveJSON(C.PKEY, C.PREFS); }}>{views.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}</select></div>
    <p className="mini">偏好只存本机（localStorage），且只能收窄显示，不能打开构建里没有的功能。</p>
    <div style={{ marginTop: 12 }}><button className="danger" onClick={() => { if (confirm('清空本地偏好与自定义视图？此操作不可撤销。')) { localStorage.removeItem(C.PKEY); localStorage.removeItem(C.VKEY); location.reload(); } }}>清空本地偏好与自定义视图</button></div>
  </div>);
}
export function DataPrivacy() {
  return (<div className="box form">
    <p>所有数据在本机处理，不联网、不上传。工作台是内嵌数据的单文件，离线可开。</p>
    <p className="mini">真实账单绝不入库：仓库只带 sample/ 合成示例；data/ 与 build/ 被 .gitignore 排除。</p>
    <div className="kpis"><div className="card"><div className="k">数据集行数</div><div className="v">{C.db.rows.length}</div></div><div className="card"><div className="k">字段数</div><div className="v">{C.FIELDS.length}</div></div><div className="card"><div className="k">schema</div><div className="v" style={{ fontSize: 13 }}>{C.WB.schema || ''}</div></div></div>
  </div>);
}

/* ================= 路由表 ================= */
export function Views({ route }: { route: string }) {
  if (route === 'dashboard') return <Dashboard />;
  if (route === 'inbox') return <Inbox />;
  if (route === 'transactions') return <Transactions />;
  if (route === 'ledger') return <Ledger />;
  if (route === 'ingest') return <Ingest />;
  if (route === 'batches') return <Batches />;
  if (route === 'sources') return <Sources />;
  if (route === 'ai') return <AI />;
  if (route === 'taxonomy') return <Taxonomy />;
  if (route === 'rules') return <Rules />;
  if (route === 'mapping') return <Mapping />;
  if (route.indexOf('reports') === 0) return <Reports route={route} />;
  if (route === 'export') return <ExportView />;
  if (route === 'exports') return <Exports />;
  if (route === 'settings') return <Settings />;
  if (route === 'data') return <DataPrivacy />;
  return <Dashboard />;
}
