import React, { useSyncExternalStore } from 'react';
import * as C from './lib/core';

/* ---------- 图标 ---------- */
export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  const fn = (window as any).wbIcon;
  const html = typeof fn === 'function' ? fn(name, size) : '';
  return React.createElement('span', { className: 'ico', dangerouslySetInnerHTML: { __html: html } });
}

/* ---------- 按钮 ---------- */
type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: '' | 'primary' | 'ghost' | 'danger' };
export function Btn({ variant = '', className = '', children, ...p }: BtnProps) {
  return React.createElement('button', { className: (variant ? variant + ' ' : '') + className, ...p }, children);
}

/* ---------- KPI 卡 ---------- */
export function KpiGrid({ items }: { items: { k: string; v: React.ReactNode; color?: string; sub?: React.ReactNode }[] }) {
  return React.createElement('div', { className: 'kpis' },
    items.map((it, i) => React.createElement('div', { className: 'card', key: i },
      React.createElement('div', { className: 'k' }, it.k),
      React.createElement('div', { className: 'v', style: it.color ? { color: it.color } : undefined }, it.v),
      it.sub != null ? React.createElement('div', { className: 's' }, it.sub) : null,
    )));
}

/* ---------- 徽章 / Chip / 空态 ---------- */
export function Badge({ tone = '', children }: { tone?: string; children: React.ReactNode }) {
  return React.createElement('span', { className: 'badge ' + (tone || '') }, children);
}
export function Chip({ on = false, onClick, children }: { on?: boolean; onClick?: () => void; children: React.ReactNode }) {
  return React.createElement('span', { className: 'chip' + (on ? ' on' : ''), onClick }, children);
}
export function EmptyState({ children }: { children: React.ReactNode }) {
  return React.createElement('div', { className: 'hint' }, children);
}

/* ---------- 条形图（对应旧 bars / barsC） ---------- */
export function Bars({ data, total, valueFmt }: { data: [string, number][]; total?: number; valueFmt?: (n: number) => string }) {
  if (!data.length) return React.createElement('div', { className: 'hint' }, '无数据');
  const mx = Math.max(1, ...data.map((a) => a[1]));
  const fmt = valueFmt || ((n: number) => C.money0(n));
  return React.createElement(React.Fragment, null,
    data.map(([k, v], i) => React.createElement('div', { className: 'brow', key: i },
      React.createElement('div', { className: 'lab', title: k }, k),
      React.createElement('div', { className: 'tr' }, React.createElement('i', { style: { width: (v / mx * 100).toFixed(1) + '%' } })),
      React.createElement('div', { className: 'val' }, fmt(v), total ? React.createElement('span', { className: 'mini' }, ' ' + Math.round(v / total * 100) + '%') : null),
    )),
  );
}

/* ---------- 折线图（对应 line / line2 / lineSigned） ---------- */
export function LineChart({ series, xLabels, signed = false, height = 250 }: { series: { label: string; color: string; values: number[] }[]; xLabels: string[]; signed?: boolean; height?: number }) {
  if (!xLabels.length) return React.createElement('div', { className: 'hint' }, '无数据');
  const W = 960, H = height, pl = 56, pb = 30, pt = 14, pr = 12;
  const all = series.flatMap((s) => s.values);
  const mx = Math.max(1, ...all);
  const mn = signed ? Math.min(0, ...all) : 0;
  const rng = (mx - mn) || 1;
  const sx = (i: number) => pl + (W - pl - pr) * (xLabels.length > 1 ? i / (xLabels.length - 1) : 0);
  const sy = (v: number) => pt + (H - pt - pb) * (1 - (v - mn) / rng);
  const zero = sy(0);
  const step = Math.ceil(xLabels.length / 14);
  return React.createElement('svg', { viewBox: `0 0 ${W} ${H}` },
    signed ? React.createElement('line', { x1: pl, y1: zero, x2: W - pr, y2: zero, stroke: '#d6d9e0' })
           : React.createElement('line', { x1: pl, y1: H - pb, x2: W - pr, y2: H - pb, stroke: '#d6d9e0' }),
    series.map((s, si) => React.createElement('path', {
      key: si, d: s.values.map((v, i) => (i ? 'L' : 'M') + sx(i).toFixed(1) + ' ' + sy(v).toFixed(1)).join(' '),
      fill: 'none', stroke: s.color, strokeWidth: 2,
    })),
    xLabels.map((m, i) => (xLabels.length <= 14 || i % step === 0)
      ? React.createElement('text', { key: i, x: sx(i).toFixed(1), y: H - 8, fontSize: 10, fill: '#6b7383', textAnchor: 'middle' }, m.slice(2))
      : null),
    React.createElement('text', { x: 6, y: 16, fontSize: 10, fill: '#6b7383' }, C.money0(mx)),
    series.length > 1
      ? React.createElement('g', { fontSize: 11 }, series.map((s, si) => React.createElement('g', { key: si },
          React.createElement('rect', { x: W - 150 + si * 74, y: 8, width: 10, height: 10, fill: s.color }),
          React.createElement('text', { x: W - 136 + si * 74, y: 18, fill: '#6b7383' }, s.label))))
      : null,
  );
}

/* ---------- 通用小表 ---------- */
export function DataTable({ cols, children }: { cols: string[]; children: React.ReactNode }) {
  return React.createElement('div', { className: 'tablewrap' }, React.createElement('table', null,
    React.createElement('thead', null, React.createElement('tr', null, cols.map((c, i) => React.createElement('th', { key: i }, c)))),
    React.createElement('tbody', null, children),
  ));
}


/* ---------- P3：全局 toast 容器 ---------- */
export function Toaster() {
  useSyncExternalStore(C.subscribeToasts, C.getToastVersion);
  const list = C.getToasts();
  return React.createElement('div', { className: 'toaster', role: 'status', 'aria-live': 'polite' },
    list.map((t: any) => React.createElement('div', { className: 'toast', key: t.id }, t.msg)));
}
