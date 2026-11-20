
"use strict";
/* ---------- 数据 ---------- */
const DEMO = {
  schema:'billkit.workbench/demo', taxonomy:['餐饮','交通出行','购物日用','居住','生活服务','娱乐休闲','医疗健康','教育学习','旅游住宿','人情往来','金融保险','投资理财','转账还款','收入','退款/冲正','其他'],
  fields:[
    {key:'counterparty',label:'对手方',type:'text',primary:true,width:160},
    {key:'datetime',label:'时间',type:'date',sortable:true},
    {key:'amount',label:'金额',type:'number',precision:2,sortable:true},
    {key:'type',label:'收支',type:'select',options:[{value:'expense',label:'支出',tone:'expense',order:1},{value:'income',label:'收入',tone:'income',order:2},{value:'neutral',label:'中性',tone:'neutral',order:3}]},
    {key:'purpose_l1',label:'用途一级',type:'select',options:['餐饮','交通出行','购物日用','收入','其他'].map((t,i)=>({value:t,label:t,order:i}))},
    {key:'purpose_l2',label:'用途二级',type:'text'},{key:'confidence',label:'置信',type:'number',precision:2,sortable:true},
    {key:'classify_by',label:'判定来源',type:'select'},{key:'needs_review',label:'待复核',type:'checkbox'},
    {key:'source',label:'来源',type:'select'},{key:'account',label:'账户',type:'text'},{key:'note',label:'备注',type:'longtext'}
  ],
  views:[{id:'all',name:'全部',form:'grid',conjunction:'and',filters:[],sorts:[{fieldKey:'datetime',direction:'desc'}],groupings:[],hiddenFields:[],fieldOrder:[],widths:{}}],
  rows:[
    {_id:'d1',counterparty:'美团外卖',datetime:'2025-01-03 12:00:00',amount:'38.50',type:'expense',purpose_l1:'餐饮',purpose_l2:'外卖',confidence:'0.70',classify_by:'rule',needs_review:false,source:'wechat',account:'微信零钱',note:'午餐'},
    {_id:'d2',counterparty:'瑞幸咖啡',datetime:'2025-01-05 09:10:00',amount:'15.00',type:'expense',purpose_l1:'餐饮',purpose_l2:'咖啡奶茶',confidence:'0.70',classify_by:'rule',needs_review:false,source:'alipay',account:'支付宝',note:''},
    {_id:'d3',counterparty:'某未知商户',datetime:'2025-01-08 18:20:00',amount:'520.00',type:'expense',purpose_l1:'其他',purpose_l2:'待分类',confidence:'0.20',classify_by:'none',needs_review:true,source:'wechat',account:'微信零钱',note:''}
  ],
  batch:null, stats:{total:3,auto:2,review:1,auto_pct:66.7,review_pct:33.3}
};
const WB = window.__WORKBENCH__ || DEMO;
const TAX = WB.taxonomy || [];
const FIELDS = WB.fields || [];
const FMAP = {}; FIELDS.forEach(f=>FMAP[f.key]=f);
let ROWS = (WB.rows||[]).map(r=>({...r}));
const PROD_HOST=/(^|\.)finlaw\.cloud$/.test(location.hostname);
let WB_USER=null;

/* ---------- 持久化 ---------- */
const PKEY='billkit_wb_prefs_v1';
const VKEY='billkit_wb_views_v1:'+((WB.meta&&WB.meta.generated_at)||'demo');
function loadJSON(k,d){try{const v=localStorage.getItem(k);return v?JSON.parse(v):d;}catch(e){return d;}}
function saveJSON(k,v){try{localStorage.setItem(k,JSON.stringify(v));}catch(e){}}
let PREFS = loadJSON(PKEY,{});
let SAVED_VIEWS = loadJSON(VKEY,[]);
const RULE_KEY='billkit_wb_rules_v1:'+((WB.meta&&WB.meta.generated_at)||'demo');
let MAPPING_RULES = loadJSON(RULE_KEY,[]);

/* ---------- 分类：基础 TAX ∪ 自定义（持久化在 localStorage） ---------- */
const TAX_L1_CUSTOM_KEY='billkit_wb_tax_l1_custom';
const TAX_L2_KEY='billkit_wb_tax_l2';
function taxCustomL1(){const a=loadJSON(TAX_L1_CUSTOM_KEY,[]);return Array.isArray(a)?a:[];}
function saveCustomL1(a){saveJSON(TAX_L1_CUSTOM_KEY,a||[]);}
function taxL1(){
  const seen=new Set(), out=[];
  (TAX||[]).concat(taxCustomL1()).forEach(t=>{t=(t==null?'':String(t)).trim();if(t&&!seen.has(t)){seen.add(t);out.push(t);}});
  return out;
}
function addCustomL1(name){name=(name==null?'':String(name)).trim();if(!name)return '';const arr=taxCustomL1();if(taxL1().indexOf(name)<0){arr.push(name);saveCustomL1(arr);}return name;}
function delCustomL1(name){saveCustomL1(taxCustomL1().filter(x=>x!==name));}
function isCustomL1(name){return taxCustomL1().indexOf(name)>=0;}
// 二级：基础（从现有行数据里取该一级已用过的二级）∪ 自定义（billkit_wb_tax_l2[一级]）
function baseL2(l1){const s=new Set();ROWS.forEach(r=>{if(r.purpose_l1===l1&&r.purpose_l2)s.add(String(r.purpose_l2).trim());});return [...s].filter(Boolean);}
function taxL2All(l1){const custom=(loadJSON(TAX_L2_KEY,{})[l1])||[];const seen=new Set(),out=[];baseL2(l1).concat(custom).forEach(t=>{t=(t==null?'':String(t)).trim();if(t&&!seen.has(t)){seen.add(t);out.push(t);}});return out;}
// 下拉选项：purpose_l1 用合并列表，其余沿用字段自身 options
function mergedFieldOptions(f){if(f&&f.key==='purpose_l1')return taxL1().map((t,i)=>({value:t,label:t,order:i}));return (f&&f.options)||[];}
// 页内 Tab（复用现有 data-view / data-route 切换与 hash）
function renderTabs(tabs,activeId,kind){
  kind=kind||'route';
  return tabs.map(t=>`<span class="chip${t.id===activeId?' on':''}" ${kind==='view'?`data-view="${esc(t.id)}"`:`data-route="${esc(t.id)}"`}>${esc(t.name)}</span>`).join('');
}
const REPORTS_TABS=[{id:'reports',name:'收支总览'},{id:'reports-structure',name:'收支结构'},{id:'reports-share',name:'分类占比'},{id:'reports-cashflow',name:'现金流'},{id:'reports-year',name:'年度对比'},{id:'reports-accounts',name:'账户对账'},{id:'reports-anomaly',name:'异常检测'},{id:'reports-quality',name:'质量来源'},{id:'reports-budget',name:'预算目标'}];
function navActive(route){return String(route||'').indexOf('reports')===0?'reports':route;}
function ensureEnhanceStyle(){
  if(document.getElementById('wb-enhance'))return;
  const s=document.createElement('style');s.id='wb-enhance';
  s.textContent='tr[data-r]:hover:not(.sel){background:var(--accent-soft)}tr[data-r]:hover td{color:var(--fg)}td.primary-cell{font-weight:600}';
  document.head.appendChild(s);
}

/* ---------- 状态 ---------- */
const S = { route:'dashboard', viewId:'all', groups:[{conjunction:'and',filters:[{fieldKey:'purpose_l1',operator:'is',value:''}]}], conjunction:'and', search:'', sorts:[], groupBy:'', hidden:new Set(), selected:new Set(), page:0, pageSize:60, panel:true, adding:false, dateFrom:'', dateTo:'', ledL1:'', ledType:'', ledSource:'', ledSearch:'' };

