import React from 'react';
import * as C from './lib/core';
import { Icon } from './ui';

export function Sidebar({ route, onNavigate, open, onClose }: { route: string; onNavigate: (r: string) => void; open: boolean; onClose: () => void }) {
  const act = C.navActive(route);
  return (
    <React.Fragment>
      <aside className={'side' + (open ? ' open' : '')}>
        <div className="brand"><span className="dot" />billkit<span className="mini" style={{ fontWeight: 400, marginLeft: 'auto' }}>个人版创业OS</span></div>
        <nav className="nav">
          {C.NAV.map((g) => (
            <div className="grp" key={g.group}>
              <div className="gl">{g.group}</div>
              {g.items.map(([r, l, ic]) => (
                <div key={r} className={'item' + (act === r ? ' on' : '')} role="button" tabIndex={0} aria-current={act === r ? 'page' : undefined} onClick={() => { onNavigate(r); onClose(); }} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { onNavigate(r); onClose(); } }}>
                  <Icon name={ic} size={16} />
                  <span className="lbl">{l}</span>
                </div>
              ))}
            </div>
          ))}
        </nav>
      </aside>
      <div className="backdrop" hidden={!open} onClick={onClose} />
    </React.Fragment>
  );
}

export function Topbar({ title, onMenu, user }: { title: string; onMenu: () => void; user: any }) {
  return (
    <div className="topbar">
      <button className="ghost nav-toggle" onClick={onMenu} aria-label="菜单"><Icon name="menu" size={18} /></button>
      <h1>{title}</h1>
      <div className="grow" />
      {user ? <span className="mini user">已登录 {user.name || user.email || ''}</span> : null}
    </div>
  );
}

const TITLES: Record<string, string> = {
  dashboard: '经营总览', inbox: '待办提醒', ingest: '数据导入', batches: '批次管理', sources: '来源与映射',
  transactions: '全部交易', ledger: '明细账本', taxonomy: '分类体系', rules: '商户规则', mapping: '字段 / 值映射',
  ai: '智能分类', reports: '收支总览', 'reports-structure': '结构占比', 'reports-trend': '趋势与现金流', 'reports-accounts': '账户',
  'reports-quality': '数据质量', 'reports-budget': '预算',
  export: '导出到账本', exports: '导出记录', settings: '偏好设置', data: '数据与隐私',
};
export function titleFor(route: string) { return TITLES[route] || '经营总览'; }
