"""Self-contained HTML for the public paper/live performance page.

No external script, font or stylesheet is loaded: the page embeds its own data
and draws its charts as inline SVG, so it works from a static host and from a
file on disk.
"""

PAGE_TITLE = "모의매매 성과"

_TEMPLATE = r"""<!doctype html>
<html lang="ko" data-up="kr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="TradingAgents 모의매매 계좌의 평가금액, 수익률, 종목별 손익, 지수 비교와 체결 내역">
<style>
:root{
  color-scheme: light;
  --bg:#f6f7f9; --surface:#ffffff; --surface-2:#f0f2f5; --line:#e3e6eb; --grid:#eceff3;
  --text:#191919; --text-2:#5b6068; --text-3:#7a8089;
  --up:#d93a3b; --down:#1f6fd0; --flat:#7a8089;
  --s-account:#6a4ce2; --s-kospi:#f47230; --s-spx:#00a07f; --s-nasdaq:#c98a00;
  --focus:#6a4ce2; --shadow:0 1px 2px rgba(20,24,31,.06);
}
html[data-up="us"]{ --up:#0f8a2a; --down:#d93a3b; }
@media (prefers-color-scheme: dark){
  :root:where(:not([data-theme="light"])){
    color-scheme: dark;
    --bg:#101215; --surface:#191919; --surface-2:#222428; --line:#2d3036; --grid:#25282d;
    --text:#efefef; --text-2:#a6abb3; --text-3:#8a9099;
    --up:#eb6263; --down:#4a9bf0; --flat:#8a9099;
    --s-account:#9887ef; --s-kospi:#e76624; --s-spx:#00a888; --s-nasdaq:#d28e05;
    --focus:#9887ef; --shadow:none;
  }
  html[data-up="us"]:where(:not([data-theme="light"])){ --up:#0aac23; --down:#eb6263; }
}
:root[data-theme="dark"]{
  color-scheme: dark;
  --bg:#101215; --surface:#191919; --surface-2:#222428; --line:#2d3036; --grid:#25282d;
  --text:#efefef; --text-2:#a6abb3; --text-3:#8a9099;
  --up:#eb6263; --down:#4a9bf0; --flat:#8a9099;
  --s-account:#9887ef; --s-kospi:#e76624; --s-spx:#00a888; --s-nasdaq:#d28e05;
  --focus:#9887ef; --shadow:none;
}
:root[data-theme="dark"][data-up="us"]{ --up:#0aac23; --down:#eb6263; }
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);
  font:15px/1.5 -apple-system,BlinkMacSystemFont,"Pretendard","Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;
  font-variant-numeric:tabular-nums}
.wrap{max-width:1180px;margin:0 auto;padding:16px}
header.top{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:flex-end;justify-content:space-between;margin:8px 0 14px}
h1{font-size:1.45rem;margin:0;letter-spacing:-.01em}
.sub{color:var(--text-2);font-size:.85rem}
.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button,select{font:inherit;color:var(--text);background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:6px 10px;cursor:pointer}
button:focus-visible,select:focus-visible,summary:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.seg{display:inline-flex;flex-wrap:wrap;max-width:100%;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--surface)}
.seg button{border:0;border-radius:0;background:transparent;padding:7px 14px;word-break:keep-all}
.seg button[aria-pressed="true"]{background:var(--text);color:var(--bg)}
.tabs{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px;box-shadow:var(--shadow);margin:0 0 14px}
.card h2{font-size:1.02rem;margin:0 0 4px}
.card .hint{color:var(--text-2);font-size:.82rem;margin:0 0 10px}
.banner{border:1px solid var(--line);background:var(--surface-2);border-radius:12px;padding:10px 14px;margin:0 0 14px;font-size:.85rem;color:var(--text-2)}
.banner b{color:var(--text)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.kpi .l{font-size:.78rem;color:var(--text-2)}
.kpi .v{font-size:1.25rem;font-weight:700;margin-top:2px;white-space:nowrap}
.kpi .s{font-size:.8rem;color:var(--text-2);margin-top:2px}
.kpi.hero{grid-column:span 2}
.kpi.hero .v{font-size:1.75rem}
.up{color:var(--up)} .down{color:var(--down)} .flat{color:var(--text-2)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:820px){.grid2{grid-template-columns:1fr}.kpi.hero{grid-column:span 1}}
.chart{position:relative;width:100%}
.chart svg{display:block;width:100%;height:auto;overflow:visible}
.axis text{fill:var(--text-3);font-size:11px}
.axis line,.gridline{stroke:var(--grid)}
.zero{stroke:var(--text-3);stroke-dasharray:3 3;opacity:.7}
.tip{position:absolute;pointer-events:none;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:8px 10px;font-size:.8rem;box-shadow:0 4px 14px rgba(0,0,0,.18);min-width:150px;z-index:3;display:none}
.tip .t{color:var(--text-2);margin-bottom:4px}
.tip .r{display:flex;justify-content:space-between;gap:14px}
.tip .sw{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
.legend{display:flex;flex-wrap:wrap;gap:6px 14px;margin:6px 0 2px;font-size:.82rem}
.legend label{display:inline-flex;align-items:center;gap:6px;cursor:pointer;color:var(--text)}
.legend .sw{width:14px;height:3px;border-radius:2px;display:inline-block}
.legend .v{color:var(--text-2)}
table{width:100%;border-collapse:collapse;font-size:.85rem}
th,td{padding:8px 8px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left}
th{color:var(--text-2);font-weight:600;font-size:.78rem;background:var(--surface-2);position:sticky;top:0}
.tw{overflow-x:auto;max-height:520px;border:1px solid var(--line);border-radius:10px}
.tw table{border-collapse:separate;border-spacing:0}
td.l,th.l{text-align:left}
.nm small{color:var(--text-3);margin-left:4px}
.tag{display:inline-block;font-size:.72rem;border:1px solid var(--line);border-radius:999px;padding:1px 8px;color:var(--text-2)}
.tag.buy{color:var(--up);border-color:var(--up)} .tag.sell{color:var(--down);border-color:var(--down)}
.bar{height:8px;border-radius:4px;background:var(--surface-2);position:relative;min-width:90px}
.bar i{position:absolute;top:0;bottom:0;border-radius:4px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:8px 18px}
.stats div{display:flex;justify-content:space-between;gap:8px;border-bottom:1px dashed var(--line);padding:5px 0;font-size:.86rem}
.stats span:first-child{color:var(--text-2)}
.empty{color:var(--text-2);padding:22px 8px;text-align:center}
details summary{cursor:pointer;color:var(--text-2);font-size:.82rem;margin-top:8px}
footer{color:var(--text-3);font-size:.78rem;margin:20px 0 40px}
.sr{position:absolute;left:-9999px}
.alloc{display:flex;height:22px;border-radius:6px;overflow:hidden;gap:2px;margin:6px 0 8px}
.alloc i{display:block;min-width:2px}
.mini{font-size:.78rem;color:var(--text-2)}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <div>
    <h1>__TITLE__</h1>
    <div class="sub" id="asof"></div>
  </div>
  <div class="tools">
    <button id="upToggle" type="button" aria-pressed="false" title="상승·하락 색상 규칙 전환"></button>
  </div>
</header>
<noscript><div class="banner">이 페이지는 JavaScript가 필요합니다. 같은 자료를 <a href="performance.json">performance.json</a>에서 받을 수 있습니다.</div></noscript>
<div class="tabs" id="kindTabs"></div>
<div class="tabs" id="acctTabs"></div>
<div id="app"></div>
<footer>
  자료: <a href="performance.json">performance.json</a> · 스키마 <span id="schema"></span>.
  모의 계좌는 실제 주문이 아니며, 계좌번호·인증정보는 게시하지 않습니다. 투자 권유가 아닙니다.
</footer>
</div>
<script id="payload" type="application/json">__DATA__</script>
<script>
(function(){
"use strict";
var DATA = JSON.parse(document.getElementById("payload").textContent);
var $ = function(s,el){return (el||document).querySelector(s)};
function h(tag, attrs, kids){
  var e = document.createElement(tag);
  if (attrs) Object.keys(attrs).forEach(function(k){
    if (k==="class") e.className = attrs[k];
    else if (k==="html") e.innerHTML = attrs[k];
    else if (k==="text") e.textContent = attrs[k];
    else e.setAttribute(k, attrs[k]);
  });
  (kids||[]).forEach(function(c){ if (c!=null) e.appendChild(typeof c==="string"?document.createTextNode(c):c); });
  return e;
}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}

/* ---------- formatting ---------- */
var KST = "Asia/Seoul";
var dtf = new Intl.DateTimeFormat("ko-KR",{timeZone:KST,month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit",hour12:false});
var df = new Intl.DateTimeFormat("ko-KR",{timeZone:KST,month:"numeric",day:"numeric"});
var dfull = new Intl.DateTimeFormat("ko-KR",{timeZone:KST,year:"numeric",month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit",hour12:false});
function fmtNum(n,d){ if(n==null||!isFinite(n)) return "–"; return Number(n).toLocaleString("ko-KR",{minimumFractionDigits:d||0,maximumFractionDigits:d||0}); }
function money(n,cur,d){
  if(n==null||!isFinite(n)) return "–";
  if(cur==="USD") return (n<0?"-":"")+"$"+fmtNum(Math.abs(n), d==null?2:d);
  return fmtNum(n, d==null?0:d)+"원";
}
function signed(n,cur){ if(n==null||!isFinite(n)) return "–"; return (n>0?"+":n<0?"−":"")+money(Math.abs(n),cur); }
function pct(n,d){ if(n==null||!isFinite(n)) return "–"; d=d==null?2:d; return (n>0?"+":n<0?"−":"")+Math.abs(n).toFixed(d)+"%"; }
function cls(n){ return n>0?"up":n<0?"down":"flat"; }
function arrow(n){ return n>0?"▲ ":n<0?"▼ ":""; }
function tstr(iso){ return dtf.format(new Date(iso)); }
function dstr(iso){ return df.format(new Date(iso)); }
function compactMoney(n,cur){
  var a=Math.abs(n), s=n<0?"-":"";
  if(cur==="USD") return s+"$"+(a>=1000?(a/1000).toFixed(1)+"k":a.toFixed(0));
  if(a>=1e8) return s+(a/1e8).toFixed(2)+"억";
  if(a>=1e4) return s+Math.round(a/1e4).toLocaleString("ko-KR")+"만";
  return s+Math.round(a).toLocaleString("ko-KR");
}
function css(name){ return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }

function nameHtml(x){ var base=String(x.ticker).split('.')[0]; return esc(x.name)+(x.name!==x.ticker&&x.name!==base?'<small>'+esc(x.ticker)+'</small>':''); }
/* ---------- state ---------- */
var accounts = DATA.accounts || [];
var state = { kind: null, id: null, mode: "return", hidden: {}, fillSide: "ALL", fillLimit: 30 };
try { var saved = localStorage.getItem("paper-up"); if (saved==="us"||saved==="kr") document.documentElement.setAttribute("data-up", saved); } catch(e){}
function kinds(){ var k=[]; accounts.forEach(function(a){ if(k.indexOf(a.kind)<0) k.push(a.kind); }); if(k.indexOf("paper")<0) k.unshift("paper"); if(k.indexOf("live")<0) k.push("live"); return k; }
var KIND_LABEL = {paper:"모의매매", live:"실계좌"};
function accountsOf(kind){ return accounts.filter(function(a){return a.kind===kind;}); }
function current(){ return accounts.filter(function(a){return a.id===state.id;})[0]; }
(function init(){
  var first = accounts.filter(function(a){return a.kind==="paper";});
  state.kind = "paper";
  state.id = first.length ? first[0].id : null;
  var hash = location.hash.replace("#","");
  var hit = accounts.filter(function(a){return a.id===hash;})[0];
  if (hit){ state.kind=hit.kind; state.id=hit.id; }
})();

function setupUp(){
  var b = $("#upToggle");
  function label(){ var us = document.documentElement.getAttribute("data-up")==="us";
    b.textContent = us ? "상승 초록 · 하락 빨강" : "상승 빨강 · 하락 파랑"; b.setAttribute("aria-pressed", us?"true":"false"); }
  label();
  b.addEventListener("click", function(){
    var us = document.documentElement.getAttribute("data-up")==="us";
    var next = us ? "kr" : "us";
    document.documentElement.setAttribute("data-up", next);
    try{ localStorage.setItem("paper-up", next);}catch(e){}
    label(); render();
  });
}

/* ---------- tabs ---------- */
function renderTabs(){
  var kt = $("#kindTabs"); kt.innerHTML="";
  var seg = h("div",{class:"seg",role:"group","aria-label":"계좌 종류"});
  kinds().forEach(function(k){
    var b = h("button",{type:"button","aria-pressed":String(state.kind===k),text:KIND_LABEL[k]});
    b.onclick=function(){ state.kind=k; var list=accountsOf(k); state.id=list.length?list[0].id:null; state.hidden={}; render(); };
    seg.appendChild(b);
  });
  kt.appendChild(seg);
  var at = $("#acctTabs"); at.innerHTML="";
  var list = accountsOf(state.kind);
  if (list.length>1){
    var s2 = h("div",{class:"seg",role:"group","aria-label":"계좌 선택"});
    list.forEach(function(a){
      var b = h("button",{type:"button","aria-pressed":String(state.id===a.id),text:a.label});
      b.onclick=function(){ state.id=a.id; state.hidden={}; location.hash=a.id; render(); };
      s2.appendChild(b);
    });
    at.appendChild(s2);
  }
}

/* ---------- generic line chart ---------- */
function niceTicks(lo,hi,n){
  if(lo===hi){ lo-=1; hi+=1; }
  var span=hi-lo, step=Math.pow(10,Math.floor(Math.log10(span/n))), err=span/n/step;
  step *= err>=7.5?10:err>=3.5?5:err>=1.5?2:1;
  var a=Math.floor(lo/step)*step, out=[];
  for(var v=a; v<=hi+step*0.5; v+=step) out.push(+v.toFixed(10));
  return out;
}
function dayTicks(t0,t1){
  var out=[], d=new Date(t0), span=(t1-t0)/864e5;
  var parts = new Intl.DateTimeFormat("en-CA",{timeZone:KST,year:"numeric",month:"2-digit",day:"2-digit"}).format(d);
  var mid = new Date(parts+"T00:00:00+09:00").getTime()+864e5;
  var stepDays = span<=8?1:span<=20?2:span<=45?7:span<=120?14:30;
  for(var t=mid; t<=t1; t+=864e5*stepDays) out.push(t);
  return out;
}
function lineChart(host, o){
  /* o: series[{id,label,color,pts:[[ms,y]],area?,dash?,width?}], fmt(y), t0,t1, zero, height, tipFmt */
  host.innerHTML="";
  var W = Math.max(280, host.clientWidth||600), H = o.height||280;
  var m = {l: 58, r: 14, t: 10, b: 24}, iw=W-m.l-m.r, ih=H-m.t-m.b;
  var vis = o.series.filter(function(s){return !state.hidden[s.id] && s.pts.length;});
  if(!vis.length){ host.appendChild(h("div",{class:"empty",text:"표시할 자료가 없습니다."})); return; }
  var ys=[]; vis.forEach(function(s){ s.pts.forEach(function(p){ ys.push(p[1]); }); });
  if(o.zero) ys.push(0);
  var lo=Math.min.apply(null,ys), hi=Math.max.apply(null,ys);
  if(o.floor!=null) lo=Math.min(lo,o.floor);
  var pad=(hi-lo)*0.08||1; lo-=o.noPadLow?0:pad; hi+=o.noPadHigh?0:pad;
  var ticks=niceTicks(lo,hi,4); lo=Math.min(lo,ticks[0]); hi=Math.max(hi,ticks[ticks.length-1]);
  var t0=o.t0, t1=o.t1>o.t0?o.t1:o.t0+36e5;
  function X(t){return m.l+(t-t0)/(t1-t0)*iw;}
  function Y(v){return m.t+(hi-v)/(hi-lo)*ih;}
  var NS="http://www.w3.org/2000/svg";
  var svg=document.createElementNS(NS,"svg"); svg.setAttribute("viewBox","0 0 "+W+" "+H); svg.setAttribute("role","img");
  svg.setAttribute("aria-label",o.aria||"차트"); svg.setAttribute("width",W); svg.setAttribute("height",H);
  var g="";
  ticks.forEach(function(v){ if(v<lo-1e-9||v>hi+1e-9) return; g+='<line class="gridline" x1="'+m.l+'" x2="'+(W-m.r)+'" y1="'+Y(v)+'" y2="'+Y(v)+'"/><text class="axis" x="'+(m.l-8)+'" y="'+(Y(v)+4)+'" text-anchor="end" style="fill:var(--text-3);font-size:11px">'+esc(o.fmt(v, ticks.length>1?ticks[1]-ticks[0]:1))+'</text>'; });
  dayTicks(t0,t1).forEach(function(t){ g+='<text x="'+X(t)+'" y="'+(H-6)+'" text-anchor="middle" style="fill:var(--text-3);font-size:11px">'+esc(df.format(new Date(t)))+'</text>'; });
  if(o.zero && 0>=lo && 0<=hi) g+='<line class="zero" x1="'+m.l+'" x2="'+(W-m.r)+'" y1="'+Y(0)+'" y2="'+Y(0)+'"/>';
  vis.forEach(function(s){
    var pts=s.pts.filter(function(p){return p[0]>=t0-1 && p[0]<=t1+1;});
    if(!pts.length) return;
    var d=pts.map(function(p,i){return (i?"L":"M")+X(p[0]).toFixed(1)+" "+Y(p[1]).toFixed(1);}).join("");
    if(s.area){
      var base=Y(Math.min(Math.max(0,lo),hi));
      g+='<path d="'+d+"L"+X(pts[pts.length-1][0]).toFixed(1)+" "+base+"L"+X(pts[0][0]).toFixed(1)+" "+base+'Z" fill="'+s.color+'" opacity="0.16"/>';
    }
    g+='<path d="'+d+'" fill="none" stroke="'+s.color+'" stroke-width="'+(s.width||2)+'" stroke-linejoin="round" stroke-linecap="round"'+(s.dash?' stroke-dasharray="'+s.dash+'"':"")+'/>';
    var last=pts[pts.length-1];
    g+='<circle cx="'+X(last[0])+'" cy="'+Y(last[1])+'" r="3.5" fill="'+s.color+'" stroke="var(--surface)" stroke-width="2"/>';
    if(pts.length<=40 && !s.noDots) pts.forEach(function(p){ g+='<circle cx="'+X(p[0])+'" cy="'+Y(p[1])+'" r="2.2" fill="'+s.color+'" opacity="0.65"/>'; });
  });
  g+='<line id="xh" y1="'+m.t+'" y2="'+(H-m.b)+'" stroke="var(--text-3)" stroke-dasharray="3 3" style="display:none"/>';
  g+='<rect x="'+m.l+'" y="'+m.t+'" width="'+iw+'" height="'+ih+'" fill="transparent" id="hit"/>';
  svg.innerHTML=g; host.appendChild(svg);
  var tip=h("div",{class:"tip"}); host.appendChild(tip);
  var hit=svg.querySelector("#hit"), xh=svg.querySelector("#xh");
  function at(s,t){ var r=null; for(var i=0;i<s.pts.length;i++){ if(s.pts[i][0]<=t) r=s.pts[i]; else break; } return r; }
  function move(ev){
    var r=svg.getBoundingClientRect(); var px=(ev.clientX-r.left)*(W/r.width);
    var t=t0+(px-m.l)/iw*(t1-t0); t=Math.max(t0,Math.min(t1,t));
    var all=[]; vis.forEach(function(s){ s.pts.forEach(function(p){all.push(p[0]);}); });
    var near=all.reduce(function(a,b){return Math.abs(b-t)<Math.abs(a-t)?b:a;}, all[0]);
    xh.setAttribute("x1",X(near)); xh.setAttribute("x2",X(near)); xh.style.display="";
    var rows="";
    vis.forEach(function(s){ var p=at(s,near); if(p) rows+='<div class="r"><span><i class="sw" style="background:'+s.color+'"></i>'+esc(s.label)+'</span><b>'+esc((o.tipFmt||o.fmt)(p[1]))+'</b></div>'; });
    tip.innerHTML='<div class="t">'+esc(dfull.format(new Date(near)))+'</div>'+rows; tip.style.display="block";
    var left=X(near)*(r.width/W)+12; if(left>r.width-180) left=X(near)*(r.width/W)-direction(tip)-12;
    tip.style.left=Math.max(4,left)+"px"; tip.style.top="8px";
  }
  function direction(el){ return el.offsetWidth||170; }
  hit.addEventListener("pointermove",move); hit.addEventListener("pointerdown",move);
  hit.addEventListener("pointerleave",function(){tip.style.display="none"; xh.style.display="none";});
}

/* ---------- sections ---------- */
function kpi(label,value,sub,klass,hero){
  return h("div",{class:"kpi"+(hero?" hero":"")},[h("div",{class:"l",text:label}),h("div",{class:"v "+(klass||""),text:value}),sub?h("div",{class:"s",html:sub}):null]);
}
function renderKpis(a){
  var s=a.summary, c=a.currency, st=a.stats||{};
  var box=h("div",{class:"kpis"});
  box.appendChild(kpi("총 평가금액", money(s.nav,c), "시작 "+money(s.initial_capital,c), "", true));
  box.appendChild(kpi("총 손익", signed(s.pnl,c), '<span class="'+cls(s.pnl)+'">'+arrow(s.pnl)+pct(s.return_pct)+'</span> · 시작 대비', cls(s.pnl), true));
  box.appendChild(kpi("실현 손익", signed(s.realized_pnl,c), "청산한 거래 "+(st.closed_trades||0)+"건", cls(s.realized_pnl)));
  box.appendChild(kpi("평가 손익", signed(s.unrealized_pnl,c), "보유 "+s.open_positions+"종목", cls(s.unrealized_pnl)));
  box.appendChild(kpi("현금", money(s.cash,c), "비중 "+fmtNum(s.cash_ratio_pct,1)+"%"));
  box.appendChild(kpi("최대 낙폭", pct(s.max_drawdown_pct), "고점 대비", s.max_drawdown_pct<0?"down":"flat"));
  if (st && st.closed_trades) box.appendChild(kpi("승률", fmtNum(st.win_rate_pct,1)+"%", st.wins+"승 "+st.losses+"패"));
  else box.appendChild(kpi("승률", "–", "청산한 거래가 아직 없습니다"));
  return box;
}
function seriesFor(a){
  var out=[];
  var base=a.summary.initial_capital;
  out.push({id:"account",label:"내 계좌",color:"var(--s-account)",width:2.4,
    pts:a.curve.map(function(p){return [Date.parse(p.t), state.mode==="return"?p.return_pct:p.nav];})});
  if(state.mode==="return"){
    var colors={KOSPI:"var(--s-kospi)",SPX:"var(--s-spx)",NASDAQ:"var(--s-nasdaq)"};
    (a.comparison||[]).forEach(function(b){
      var pts=[[Date.parse(a.started_at),0]];
      b.series.forEach(function(p){ pts.push([Date.parse(p.t), (p.close/b.base_close-1)*100]); });
      out.push({id:b.id,label:b.label,color:colors[b.id]||"var(--text-3)",pts:pts,dash:"5 3",width:1.8,noDots:true});
    });
  }
  return out;
}
function renderEquity(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"자산 추이와 지수 비교"}));
  card.appendChild(h("p",{class:"hint",text:"계좌 시작 시점을 0%로 맞춰 같은 기간의 지수와 비교합니다. 선 위에 마우스를 올리거나 터치하면 값이 보입니다."}));
  var tools=h("div",{class:"tools"});
  var seg=h("div",{class:"seg",role:"group","aria-label":"표시 단위"});
  [["return","수익률"],["value","평가금액"]].forEach(function(x){
    var b=h("button",{type:"button","aria-pressed":String(state.mode===x[0]),text:x[1]});
    b.onclick=function(){state.mode=x[0];render();}; seg.appendChild(b);
  });
  tools.appendChild(seg); card.appendChild(tools);
  var ser=seriesFor(a);
  var legend=h("div",{class:"legend"});
  ser.forEach(function(s){
    var last=s.pts[s.pts.length-1]; var v=last?(state.mode==="return"?pct(last[1]):money(last[1],a.currency)):"–";
    var id="lg-"+s.id; var cb=h("input",{type:"checkbox",id:id}); cb.checked=!state.hidden[s.id];
    cb.onchange=function(){ state.hidden[s.id]=!cb.checked; draw(); };
    var lab=h("label",{for:id},[cb,h("i",{class:"sw",style:"background:"+s.color}),h("span",{text:s.label}),h("span",{class:"v",text:v})]);
    legend.appendChild(lab);
  });
  card.appendChild(legend);
  var host=h("div",{class:"chart"}); card.appendChild(host);
  var t0=Date.parse(a.curve[0].t), t1=Date.parse(a.curve[a.curve.length-1].t);
  function draw(){
    var ser2=seriesFor(a);
    lineChart(host,{series:ser2,t0:t0,t1:t1,zero:state.mode==="return",aria:"자산 추이",
      fmt:function(v,st){return state.mode==="return"?pct(v,st<0.1?2:1):compactMoney(v,a.currency);},
      tipFmt:function(v){return state.mode==="return"?pct(v,2):money(v,a.currency);}});
  }
  card.appendChild(host); draw(); host._draw=draw; chartRedraw.push(draw);
  if(!(a.comparison||[]).length) card.appendChild(h("p",{class:"mini",text:"지수 자료를 불러오지 못해 비교선 없이 표시합니다."}));
  var det=h("details"); det.appendChild(h("summary",{text:"표로 보기"}));
  var tb='<div class="tw"><table><thead><tr><th>시각(KST)</th><th>평가금액</th><th>현금</th><th>수익률</th></tr></thead><tbody>';
  a.curve.slice().reverse().forEach(function(p){ tb+='<tr><td>'+esc(dfull.format(new Date(p.t)))+'</td><td>'+money(p.nav,a.currency)+'</td><td>'+money(p.cash,a.currency)+'</td><td class="'+cls(p.return_pct)+'">'+pct(p.return_pct)+'</td></tr>'; });
  det.appendChild(h("div",{html:tb+'</tbody></table></div>'})); card.appendChild(det);
  return card;
}
function renderCompare(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"주요 지수와 비교"}));
  card.appendChild(h("p",{class:"hint",text:"초과수익 = 내 계좌 수익률 − 지수 수익률. 지수는 계좌 시작 직전 종가에서 최신 값까지입니다."}));
  if(!(a.comparison||[]).length){ card.appendChild(h("div",{class:"empty",text:"지수 자료를 아직 받지 못했습니다."})); return card; }
  var t='<div class="tw"><table><thead><tr><th>비교 대상</th><th>기준일</th><th>수익률</th><th>초과수익</th></tr></thead><tbody>';
  t+='<tr><td><b>내 계좌</b></td><td>'+esc(dstr(a.started_at))+'</td><td class="'+cls(a.summary.return_pct)+'">'+pct(a.summary.return_pct)+'</td><td>–</td></tr>';
  a.comparison.forEach(function(b){
    t+='<tr><td>'+esc(b.label)+(b.stale?' <span class="tag">지연 자료</span>':"")+'</td><td>'+esc(b.base_date.slice(5).replace("-","/"))+' 종가</td><td class="'+cls(b.return_pct)+'">'+pct(b.return_pct)+'</td><td class="'+cls(b.excess_pct)+'">'+arrow(b.excess_pct)+pct(b.excess_pct)+'</td></tr>';
  });
  card.appendChild(h("div",{html:t+'</tbody></table></div>'}));
  return card;
}
function renderDrawdown(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"낙폭 (고점 대비 하락률)"}));
  card.appendChild(h("p",{class:"hint",text:"최대 낙폭 "+pct(a.summary.max_drawdown_pct)+" · 0%에 가까울수록 고점에 있다는 뜻입니다."}));
  var host=h("div",{class:"chart"}); card.appendChild(host);
  var t0=Date.parse(a.drawdown[0].t), t1=Date.parse(a.drawdown[a.drawdown.length-1].t);
  function draw(){ lineChart(host,{series:[{id:"dd",label:"낙폭",color:"var(--down)",area:true,pts:a.drawdown.map(function(p){return [Date.parse(p.t),p.dd_pct];})}],
    t0:t0,t1:t1,zero:true,height:190,noPadHigh:true,aria:"낙폭",fmt:function(v,st){return pct(v,st<0.1?2:1);},tipFmt:function(v){return pct(v,2);}}); }
  draw(); chartRedraw.push(draw);
  return card;
}
function renderHoldings(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"보유 종목 (종목별 금액·손익)"}));
  if(!a.holdings.length){ card.appendChild(h("div",{class:"empty",text:"현재 보유한 종목이 없습니다."})); return card; }
  card.appendChild(h("p",{class:"hint",text:"비중은 총 평가금액 대비입니다. 손절·목표 막대는 손절가에서 목표가 사이 현재가의 위치입니다."}));
  var palette=["var(--s-account)","var(--s-kospi)","var(--s-spx)","var(--s-nasdaq)","#ee7fac","#008a17","#6a4ce2","#ec4647"];
  var alloc=h("div",{class:"alloc",role:"img","aria-label":"종목별 비중"});
  a.holdings.forEach(function(x,i){ alloc.appendChild(h("i",{title:x.name+" "+x.weight_pct+"%",style:"width:"+Math.max(x.weight_pct,0.4)+"%;background:"+palette[i%palette.length]})); });
  var cashw=Math.max(0,a.summary.cash_ratio_pct); alloc.appendChild(h("i",{title:"현금 "+cashw+"%",style:"flex:1;background:var(--surface-2)"}));
  card.appendChild(alloc);
  var t='<div class="tw"><table><thead><tr><th>종목</th><th>수량</th><th>평균단가</th><th>현재가</th><th>평가금액</th><th>손익</th><th>수익률</th><th>비중</th><th>손절·목표</th></tr></thead><tbody>';
  a.holdings.forEach(function(x,i){
    var pos="";
    if(x.stop_loss!=null&&x.target_price!=null&&x.target_price>x.stop_loss){
      var r=Math.max(0,Math.min(1,(x.price-x.stop_loss)/(x.target_price-x.stop_loss)));
      pos='<div class="bar" title="손절 '+esc(money(x.stop_loss,a.currency,2))+' · 목표 '+esc(money(x.target_price,a.currency,2))+'"><i style="left:0;width:'+(r*100)+'%;background:var(--text-3);opacity:.45"></i><i style="left:calc('+(r*100)+'% - 2px);width:4px;background:var(--text)"></i></div>';
    }
    t+='<tr><td class="l nm"><i class="sw" style="display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:'+palette[i%palette.length]+'"></i>'+nameHtml(x)+(x.runner?' <span class="tag">주도주</span>':"")+'</td>'
      +'<td>'+fmtNum(x.quantity)+'</td><td>'+money(x.avg_price,a.currency,a.currency==="USD"?2:0)+'</td><td>'+money(x.price,a.currency,a.currency==="USD"?2:0)+'</td><td>'+money(x.market_value,a.currency)+'</td>'
      +'<td class="'+cls(x.pnl)+'">'+signed(x.pnl,a.currency)+'</td><td class="'+cls(x.return_pct)+'">'+arrow(x.return_pct)+pct(x.return_pct)+'</td><td>'+fmtNum(x.weight_pct,1)+'%</td><td>'+pos+'</td></tr>';
  });
  card.appendChild(h("div",{html:t+'</tbody></table></div>'}));
  return card;
}
function renderPnlBars(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"종목별 누적 손익"}));
  card.appendChild(h("p",{class:"hint",text:"청산 손익(실현)과 보유 평가 손익을 합친 값입니다."}));
  var rows=a.by_ticker.slice();
  if(!rows.length){ card.appendChild(h("div",{class:"empty",text:"아직 거래가 없습니다."})); return card; }
  var max=Math.max.apply(null,rows.map(function(r){return Math.abs(r.total_pnl);}))||1;
  var box=h("div");
  rows.forEach(function(r){
    var w=Math.abs(r.total_pnl)/max*50;
    var row=h("div",{style:"display:grid;grid-template-columns:minmax(80px,1.1fr) 3fr minmax(84px,1fr);gap:8px;align-items:center;margin:5px 0;font-size:.84rem"});
    row.appendChild(h("div",{text:r.name,title:r.ticker,style:"overflow:hidden;text-overflow:ellipsis;white-space:nowrap"}));
    var track=h("div",{style:"position:relative;height:14px"});
    track.appendChild(h("i",{style:"position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--line)"}));
    track.appendChild(h("i",{style:"position:absolute;top:2px;bottom:2px;border-radius:3px;background:var(--"+(r.total_pnl>=0?"up":"down")+");"+(r.total_pnl>=0?"left:50%;":"right:50%;")+"width:"+w+"%"}));
    row.appendChild(track);
    row.appendChild(h("div",{class:cls(r.total_pnl),style:"text-align:right",text:signed(r.total_pnl,a.currency)}));
    box.appendChild(row);
  });
  card.appendChild(box); return card;
}
function renderStats(a){
  var st=a.stats, card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"거래 성과 지표"}));
  if(!st){ card.appendChild(h("div",{class:"empty",text:"합산 계좌는 종목·거래 지표를 제공하지 않습니다. 시장별 계좌를 선택하세요."})); return card; }
  var c=a.currency;
  function row(l,v,k){ return '<div><span>'+esc(l)+'</span><b class="'+(k||"")+'">'+v+'</b></div>'; }
  function na(v,f){ return v==null?"–":f(v); }
  var nd="데이터 부족";
  var html=
   row("청산 거래",st.closed_trades+"건")+
   row("승률",na(st.win_rate_pct,function(v){return fmtNum(v,1)+"% ("+st.wins+"승 "+st.losses+"패)";}))+
   row("평균 수익",na(st.avg_win_pct,function(v){return pct(v);}),"up")+
   row("평균 손실",na(st.avg_loss_pct,function(v){return pct(v);}),"down")+
   row("손익비",na(st.payoff_ratio,function(v){return v.toFixed(2);}))+
   row("프로핏 팩터",na(st.profit_factor,function(v){return v.toFixed(2);}))+
   row("거래당 기대수익",na(st.expectancy_pct,function(v){return pct(v);}))+
   row("평균 보유일",na(st.avg_holding_days,function(v){return v+"일";}))+
   row("누적 수수료·세금",money(st.total_fees,c,c==="USD"?2:0))+
   row("최고 거래",st.best_trade?esc(st.best_trade.name)+" "+pct(st.best_trade.return_pct):"–")+
   row("최악 거래",st.worst_trade?esc(st.worst_trade.name)+" "+pct(st.worst_trade.return_pct):"–")+
   row("최대 연승 / 연패",st.max_consecutive_wins+" / "+st.max_consecutive_losses)+
   row("보유 중 수익 / 손실 종목",st.open_in_profit+" / "+st.open_in_loss)+
   row("관측 일수",st.observed_days+"일")+
   row("최고 일간 수익",st.best_day?pct(st.best_day.return_pct)+" ("+esc(st.best_day.date.slice(5))+")":"–")+
   row("최악 일간 수익",st.worst_day?pct(st.worst_day.return_pct)+" ("+esc(st.worst_day.date.slice(5))+")":"–")+
   row("연환산 변동성",st.volatility_pct==null?nd:fmtNum(st.volatility_pct,1)+"%")+
   row("샤프 비율",st.sharpe==null?nd:st.sharpe.toFixed(2));
  card.appendChild(h("div",{class:"stats",html:html}));
  card.appendChild(h("p",{class:"mini",text:"변동성과 샤프 비율은 일간 수익률이 10일 이상 쌓이면 표시됩니다."}));
  return card;
}
function renderTradeBars(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"거래별 수익률"}));
  card.appendChild(h("p",{class:"hint",text:"청산 순서대로 한 막대가 거래 한 건입니다."}));
  var trades=a.trades.slice().reverse();
  if(!trades.length){ card.appendChild(h("div",{class:"empty",text:"청산한 거래가 아직 없습니다."})); return card; }
  var W=Math.max(280,card.clientWidth||600), H=170, m={l:44,r:8,t:8,b:20};
  var max=Math.max.apply(null,trades.map(function(t){return Math.abs(t.return_pct);}))||1;
  var host=h("div",{class:"chart"}); card.appendChild(host);
  function draw(){
    var w=Math.max(280,host.clientWidth||600), iw=w-m.l-m.r, ih=H-m.t-m.b, mid=m.t+ih/2, bw=Math.min(28,iw/trades.length*0.7);
    var s='<line class="gridline" x1="'+m.l+'" x2="'+(w-m.r)+'" y1="'+mid+'" y2="'+mid+'" style="stroke:var(--text-3)"/>';
    s+='<text x="'+(m.l-6)+'" y="'+(m.t+9)+'" text-anchor="end" style="fill:var(--text-3);font-size:11px">+'+max.toFixed(1)+'%</text><text x="'+(m.l-6)+'" y="'+(H-m.b)+'" text-anchor="end" style="fill:var(--text-3);font-size:11px">−'+max.toFixed(1)+'%</text>';
    trades.forEach(function(t,i){
      var cx=m.l+iw*(i+0.5)/trades.length, hh=Math.abs(t.return_pct)/max*(ih/2);
      s+='<rect x="'+(cx-bw/2)+'" y="'+(t.return_pct>=0?mid-hh:mid)+'" width="'+bw+'" height="'+Math.max(hh,1)+'" rx="2" fill="var(--'+(t.return_pct>=0?"up":"down")+')"><title>'+esc(t.name+" "+pct(t.return_pct)+" · "+dstr(t.closed_at))+'</title></rect>';
    });
    host.innerHTML='<svg viewBox="0 0 '+w+' '+H+'" width="'+w+'" height="'+H+'" role="img" aria-label="거래별 수익률">'+s+'</svg>';
  }
  draw(); chartRedraw.push(draw);
  return card;
}
function renderFills(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"체결 내역"}));
  card.appendChild(h("p",{class:"hint",text:"텔레그램으로 오는 매수·매도 체결 알림과 같은 자료입니다. 최신순."}));
  if(!a.fills.length){ card.appendChild(h("div",{class:"empty",text:"체결 내역이 없습니다."})); return card; }
  var seg=h("div",{class:"seg",role:"group","aria-label":"체결 구분"});
  [["ALL","전체"],["BUY","매수"],["SELL","매도"]].forEach(function(x){
    var b=h("button",{type:"button","aria-pressed":String(state.fillSide===x[0]),text:x[1]});
    b.onclick=function(){state.fillSide=x[0];state.fillLimit=30;render();}; seg.appendChild(b);
  });
  card.appendChild(seg);
  var list=a.fills.filter(function(f){return state.fillSide==="ALL"||f.side===state.fillSide;});
  var t='<div class="tw" style="margin-top:10px"><table><thead><tr><th>시각(KST)</th><th>구분</th><th>종목</th><th>수량</th><th>체결가</th><th>체결금액</th><th>실현손익</th><th>사유</th></tr></thead><tbody>';
  list.slice(0,state.fillLimit).forEach(function(f){
    var sell=f.side==="SELL";
    t+='<tr><td class="l">'+esc(f.t?dfull.format(new Date(f.t)):"–")+'</td><td><span class="tag '+(sell?"sell":"buy")+'">'+(sell?"매도":"매수")+'</span></td><td class="l nm">'+nameHtml(f)+'</td><td>'+fmtNum(f.quantity)+'</td><td>'+money(f.price,a.currency,a.currency==="USD"?2:0)+'</td><td>'+money(f.amount,a.currency)+'</td>'
      +'<td class="'+(sell?cls(f.pnl):"")+'">'+(sell?signed(f.pnl,a.currency)+" ("+pct(f.return_pct)+")":"–")+'</td><td class="l">'+esc(f.reason||"–")+'</td></tr>';
  });
  card.appendChild(h("div",{html:t+'</tbody></table></div>'}));
  if(list.length>state.fillLimit){ var more=h("button",{type:"button",text:"더 보기 ("+(list.length-state.fillLimit)+"건 남음)",style:"margin-top:10px"}); more.onclick=function(){state.fillLimit+=50;render();}; card.appendChild(more); }
  return card;
}
function renderTrades(a){
  var card=h("section",{class:"card"});
  card.appendChild(h("h2",{text:"청산 거래 (매수→매도 한 쌍)"}));
  if(!a.trades.length){ card.appendChild(h("div",{class:"empty",text:"청산한 거래가 아직 없습니다."})); return card; }
  var t='<div class="tw"><table><thead><tr><th>종목</th><th>매수</th><th>매도</th><th>수량</th><th>손익(수수료 반영)</th><th>수익률</th><th>보유</th><th>사유</th></tr></thead><tbody>';
  a.trades.forEach(function(x){
    t+='<tr><td class="l nm">'+nameHtml(x)+'</td><td>'+money(x.buy_price,a.currency,a.currency==="USD"?2:0)+'</td><td>'+money(x.sell_price,a.currency,a.currency==="USD"?2:0)+'</td><td>'+fmtNum(x.quantity)+'</td><td class="'+cls(x.pnl)+'">'+signed(x.pnl,a.currency)+'</td><td class="'+cls(x.return_pct)+'">'+arrow(x.return_pct)+pct(x.return_pct)+'</td><td>'+x.holding_days+'일</td><td class="l">'+esc(x.exit_reason)+'</td></tr>';
  });
  card.appendChild(h("div",{html:t+'</tbody></table></div>'}));
  return card;
}
function renderLiveEmpty(){
  return h("section",{class:"card"},[
    h("h2",{text:"실계좌"}),
    h("div",{class:"empty",text:"아직 실계좌 거래가 없습니다. 실계좌 매매가 시작되면 모의매매와 같은 화면(평가금액, 손익, 지수 비교, 체결 내역)으로 이곳에 표시됩니다."})
  ]);
}
function renderFx(a){
  if(!a.fx) return null;
  return h("div",{class:"banner"},[h("b",{text:"원화 환산 합산 · "}),document.createTextNode("1달러 = "+fmtNum(a.fx.krw_per_usd,2)+"원 고정. "+a.fx.note)]);
}

var chartRedraw=[];
function render(){
  chartRedraw=[];
  renderTabs();
  var app=$("#app"); app.innerHTML="";
  $("#asof").textContent = DATA.generated_at ? "갱신 "+dfull.format(new Date(DATA.generated_at))+" KST" : "";
  $("#schema").textContent = DATA.schema||"";
  var a=current();
  if(state.kind==="live" && !accountsOf("live").length){ app.appendChild(renderLiveEmpty()); return; }
  if(!a){ app.appendChild(h("div",{class:"card"},[h("div",{class:"empty",text:"표시할 계좌가 아직 없습니다. 첫 모의 체결이 기록되면 나타납니다."})])); return; }
  var note = a.kind==="paper" ? DATA.notes.paper : "실제 계좌의 체결·잔고 기준입니다.";
  app.appendChild(h("div",{class:"banner"},[h("b",{text:a.label+" · "}),document.createTextNode(note)]));
  var fx=renderFx(a); if(fx) app.appendChild(fx);
  app.appendChild(renderKpis(a));
  app.appendChild(h("div",{style:"height:14px"}));
  app.appendChild(renderEquity(a));
  var g=h("div",{class:"grid2"}); g.appendChild(renderCompare(a)); g.appendChild(renderDrawdown(a)); app.appendChild(g);
  if(a.holdings.length||a.trades.length||a.fills.length){
    app.appendChild(renderHoldings(a));
    var g2=h("div",{class:"grid2"}); g2.appendChild(renderPnlBars(a)); g2.appendChild(renderStats(a)); app.appendChild(g2);
    app.appendChild(renderTradeBars(a));
    app.appendChild(renderFills(a));
    app.appendChild(renderTrades(a));
  } else if(a.stats){
    app.appendChild(renderStats(a));
  }
  if(a.market==="ALL") app.appendChild(h("div",{class:"banner"},[h("b",{text:"종목·체결 상세 · "}),document.createTextNode("보유 종목, 체결 내역, 청산 거래는 통화가 달라 한국·미국 계좌 탭에서 각각 확인하세요.")]));
  // charts need laid-out width: draw again after insertion
  chartRedraw.forEach(function(f){f();});
}
var rz; window.addEventListener("resize",function(){ clearTimeout(rz); rz=setTimeout(function(){chartRedraw.forEach(function(f){f();});},120); });
setupUp(); render();
})();
</script>
</body>
</html>
"""