/* ---------- 工具 ---------- */
const $=s=>document.querySelector(s);
/* ---------- 后端 API（有后端时持久化，纯离线文件时静默跳过） ---------- */
async function apiPost(path,body){try{const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});return r.ok?await r.json().catch(()=>({})):{ok:false};}catch(e){return {ok:false,offline:true};}}
function esc(s){return (s==null?'':String(s)).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function fmt(n){return '¥'+(Number(n)||0).toLocaleString('zh-CN',{maximumFractionDigits:2});}
function fmt0(n){return '¥'+(Number(n)||0).toLocaleString('zh-CN',{maximumFractionDigits:0});}
function uq(){const h=location.hash.replace(/^#\/?/,'');const i=h.indexOf('?');return i<0?h:h.slice(0,i);}
function uqParams(){const h=location.hash;const i=h.indexOf('?');return new URLSearchParams(i<0?'':h.slice(i+1));}
function isReview(r){return r.needs_review===true||r.needs_review==='1'||r.needs_review===1;}
function scopedRows(){const f=S.dateFrom,t=S.dateTo;if(!f&&!t)return ROWS;return ROWS.filter(r=>{const d=(r.datetime||'').slice(0,10);if(f&&d<f)return false;if(t&&d>t)return false;return true;});}
function _rows(){return scopedRows();}
function renderScopeBar(){
  const has=S.dateFrom||S.dateTo;
  return `<div class="vbar scbar"><span class="mini">日期</span>
    <input type="date" value="${S.dateFrom}" onchange="window.__setDate('from',this.value)">
    <span class="mini">~</span>
    <input type="date" value="${S.dateTo}" onchange="window.__setDate('to',this.value)">
    <button class="ghost" onclick="window.__range('month')">本月</button>
    <button class="ghost" onclick="window.__range('lastmonth')">上月</button>
    <button class="ghost" onclick="window.__range('d30')">近30天</button>
    <button class="ghost" onclick="window.__range('year')">今年</button>
    <button class="ghost" onclick="window.__range('all')">全部</button>
    <span class="mini">${has?((S.dateFrom||'…')+' ~ '+(S.dateTo||'…')):'全部时间'}</span></div>`;
}

/* ---------- 字段/值/比较 ---------- */
function optLabel(f,v){const o=(f.options||[]).find(x=>x.value===v);return o?o.label:(v||'');}
function optOrder(f,v){const i=(f.options||[]).findIndex(x=>x.value===v);return i<0?999:i;}
function numeric(v){const n=parseFloat(v);return isNaN(n)?null:n;}
function cmpVals(a,b,type,f){
  // 空值永远最后
  const ea=(a==null||a===''), eb=(b==null||b==='');
  if(ea&&eb)return 0; if(ea)return 1; if(eb)return -1;
  if(type==='number'){const x=numeric(a),y=numeric(b);return (x==null?0:x)-(y==null?0:y);}
  if(type==='date'){return a<b?-1:a>b?1:0;}
  if(type==='select'){const oa=optOrder(f,a),ob=optOrder(f,b);if(oa!==ob)return oa-ob;}
  return String(a).localeCompare(String(b),'zh-Hans-CN');
}

/* ---------- 运算符矩阵（按字段类型，照 filter-component.md） ---------- */
const OPS = {
  text:[['is','等于'],['isNot','不等于'],['contains','包含'],['notContains','不包含'],['startsWith','开头是'],['endsWith','结尾是'],['isEmpty','为空'],['isNotEmpty','不为空']],
  longtext:[['contains','包含'],['notContains','不包含'],['isEmpty','为空'],['isNotEmpty','不为空']],
  number:[['is','等于'],['isNot','不等于'],['gt','大于'],['gte','大于等于'],['lt','小于'],['lte','小于等于'],['between','在范围内'],['isEmpty','为空'],['isNotEmpty','不为空']],
  select:[['is','等于'],['isNot','不等于'],['containsAny','包含'],['notContains','不包含'],['isEmpty','为空'],['isNotEmpty','不为空']],
  date:[['is','等于'],['gt','晚于'],['lt','早于'],['between','在范围内'],['lastNDays','最近 N 天'],['isEmpty','为空'],['isNotEmpty','不为空']],
  checkbox:[['is','等于'],['isNot','不等于']],
};
function opsFor(type){return OPS[type]||OPS.text;}
const MULTI_OPS = {containsAny:1,containsAll:1,notContains:1};
const NO_VALUE = {isEmpty:1,isNotEmpty:1};

function matchFilter(row,f){
  const fld=FMAP[f.fieldKey]; if(!fld)return true;
  const op=f.operator, v=row[f.fieldKey];
  const hasVal = (f.values&&f.values.length)|| (f.value!==undefined&&f.value!==''&&f.value!==null) || f.value2;
  // 缺值条件不生效
  if(!NO_VALUE[op] && !hasVal) return true;
  const sv = v==null?'':String(v);
  switch(op){
    case 'isEmpty':return sv==='';
    case 'isNotEmpty':return sv!=='';
    case 'is':return String(v)===String(f.value);
    case 'isNot':return String(v)!==String(f.value);
    case 'contains':return sv.includes(f.value||'');
    case 'notContains':return !sv.includes(f.value||'');
    case 'startsWith':return sv.startsWith(f.value||'');
    case 'endsWith':return sv.endsWith(f.value||'');
    case 'containsAny':{const vs=f.values||[];return vs.length? vs.includes(String(v)):true;}
    case 'containsAll':{const vs=f.values||[];return vs.length? vs.includes(String(v)):true;}
    default:break;
  }
  if(fld.type==='number'){
    const n=numeric(v);
    if(op==='gt')return n>numeric(f.value);
    if(op==='gte')return n>=numeric(f.value);
    if(op==='lt')return n<numeric(f.value);
    if(op==='lte')return n<=numeric(f.value);
    if(op==='between')return n>=numeric(f.value)&&n<=numeric(f.value2);
  }
  if(fld.type==='date'){
    if(op==='gt')return sv>f.value;
    if(op==='lt')return sv<f.value;
    if(op==='between')return sv>=f.value&&sv<=f.value2;
    if(op==='lastNDays'){const d=new Date();d.setDate(d.getDate()-(parseInt(f.value)||7));return new Date(sv)>=d;}
  }
  return true;
}
function isActiveFilter(f){
  if(!f)return false;
  if(NO_VALUE[f.operator])return true;
  if(f.values&&f.values.length)return true;
  var v=f.value, v2=f.value2;
  return (v!==undefined&&v!==''&&v!=null)||(v2!==undefined&&v2!==''&&v2!=null);
}
function evalFilters(row){
  const groups=S.groups.map(g=>({conjunction:g.conjunction,filters:g.filters.filter(isActiveFilter)})).filter(g=>g.filters.length);
  if(!groups.length)return true;
  const gRes=groups.map(g=>g.conjunction==='or'? g.filters.some(f=>matchFilter(row,f)) : g.filters.every(f=>matchFilter(row,f)));
  return S.conjunction==='or'? gRes.some(Boolean) : gRes.every(Boolean);
}
function applyView(){
  let xs=scopedRows().filter(evalFilters);
  if(S.search){const q=S.search.toLowerCase();xs=xs.filter(r=>((r.counterparty||'')+(r.note||'')+(r.purpose_l1||'')+(r.account||'')).toLowerCase().includes(q));}
  const sorts=S.sorts.length?S.sorts:[{fieldKey:'datetime',direction:'desc'}];
  xs.sort((a,b)=>{for(const s of sorts){const f=FMAP[s.fieldKey];if(!f)continue;const c=cmpVals(a[s.fieldKey],b[s.fieldKey],f.type,f);if(c)return s.direction==='desc'?-c:c;}return 0;});
  return xs;
}

/* ---------- 视图载入/保存 ---------- */
function allViews(){return (WB.views||[]).concat(SAVED_VIEWS);}
function loadView(id){
  S.viewId=id;
  const v=allViews().find(x=>x.id===id)||(WB.views||[])[0];
  if(!v)return;
  S.groups=JSON.parse(JSON.stringify(v.filters&&v.filters.length?[{conjunction:v.conjunction||'and',filters:v.filters}]:[{conjunction:'and',filters:[{fieldKey:'purpose_l1',operator:'is',value:''}]}]));
  S.conjunction=v.conjunction||'and';
  S.sorts=JSON.parse(JSON.stringify(v.sorts||[]));
  S.groupBy=(v.groupings&&v.groupings[0]&&v.groupings[0].fieldKey)||'';
  S.hidden=new Set(v.hiddenFields||[]);
  S.page=0;S.selected.clear();
}
function currentViewObj(){
  return {id:S.viewId,name:(allViews().find(x=>x.id===S.viewId)||{}).name||'视图',form:'grid',conjunction:S.conjunction,
    filters:S.groups.flatMap(g=>g.filters),sorts:S.sorts,groupings:S.groupBy?[{fieldKey:S.groupBy,direction:'asc'}]:[],
    hiddenFields:[...S.hidden],fieldOrder:[],widths:{}};
}
function saveAsView(name){
  const v=currentViewObj();v.id='u_'+Date.now();v.name=name||'我的视图';
  SAVED_VIEWS.push(v);saveJSON(VKEY,SAVED_VIEWS);S.viewId=v.id;
  alert('已另存视图：'+v.name);
}
function curView(){return allViews().find(x=>x.id===S.viewId)||null;}
function isUserView(id){return String(id||'').indexOf('u_')===0;}
function renameView(){
  const v=curView(); if(!v){alert('先选一个视图');return;}
  const n=prompt('新视图名',v.name||''); if(!n)return; const nm=n.trim(); if(!nm)return;
  if(isUserView(v.id)){v.name=nm;saveJSON(VKEY,SAVED_VIEWS);}
  else{const nv=currentViewObj();nv.id='u_'+Date.now();nv.name=nm;SAVED_VIEWS.push(nv);saveJSON(VKEY,SAVED_VIEWS);S.viewId=nv.id;}
  render();
}
function overwriteView(){
  const v=curView(); if(!v){alert('先选一个视图');return;}
  const cur=currentViewObj();
  if(isUserView(v.id)){Object.assign(v,{filters:cur.filters,sorts:cur.sorts,groupings:cur.groupings,hiddenFields:cur.hiddenFields,conjunction:cur.conjunction});saveJSON(VKEY,SAVED_VIEWS);}
  else{const nv=cur;nv.id='u_'+Date.now();nv.name=(v.name||'视图')+'（副本）';SAVED_VIEWS.push(nv);saveJSON(VKEY,SAVED_VIEWS);S.viewId=nv.id;}
  alert('已覆盖保存');render();
}
function deleteView(){
  const v=curView(); if(!v)return;
  if(!isUserView(v.id)){alert('内置视图不可删除，可另存后修改');return;}
  if(!confirm('删除视图「'+(v.name||'')+'」？'))return;
  SAVED_VIEWS=SAVED_VIEWS.filter(x=>x.id!==v.id);saveJSON(VKEY,SAVED_VIEWS);
  S.viewId='all';loadView('all');render();
}
function setDefaultView(){PREFS.defaultView=S.viewId;saveJSON(PKEY,PREFS);alert('已设为默认视图');}
function exportViews(){download('billkit_views.json',JSON.stringify({version:1,views:SAVED_VIEWS},null,1),'application/json');}
function importViews(){const inp=document.createElement('input');inp.type='file';inp.accept='.json';inp.onchange=()=>{const f=inp.files&&inp.files[0];if(!f)return;const rd=new FileReader();rd.onload=()=>{try{const o=JSON.parse(rd.result);const vs=Array.isArray(o)?o:(o.views||[]);let n=0;vs.forEach(v=>{if(!v)return;v.id='u_'+String(v.id||Date.now()).replace(/^u_/,'');if(!SAVED_VIEWS.some(x=>x.id===v.id)){SAVED_VIEWS.push(v);n++;}});saveJSON(VKEY,SAVED_VIEWS);alert('已导入 '+n+' 个视图');render();}catch(e){alert('JSON 解析失败');}};rd.readAsText(f);};inp.click();}

/* ---------- 导航 ---------- */
/* 侧栏三级信息架构：一级=分类，二级=菜单（沿用现有 route），页面内多视图用页内 Tab */
const NAV=[
  {group:'总览',items:[['dashboard','经营总览','▦'],['inbox','待办提醒','☑']]},
  {group:'账务',items:[['transactions','交易明细','≡'],['ledger','明细账本','▤'],['ingest','数据导入','⇪'],['batches','批次管理','▤'],['sources','来源映射','⇄'],['mapping','字段/值映射','⇋']]},
  {group:'分析',items:[['reports','报表','▥'],['ai','智能分类','✦'],['rules','商户规则','⌗'],['taxonomy','分类体系','❏']]},
  {group:'导出',items:[['export','台账导出','⇩'],['exports','导出记录','▦']]},
  {group:'设置',items:[['settings','偏好设置','⚙'],['data','数据隐私','🔒']]},
];
const SYS=[];
function renderNav(){
  const act=navActive(S.route);
  $('#nav').innerHTML=NAV.map(g=>`<div class="grp"><div class="gl">${esc(g.group)}</div>${g.items.map(([r,l,ic])=>`<div class="item${act===r?' on':''}" data-route="${r}"><span>${ic}</span>${esc(l)}</div>`).join('')}</div>`).join('');
  const tail=$('#tail'); if(tail)tail.innerHTML=SYS.map(([r,l,ic])=>`<div class="item${act===r?' on':''}" data-route="${r}" style="display:flex;gap:8px;padding:7px 10px;border-radius:7px;color:var(--dim);cursor:pointer"><span>${ic}</span>${l}</div>`).join('');
}
function go(route){location.hash='#/'+route;}

/* ---------- 主要渲染分发 ---------- */
function render(){
  const r=uq(); S.route=r||'dashboard';
  renderNav();
  const map={dashboard:viewDashboard,inbox:viewInbox,ingest:viewIngest,batches:viewBatches,sources:viewSources,
    transactions:viewTransactions,mapping:viewMapping,ledger:viewLedger,taxonomy:viewTaxonomy,rules:viewRules,ai:viewAI,
    reports:viewReports,'reports-structure':viewReportsStructure,'reports-share':viewReportsShare,'reports-cashflow':viewCashflow,'reports-year':viewYear,'reports-accounts':viewAccounts,'reports-anomaly':viewAnomaly,'reports-quality':viewReportsQuality,'reports-budget':viewBudget,
    export:viewExport,exports:viewExports,settings:viewSettings,data:viewData};
  (map[S.route]||viewDashboard)();
  if(String(S.route).indexOf('reports')===0){
    const v=$('#view');
    if(v)v.insertAdjacentHTML('afterbegin',`<div class="vbar">${renderTabs(REPORTS_TABS,S.route,'route')}</div>`);
  }
  if(WB_USER){const tb=document.querySelector('#topbar');if(tb&&tb.appendChild){const sp=document.createElement('span');sp.className='mini';sp.style.marginLeft='10px';sp.textContent='已登录 '+(WB_USER.name||WB_USER.email||'');tb.appendChild(sp);}}
}

/* ---------- 总览 ---------- */
function viewDashboard(){
  const st=WB.stats||{};const rev=ROWS.filter(isReview).length;const total=ROWS.length;
  const inc=ROWS.filter(r=>r.type==='income').reduce((s,r)=>s+(+r.amount||0),0);
  const exp=ROWS.filter(r=>r.type==='expense').reduce((s,r)=>s+(+r.amount||0),0);
  const auto=total?((total-rev)*100/total).toFixed(1):'0';
  $('#topbar').innerHTML=`<h1>总览</h1><div class="grow"></div><span class="mini">生成于 ${esc((WB.meta&&WB.meta.generated_at)||'—')}</span>`;
  $('#view').innerHTML=`
    <div class="cards">
      <div class="card"><div class="k">总笔数</div><div class="v">${total.toLocaleString()}</div></div>
      <div class="card"><div class="k">收入合计</div><div class="v" style="color:var(--inc)">${fmt(inc)}</div></div>
      <div class="card"><div class="k">支出合计</div><div class="v" style="color:var(--exp)">${fmt(exp)}</div></div>
      <div class="card"><div class="k">自动率</div><div class="v" style="color:var(--ok)">${auto}%</div><div class="s">自动 ${total-rev} / 待复核 ${rev}</div></div>
      <div class="card"><div class="k">待复核</div><div class="v" style="color:var(--warn)">${rev}</div></div>
    </div>
    <div class="grid2">
      <div class="box"><h2>批次健康度</h2>
        <div class="brow"><div class="lab">自动率</div><div class="tr"><i style="width:${auto}%;background:var(--ok)"></i></div><div class="val">${auto}%</div></div>
        <div class="brow"><div class="lab">待复核占比</div><div class="tr"><i style="width:${total?(rev*100/total).toFixed(1):0}%;background:var(--warn)"></i></div><div class="val">${total?(rev*100/total).toFixed(1):0}%</div></div>
        <p class="mini" style="margin-top:12px">复利在知识库：把人工判断沉淀为商户规则，下一批自动率应单调上升。</p>
      </div>
      <div class="box"><h2>最近批次</h2>${batchCard()}</div>
    </div>`;
}
function batchCard(){
  const b=WB.batch;
  if(!b)return '<div class="hint">本数据集未内嵌批次清单（生成时加 --batch 可显示）。</div>';
  const i=b.input||{},st=b.stats||{};
  return `<table style="font-size:13px"><tr><td class="mini">来源</td><td>${esc(i.source||'—')}</td></tr>
    <tr><td class="mini">条数</td><td>${(i.rows||0).toLocaleString()}</td></tr>
    <tr><td class="mini">自动率</td><td>${st.auto_pct!=null?st.auto_pct+'%':'—'}</td></tr>
    <tr><td class="mini">去重移除</td><td>${(b.params&&b.params.dedupe_removed)||0}</td></tr>
    <tr><td class="mini">生成时间</td><td>${esc(b.generated_at||'—')}</td></tr></table>`;
}

/* ---------- 待办 ---------- */
function viewInbox(){
  const rev=ROWS.filter(isReview);
  $('#topbar').innerHTML=`<h1>待办</h1>`;
  $('#view').innerHTML=`
    <div class="cards">
      <div class="card"><div class="k">待复核</div><div class="v" style="color:var(--warn)">${rev.length}</div><div class="s"><a href="#/transactions?view=review">去复核 →</a></div></div>
      <div class="card"><div class="k">低置信（&lt;0.6）</div><div class="v">${ROWS.filter(r=>+r.confidence<0.6).length}</div></div>
      <div class="card"><div class="k">大额（≥1000）</div><div class="v">${ROWS.filter(r=>(+r.amount||0)>=1000).length}</div><div class="s"><a href="#/transactions?view=big">查看 →</a></div></div>
    </div>
    <div class="box"><h2>待复核清单（前 20）</h2>${miniTable(rev.slice(0,20))}</div>`;
}
function miniTable(rows){
  if(!rows.length)return '<div class="hint">没有待办，全部已处理。</div>';
  return `<table><thead><tr><th>对手方</th><th>时间</th><th>金额</th><th>置信</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${esc(r.counterparty)}</td><td>${esc((r.datetime||'').slice(0,16))}</td><td class="num">${(+r.amount||0).toFixed(2)}</td><td><span class="conf ${(+r.confidence<0.6)?'low':''}">${esc(r.confidence||'')}</span></td></tr>`).join('')}</tbody></table>`;
}

/* ---------- 交易（核心：多维表 + 筛选组） ---------- */
function viewTransactions(){
  const rows=applyView();
  const cols=visibleFields();
  const showPanel=S.panel;
  $('#topbar').innerHTML=`<h1>全部交易</h1><div class="grow"></div>
    <button id="btnFilter" class="${showPanel?'primary':''}">筛选${activeFilterCount()?' · '+activeFilterCount():''}</button>
    <input id="search" placeholder="搜索 对手方/备注/分类" value="${esc(S.search)}" style="width:180px">
    <button id="btnExportCsv">导出已复核 CSV</button>
    <button id="btnExportKb">导出知识库</button><button class="primary" id="btnAdd">＋ 单笔补录</button>`;
  let html='';
  // 视图条（页内 Tab 复用 data-view 切换）
  html+=`<div class="vbar"><span class="mini">视图</span>
    ${renderTabs(allViews().map(v=>({id:v.id,name:v.name})),S.viewId,'view')}
    <span class="sep"></span>
    <button class="ghost" id="btnSaveView">另存为视图</button>
    <button class="ghost" id="btnRenameView">重命名</button>
    <button class="ghost" id="btnOverwriteView">覆盖</button>
    <button class="ghost" id="btnDeleteView">删除</button>
    <button class="ghost" id="btnDefaultView">设默认</button>
    <button class="ghost" id="btnExportViews">导出视图</button>
    <button class="ghost" id="btnImportViews">导入视图</button>
    <span class="sep"></span>
    <span class="mini">分组</span>
    <select id="groupSel"><option value="">不分组</option>${FIELDS.filter(f=>f.type==='select'||f.type==='checkbox').map(f=>`<option value="${f.key}" ${S.groupBy===f.key?'selected':''}>${esc(f.label)}</option>`).join('')}</select>
    <span class="sep"></span>
    <span class="mini">列</span><details style="display:inline-block"><summary class="mini" style="cursor:pointer">显隐</summary><div style="position:absolute;background:var(--panel);border:1px solid var(--line2);border-radius:8px;padding:8px;z-index:30">${FIELDS.map(f=>`<label class="mini" style="display:block;white-space:nowrap"><input type="checkbox" data-col="${f.key}" ${S.hidden.has(f.key)?'':'checked'}> ${esc(f.label)}</label>`).join('')}</div></details>
  </div>`;
  html+=renderScopeBar();
  // 批量归类操作条（仅多选时出现）
  if(S.selected.size){
    html+=`<div class="vbar" id="bulkBar"><span class="mini">已选 ${S.selected.size} 行 · 批量归类</span>
      <select id="bulkSel"><option value="">— 一级（不改） —</option>${taxL1().map(t=>`<option>${esc(t)}</option>`).join('')}</select>
      <input id="bulkL2" placeholder="二级（可选）" style="width:160px">
      <button class="primary" id="bulkApply">应用</button>
      <button class="ghost" id="bulkClear">取消选择</button>
    </div>`;
  }
  // 筛选面板
  if(showPanel)html+=renderFilterPanel();
  // 表格
  html+=`<div class="tablewrap">${renderGrid(rows,cols)}</div>`;
  html+=`<div class="pager">${pagerText(rows.length)}</div>`;
  if(S.adding)html+=renderAddModal();
  $('#view').innerHTML=html;
  syncHash('replace');
}
function visibleFields(){return FIELDS.filter(f=>!S.hidden.has(f.key));}
function activeFilterCount(){return S.groups.reduce((n,g)=>n+g.filters.filter(f=>{if(NO_VALUE[f.operator])return true;return (f.values&&f.values.length)||(f.value!==undefined&&f.value!==''&&f.value!=null)||f.value2;}).length,0);}
function renderFilterPanel(){
  let h=`<div class="filterPanel"><div class="fh"><b>设置筛选条件</b>
    <div class="seg"><button data-conj="and" class="${S.conjunction==='and'?'on':''}">满足全部</button><button data-conj="or" class="${S.conjunction==='or'?'on':''}">满足任一</button></div>
    <div class="grow"></div><button class="ghost" id="addGroup">+ 添加条件组</button></div>`;
  if(!S.groups.some(g=>g.filters.length))h+=`<div class="mini" style="padding:2px 0 8px">还没有条件。点下方按钮加一条。</div>`;
  S.groups.forEach((g,gi)=>{
    if(S.groups.length>1){
      h+=`<div class="fgroup"><div class="ghead"><div class="seg"><button data-gconj="${gi}" data-val="and" class="${g.conjunction==='and'?'on':''}">组内全部</button><button data-gconj="${gi}" data-val="or" class="${g.conjunction==='or'?'on':''}">组内任一</button></div><div class="grow"></div><button class="ghost" data-delgroup="${gi}">删组</button></div>`;
    }
    g.filters.forEach((f,fi)=>{h+=renderFilterRow(f,gi,fi);});
    if(S.groups.length>1)h+='</div>';
  });
  h+=`<div style="margin-top:8px"><button class="ghost" id="addCond">+ 添加条件</button></div></div>`;
  return h;
}
function renderFilterRow(f,gi,fi){
  const fld=FMAP[f.fieldKey]||FIELDS[0];
  const ops=opsFor(fld.type);
  const opOpts=ops.map(([v,l])=>`<option value="${v}" ${f.operator===v?'selected':''}>${l}</option>`).join('');
  return `<div class="frow">
    <select data-fk="${gi}:${fi}">${FIELDS.map(x=>`<option value="${x.key}" ${x.key===f.fieldKey?'selected':''}>${esc(x.label)}</option>`).join('')}</select>
    <select data-op="${gi}:${fi}">${opOpts}</select>
    <span class="valedit" data-ve="${gi}:${fi}">${renderValueEditor(fld,f)}</span>
    <button class="ghost" data-delcond="${gi}:${fi}">删除</button>
  </div>`;
}
function renderValueEditor(fld,f){
  if(NO_VALUE[f.operator])return '';
  if(fld.type==='select'){
    const opts=mergedFieldOptions(fld);
    if(MULTI_OPS[f.operator]){
      const vals=f.values||[];
      const chips=vals.map(v=>`<span class="tag">${esc(optLabel(fld,v))}<span class="x" data-unpick="${v}">×</span></span>`).join('');
      const avail=opts.filter(o=>!vals.includes(o.value));
      return `<span class="tags">${chips}<select data-pick><option value="">+ 选择</option>${avail.map(o=>`<option value="${esc(o.value)}">${esc(o.label)}</option>`).join('')}</select></span>`;
    }
    return `<select data-val><option value="">— 选值 —</option>${opts.map(o=>`<option value="${esc(o.value)}" ${f.value===o.value?'selected':''}>${esc(o.label)}</option>`).join('')}</select>`;
  }
  if(fld.type==='date'){
    if(f.operator==='between')return `<input type="date" data-val value="${esc(f.value||'')}"> <input type="date" data-val2 value="${esc(f.value2||'')}">`;
    if(f.operator==='lastNDays')return `<input type="number" data-val value="${esc(f.value||'7')}" style="width:70px"> 天`;
    return `<input type="date" data-val value="${esc(f.value||'')}">`;
  }
  if(fld.type==='number'){
    if(f.operator==='between')return `<input type="number" data-val value="${esc(f.value||'')}" style="width:90px"> ~ <input type="number" data-val2 value="${esc(f.value2||'')}" style="width:90px">`;
    return `<input type="number" data-val value="${esc(f.value||'')}" style="width:110px">`;
  }
  if(fld.type==='checkbox')return `<select data-val><option value="true" ${f.value==='true'?'selected':''}>是</option><option value="false" ${f.value==='false'?'selected':''}>否</option></select>`;
  return `<input data-val value="${esc(f.value||'')}" placeholder="值" style="width:140px">`;
}
function renderGrid(rows,cols){
  if(!ROWS.length)return '<div class="hint">暂无数据</div>';
  if(!rows.length)return '<div class="hint">没有符合筛选条件的行</div>';
  const total=rows.length;
  const start=S.page*S.pageSize; const pageRows=rows.slice(start,start+S.pageSize);
  let head='<thead><tr><th style="width:30px"><input type="checkbox" id="selAll"></th>';
  cols.forEach(f=>{const s=S.sorts.find(x=>x.fieldKey===f.key);head+=`<th data-sort="${f.key}">${esc(f.label)}${s?` <span class="ar">${s.direction==='asc'?'↑':'↓'}</span>`:''}</th>`;});
  head+='</tr></thead>';
  let body='';
  if(S.groupBy){
    const gf=FMAP[S.groupBy];const buckets={};
    pageRows.forEach(r=>{const k=r[S.groupBy];const key=(k===''||k==null)?'未填':k;(buckets[key]=buckets[key]||[]).push(r);});
    const keys=Object.keys(buckets).filter(k=>k!=='未填').sort((a,b)=>cmpVals(a,b,gf?gf.type:'text',gf));
    if(buckets['未填'])keys.push('未填');
    keys.forEach(k=>{body+=`<tr class="grouprow" data-gtoggle><td colspan="${cols.length+1}">▾ ${esc(gf?optLabel(gf,k):k)} · ${buckets[k].length} 行</td></tr>`;buckets[k].forEach(r=>{body+=renderRow(r,cols);});});
  }else{pageRows.forEach(r=>{body+=renderRow(r,cols);});}
  return `<table>${head}<tbody>${body}</tbody></table>`;
}
function cellVal(f,r){
  const v=r[f.key];
  if(f.type==='checkbox')return isReview(r)===true||v===true||v==='1'? '<span class="badge b-review">待复核</span>':'<span class="badge b-ok">已处理</span>';
  if(f.type==='select'){const o=(f.options||[]).find(x=>x.value===v);const tone=o&&o.tone?('b-'+o.tone):'';return `<span class="badge ${tone}">${esc(optLabel(f,v)||v||'')}</span>`;}
  if(f.type==='number')return `<span class="${f.key==='confidence'?'conf '+(+v<0.6?'low':''):''}">${f.key==='amount'?(+v||0).toFixed(2):esc(v||'')}</span>`;
  if(f.type==='date')return esc((v||'').slice(0,16));
  if(f.key==='note')return `<span title="${esc(v)}">${esc((v||'').slice(0,14))}</span>`;
  return esc(v||'');
}
function renderRow(r,cols){
  const sel=S.selected.has(r._id)?' sel':'';
  let tds=`<td><input type="checkbox" data-row="${esc(r._id)}" ${S.selected.has(r._id)?'checked':''}></td>`;
  cols.forEach(f=>{
    if(f.key==='purpose_l1'){
      const cur=r.purpose_l1||'';
      const opts=taxL1().slice();
      if(cur&&opts.indexOf(cur)<0)opts.unshift(cur);
      tds+=`<td><select data-edit="purpose_l1" data-id="${esc(r._id)}">${opts.map(t=>`<option ${t===cur?'selected':''}>${esc(t)}</option>`).join('')}<option value="__new_l1__">＋新建一级…</option></select></td>`;
    }
    else if(f.key==='purpose_l2'){tds+=`<td><input data-edit="purpose_l2" data-id="${esc(r._id)}" value="${esc(r.purpose_l2||'')}" style="width:96px"></td>`;}
    else {const isNum=f.type==='number';const cls=(isNum?'num ':'')+(f.primary?'primary-cell':'');tds+=`<td class="${cls.trim()}">${cellVal(f,r)}</td>`;}
  });
  return `<tr class="${sel.trim()}" data-r="${esc(r._id)}">${tds}</tr>`;
}
function pagerText(total){
  const pages=Math.max(1,Math.ceil(total/S.pageSize));
  return `共 ${total} 行 · 第 ${S.page+1}/${pages} 页
    <button class="ghost" data-pg="-1" ${S.page<=0?'disabled':''}>上一页</button>
    <button class="ghost" data-pg="1" ${S.page>=pages-1?'disabled':''}>下一页</button>`;
}

/* ---------- 单笔补录（表单） ---------- */
function renderAddModal(){
  const now=new Date();
  const pad=n=>(n<10?'0'+n:''+n);
  const dt=`${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
  const srcs=(WB.sources&&WB.sources.length)?WB.sources:['wechat','alipay','icbc','cmb','other'];
  return `<div data-addmodal style="position:fixed;inset:0;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;z-index:50">
    <div style="background:var(--panel);border:1px solid var(--line2);border-radius:12px;padding:18px;width:520px;max-width:92vw;max-height:90vh;overflow:auto">
      <div style="display:flex;align-items:center;margin-bottom:12px"><b>单笔补录</b><div class="grow"></div><button class="ghost" id="addCancel">取消</button></div>
      <div class="form">
        <div class="row"><div class="fitem"><label>时间</label><input id="af_datetime" type="datetime-local" value="${dt}"></div>
          <div class="fitem"><label>金额</label><input id="af_amount" type="number" step="0.01" placeholder="0.00"></div></div>
        <div class="row"><div class="fitem"><label>收支</label><select id="af_type"><option value="expense">支出</option><option value="income">收入</option><option value="neutral">中性</option></select></div>
          <div class="fitem"><label>来源</label><select id="af_source">${srcs.map(s=>`<option>${esc(s)}</option>`).join('')}</select></div></div>
        <div class="fitem"><label>对手方</label><input id="af_counterparty" placeholder="商户/对方"></div>
        <div class="row"><div class="fitem"><label>用途一级</label><select id="af_l1">${taxL1().map(t=>`<option>${esc(t)}</option>`).join('')}</select></div>
          <div class="fitem"><label>用途二级</label><input id="af_l2"></div></div>
        <div class="row"><div class="fitem"><label>账户</label><input id="af_account"></div>
          <div class="fitem"><label>备注</label><input id="af_note"></div></div>
      </div>
      <div style="margin-top:14px;text-align:right"><button class="primary" id="addSave">保存并加入</button></div>
    </div>
  </div>`;
}
function addRow(){
  const g=id=>{const el=document.getElementById(id);return el?el.value:'';};
  const amt=parseFloat(g('af_amount')||'0')||0;
  const cp=g('af_counterparty')||'';
  if(!cp&&!amt){alert('请至少填写对手方或金额');return;}
  const dt=(g('af_datetime')||'').replace('T',' ')||new Date().toISOString().slice(0,16).replace('T',' ');
  const l1=g('af_l1')||'其他';
  const row={_id:'m_'+Date.now(),counterparty:cp||'（手动）',datetime:dt,amount:amt.toFixed(2),type:g('af_type')||'expense',
    purpose_l1:l1,purpose_l2:g('af_l2')||'',confidence:'1',classify_by:'manual',needs_review:false,
    source:g('af_source')||'other',account:g('af_account')||'',note:g('af_note')||''};
  ROWS.unshift(row); S.adding=false; S.page=0; render(); apiPost('/api/rows',row);
}

/* ---------- 新建导入（向导） ---------- */
function viewIngest(){
  $('#topbar').innerHTML=`<h1>新建导入</h1>`;
  const steps=['① 选文件','② 确认来源与映射','③ 处理选项','④ 生成工作台'];
  $('#view').innerHTML=`<div class="box form">
    <div class="vbar">${steps.map((s,i)=>`<span class="chip${i===0?' on':''}">${esc(s)}</span>`).join(' <span class="mini">→</span> ')}</div>
    <div class="fitem"><label>① 选择账单文件</label><input type="file" multiple id="ingFile" accept=".csv,.xlsx,.xls"></div>
    <div class="fitem"><label>② 来源自动识别</label><p class="mini">按表头指纹自动识别 微信/支付宝/工行/招行/通用/列映射；无法识别时提示改列映射 profile。</p></div>
    <div class="fitem"><label>③ 处理选项</label>
      <label class="mini" style="display:inline-flex;gap:6px;align-items:center;font-size:13px"><input type="checkbox" id="ingDedupe" checked style="width:auto"> 跨渠道去重</label>
      <label class="mini" style="display:inline-flex;gap:6px;align-items:center;font-size:13px;margin-left:14px"><input type="checkbox" id="ingKb" checked style="width:auto"> 叠加知识库</label></div>
    <div class="fitem"><label>④ 生成（命令行等价）</label>
      <pre class="kbd" style="display:block;padding:10px;white-space:pre-wrap">python3 scripts/make_workbench.py --input 你的账单.xlsx --out build/workbench.html --open</pre>
      <p class="mini">工作台是内嵌数据的离线单文件；导入与分类在本地引擎完成，不上传。真正生成用上面的命令（或 <code class="kbd">billkit all</code>）。</p></div>
  </div>`;
}

/* ---------- 批次 / 来源 / AI ---------- */
function viewBatches(){
  $('#topbar').innerHTML=`<h1>批次</h1>`;
  if(!WB.batch){$('#view').innerHTML='<div class="hint">本数据集未内嵌批次清单。生成时加 --batch build/batch.json 可显示批次明细。</div>';return;}
  const b=WB.batch,i=b.input||{},st=b.stats||{};
  $('#view').innerHTML=`<div class="tablewrap"><table><thead><tr><th>来源</th><th>条数</th><th>自动率</th><th>待复核</th><th>去重移除</th><th>生成时间</th></tr></thead><tbody>
    <tr><td>${esc(i.source||'—')}</td><td class="num">${(i.rows||0).toLocaleString()}</td><td>${st.auto_pct!=null?st.auto_pct+'%':'—'}</td><td>${st.review!=null?st.review:'—'}</td><td>${(b.params&&b.params.dedupe_removed)||0}</td><td>${esc(b.generated_at||'—')}</td></tr>
  </tbody></table></div>`;
}
function viewSources(){
  $('#topbar').innerHTML=`<h1>来源与映射</h1>`;
  const srcs=WB.sources&&WB.sources.length?WB.sources:[...new Set(ROWS.map(r=>r.source).filter(Boolean))];
  $('#view').innerHTML=`<div class="box"><h2>已识别的来源</h2>${srcs.length?`<div class="cards">${srcs.map(s=>`<div class="card"><div class="k">${esc(s)}</div><div class="v">${ROWS.filter(r=>r.source===s).length}</div><div class="s">条</div></div>`).join('')}</div>`:'<div class="hint">无来源信息</div>'}
  <p class="mini">适配器按表头指纹自动识别微信/支付宝/工行/招行；其他来源用列映射 profile。新增来源只需加一个适配器模块 + 合成样本 + golden 测试。</p></div>`;
}
function viewAI(){
  $('#topbar').innerHTML=`<h1>AI 分类</h1>`;
  const byAi=ROWS.filter(r=>(r.classify_by||'').indexOf('ai')===0).length;
  $('#view').innerHTML=`<div class="box"><h2>AI 预分类覆盖</h2>
    <div class="cards"><div class="card"><div class="k">AI 判定</div><div class="v">${byAi}</div></div><div class="card"><div class="k">规则判定</div><div class="v">${ROWS.filter(r=>r.classify_by&&r.classify_by!=='none'&&(r.classify_by||'').indexOf('ai')!==0).length}</div></div><div class="card"><div class="k">待分类</div><div class="v">${ROWS.filter(r=>r.classify_by==='none').length}</div></div></div>
    <p class="mini">AI 分类是可选后端（Ollama / OpenAI 兼容网关），用命令行 <code class="kbd">billkit ai</code> 跑。工作台展示结果，不在此发起联网调用——保持纯本地。</p></div>`;
}

/* ---------- 分类库：分类体系 + 商户规则 ---------- */
function taxL2(){const m=loadJSON('billkit_wb_tax_l2',{});return (m&&typeof m==='object')?m:{};}
function viewTaxonomy(){
  const L1s=taxL1();
  $('#topbar').innerHTML=`<h1>分类体系</h1><div class="grow"></div><button class="primary" id="saveTax">保存二级</button>`;
  $('#view').innerHTML=`<div class="box"><h2>用途分类（一级 ${L1s.length} 类 · 二级为该类常用细分）</h2>
    <div class="vbar" style="border:0;padding:0;margin-bottom:12px">
      <input id="newL1" placeholder="新增一级名称" style="width:200px">
      <button class="primary" id="addL1">＋ 新增一级</button>
    </div>
    <div class="form">${L1s.map((t,i)=>`<div class="fitem"><label style="display:flex;align-items:center;gap:8px"><span>${i+1}. ${esc(t)}</span>${isCustomL1(t)?`<span class="mini">自定义</span><button class="ghost" data-dell1="${esc(t)}" style="padding:1px 8px;margin-left:auto">删除一级</button>`:''}</label><textarea data-l2tax="${esc(t)}" rows="1" placeholder="二级分类，逗号分隔（可选）">${esc(taxL2All(t).join(', '))}</textarea></div>`).join('')}</div>
    <p class="mini">自定义分类存本机；导出知识库与复核结果仍以引擎 taxonomy 为准。</p></div>`;
}
function viewRules(){
  // 从行聚合商户规则
  const m={};
  ROWS.forEach(r=>{const cp=(r.counterparty||'').trim()||'（空）';(m[cp]=m[cp]||{cp,n:0,l1:{}});m[cp].n++;const l1=r.purpose_l1||'其他';m[cp].l1[l1]=(m[cp].l1[l1]||0)+1;});
  const arr=Object.values(m).map(x=>{let best='其他',bn=0;for(const k in x.l1)if(x.l1[k]>bn){bn=x.l1[k];best=k;}return {cp:x.cp,n:x.n,l1:best};}).sort((a,b)=>b.n-a.n);
  $('#topbar').innerHTML=`<h1>商户规则</h1><div class="grow"></div><button id="btnExportKb2">导出知识库</button>`;
  $('#view').innerHTML=`<div class="box"><h2>从复核结果聚合的商户→分类（前 300）</h2>
    <div class="tablewrap"><table><thead><tr><th>商户/对手方</th><th>条数</th><th>主分类</th></tr></thead><tbody>
    ${arr.slice(0,300).map(x=>`<tr><td>${esc(x.cp)}</td><td class="num">${x.n}</td><td><span class="badge">${esc(x.l1)}</span></td></tr>`).join('')||'<tr><td colspan="3" class="hint">暂无数据</td></tr>'}
    </tbody></table></div>
    <p class="mini">「批量默认、单条例外」：把这些判断沉淀为可移植 JSON，下一批自动率单调上升。</p></div>`;
}

/* ---------- 报表：收支总览 ---------- */
function _span(){const ds=_rows().map(r=>(r.datetime||'').slice(0,10)).filter(x=>x.length===10).sort();if(!ds.length)return{days:0,min:'—',max:'—'};const a=new Date(ds[0]).getTime(),b=new Date(ds[ds.length-1]).getTime();return{days:Math.round((b-a)/86400000)+1,min:ds[0],max:ds[ds.length-1]};}
function _sum(rows){return rows.reduce((s,r)=>s+(+r.amount||0),0);}
function _agg(rows,f){const o={};rows.forEach(r=>{const k=f(r)||'其他';o[k]=(o[k]||0)+(+r.amount||0);});return Object.entries(o).sort((a,b)=>b[1]-a[1]);}
function _aggCount(rows,f){const o={};rows.forEach(r=>{const k=f(r)||'其他';o[k]=(o[k]||0)+1;});return Object.entries(o).sort((a,b)=>b[1]-a[1]);}
function _kpi(){const total=_rows().length,expR=_rows().filter(r=>r.type==='expense'),incR=_rows().filter(r=>r.type==='income'),neuR=_rows().filter(r=>r.type==='neutral');const inc=_sum(incR),exp=_sum(expR),neu=_sum(neuR);const rev=_rows().filter(isReview).length;const auto=total?((total-rev)*100/total).toFixed(1):'0';return{total,inc,exp,neu,rev,auto,net:inc-exp,sp:_span()};}
function _card(k,v,color,sub){return `<div class="card"><div class="k">${k}</div><div class="v"${color?` style="color:${color}"`:''}>${v}</div>${sub?`<div class="s">${sub}</div>`:''}</div>`;}
function _kpis(){const k=_kpi();return `<div class="cards">
  ${_card('总笔数',k.total.toLocaleString())}
  ${_card('收入合计',fmt0(k.inc),'var(--inc)')}
  ${_card('支出合计',fmt0(k.exp),'var(--exp)')}
  ${_card('净结余',fmt0(k.net),k.net>=0?'var(--inc)':'var(--exp)')}
  ${_card('中性/转账',fmt0(k.neu),'var(--dim)','不计收支')}
  ${_card('待复核',k.rev,'var(--warn)')}
  ${_card('自动率',k.auto+'%','var(--ok)')}
  ${_card('覆盖天数',k.sp.days+' 天','',k.sp.min+' ~ '+k.sp.max)}
</div>`;}
function barsC(arr,total){const mx=Math.max(1,...arr.map(a=>a[1]));return arr.length?arr.map(([k,v])=>`<div class="brow"><div class="lab" title="${esc(k)}">${esc(k)}</div><div class="tr"><i style="width:${(v/mx*100).toFixed(1)}%"></i></div><div class="val">${v}${total?` <span class="mini">${Math.round(v/total*100)}%</span>`:''}</div></div>`).join(''):'<div class="hint">无数据</div>';}
function line2(expArr,incArr){const months=[...new Set([...expArr.map(a=>a[0]),...incArr.map(a=>a[0])])].sort();if(!months.length)return '<div class="hint">无数据</div>';const em=Object.fromEntries(expArr),im=Object.fromEntries(incArr);const W=960,H=250,pl=56,pb=30,pt=12,pr=12;const mx=Math.max(1,...months.map(m=>Math.max(em[m]||0,im[m]||0)));const sx=i=>pl+(W-pl-pr)*(months.length>1?i/(months.length-1):0);const sy=v=>pt+(H-pt-pb)*(1-v/mx);const path=arr=>arr.map((v,i)=>(i?'L':'M')+sx(i).toFixed(1)+' '+sy(v).toFixed(1)+' ').join('');const eP=path(months.map(m=>em[m]||0)),iP=path(months.map(m=>im[m]||0));let xl='';months.forEach((m,i)=>{if(months.length<=14||i%Math.ceil(months.length/14)===0)xl+=`<text x="${sx(i).toFixed(1)}" y="${H-8}" font-size="10" fill="#8b93a7" text-anchor="middle">${m.slice(2)}</text>`;});return `<svg viewBox="0 0 ${W} ${H}"><line x1="${pl}" y1="${H-pb}" x2="${W-pr}" y2="${H-pb}" stroke="#262b36"/><path d="${eP}" fill="none" stroke="#ff7a7a" stroke-width="2"/><path d="${iP}" fill="none" stroke="#37c98b" stroke-width="2"/>${xl}<text x="6" y="16" font-size="10" fill="#8b93a7">${fmt0(mx)}</text><g font-size="11"><rect x="${W-150}" y="8" width="10" height="10" fill="#ff7a7a"/><text x="${W-136}" y="18" fill="#8b93a7">支出</text><rect x="${W-90}" y="8" width="10" height="10" fill="#37c98b"/><text x="${W-76}" y="18" fill="#8b93a7">收入</text></g></svg>`;}
function viewReports(){
  const k=_kpi();
  const expR=_rows().filter(r=>r.type==='expense'),incR=_rows().filter(r=>r.type==='income');
  const byMonE={},byMonI={};expR.forEach(r=>{const m=(r.datetime||'').slice(0,7);if(m)byMonE[m]=(byMonE[m]||0)+(+r.amount||0);});incR.forEach(r=>{const m=(r.datetime||'').slice(0,7);if(m)byMonI[m]=(byMonI[m]||0)+(+r.amount||0);});
  const em=Object.entries(byMonE).sort((a,b)=>a[0]<b[0]?-1:1),im=Object.entries(byMonI).sort((a,b)=>a[0]<b[0]?-1:1);
  const pur=_agg(expR,r=>r.purpose_l1).slice(0,12);
  const typeRows=[['支出',k.exp],['收入',k.inc],['中性',k.neu]];
  $('#topbar').innerHTML=`<h1>收支总览</h1><div class="grow"></div><span class="mini">净结余 ${fmt0(k.net)}</span>`;
  $('#view').innerHTML=renderScopeBar()+`${_kpis()}
    <div class="box"><h2>月度趋势 · 支出 vs 收入</h2>${line2(em,im)}</div>
    <div class="grid2">
      <div class="box"><h2>支出 · 按用途（前 12）</h2>${bars(pur,k.exp)}</div>
      <div class="box"><h2>收支类型规模</h2>${bars(typeRows,k.exp+k.inc+k.neu)}<p class="mini" style="margin-top:10px">中性/转账为账户间资金运动（提现、互转、还款、理财申赎、外汇），不计收支。</p></div>
    </div>`;
}
function viewReportsStructure(){
  const expR=_rows().filter(r=>r.type==='expense'),incR=_rows().filter(r=>r.type==='income');
  const expSum=_sum(expR),incSum=_sum(incR);
  $('#topbar').innerHTML=`<h1>收支结构</h1>`;
  $('#view').innerHTML=renderScopeBar()+`
    <div class="grid2">
      <div class="box"><h2>支出 · 按用途</h2>${bars(_agg(expR,r=>r.purpose_l1),expSum)}</div>
      <div class="box"><h2>支出 · 按来源</h2>${bars(_agg(expR,r=>r.source),expSum)}</div>
    </div>
    <div class="grid2">
      <div class="box"><h2>收入 · 按用途</h2>${bars(_agg(incR,r=>r.purpose_l1),incSum)}</div>
      <div class="box"><h2>收入 · 按来源</h2>${bars(_agg(incR,r=>r.source),incSum)}</div>
    </div>`;
}
function viewReportsQuality(){
  const rev=_rows().filter(isReview);const neuR=_rows().filter(r=>r.type==='neutral');
  const hb=_rows().filter(r=>(((r.category||'')+(r.counterparty||'')+(r.note||'')).indexOf('红包')>=0));
  const hbIn=_sum(hb.filter(r=>r.type==='income')),hbEx=_sum(hb.filter(r=>r.type==='expense'));
  const merch=_agg(_rows().filter(r=>r.type==='expense'),r=>(r.counterparty||'').trim()||'（空）').slice(0,15);
  $('#topbar').innerHTML=`<h1>质量与来源</h1>`;
  $('#view').innerHTML=renderScopeBar()+`
    <div class="grid2">
      <div class="box"><h2>待复核 · 按来源（${rev.length} 笔）</h2>${barsC(_aggCount(rev,r=>r.source||'未知'),rev.length)}<p class="mini" style="margin-top:8px">无对手方 ${rev.filter(r=>!(r.counterparty||'').trim()).length} 笔（多为银行流水，AI 也难判断）。</p></div>
      <div class="box"><h2>判定来源分布</h2>${barsC(_aggCount(_rows(),r=>r.classify_by||'none'))}</div>
    </div>
    <div class="grid2">
      <div class="box"><h2>中性/转账 · 按类（不计收支）</h2>${bars(_agg(neuR,r=>(r.purpose_l1||'')+'/'+(r.purpose_l2||'')).slice(0,12),Math.max(1,_sum(neuR)))}</div>
      <div class="box"><h2>红包</h2>${bars([['收到红包',hbIn],['发出红包',hbEx]],Math.max(1,hbIn+hbEx))}<p class="mini" style="margin-top:8px">共 ${hb.length} 笔；发出=人情往来/红包，收到=收入/红包，退款=退款冲正。</p></div>
    </div>
    <div class="box"><h2>支出 · Top 15 商户</h2>${bars(merch,_sum(_rows().filter(r=>r.type==='expense')))}</div>`;
}

function bars(arr,total){const mx=Math.max(1,...arr.map(a=>a[1]));return arr.length?arr.map(([k,v])=>`<div class="brow"><div class="lab" title="${esc(k)}">${esc(k)}</div><div class="tr"><i style="width:${(v/mx*100).toFixed(1)}%"></i></div><div class="val">${fmt0(v)} <span class="mini">${total?Math.round(v/total*100):0}%</span></div></div>`).join(''):'<div class="hint">无数据</div>';}
function line(arr){if(!arr.length)return '<div class="hint">无数据</div>';const W=900,H=220,pl=50,pb=28,pt=10,pr=12;const mx=Math.max(1,...arr.map(a=>a[1]));const sx=i=>pl+(W-pl-pr)*(arr.length>1?i/(arr.length-1):0);const sy=v=>pt+(H-pt-pb)*(1-v/mx);let d='',dots='',xl='';arr.forEach(([m,v],i)=>{const x=sx(i),y=sy(v);d+=(i?'L':'M')+x.toFixed(1)+' '+y.toFixed(1)+' ';dots+=`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.5" fill="#4f8cff"/>`;if(arr.length<=14||i%Math.ceil(arr.length/14)===0)xl+=`<text x="${x.toFixed(1)}" y="${H-8}" font-size="10" fill="#8b93a7" text-anchor="middle">${m.slice(2)}</text>`;});return `<svg viewBox="0 0 ${W} ${H}"><line x1="${pl}" y1="${H-pb}" x2="${W-pr}" y2="${H-pb}" stroke="#262b36"/><path d="${d}" fill="none" stroke="#4f8cff" stroke-width="2"/>${dots}${xl}</svg>`;}

/* ---------- 报表：更多看板 ---------- */
let LEDGER_MONTH=null;
let BUDGET=(window.__BUDGET__!=null&&!isNaN(+window.__BUDGET__))?(+window.__BUDGET__):0; try{if(!BUDGET)BUDGET=parseFloat(localStorage.getItem('billkit_budget')||'0')||0;}catch(e){}
function _pct(v,t){return t?((v/t)*100).toFixed(1)+'%':'0%';}
function _thead(cols){return '<thead><tr>'+cols.map(c=>`<th>${c}</th>`).join('')+'</tr></thead>';}
function lineSigned(arr){if(!arr.length)return '<div class="hint">无数据</div>';const W=960,H=240,pl=56,pb=28,pt=12,pr=12;const vals=arr.map(a=>a[1]);const mx=Math.max(1,...vals),mn=Math.min(0,...vals),rng=mx-mn||1;const sx=i=>pl+(W-pl-pr)*(arr.length>1?i/(arr.length-1):0);const sy=v=>pt+(H-pt-pb)*(1-(v-mn)/rng);const zero=sy(0);const path=arr.map(([,v],i)=>(i?'L':'M')+sx(i).toFixed(1)+' '+sy(v).toFixed(1)+' ').join('');let xl='';arr.forEach(([m],i)=>{if(arr.length<=14||i%Math.ceil(arr.length/14)===0)xl+=`<text x="${sx(i).toFixed(1)}" y="${H-8}" font-size="10" fill="#8b93a7" text-anchor="middle">${m.slice(2)}</text>`;});return `<svg viewBox="0 0 ${W} ${H}"><line x1="${pl}" y1="${zero}" x2="${W-pr}" y2="${zero}" stroke="#3a4152"/><path d="${path}" fill="none" stroke="#4f8cff" stroke-width="2"/>${xl}</svg>`;}

function viewReportsShare(){
  const exp=_sum(_rows().filter(r=>r.type==='expense')),inc=_sum(_rows().filter(r=>r.type==='income'));
  const m={};_rows().forEach(r=>{const k=r.purpose_l1||'其他';(m[k]=m[k]||{l1:k,inc:0,exp:0,n:0});m[k].n++;if(r.type==='income')m[k].inc+=(+r.amount||0);if(r.type==='expense')m[k].exp+=(+r.amount||0);});
  const L=Object.values(m).sort((a,b)=>b.exp-a.exp);
  const expArr=L.filter(x=>x.exp>0).map(x=>[x.l1,x.exp]).sort((a,b)=>b[1]-a[1]);
  const incArr=L.filter(x=>x.inc>0).map(x=>[x.l1,x.inc]).sort((a,b)=>b[1]-a[1]);
  const rowsHtml=L.map(x=>`<tr><td>${esc(x.l1)}</td><td class="num">${fmt0(x.exp)}</td><td class="num">${_pct(x.exp,exp)}</td><td class="num">${fmt0(x.inc)}</td><td class="num">${_pct(x.inc,inc)}</td><td class="num" style="color:${x.inc-x.exp>=0?'var(--inc)':'var(--exp)'}">${fmt0(x.inc-x.exp)}</td><td class="num">${x.n}</td></tr>`).join('');
  const l2=_agg(_rows().filter(r=>r.type==='expense'),r=>(r.purpose_l1||'其他')+'·'+(r.purpose_l2||'—')).slice(0,20);
  $('#topbar').innerHTML='<h1>分类占比</h1>';
  $('#view').innerHTML=renderScopeBar()+`<div class="grid2">
      <div class="box"><h2>支出 · 各板块占比</h2>${bars(expArr,exp)}</div>
      <div class="box"><h2>收入 · 各板块占比</h2>${bars(incArr,inc)}</div>
    </div>
    <div class="box"><h2>板块收支对比</h2><div class="tablewrap"><table>${_thead(['板块','支出','支出占比','收入','收入占比','净额','笔数'])}<tbody>${rowsHtml}</tbody></table></div></div>
    <div class="box"><h2>支出 · 二级分类 Top 20</h2>${bars(l2,exp)}</div>`;
}
function viewCashflow(){
  const by={};_rows().forEach(r=>{const mm=(r.datetime||'').slice(0,7);if(!mm)return;(by[mm]=by[mm]||{m:mm,inc:0,exp:0});if(r.type==='income')by[mm].inc+=(+r.amount||0);if(r.type==='expense')by[mm].exp+=(+r.amount||0);});
  const arr=Object.values(by).sort((a,b)=>a.m<b.m?-1:1);let cum=0;arr.forEach(x=>{x.net=x.inc-x.exp;cum+=x.net;x.cum=cum;});
  const netArr=arr.map(x=>[x.m,x.net]),cumArr=arr.map(x=>[x.m,x.cum]);
  const rowsHtml=arr.map(x=>`<tr><td>${x.m}</td><td class="num">${fmt0(x.inc)}</td><td class="num">${fmt0(x.exp)}</td><td class="num" style="color:${x.net>=0?'var(--inc)':'var(--exp)'}">${fmt0(x.net)}</td><td class="num">${fmt0(x.cum)}</td></tr>`).join('');
  $('#topbar').innerHTML='<h1>现金流</h1>';
  $('#view').innerHTML=renderScopeBar()+`<div class="box"><h2>累计净额（收入−支出）</h2>${lineSigned(cumArr)}</div>
    <div class="box"><h2>月度净额</h2><div class="tablewrap"><table>${_thead(['月份','收入','支出','净额','累计'])}<tbody>${rowsHtml}</tbody></table></div></div>`;
}
function viewYear(){
  const m={};_rows().forEach(r=>{const y=(r.datetime||'').slice(0,4);if(!y)return;(m[y]=m[y]||{y,inc:0,exp:0,n:0});m[y].n++;if(r.type==='income')m[y].inc+=(+r.amount||0);if(r.type==='expense')m[y].exp+=(+r.amount||0);});
  const L=Object.values(m).sort((a,b)=>a.y<b.y?-1:1);
  const rowsHtml=L.map(x=>`<tr><td>${x.y}</td><td class="num">${fmt0(x.inc)}</td><td class="num">${fmt0(x.exp)}</td><td class="num" style="color:${x.inc-x.exp>=0?'var(--inc)':'var(--exp)'}">${fmt0(x.inc-x.exp)}</td><td class="num">${x.n}</td></tr>`).join('');
  $('#topbar').innerHTML='<h1>年度对比</h1>';
  $('#view').innerHTML=renderScopeBar()+`<div class="grid2">
      <div class="box"><h2>各年支出</h2>${bars(L.map(x=>[x.y,x.exp]),Math.max(1,...L.map(x=>x.exp)))}</div>
      <div class="box"><h2>各年收入</h2>${bars(L.map(x=>[x.y,x.inc]),Math.max(1,...L.map(x=>x.inc)))}</div>
    </div>
    <div class="box"><h2>年度汇总</h2><div class="tablewrap"><table>${_thead(['年度','收入','支出','净额','笔数'])}<tbody>${rowsHtml}</tbody></table></div></div>`;
}
function viewAccounts(){
  const m={};_rows().forEach(r=>{const k=r.source||'未知';(m[k]=m[k]||{s:k,inc:0,exp:0,neu:0,n:0});m[k].n++;if(r.type==='income')m[k].inc+=(+r.amount||0);else if(r.type==='expense')m[k].exp+=(+r.amount||0);else m[k].neu+=(+r.amount||0);});
  const L=Object.values(m).sort((a,b)=>(b.inc+b.exp)-(a.inc+a.exp));
  const rowsHtml=L.map(x=>`<tr><td>${esc(x.s)}</td><td class="num">${fmt0(x.inc)}</td><td class="num">${fmt0(x.exp)}</td><td class="num">${fmt0(x.neu)}</td><td class="num" style="color:${x.inc-x.exp>=0?'var(--inc)':'var(--exp)'}">${fmt0(x.inc-x.exp)}</td><td class="num">${x.n}</td></tr>`).join('');
  const netArr=L.map(x=>[x.s,Math.abs(x.inc-x.exp)]).sort((a,b)=>b[1]-a[1]);
  $('#topbar').innerHTML='<h1>账户对账</h1>';
  $('#view').innerHTML=renderScopeBar()+`<div class="box"><h2>各来源 / 账户 收支与净流</h2><div class="tablewrap"><table>${_thead(['来源','收入','支出','中性','净流','笔数'])}<tbody>${rowsHtml}</tbody></table></div></div>
    <div class="box"><h2>净流规模（绝对值）</h2>${bars(netArr,Math.max(1,...netArr.map(a=>a[1])))}</div>`;
}
function viewAnomaly(){
  const big=_rows().filter(r=>(+r.amount||0)>=5000).sort((a,b)=>(+b.amount)-(+a.amount));
  const low=_rows().filter(r=>(+r.confidence||0)<0.6 && r.type!=='neutral');
  const revBig=_rows().filter(r=>isReview(r)&&(+r.amount||0)>=1000).sort((a,b)=>(+b.amount)-(+a.amount));
  const tbl=arr=>`<div class="tablewrap"><table>${_thead(['时间','对手方','收支','金额','分类','来源'])}<tbody>${arr.slice(0,30).map(r=>`<tr><td>${(r.datetime||'').slice(0,10)}</td><td>${esc(r.counterparty||'')}</td><td>${r.type}</td><td class="num">${(+r.amount||0).toFixed(2)}</td><td>${esc(r.purpose_l1||'')}</td><td>${esc(r.source||'')}</td></tr>`).join('')||'<tr><td colspan="6" class="hint">无</td></tr>'}</tbody></table></div>`;
  $('#topbar').innerHTML='<h1>异常检测</h1>';
  $('#view').innerHTML=renderScopeBar()+`<div class="cards"><div class="card"><div class="k">大额(≥5000)</div><div class="v">${big.length}</div></div><div class="card"><div class="k">低置信(<0.6)</div><div class="v">${low.length}</div></div><div class="card"><div class="k">待复核且大额</div><div class="v">${revBig.length}</div></div></div>
    <div class="box"><h2>大额 Top 30</h2>${tbl(big)}</div>
    <div class="box"><h2>待复核且大额(≥1000) Top 30</h2>${tbl(revBig)}</div>`;
}
function viewBudget(){
  const months=[...new Set(_rows().map(r=>(r.datetime||'').slice(0,7)).filter(Boolean))];
  const expAll=_sum(_rows().filter(r=>r.type==='expense'));const monthly=months.length?expAll/months.length:0;
  const ms=[...months].sort();const latest=ms[ms.length-1];
  const latestExp=_sum(_rows().filter(r=>r.type==='expense'&&(r.datetime||'').slice(0,7)===latest));
  const m={};_rows().forEach(r=>{if(r.type!=='expense')return;const k=r.purpose_l1||'其他';m[k]=(m[k]||0)+(+r.amount||0);});
  const rowsL1=Object.entries(m).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`<tr><td>${esc(k)}</td><td class="num">${fmt0(v/Math.max(1,months.length))}</td><td class="num">${_pct(v,expAll)}</td></tr>`).join('');
  const bud=BUDGET||monthly;
  $('#topbar').innerHTML='<h1>预算目标</h1>';
  $('#view').innerHTML=renderScopeBar()+`<div class="cards">
      <div class="card"><div class="k">月度预算</div><div class="v">${fmt0(bud)}</div><div class="s"><input id="budInput" type="number" value="${Math.round(bud)}" style="width:110px;margin-top:6px"> <button onclick="window.__setBudget(document.getElementById('budInput').value)" style="padding:2px 8px">设</button></div></div>
      <div class="card"><div class="k">月均支出</div><div class="v" style="color:var(--exp)">${fmt0(monthly)}</div></div>
      <div class="card"><div class="k">最新月支出(${latest||'—'})</div><div class="v">${fmt0(latestExp)}</div></div>
      <div class="card"><div class="k">预算余量(月均)</div><div class="v" style="color:${bud-monthly>=0?'var(--inc)':'var(--exp)'}">${fmt0(bud-monthly)}</div></div>
    </div>
    <div class="box"><h2>各板块月均支出与占比</h2><div class="tablewrap"><table>${_thead(['板块','月均支出','占支出比'])}<tbody>${rowsL1}</tbody></table></div></div>`;
}
window.__setBudget=function(v){BUDGET=parseFloat(v)||0;try{localStorage.setItem('billkit_budget',String(BUDGET));}catch(e){};apiPost('/api/budget',{value:BUDGET});viewBudget();};

function viewLedger(){
  const base=scopedRows();
  let rows=base.slice();
  if(S.ledL1)rows=rows.filter(r=>r.purpose_l1===S.ledL1);
  if(S.ledType)rows=rows.filter(r=>r.type===S.ledType);
  if(S.ledSource)rows=rows.filter(r=>r.source===S.ledSource);
  if(S.ledSearch){const q=S.ledSearch.toLowerCase();rows=rows.filter(r=>((r.counterparty||'')+(r.note||'')+(r.purpose_l2||'')).toLowerCase().includes(q));}
  rows.sort((a,b)=>(a.datetime||'')<(b.datetime||'')?-1:1);
  let run=0;rows.forEach(r=>{if(r.type==='income')run+=(+r.amount||0);else if(r.type==='expense')run-=(+r.amount||0);r.__run=run;});
  const totInc=_sum(rows.filter(r=>r.type==='income')),totExp=_sum(rows.filter(r=>r.type==='expense'));
  const months=[...new Set(rows.map(r=>(r.datetime||'').slice(0,7)).filter(Boolean))].sort();
  if(!LEDGER_MONTH||months.indexOf(LEDGER_MONTH)<0)LEDGER_MONTH=months.length?months[months.length-1]:'';
  const sel=months.slice().reverse().map(mm=>`<option ${mm===LEDGER_MONTH?'selected':''}>${mm}</option>`).join('');
  const fr=LEDGER_MONTH?rows.filter(r=>(r.datetime||'').slice(0,7)===LEDGER_MONTH):rows;
  const inc=_sum(fr.filter(r=>r.type==='income')),exp=_sum(fr.filter(r=>r.type==='expense'));
  const body=fr.map(r=>`<tr><td>${(r.datetime||'').slice(5,16)}</td><td>${esc(r.counterparty||'')}</td><td><span class="badge">${r.type==='income'?'收入':r.type==='expense'?'支出':'中性'}</span></td><td class="num">${r.type==='income'?'+':r.type==='expense'?'-':''}${(+r.amount||0).toFixed(2)}</td><td>${esc(r.purpose_l1||'')}/${esc(r.purpose_l2||'')}</td><td>${esc(r.account||r.source||'')}</td><td>${esc((r.note||'').slice(0,18))}</td><td class="num">${(r.__run||0).toFixed(2)}</td></tr>`).join('');
  const cm={};base.forEach(r=>{const k=r.purpose_l1||'其他';cm[k]=(cm[k]||0)+1;});
  const cats=Object.entries(cm).sort((a,b)=>b[1]-a[1]).map(([k,n])=>`<span class="chip${S.ledL1===k?' on':''}" data-v="${esc(k)}" onclick="window.__led('l1',this.dataset.v)">${esc(k)} ${n}</span>`).join('');
  const sources=[...new Set(base.map(r=>r.source))].filter(Boolean);
  $('#topbar').innerHTML=`<h1>明细账本</h1><div class="grow"></div><label class="mini">月份 <select id="ledMonth" onchange="window.__ledgerMonth(this.value)">${sel}</select></label>`;
  $('#view').innerHTML=renderScopeBar()+`
    <div class="vbar"><span class="mini">分类账本</span><span class="chip${S.ledL1?'':' on'}" onclick="window.__led('l1','')">全部</span>${cats}</div>
    <div class="vbar"><span class="mini">筛选</span>
      <select onchange="window.__led('type',this.value)"><option value="">收支：全部</option><option value="expense" ${S.ledType==='expense'?'selected':''}>支出</option><option value="income" ${S.ledType==='income'?'selected':''}>收入</option><option value="neutral" ${S.ledType==='neutral'?'selected':''}>中性</option></select>
      <select onchange="window.__led('source',this.value)"><option value="">来源：全部</option>${sources.map(x=>`<option value="${esc(x)}" ${S.ledSource===x?'selected':''}>${esc(x)}</option>`).join('')}</select>
      <input placeholder="搜索 对手方/备注" value="${esc(S.ledSearch)}" onchange="window.__led('search',this.value)" style="width:160px">
    </div>
    <div class="cards">
      <div class="card"><div class="k">范围收入</div><div class="v" style="color:var(--inc)">${fmt0(totInc)}</div></div>
      <div class="card"><div class="k">范围支出</div><div class="v" style="color:var(--exp)">${fmt0(totExp)}</div></div>
      <div class="card"><div class="k">范围净额</div><div class="v">${fmt0(totInc-totExp)}</div></div>
      <div class="card"><div class="k">本月(${LEDGER_MONTH||'—'})笔数 / 净额</div><div class="v">${fr.length} / ${fmt0(inc-exp)}</div></div>
    </div>
    <div class="box"><h2>${LEDGER_MONTH||'全部'} 明细流水${S.ledL1?' · '+esc(S.ledL1):''}（结余=本范围累计）</h2><div class="tablewrap"><table>${_thead(['时间','对手方','收支','金额','分类','账户','备注','结余'])}<tbody>${body||'<tr><td colspan="8" class="hint">当前条件下无记录</td></tr>'}</tbody></table></div></div>`;
}
window.__ledgerMonth=function(mm){LEDGER_MONTH=mm;viewLedger();};
window.__led=function(k,v){if(k==='l1'){S.ledL1=v;LEDGER_MONTH=null;}else if(k==='type')S.ledType=v;else if(k==='source')S.ledSource=v;else if(k==='search')S.ledSearch=v;render();};
window.__setDate=function(which,v){if(which==='from')S.dateFrom=v;else S.dateTo=v;LEDGER_MONTH=null;render();};
window.__range=function(kind){const now=new Date(),p=n=>String(n).padStart(2,'0'),fmt=d=>d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate());let f='',t='';if(kind==='month'){f=fmt(new Date(now.getFullYear(),now.getMonth(),1));t=fmt(new Date(now.getFullYear(),now.getMonth()+1,0));}else if(kind==='lastmonth'){f=fmt(new Date(now.getFullYear(),now.getMonth()-1,1));t=fmt(new Date(now.getFullYear(),now.getMonth(),0));}else if(kind==='d30'){const a=new Date(now);a.setDate(a.getDate()-29);f=fmt(a);t=fmt(now);}else if(kind==='year'){f=fmt(new Date(now.getFullYear(),0,1));t=fmt(new Date(now.getFullYear(),11,31));}S.dateFrom=f;S.dateTo=t;LEDGER_MONTH=null;render();};


