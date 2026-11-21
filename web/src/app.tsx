import React, { useEffect, useState, useSyncExternalStore } from 'react';
import * as C from './lib/core';
import { Sidebar, Topbar, titleFor } from './layout';
import { Views } from './views';
import { Toaster } from './ui';

function getRoute(): string {
  const h = location.hash.replace(/^#\/?/, '');
  const i = h.indexOf('?');
  return (i < 0 ? h : h.slice(0, i)) || 'dashboard';
}
function parseQuery(): URLSearchParams {
  const h = location.hash; const i = h.indexOf('?');
  return new URLSearchParams(i < 0 ? '' : h.slice(i + 1));
}

function bootTransactionState(route: string) {
  C.S.route = route;
  if (route === 'transactions') {
    const p = parseQuery();
    const vid = p.get('view');
    if (vid) C.loadView(vid);
  }
}

/* ---------- 鉴权门禁（线上 finlaw.cloud 生效；本地离线直开） ---------- */
function useAuth() {
  const forcedGate = (window as any).__WB_AUTH__ === 'required';
  const [state, setState] = useState<'checking' | 'ok' | 'gate'>(forcedGate ? 'gate' : (C.PROD_HOST ? 'checking' : 'ok'));
  const [msg, setMsg] = useState('');
  useEffect(() => {
    if (forcedGate) { setMsg('请先登录创业OS 后重试'); return; }
    if (!C.PROD_HOST) return;
    (async () => {
      try {
        const r = await fetch('/api/auth/session?product=billkit', { credentials: 'include' });
        if (!r.ok) { setMsg(r.status === 401 ? '未检测到登录态，请先登录创业OS' : '登录服务暂时不可用'); setState('gate'); return; }
        const s = await r.json(); let me = s.user;
        try { const pr = await fetch('/api/auth/profile', { headers: { Authorization: 'Bearer ' + (s.accessToken || '') } }); if (pr.ok) me = await pr.json(); } catch (e) {}
        C.setUser(me || s.user || {}); setState('ok');
      } catch (e) { setMsg('登录服务暂时不可用'); setState('gate'); }
    })();
  }, []);
  return { state, msg };
}

function AuthGate({ msg }: { msg: string }) {
  const [tab, setTab] = useState<'login' | 'reg'>('login');
  const [form, setForm] = useState<any>({});
  const set = (k: string, v: any) => setForm((p: any) => ({ ...p, [k]: v }));
  return (
    <div style={{ position: 'fixed', inset: 0, background: 'var(--bg)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 200 }}>
      <div style={{ background: 'var(--panel)', border: '1px solid var(--line2)', borderRadius: 14, padding: 24, width: 380, maxWidth: '92vw' }}>
        <div style={{ textAlign: 'center', fontSize: 18, fontWeight: 700 }}>billkit</div>
        <div style={{ display: 'flex', justifyContent: 'center', gap: 8, margin: '12px 0' }}>
          <button className={tab === 'login' ? 'on' : ''} onClick={() => setTab('login')}>登录</button>
          <button className={tab === 'reg' ? 'on' : ''} onClick={() => setTab('reg')}>注册</button>
        </div>
        {tab === 'login' ? (
          <div>
            <button className="primary" style={{ width: '100%', padding: 10 }} onClick={() => window.open('https://app.finlaw.cloud/', '_blank')}>使用创业OS 登录</button>
            <div className="mini" style={{ marginTop: 10, textAlign: 'center' }}>{msg}</div>
            <button className="ghost" style={{ width: '100%', marginTop: 8 }} onClick={() => location.reload()}>我已登录，重试</button>
          </div>
        ) : (
          <div>
            <div className="fitem"><label>邮箱</label><input type="email" placeholder="you@example.com" value={form.email || ''} onChange={(e) => set('email', e.target.value)} /></div>
            <div className="fitem"><label>验证码</label><input inputMode="numeric" placeholder="6位验证码" value={form.code || ''} onChange={(e) => set('code', e.target.value)} /></div>
            <div className="fitem"><label>姓名</label><input placeholder="你的名字" value={form.name || ''} onChange={(e) => set('name', e.target.value)} /></div>
            <div className="fitem"><label>密码</label><input type="password" placeholder="至少8位" value={form.pwd || ''} onChange={(e) => set('pwd', e.target.value)} /></div>
            <label className="mini" style={{ display: 'flex', gap: 6, alignItems: 'flex-start', margin: '6px 0' }}><input type="checkbox" checked={!!form.agree} onChange={(e) => set('agree', e.target.checked)} /> 我已阅读并同意服务条款、隐私政策与责任限制条款</label>
            <button className="primary" style={{ width: '100%', padding: 10 }} onClick={async () => {
              if (!form.email || !form.code || !form.pwd) return alert('请填写邮箱、验证码、密码');
              if (form.pwd.length < 8) return alert('密码至少 8 位');
              if (!form.agree) return alert('请先勾选同意条款');
              const reg = await fetch('/api/auth/register', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: form.email, password: form.pwd, name: form.name, code: form.code, terms_accepted: true, liability_terms_accepted: true, product: 'billkit' }) }).catch(() => ({ ok: false } as any));
              if (!reg.ok) return alert('注册失败');
              const lg = await fetch('/api/auth/login', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: form.email, password: form.pwd, product: 'billkit' }) }).catch(() => ({ ok: false } as any));
              if (!lg.ok) return alert('注册成功，请用登录入口登录');
              location.reload();
            }}>注册并进入</button>
          </div>
        )}
      </div>
    </div>
  );
}