_LANE_VIEW = """
function renderLaneComparison(app){
  var comparison=DATA.lane_comparison, primary=comparison.primary;
  var card=h("section",{class:"card","aria-labelledby":"lane-primary"},[
    h("h2",{id:"lane-primary",text:"주 가설 "+primary.id+" · "+primary.market}),
    h("p",{text:primary.status})
  ]);
  if(primary.target_sessions!=null){
    card.appendChild(h("p",{text:"거래일 "+primary.sessions+" / "+primary.target_sessions
      +" · L1 청산 "+primary.closed_trades+" / "+primary.min_closed_trades+"건"}));
  }
  if(primary.reason){
    var reasons={WINDOW_NOT_RECORDED:"검정 창 시작 전",TOO_FEW_TRADES:"청산 표본 부족",
      MISSING_NAV_OR_SESSION:"거래일 또는 순자산 누락",TOO_MANY_MISSING_SESSIONS:"실행이 빠진 거래일이 허용 한도 초과",PREREGISTRATION_CHANGED:"사전등록 변경"};
    card.appendChild(h("p",{text:reasons[primary.reason]||primary.reason}));
  }
  if(primary.edge_pp!=null){
    card.appendChild(h("p",{text:"누적 순수익률 차이 "+fmtNum(primary.edge_pp,2)+"%p · 최소 "
      +fmtNum(primary.min_edge_pp,2)+"%p"}));
    card.appendChild(h("p",{text:"부트스트랩 단측 하한 "+fmtNum(primary.lower_bound_pp,4)+"%p"}));
  }
  app.appendChild(card);
  var exploratory=h("details",{class:"card",open:""},[
    h("summary",{text:"탐색 비교"}),
    h("p",{text:"각 시장 레인의 현재 실행 구간 기준"})
  ]);
  var list=h("ul");
  comparison.exploratory.forEach(function(row){
    var value=row.value==null?"자료 부족":fmtNum(row.value,2)+row.unit;
    if(row.lower_bound_pp!=null) value+=" · 부트스트랩 단측 하한 "+fmtNum(row.lower_bound_pp,4)+"%p";
    list.appendChild(h("li",{text:row.label+" · "+value}));
  });
  exploratory.appendChild(list);
  app.appendChild(exploratory);
}
"""


def render_page(embedded_json: str, *, show_lanes: bool = False) -> str:
    template = _TEMPLATE
    if show_lanes:
        template = template.replace('if (k.indexOf("live")<0) k.push("live"); return k;',
                                    'if (k.indexOf("live")<0) k.push("live"); k.push("lanes"); return k;')
        template = template.replace('live:"실계좌"};', 'live:"실계좌", lanes:"레인 비교"};')
        template = template.replace("var chartRedraw=[];", _LANE_VIEW + "\nvar chartRedraw=[];")
        template = template.replace("  var a=current();\n", '  if(state.kind==="lanes"){ renderLaneComparison(app); return; }\n'
                                    "  var a=current();\n")
    return template.replace("__TITLE__", PAGE_TITLE).replace("__DATA__", embedded_json)