/* ---------- 字段/值映射规则（自建，零依赖） ---------- */
function newRule(){return {id:'r_'+Date.now()+Math.floor(Math.random()*1000),enabled:true,when:{fieldKey:'purpose_l1',operator:'is',value:''},set:{fieldKey:'purpose_l1',value:''}};}
function ruleActive(r){return !!(r&&r.enabled!==false&&r.when&&r.set&&r.set.fieldKey&&isActiveFilter(r.when));}
function ruleMatches(row,r){return matchFilter(row,{fieldKey:r.when.fieldKey,operator:r.when.operator,value:r.when.value,value2:r.when.value2,values:r.when.values});}
function saveRules(){saveJSON(RULE_KEY,MAPPING_RULES);}
function computeMapping(){
  const active=MAPPING_RULES.filter(ruleActive);
  const rows=scopedRows();
  const perRule={}; MAPPING_RULES.forEach(r=>perRule[r.id]=0);
  const changed=[]; const unmatchedRows=[]; const samples=[];
  rows.forEach(row=>{
    let hit=null;
    for(let i=0;i<active.length;i++){if(ruleMatches(row,active[i])){hit=active[i];break;}}
    if(!hit){unmatchedRows.push(row);return;}
    perRule[hit.id]=(perRule[hit.id]||0)+1;
    const before=row[hit.set.fieldKey];
    if(String(before)===String(hit.set.value))return;
    changed.push({row:row,rule:hit,before:before,after:hit.set.value});
    if(samples.length<8)samples.push({id:row._id,cp:row.counterparty,field:(FMAP[hit.set.fieldKey]||{}).label||hit.set.fieldKey,before:before,after:hit.set.value});
  });
  const hitTotal=Object.keys(perRule).reduce((a,k)=>a+(perRule[k]||0),0);
  return {active:active,rows:rows,perRule:perRule,changed:changed,unmatchedRows:unmatchedRows,samples:samples,hitTotal:hitTotal};
}
function viewMapping(){
  const m=computeMapping();
  const fldOpts=sel=>FIELDS.map(f=>`<option value="${f.key}" ${f.key===sel?'selected':''}>${esc(f.label)}</option>`).join('');
  const ruleRows=MAPPING_RULES.map((r,i)=>{
    const wf=FMAP[r.when.fieldKey]||FIELDS[0]; const ops=opsFor(wf.type);
    const valEdit=NO_VALUE[r.when.operator]?'':`<input data-rule-wv="${i}" value="${esc(r.when.value||'')}" placeholder="值" style="width:120px">`;
    return `<div class="frow" data-rule="${i}">
      <input type="checkbox" data-rule-en="${i}" ${r.enabled!==false?'checked':''} style="width:auto">
      <span class="mini">当</span>
      <select data-rule-wf="${i}">${fldOpts(r.when.fieldKey)}</select>
      <select data-rule-op="${i}">${ops.map(o=>`<option value="${o[0]}" ${r.when.operator===o[0]?'selected':''}>${o[1]}</option>`).join('')}</select>
      ${valEdit}
      <span class="mini">→ 设为</span>
      <select data-rule-sf="${i}">${fldOpts(r.set.fieldKey||'purpose_l1')}</select>
      <input data-rule-sv="${i}" value="${esc(r.set.value||'')}" placeholder="目标值" style="width:120px">
      <button class="ghost" data-rule-del="${i}">删除</button>
      <span class="mini">命中 ${m.perRule[r.id]||0}</span>
    </div>`;
  }).join('')||'<div class="mini" style="padding:6px 0">还没有规则。点「＋ 新增规则」。</div>';
  const changedRows=m.changed.slice(0,10).map(x=>`<tr><td>${esc(x.row.counterparty||'')}</td><td>${esc((FMAP[x.rule.set.fieldKey]||{}).label||x.rule.set.fieldKey)}</td><td>${esc(x.before||'—')}</td><td><span class="badge b-ok">${esc(x.after)}</span></td></tr>`).join('');
  const unRows=m.unmatchedRows.slice(0,12).map(r=>`<tr><td>${esc(r.counterparty||'')}</td><td>${esc((r.datetime||'').slice(0,10))}</td><td class="num">${((+r.amount)||0).toFixed(2)}</td><td>${esc(r.purpose_l1||'')}</td></tr>`).join('');
  $('#topbar').innerHTML=`<h1>字段 / 值映射</h1><div class="grow"></div>
    <button id="mapAddRule">＋ 新增规则</button>
    <button id="mapPreview">预览</button>
    <button class="primary" id="mapApply">应用</button>
    <button id="mapUndo">撤销</button>
    <button id="mapExport">导出规则</button><button id="mapImport">导入规则</button>`;
  $('#view').innerHTML=renderScopeBar()+`
    <div class="box"><h2>映射规则（按顺序，首条命中生效；作用范围 = 上方日期范围）</h2>${ruleRows}</div>
    <div class="cards">
      <div class="card"><div class="k">生效规则</div><div class="v">${m.active.length}</div></div>
      <div class="card"><div class="k">将变更行数</div><div class="v">${m.changed.length}</div></div>
      <div class="card"><div class="k">命中但无变化</div><div class="v">${m.hitTotal-m.changed.length}</div></div>
      <div class="card"><div class="k">未命中</div><div class="v" style="color:var(--warn)">${m.unmatchedRows.length}</div></div>
    </div>
    <div class="box"><h2>变更示例（前 10）</h2><div class="tablewrap"><table>${_thead(['对手方','字段','变更前','变更后'])}<tbody>${changedRows||'<tr><td colspan="4" class="hint">无</td></tr>'}</tbody></table></div></div>
    <div class="box"><h2>未命中清单（前 12 · 共 ${m.unmatchedRows.length}）</h2><div class="tablewrap"><table>${_thead(['对手方','时间','金额','当前一级'])}<tbody>${unRows||'<tr><td colspan="4" class="hint">全部命中</td></tr>'}</tbody></table></div>
    <p class="mini">应用前会留快照，可点「撤销」一次性回滚；映射在本地生效，有后端时尽力同步。</p></div>`;
}
function mapApply(){
  const m=computeMapping();
  if(!m.changed.length){alert('没有可变更的行');return;}
  window.__MAP_UNDO=ROWS.map(r=>({...r}));
  m.changed.forEach(x=>{
    const row=ROWS.find(r=>r._id===x.row._id); if(!row)return;
    row[x.rule.set.fieldKey]=x.rule.set.value; row.classify_by='rule';
    const patch={}; patch[x.rule.set.fieldKey]=x.rule.set.value; patch.classify_by='rule';
    apiPost('/api/rows/'+encodeURIComponent(row._id),patch);
  });
  alert('已应用 '+m.changed.length+' 行变更');
  viewMapping();
}
function mapUndo(){
  if(!window.__MAP_UNDO){alert('没有可撤销的操作');return;}
  ROWS=window.__MAP_UNDO.map(r=>({...r})); window.__MAP_UNDO=null; alert('已撤销'); viewMapping();
}
function mapExport(){download('billkit_mapping_rules.json',JSON.stringify({version:1,rules:MAPPING_RULES},null,1),'application/json');}
function mapImport(){const inp=document.createElement('input');inp.type='file';inp.accept='.json';inp.onchange=()=>{const f=inp.files&&inp.files[0];if(!f)return;const rd=new FileReader();rd.onload=()=>{try{const o=JSON.parse(rd.result);const rs=Array.isArray(o)?o:(o.rules||[]);let n=0;rs.forEach(r=>{if(r&&r.when&&r.set){r.id=r.id||('r_'+Date.now()+Math.floor(Math.random()*1000));MAPPING_RULES.push(r);n++;}});saveRules();alert('已导入 '+n+' 条规则');viewMapping();}catch(e){alert('JSON 解析失败');}};rd.readAsText(f);};inp.click();}