class ErrorBoundary extends React.Component<{ children: React.ReactNode }, { err: any }> {
  constructor(props: any) { super(props); this.state = { err: null }; }
  static getDerivedStateFromError(err: any) { return { err }; }
  render() {
    if (this.state.err) {
      return (
        <div className="hint" style={{ padding: 40 }}>
          <div style={{ fontWeight: 600, marginBottom: 8 }}>这个视图出错了</div>
          <div className="mini" style={{ marginBottom: 12 }}>{String(this.state.err && this.state.err.message || this.state.err)}</div>
          <button className="primary" onClick={() => location.reload()}>重新加载</button>
        </div>
      );
    }
    return this.props.children as any;
  }
}

export function App() {
  useSyncExternalStore(C.subscribe, C.getVersion, C.getVersion);
  const auth = useAuth();
  const [route, setRoute] = useState<string>(getRoute());
  const [drawer, setDrawer] = useState(false);

  useEffect(() => {
    // 初始化默认视图
    C.S.viewId = parseQuery().get('view') || C.PREFS.defaultView || 'all';
    bootTransactionState(getRoute());
    if (!location.hash) location.hash = '#/dashboard';
    const onHash = () => { const r = getRoute(); C.S.page = 0; bootTransactionState(r); setRoute(r); C.refresh(); };
    window.addEventListener('hashchange', onHash);
    C.refresh();
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setDrawer(false);
        if (C.S.adding) { C.S.adding = false; C.refresh(); }
        if (C.S.panel) { C.S.panel = false; C.refresh(); }
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  if (auth.state === 'checking') return <div className="hint" style={{ padding: 80 }}>正在校验登录状态…</div>;
  if (auth.state === 'gate') return <AuthGate msg={auth.msg} />;

  return (
    <div className="app">
      <Sidebar route={route} open={drawer} onClose={() => setDrawer(false)} onNavigate={(r) => { location.hash = '#/' + r; }} />
      <section className="main">
        <Topbar title={titleFor(route)} onMenu={() => setDrawer(true)} user={C.WB_USER} />
        <div className="content"><ErrorBoundary><Views route={route} /></ErrorBoundary></div>
      </section>
      <Toaster />
    </div>
  );
}