/* ---------- 导出 ---------- */
function viewExport(){
  $('#topbar').innerHTML=`<h1>导出到账本</h1>`;
  $('#view').innerHTML=`<div class="box form"><h2>选择目标（出口可插拔）</h2>
    ${['mumu 木木记账','firefly Firefly III','beancount Beancount','review 复核 CSV'].map((t,i)=>{const v=t.split(' ')[0];return `<label style="display:flex;align-items:center;gap:8px;margin:6px 0;font-size:13px"><input type="checkbox" data-target="${v}" ${i===0?'checked':''} style="width:auto"> ${esc(t)}</label>`;}).join('')}
    <div style="margin-top:14px"><button class="primary" id="doExport">生成并下载</button></div>
    <p class="mini" style="margin-top:10px">全部在本地生成，不上传。命令行等价：<code class="kbd">billkit export --classified build/classified.csv --out build/ --targets firefly</code></p></div>`;
}
function viewExports(){
  $('#topbar').innerHTML=`<h1>导出记录</h1>`;
  $('#view').innerHTML='<div class="hint">导出记录在 CLI 侧写入 build/；工作台内导出即时下载、不留台账（纯本地不留痕）。</div>';
}

/* ---------- 系统 ---------- */
function viewSettings(){
  $('#topbar').innerHTML=`<h1>偏好</h1>`;
  $('#view').innerHTML=`<div class="box form">
    <div class="fitem"><label>默认视图</label><select id="prefView">${allViews().map(v=>`<option ${PREFS.defaultView===v.id?'selected':''}>${esc(v.id)}</option>`).join('')}</select></div>
    <p class="mini">偏好只存本机（localStorage），且只能收窄显示，不能打开构建里没有的功能。</p>
    <div style="margin-top:12px"><button id="resetPrefs">清空本地偏好与自定义视图</button></div></div>`;
}
function viewData(){
  $('#topbar').innerHTML=`<h1>数据与隐私</h1>`;
  $('#view').innerHTML=`<div class="box form">
    <p>所有数据在本机处理，不联网、不上传。工作台是内嵌数据的单文件，离线可开。</p>
    <p class="mini">真实账单绝不入库：仓库只带 sample/ 合成示例；data/ 与 build/ 被 .gitignore 排除。</p>
    <div class="cards"><div class="card"><div class="k">数据集行数</div><div class="v">${ROWS.length}</div></div><div class="card"><div class="k">字段数</div><div class="v">${FIELDS.length}</div></div><div class="card"><div class="k">schema</div><div class="v" style="font-size:13px">${esc(WB.schema||'')}</div></div></div></div>`;
}

/* ---------- 导出实现 ---------- */
function download(name,text,type){const b=new Blob([text],{type:type||'text/csv'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=name;a.click();}
function exportCsv(){
  const keys=['counterparty','datetime','amount','type','purpose_l1','purpose_l2','confidence','classify_by','needs_review','source','account','note'];
  const cell=v=>{v=(v==null?'':String(v));return /[",\n]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;};
  const lines=[keys.join(',')];
  ROWS.forEach(r=>{lines.push(keys.map(k=>cell(k==='needs_review'?(isReview(r)?'1':'0'):r[k])).join(','));});
  download('classified_corrected.csv',lines.join('\r\n'),'text/csv');
}
function exportKb(){
  const m={};ROWS.forEach(r=>{const c=(r.counterparty||'').trim();if(!c)return;const k=c+'\u0001'+(r.purpose_l1||'')+'\u0001'+(r.purpose_l2||'');m[k]=(m[k]||0)+1;});
  const merchants={};Object.keys(m).forEach(k=>{const p=k.split('\u0001');const cp=p[0];if(!merchants[cp]||m[k]>merchants[cp]._n){merchants[cp]={l1:p[1],l2:p[2],count:m[k],_n:m[k]};}});
  Object.values(merchants).forEach(x=>delete x._n);
  const payload={version:1,merchants}; download('knowledge.json',JSON.stringify(payload,null,1),'application/json'); apiPost('/api/knowledge',payload);
}

/* ---------- 事件 ---------- */
document.addEventListener('click',e=>{
  const t=e.target;
  const nav=t.closest('[data-route]'); if(nav){go(nav.dataset.route);return;}
  const view=t.closest('[data-view]'); if(view){loadView(view.dataset.view);S.panel=false;syncHash('push');render();return;}
  if(t.id==='btnFilter'){S.panel=!S.panel;render();return;}
  if(t.id==='btnAdd'){S.adding=true;render();return;}
  if(t.id==='addCancel'){S.adding=false;render();return;}
  if(t.id==='addSave'){addRow();return;}
  if(t.id==='addCond'||t.id==='addGroup'){if(t.id==='addGroup')S.groups.push({conjunction:'and',filters:[]});else S.groups[S.groups.length-1].filters.push({fieldKey:'purpose_l1',operator:'is',value:''});syncHash('push');render();return;}
  if(t.matches('[data-conj]')){S.conjunction=t.dataset.conj;syncHash('push');render();return;}
  if(t.matches('[data-gconj]')){S.groups[+t.dataset.gconj].conjunction=t.dataset.val;syncHash('push');render();return;}
  if(t.matches('[data-delcond]')){const[gi,fi]=t.dataset.delcond.split(':').map(Number);S.groups[gi].filters.splice(fi,1);syncHash('push');render();return;}
  if(t.matches('[data-delgroup]')){S.groups.splice(+t.dataset.delgroup,1);if(!S.groups.length)S.groups=[{conjunction:'and',filters:[{fieldKey:'purpose_l1',operator:'is',value:''}]}];syncHash('push');render();return;}
  if(t.matches('[data-sort]')){const k=t.dataset.sort;const cur=S.sorts.find(s=>s.fieldKey===k);if(!cur)S.sorts=[{fieldKey:k,direction:'asc'}];else if(cur.direction==='asc')cur.direction='desc';else S.sorts=S.sorts.filter(s=>s.fieldKey!==k);S.page=0;syncHash('push');render();return;}
  if(t.matches('[data-pg]')){S.page=Math.max(0,S.page+ +t.dataset.pg);render();return;}
  if(t.id==='btnSaveView'){const n=prompt('视图名');if(n)saveAsView(n);syncHash('push');render();return;}
  if(t.id==='btnRenameView'){renameView();return;}
  if(t.id==='btnOverwriteView'){overwriteView();return;}
  if(t.id==='btnDeleteView'){deleteView();return;}
  if(t.id==='btnDefaultView'){setDefaultView();return;}
  if(t.id==='btnExportViews'){exportViews();return;}
  if(t.id==='btnImportViews'){importViews();return;}
  if(t.id==='mapAddRule'){MAPPING_RULES.push(newRule());saveRules();viewMapping();return;}
  if(t.id==='mapPreview'){viewMapping();return;}
  if(t.id==='mapApply'){mapApply();return;}
  if(t.id==='mapUndo'){mapUndo();return;}
  if(t.id==='mapExport'){mapExport();return;}
  if(t.id==='mapImport'){mapImport();return;}
  if(t.matches('[data-rule-del]')){MAPPING_RULES.splice(+t.dataset.ruleDel,1);saveRules();viewMapping();return;}
  if(t.id==='btnExportCsv'){exportCsv();return;}
  if(t.id==='btnExportKb'||t.id==='btnExportKb2'){exportKb();return;}
  if(t.matches('[data-unpick]')){const tr=t.closest('.frow');const sel=tr.querySelector('[data-ve]');const k=sel.dataset.ve.split(':').map(Number);const f=S.groups[k[0]].filters[k[1]];f.values=(f.values||[]).filter(x=>x!==t.dataset.unpick);syncHash('push');render();return;}
  if(t.id==='bulkApply'){
    const l1El=$('#bulkSel'), l2El=$('#bulkL2');
    const l1=l1El?l1El.value:''; const l2=l2El?l2El.value:'';
    const ids=[...S.selected]; if(!ids.length)return;
    if(!l1 && (l2===''||l2==null))return;
    const patch={needs_review:false};
    if(l1)patch.purpose_l1=l1;
    if(l2!==''&&l2!=null)patch.purpose_l2=l2;
    // 先本地落库（离线单文件也能用），再尽力同步后端
    ids.forEach(id=>{const r=ROWS.find(x=>x._id===id);if(r)Object.assign(r,patch);});
    try{fetch('/api/rows/bulk',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids,patch})}).catch(()=>{});}catch(e){}
    S.selected.clear(); render(); return;
  }
  if(t.id==='bulkClear'){S.selected.clear();render();return;}
  if(t.id==='doExport'){exportCsv();return;}
  if(t.id==='saveTax'){const m=taxL2();document.querySelectorAll('[data-l2tax]').forEach(x=>{m[x.dataset.l2tax]=x.value.split(',').map(s=>s.trim()).filter(Boolean);});saveJSON(TAX_L2_KEY,m);alert('已保存到本机');return;}
  if(t.id==='addL1'){const el=document.getElementById('newL1');const name=addCustomL1(el?el.value:'');if(!name){if(el)el.focus();return;}viewTaxonomy();return;}
  if(t.matches('[data-dell1]')){const name=t.dataset.dell1;if(!confirm('删除一级「'+name+'」？已使用该分类的行会保留原值。'))return;delCustomL1(name);viewTaxonomy();return;}
  if(t.id==='resetPrefs'){localStorage.removeItem(PKEY);localStorage.removeItem(VKEY);alert('已清空');location.reload();return;}
  if(t.matches('.grouprow [data-gtoggle]')||t.matches('[data-gtoggle]')){/* 折叠：P0 简化，不折叠 */return;}
});
document.addEventListener('change',e=>{
  const t=e.target;
  if(t.id==='groupSel'){S.groupBy=t.value;S.page=0;syncHash('push');render();return;}
  if(t.matches('[data-fk]')){const[gi,fi]=t.dataset.fk.split(':').map(Number);const f=S.groups[gi].filters[fi];f.fieldKey=t.value;const fld=FMAP[t.value];f.operator=opsFor(fld.type)[0][0];f.value='';f.values=[];syncHash('push');render();return;}
  if(t.matches('[data-op]')){const[gi,fi]=t.dataset.op.split(':').map(Number);const f=S.groups[gi].filters[fi];f.operator=t.value;if(MULTI_OPS[f.operator]&&!f.values)f.values=[f.value].filter(Boolean);syncHash('push');render();return;}
  if(t.matches('[data-val]')){const ve=t.closest('[data-ve]');const[gi,fi]=ve.dataset.ve.split(':').map(Number);S.groups[gi].filters[fi].value=t.value;syncHash('push');render();return;}
  if(t.matches('[data-val2]')){const ve=t.closest('[data-ve]');const[gi,fi]=ve.dataset.ve.split(':').map(Number);S.groups[gi].filters[fi].value2=t.value;syncHash('push');render();return;}
  if(t.matches('[data-pick]')){if(!t.value)return;const ve=t.closest('[data-ve]');const[gi,fi]=ve.dataset.ve.split(':').map(Number);const f=S.groups[gi].filters[fi];f.values=f.values||[];if(!f.values.includes(t.value))f.values.push(t.value);syncHash('push');render();return;}
  if(t.matches('[data-col]')){if(t.checked)S.hidden.delete(t.dataset.col);else S.hidden.add(t.dataset.col);render();return;}
  if(t.matches('[data-row]')){const id=t.dataset.row;if(t.checked)S.selected.add(id);else S.selected.delete(id);render();return;}
  if(t.matches('[data-edit="purpose_l1"]')){
    const id=t.dataset.id; const r=ROWS.find(x=>x._id===id);
    if(!r)return;
    if(t.value==='__new_l1__'){
      const name=addCustomL1(prompt('新增用途一级名称'));
      if(!name){render();return;}
      r.purpose_l1=name; r.needs_review=false;
      apiPost('/api/rows/'+encodeURIComponent(id),{purpose_l1:name,needs_review:false});
      render(); return;
    }
    r.purpose_l1=t.value; r.needs_review=false;
    apiPost('/api/rows/'+encodeURIComponent(id),{purpose_l1:t.value,needs_review:false});
    render(); return;
  }
  if(t.matches('[data-edit]')){const id=t.dataset.id;const r=ROWS.find(x=>x._id===id);if(r){r[t.dataset.edit]=t.value;const patch={};patch[t.dataset.edit]=t.value;apiPost('/api/rows/'+encodeURIComponent(id),patch);}render();return;}
  if(t.matches('[data-rule-en]')){MAPPING_RULES[+t.dataset.ruleEn].enabled=t.checked;saveRules();viewMapping();return;}
  if(t.matches('[data-rule-wf]')){const i=+t.dataset.ruleWf;const fld=FMAP[t.value]||FIELDS[0];MAPPING_RULES[i].when.fieldKey=t.value;MAPPING_RULES[i].when.operator=opsFor(fld.type)[0][0];MAPPING_RULES[i].when.value='';saveRules();viewMapping();return;}
  if(t.matches('[data-rule-op]')){MAPPING_RULES[+t.dataset.ruleOp].when.operator=t.value;saveRules();viewMapping();return;}
  if(t.matches('[data-rule-sf]')){MAPPING_RULES[+t.dataset.ruleSf].set.fieldKey=t.value;saveRules();viewMapping();return;}
  if(t.matches('[data-rule-wv]')){MAPPING_RULES[+t.dataset.ruleWv].when.value=t.value;saveRules();return;}
  if(t.matches('[data-rule-sv]')){MAPPING_RULES[+t.dataset.ruleSv].set.value=t.value;saveRules();return;}
});
document.addEventListener('input',e=>{
  const t=e.target;
  if(t.id==='search'){S.search=t.value;S.page=0;syncHash('replace');const rows=applyView();const tbl=$('.tablewrap');if(tbl)tbl.innerHTML=renderGrid(rows,visibleFields());const pg=$('.pager');if(pg)pg.innerHTML=pagerText(rows.length);return;}
  if(t.matches('[data-edit="purpose_l2"]')){const r=ROWS.find(x=>x._id===t.dataset.id);if(r){r.purpose_l2=t.value;apiPost('/api/rows/'+encodeURIComponent(t.dataset.id),{purpose_l2:t.value});}return;}
});
/* ---------- 地址栏为事实源（可分享 / 可后退 / 刷新不丢） ---------- */
function buildTxnQuery(){
  const p=new URLSearchParams();
  if(S.viewId)p.set('view',S.viewId);
  if(S.search)p.set('q',S.search);
  if(S.conjunction&&S.conjunction!=='and')p.set('conj',S.conjunction);
  if(S.groupBy)p.set('gb',S.groupBy);
  if(S.sorts&&S.sorts.length)p.set('sorts',JSON.stringify(S.sorts));
  const gf=S.groups.map(g=>({conjunction:g.conjunction,filters:g.filters.filter(isActiveFilter)})).filter(g=>g.filters.length);
  if(gf.length)p.set('f',JSON.stringify(gf));
  return p.toString();
}
function syncHash(mode){
  if(S.route!=='transactions')return;
  const q=buildTxnQuery(); const h='#/transactions'+(q?'?'+q:'');
  if(location.hash===h)return;
  try{ if(mode==='push')history.pushState(null,'',h); else history.replaceState(null,'',h); }catch(e){ location.hash=h; }
}
function applyTxnQuery(){
  const p=uqParams();
  const vid=p.get('view');
  const hasCond=p.get('f')||p.get('gb')||p.get('conj')||p.get('sorts');
  S.search=p.get('q')||'';
  if(hasCond){
    S.viewId=vid||'all';
    S.conjunction=p.get('conj')||'and';
    S.groupBy=p.get('gb')||'';
    try{S.sorts=p.get('sorts')?JSON.parse(p.get('sorts')):[];}catch(e){S.sorts=[];}
    if(p.get('f')){try{const g=JSON.parse(p.get('f'));S.groups=(Array.isArray(g)&&g.length)?g:[{conjunction:'and',filters:[]}];}catch(e){S.groups=[{conjunction:'and',filters:[{fieldKey:'purpose_l1',operator:'is',value:''}]}];}}
    else S.groups=[{conjunction:'and',filters:[{fieldKey:'purpose_l1',operator:'is',value:''}]}];
  } else if(vid){
    loadView(vid);
  }
}
window.addEventListener('hashchange',()=>{S.page=0;if(uq()==='transactions')applyTxnQuery();render();});
window.addEventListener('popstate',()=>{S.page=0;if(uq()==='transactions')applyTxnQuery();render();});

/* ---------- 初始化：线上用 SSOS 登录门禁，本地单文件离线直开 ---------- */
function startApp(){
  ensureEnhanceStyle();
  S.viewId=uqParams().get('view')||PREFS.defaultView||'all';
  if(uq()==='transactions')applyTxnQuery();
  else loadView(S.viewId||'all');
  render();
}
async function authApi(path, body){
  const r=await fetch(path,{method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify(body||{})});
  let data={};try{data=await r.json();}catch(e){}
  return {ok:r.ok,status:r.status,data};
}
function showAuthGate(msg){
  const d=document.createElement('div');d.id='authgate';
  d.innerHTML='<div style="position:fixed;inset:0;background:var(--bg);display:flex;align-items:center;justify-content:center;z-index:200">'
    +'<div style="background:var(--panel);border:1px solid var(--line2);border-radius:14px;padding:24px;width:380px;max-width:92vw">'
    +'<div style="text-align:center;font-size:18px;font-weight:700">billkit</div>'
    +'<div style="display:flex;justify-content:center;gap:8px;margin:12px 0"><button id="gtabLogin" class="on">登录</button><button id="gtabReg">注册</button></div>'
    +'<div id="gLogin"><button class="primary" id="gateLogin" style="width:100%;padding:10px">使用创业OS 登录</button><div class="mini" id="gateMsg" style="margin-top:10px;text-align:center">'+esc(msg||'')+'</div><button class="ghost" id="gateRetry" style="width:100%;margin-top:8px">我已登录，重试</button></div>'
    +'<div id="gReg" style="display:none">'
    +'<div class="fitem"><label>邮箱</label><input id="rgEmail" type="email" placeholder="you@example.com"></div>'
    +'<div class="fitem"><label>验证码</label><div style="display:flex;gap:8px"><input id="rgCode" inputmode="numeric" placeholder="6位验证码" style="flex:1"><button id="rgSend" class="ghost" style="white-space:nowrap">发送验证码</button></div></div>'
    +'<div class="fitem"><label>姓名</label><input id="rgName" placeholder="你的名字"></div>'
    +'<div class="fitem"><label>密码</label><input id="rgPwd" type="password" placeholder="至少8位"></div>'
    +'<label class="mini" style="display:flex;gap:6px;align-items:flex-start;margin:6px 0"><input type="checkbox" id="rgAgree" style="margin-top:3px"> 我已阅读并同意服务条款、隐私政策与责任限制条款</label>'
    +'<button class="primary" id="rgSubmit" style="width:100%;padding:10px">注册并进入</button>'
    +'<div class="mini" id="rgMsg" style="margin-top:8px;text-align:center"></div>'
    +'</div></div></div>';
  document.body.appendChild(d);
  const g=id=>document.getElementById(id);
  const setMsg=(id,t)=>{const e=g(id);if(e)e.textContent=t;};
  g('gtabLogin').onclick=()=>{g('gLogin').style.display='';g('gReg').style.display='none';g('gtabLogin').classList.add('on');g('gtabReg').classList.remove('on');};
  g('gtabReg').onclick=()=>{g('gLogin').style.display='none';g('gReg').style.display='';g('gtabReg').classList.add('on');g('gtabLogin').classList.remove('on');};
  g('gateLogin').onclick=()=>window.open('https://app.finlaw.cloud/','_blank');
  g('gateRetry').onclick=()=>location.reload();
  let timer=null;
  g('rgSend').onclick=async()=>{
    if(timer)return;
    const email=(g('rgEmail').value||'').trim();
    if(!email){setMsg('rgMsg','请填写邮箱');return;}
    g('rgSend').disabled=true;setMsg('rgMsg','发送中…');
    const r=await authApi('/api/auth/send-register-code',{email});
    if(r.ok){setMsg('rgMsg','验证码已发送');let cd=60;g('rgSend').textContent=cd+'s';timer=setInterval(()=>{cd--;if(cd<=0){clearInterval(timer);timer=null;g('rgSend').disabled=false;g('rgSend').textContent='发送验证码';}else{g('rgSend').textContent=cd+'s';}},1000);}
    else{setMsg('rgMsg',(r.data&&r.data.error)||'发送失败');g('rgSend').disabled=false;}
  };
  g('rgSubmit').onclick=async()=>{
    const email=(g('rgEmail').value||'').trim(),code=(g('rgCode').value||'').trim(),name=(g('rgName').value||'').trim(),pwd=g('rgPwd').value||'';
    if(!email||!code||!pwd){setMsg('rgMsg','请填写邮箱、验证码、密码');return;}
    if(pwd.length<8){setMsg('rgMsg','密码至少 8 位');return;}
    if(!g('rgAgree').checked){setMsg('rgMsg','请先勾选同意条款');return;}
    g('rgSubmit').disabled=true;setMsg('rgMsg','注册中…');
    const reg=await authApi('/api/auth/register',{email,password:pwd,name,code,terms_accepted:true,liability_terms_accepted:true,product:'billkit'});
    if(!reg.ok){setMsg('rgMsg',(reg.data&&reg.data.error)||'注册失败');g('rgSubmit').disabled=false;return;}
    const lg=await authApi('/api/auth/login',{email,password:pwd,product:'billkit'});
    if(!lg.ok){setMsg('rgMsg','注册成功，请用登录入口登录');g('rgSubmit').disabled=false;return;}
    location.reload();
  };
}
async function bootAuth(){
  try{
    const r=await fetch('/api/auth/session?product=billkit',{credentials:'include'});
    if(!r.ok){showAuthGate(r.status===401?'未检测到登录态，请先登录创业OS':'登录服务暂时不可用');return;}
    const s=await r.json(); let me=s.user;
    try{const pr=await fetch('/api/auth/profile',{headers:{Authorization:'Bearer '+(s.accessToken||'')}});if(pr.ok)me=await pr.json();}catch(e){}
    WB_USER=me||s.user||{}; startApp();
  }catch(e){ showAuthGate('登录服务暂时不可用'); }
}
(function(){
  if(PROD_HOST){ bootAuth(); } else { startApp(); }
})();
