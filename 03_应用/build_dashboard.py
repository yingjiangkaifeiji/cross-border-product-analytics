# -*- coding: utf-8 -*-
"""
题目G —— 单文件选品看板生成器（离线可用，无外部依赖）
作者：毕鑫宇（学号：202471002）
生成：选品看板.html（v2 主版本，含版本切换）与 选品看板_v1.html
四类筛选联动：平台 / 品类 / 时间(月份起止) / 生命周期；6 图 + 1 明细表，纯原生 SVG。
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]  # 本文件位于 03_应用/，上一级即仓库根
MID = ROOT / "02_分析" / "中间结果"
OUT = Path(__file__).resolve().parent
lc = pd.read_csv(MID / "lifecycle_stage.csv", encoding="utf-8-sig")
stage_map = lc.set_index("product_id")["stage"].to_dict()

PLATFORMS = ["Amazon-US", "Shopee-SG", "TikTokShop-UK"]
STAGES = ["导入期", "成长期", "成熟期", "衰退期"]
COLORS_P = ["#4472C4", "#70AD47", "#ED7D31"]
COLORS_S = ["#A5A5A5", "#ED7D31", "#4472C4", "#C0504D"]


def payload(mpp_file, enriched_file):
    mpp = pd.read_csv(MID / mpp_file, encoding="utf-8-sig")
    enr = pd.read_csv(MID / enriched_file, encoding="utf-8-sig")
    prod = pd.read_csv(ROOT / "01_数据" / "清洗后数据" / "products_clean.csv", encoding="utf-8-sig")
    mpp = mpp.merge(prod[["product_id", "category"]], on="product_id", how="left")
    months = sorted(enr["ym"].unique().tolist())
    cats = sorted(enr["category"].unique().tolist())
    mpp["stage"] = mpp["product_id"].map(stage_map).fillna("成熟期")
    rows = []
    for _, r in mpp.iterrows():
        rows.append([
            months.index(r["ym"]), PLATFORMS.index(r["platform"]), r["product_id"],
            cats.index(r["category"]), int(r["units"]), round(r["gmv_cny"], 2),
            round(r["ad_cny"], 2), round(r["cogs_cny"], 2), round(r["return_units"], 2),
            round(r["return_cny"], 2), round(r["gross_profit_cny"], 2),
            STAGES.index(r["stage"])])
    return {"months": months, "categories": cats, "rows": rows}


data = {"v1": payload("monthly_product_platform_v1.csv", "sales_enriched.csv"),
        "v2": payload("monthly_product_platform_v2.csv", "sales_enriched_v2.csv")}

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>跨境电商选品与商品生命周期分析助手 · 毕鑫宇 202471002</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Microsoft YaHei","SimHei",sans-serif;background:#f3f5fa;color:#222;padding:18px}
h1{font-size:21px;color:#1f3864;margin-bottom:4px}
.sub{color:#666;font-size:12px;margin-bottom:14px}
.bar{background:#fff;border-radius:10px;padding:14px 16px;display:flex;flex-wrap:wrap;gap:14px;
     align-items:flex-end;box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:14px}
.fg{display:flex;flex-direction:column;gap:5px}
.fg label{font-size:12px;color:#555}
select,button{padding:7px 10px;border:1px solid #c8cfdd;border-radius:7px;font-size:13px;background:#fff;cursor:pointer}
button.primary{background:#4472C4;color:#fff;border-color:#4472C4}
.vt{display:flex;gap:0}
.vt button{border-radius:0}
.vt button:first-child{border-radius:7px 0 0 7px}
.vt button:last-child{border-radius:0 7px 7px 0}
.vt button.on{background:#1f3864;color:#fff;border-color:#1f3864}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:14px}
.kpi{background:#fff;border-radius:10px;padding:13px;box-shadow:0 1px 4px rgba(0,0,0,.08)}
.kpi .n{font-size:19px;font-weight:700;color:#1f3864;margin-top:4px}
.kpi .l{font-size:12px;color:#777}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px}
.card{background:#fff;border-radius:10px;padding:13px 15px;box-shadow:0 1px 4px rgba(0,0,0,.08)}
.card h3{font-size:14px;color:#1f3864;margin-bottom:6px}
.note{font-size:11px;color:#888;margin-top:5px}
svg{width:100%;height:auto;display:block}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{border-bottom:1px solid #e6e9f0;padding:7px 8px;text-align:right;white-space:nowrap}
th{background:#eef2fb;color:#333;position:sticky;top:0}
td:first-child,th:first-child,td:nth-child(2),td:nth-child(3),td:nth-child(4),td:nth-child(5){text-align:left}
.tblwrap{max-height:430px;overflow:auto}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:11px;color:#555;margin-top:4px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px}
</style>
</head>
<body>
<h1>跨境电商选品与商品生命周期分析助手</h1>
<div class="sub">澜途出海 · 24级电商（商务智能方向）班 · 毕鑫宇 学号202471002 · 金额口径：下单日汇率折算人民币（CNY）</div>

<div class="bar">
 <div class="fg"><label>数据版本</label><div class="vt">
   <button id="btV1" onclick="setVersion('v1')">v1 基线(至2026-11)</button>
   <button id="btV2" class="on" onclick="setVersion('v2')">v2 变更后(至2027-02)</button></div></div>
 <div class="fg"><label>平台</label><select id="fP"></select></div>
 <div class="fg"><label>品类</label><select id="fC"></select></div>
 <div class="fg"><label>生命周期阶段</label><select id="fS"></select></div>
 <div class="fg"><label>起始月份</label><select id="fM0"></select></div>
 <div class="fg"><label>截止月份</label><select id="fM1"></select></div>
 <div class="fg"><label>&nbsp;</label><button class="primary" onclick="resetF()">重置筛选</button></div>
</div>

<div class="kpis" id="kpis"></div>

<div class="grid">
 <div class="card"><h3>图1 三平台 GMV 对比（万元）</h3><svg id="c1" viewBox="0 0 560 320"></svg></div>
 <div class="card"><h3>图2 月度 GMV 趋势（万元）</h3><svg id="c2" viewBox="0 0 560 320"></svg>
   <div class="legend" id="lg2"></div></div>
 <div class="card"><h3>图3 商品生命周期阶段分布（按商品数）</h3><svg id="c3" viewBox="0 0 560 320"></svg>
   <div class="legend" id="lg3"></div></div>
 <div class="card"><h3>图4 平台退款率与广告占比对比（%）</h3><svg id="c4" viewBox="0 0 560 320"></svg></div>
 <div class="card"><h3>图5 各品类 GMV 对比（万元）</h3><svg id="c5" viewBox="0 0 560 320"></svg></div>
 <div class="card"><h3>图6 商品净 GMV Top10（万元）</h3><svg id="c6" viewBox="0 0 560 320"></svg></div>
</div>

<div class="card"><h3>明细表（平台 × 商品 × 月份，单位：人民币元）</h3><div class="tblwrap">
 <table id="dt"><thead><tr><th>月份</th><th>平台</th><th>商品</th><th>品类</th><th>阶段</th>
 <th>销量(件)</th><th>GMV</th><th>净GMV</th><th>退款率</th><th>广告占比</th><th>毛利率</th></tr></thead>
 <tbody id="dtb"></tbody></table></div>
 <div class="note" id="tbn"></div></div>

<script>
const DATA = __DATA__;
const PLATFORMS=["Amazon-US","Shopee-SG","TikTokShop-UK"];
const STAGES=["导入期","成长期","成熟期","衰退期"];
const CP=["#4472C4","#70AD47","#ED7D31"];
const CS=["#A5A5A5","#ED7D31","#4472C4","#C0504D"];
let version="v2", F={p:-1,c:-1,s:-1,m0:0,m1:0};

const SVGNS="http://www.w3.org/2000/svg";
function E(t,a,p){const e=document.createElementNS(SVGNS,t);for(const k in a)e.setAttribute(k,a[k]);
 if(p)p.appendChild(e);return e;}
function txt(p,x,y,s,sz,col,anchor){const e=E("text",{x,y,"font-size":sz||11,fill:col||"#444",
 "text-anchor":anchor||"middle"},p);e.textContent=s;return e;}
function money(v){return Math.round(v).toLocaleString("zh-CN");}
function pct(v){v=isFinite(v)?v*100:0;return v.toFixed(2)+"%";}
function clearSvg(id){const n=document.getElementById(id);while(n.firstChild)n.removeChild(n.firstChild);return n;}

function initSelects(){
 const d=DATA[version];
 const fill=(id,arr,all)=>{const x=document.getElementById(id);x.innerHTML="";
  const o=document.createElement("option");o.value=-1;o.textContent=all;x.appendChild(o);
  arr.forEach((v,i)=>{const q=document.createElement("option");q.value=i;q.textContent=v;x.appendChild(q);});};
 fill("fP",PLATFORMS,"全部平台");fill("fC",d.categories,"全部品类");fill("fS",STAGES,"全部阶段");
 const m0=document.getElementById("fM0"),m1=document.getElementById("fM1");
 m0.innerHTML="";m1.innerHTML="";
 d.months.forEach((m,i)=>{m0.appendChild(new Option(m,i));m1.appendChild(new Option(m,i));});
 F={p:-1,c:-1,s:-1,m0:0,m1:d.months.length-1};bindSelects();
}
function bindSelects(){
 fP.value=F.p;fC.value=F.c;fS.value=F.s;fM0.value=F.m0;fM1.value=F.m1;
}
function readFilters(){
 F={p:+fP.value,c:+fC.value,s:+fS.value,m0:+fM0.value,m1:+fM1.value};
 if(F.m1<F.m0){const t=F.m0;F.m0=F.m1;F.m1=t;bindSelects();}
}
function resetF(){initSelects();render();}
function setVersion(v){version=v;
 document.getElementById("btV1").classList.toggle("on",v==="v1");
 document.getElementById("btV2").classList.toggle("on",v==="v2");initSelects();render();}

function filtered(){
 // row:[mi,p,pid,ci,units,gmv,ad,cogs,ru,rc,gp,si]
 return DATA[version].rows.filter(r=>(F.p<0||r[1]===F.p)&&(F.c<0||r[3]===F.c)
  &&(F.s<0||r[11]===F.s)&&r[0]>=F.m0&&r[0]<=F.m1);
}
function agg(rows,keyIdx){
 const m=new Map();rows.forEach(r=>{const k=r[keyIdx];const g=m.get(k)||{u:0,g:0,a:0,ru:0,rc:0,gp:0};
  g.u+=r[4];g.g+=r[5];g.a+=r[6];g.ru+=r[8];g.rc+=r[9];g.gp+=r[10];m.set(k,g);});return m;
}

function render(){
 readFilters();
 const d=DATA[version],rows=filtered();
 const T=rows.reduce((o,r)=>({u:o.u+r[4],g:o.g+r[5],a:o.a+r[6],ru:o.ru+r[8],rc:o.rc+r[9],gp:o.gp+r[10]}),
  {u:0,g:0,a:0,ru:0,rc:0,gp:0});
 const net=T.g-T.rc;
 const kd=[["销量(件)",money(T.u)],["GMV(元)",money(T.g)],["净GMV(元)",money(net)],
  ["退款率",pct(T.u?T.ru/T.u:0)],["广告占比",pct(T.g?T.a/T.g:0)],
  ["毛利率",pct(net?T.gp/net:0)]];
 document.getElementById("kpis").innerHTML=kd.map(k=>
  `<div class="kpi"><div class="l">${k[0]}</div><div class="n">${k[1]}</div></div>`).join("");

 drawPlatform(rows);drawTrend(rows);drawStage(rows);drawRate(rows);drawCat(rows);drawTop(rows);drawTable(rows,d);
}

// 通用坐标
function axes(svg,W,H,pad){
 E("line",{x1:pad.l,y1:H-pad.b,x2:W-pad.r,y2:H-pad.b,stroke:"#999"},svg);
 E("line",{x1:pad.l,y1:pad.t,x2:pad.l,y2:H-pad.b,stroke:"#999"},svg);
}
function niceMax(v){if(v<=0)return 1;const p=Math.pow(10,Math.floor(Math.log10(v)));
 const n=v/p;const z=n<=1?1:n<=2?2:n<=5?5:10;return z*p;}

function drawPlatform(rows){
 const svg=clearSvg("c1"),W=560,H=320,pad={l:58,r:14,t:18,b:46};
 const m=agg(rows,1);const data=PLATFORMS.map((p,i)=>({i,v:(m.get(i)?.g||0)/10000}));
 const mx=niceMax(Math.max(...data.map(d=>d.v),0.1));
 axes(svg,W,H,pad);
 for(let k=0;k<=4;k++){const y=H-pad.b-(H-pad.t-pad.b)*k/4;
  E("line",{x1:pad.l,y1:y,x2:W-pad.r,y2:y,stroke:"#eee"},svg);
  txt(svg,pad.l-6,y,(mx*k/4).toFixed(mx<10?1:0),10,"#888","end");}
 const bw=46,slot=(W-pad.l-pad.r)/3;
 data.forEach((d,k)=>{const x=pad.l+slot*k+slot/2;const h=(H-pad.t-pad.b)*d.v/mx;
  E("rect",{x:x-bw/2,y:H-pad.b-h,width:bw,height:h,fill:CP[k],rx:3},svg);
  txt(svg,x,H-pad.b-h-6,d.v.toFixed(1),11,"#333");
  txt(svg,x,H-pad.b+16,PLATFORMS[k],11,"#333");});
 txt(svg,12,(pad.t+H-pad.b)/2,"万元",10,"#888");
}

function drawTrend(rows){
 const svg=clearSvg("c2"),W=560,H=320,pad={l:52,r:14,t:16,b:52};
 const months=DATA[version].months;
 const series=PLATFORMS.map((p,i)=>({i,v:months.map(()=>0)}));
 const tot=months.map(()=>0);
 rows.forEach(r=>{series[r[1]].v[r[0]]+=r[5]/10000;tot[r[0]]+=r[5]/10000;});
 const mx=niceMax(Math.max(...tot,0.1));
 axes(svg,W,H,pad);
 for(let k=0;k<=4;k++){const y=H-pad.b-(H-pad.t-pad.b)*k/4;
  E("line",{x1:pad.l,y1:y,x2:W-pad.r,y2:y,stroke:"#eee"},svg);
  txt(svg,pad.l-6,y,(mx*k/4).toFixed(mx<10?1:0),10,"#888","end");}
 const x=i=>pad.l+(W-pad.l-pad.r)*(months.length===1?0.5:i/(months.length-1));
 const y=v=>H-pad.b-(H-pad.t-pad.b)*v/mx;
 const showAll=F.p<0;
 const set=showAll?series:[{i:F.p,v:series[F.p].v}];
 set.forEach(s=>{let d="";s.v.forEach((v,i)=>{d+=(i?"L":"M")+x(i)+","+y(v);});
  E("path",{d,fill:"none",stroke:CP[s.i],"stroke-width":1.8},svg);
  s.v.forEach((v,i)=>E("circle",{cx:x(i),cy:y(v),r:2.6,fill:CP[s.i]},svg));});
 months.forEach((m,i)=>{if(i%2===0||months.length<=10)txt(svg,x(i),H-pad.b+15,m.slice(2),9.5,"#777");});
 document.getElementById("lg2").innerHTML=(showAll?PLATFORMS:[PLATFORMS[F.p]]).map((p,i)=>
  `<span><span class="dot" style="background:${CP[showAll?i:F.p]}"></span>${p}</span>`).join("");
}

function drawStage(rows){
 const svg=clearSvg("c3"),W=560,H=320;
 const uniq=new Map();
 rows.forEach(r=>{uniq.set(r[2],r[11]);});
 const cnt=[0,0,0,0];uniq.forEach(v=>cnt[v]++);
 const cx=180,cy=150,r=95,total=cnt.reduce((a,b)=>a+b,0)||1;
 let off=0;
 cnt.forEach((v,i)=>{const frac=v/total;
  E("circle",{cx,cy,r,fill:"none",stroke:CS[i],"stroke-width":34,
   "stroke-dasharray":`${2*Math.PI*r*frac} ${2*Math.PI*r}`,
   transform:`rotate(-90 ${cx} ${cy})`,"stroke-dashoffset":-2*Math.PI*r*off},svg);
  off+=frac;});
 E("text",{x:cx,y:cy-4,"text-anchor":"middle","font-size":22,fill:"#1f3864",
  id:"dnum"},svg).textContent=total;
 txt(svg,cx,cy+16,"商品数",12,"#777");
 let ly=70;
 cnt.forEach((v,i)=>{E("rect",{x:330,y:ly-10,width:12,height:12,fill:CS[i],rx:2},svg);
  txt(svg,348,ly,`${STAGES[i]} ${v}个 (${(v/total*100).toFixed(1)}%)`,12,"#444","start");ly+=34;});
}

function drawRate(rows){
 const svg=clearSvg("c4"),W=560,H=320,pad={l:52,r:14,t:18,b:46};
 const m=agg(rows,1);
 const data=PLATFORMS.map((p,i)=>{const g=m.get(i);
  return{i,rr:g&&g.u?g.ru/g.u*100:0,ar:g&&g.g?g.a/g.g*100:0};});
 const mx=niceMax(Math.max(...data.flatMap(d=>[d.rr,d.ar]),1));
 axes(svg,W,H,pad);
 for(let k=0;k<=4;k++){const y=H-pad.b-(H-pad.t-pad.b)*k/4;
  E("line",{x1:pad.l,y1:y,x2:W-pad.r,y2:y,stroke:"#eee"},svg);
  txt(svg,pad.l-6,y,(mx*k/4).toFixed(1),10,"#888","end");}
 const slot=(W-pad.l-pad.r)/3,bw=26;
 data.forEach((d,k)=>{const x=pad.l+slot*k+slot/2;
  const h1=(H-pad.t-pad.b)*d.rr/mx,h2=(H-pad.t-pad.b)*d.ar/mx;
  E("rect",{x:x-bw-2,y:H-pad.b-h1,width:bw,height:h1,fill:"#4472C4",rx:3},svg);
  E("rect",{x:x+2,y:H-pad.b-h2,width:bw,height:h2,fill:"#ED7D31",rx:3},svg);
  txt(svg,x-bw/2-2,H-pad.b-h1-5,d.rr.toFixed(2),9.5,"#333");
  txt(svg,x+bw/2+2,H-pad.b-h2-5,d.ar.toFixed(2),9.5,"#333");
  txt(svg,x,H-pad.b+16,PLATFORMS[k],10.5,"#333");});
 txt(svg,12,(pad.t+H-pad.b)/2,"%",10,"#888");
}

function drawCat(rows){
 const svg=clearSvg("c5"),W=560,H=320,pad={l:52,r:14,t:18,b:58};
 const cats=DATA[version].categories;
 const m=agg(rows,3);
 const data=cats.map((c,i)=>({c,v:(m.get(i)?.g||0)/10000}));
 const mx=niceMax(Math.max(...data.map(d=>d.v),0.1));
 axes(svg,W,H,pad);
 for(let k=0;k<=4;k++){const y=H-pad.b-(H-pad.t-pad.b)*k/4;
  E("line",{x1:pad.l,y1:y,x2:W-pad.r,y2:y,stroke:"#eee"},svg);
  txt(svg,pad.l-6,y,(mx*k/4).toFixed(mx<10?1:0),10,"#888","end");}
 const bw=44,slot=(W-pad.l-pad.r)/cats.length;
 data.forEach((d,k)=>{const x=pad.l+slot*k+slot/2;const h=(H-pad.t-pad.b)*d.v/mx;
  E("rect",{x:x-bw/2,y:H-pad.b-h,width:bw,height:h,fill:"#70AD47",rx:3},svg);
  txt(svg,x,H-pad.b-h-6,d.v.toFixed(1),11,"#333");
  txt(svg,x,H-pad.b+15,d.c,10.5,"#333");});
}

function drawTop(rows){
 const svg=clearSvg("c6"),W=560,H=320,pad={l:96,r:40,t:12,b:30};
 const m=new Map();
 rows.forEach(r=>{const g=m.get(r[2])||0;m.set(r[2],g+r[5]-r[9]);});
 const top=[...m.entries()].sort((a,b)=>b[1]-a[1]).slice(0,10).reverse();
 const mx=niceMax((top[top.length-1]?.[1]||1)/10000);
 axes(svg,W,H,pad);
 const bh=18,gap=(H-pad.t-pad.b)/10;
 top.forEach((d,k)=>{const y=pad.t+gap*k+3;const v=d[1]/10000;const w=(W-pad.l-pad.r)*v/mx;
  E("rect",{x:pad.l,y,width:w,height:bh,fill:"#4472C4",rx:3},svg);
  txt(svg,pad.l-6,y+13,d[0],11,"#333","end");
  txt(svg,pad.l+w+5,y+13,v.toFixed(1),10,"#333","start");});
}

function drawTable(rows,d){
 const tb=document.getElementById("dtb");
 const view=rows.slice(0,400);
 tb.innerHTML=view.map(r=>{const net=r[5]-r[9];
  return `<tr><td>${d.months[r[0]]}</td><td>${PLATFORMS[r[1]]}</td><td>${r[2]}</td>
  <td>${d.categories[r[3]]}</td><td>${STAGES[r[11]]}</td><td>${r[4]}</td>
  <td>${money(r[5])}</td><td>${money(net)}</td>
  <td>${r[4]?(r[8]/r[4]*100).toFixed(2)+"%":"0.00%"}</td>
  <td>${r[5]?(r[6]/r[5]*100).toFixed(2)+"%":"0.00%"}</td>
  <td>${net?(r[10]/net*100).toFixed(2)+"%":"0.00%"}</td></tr>`;}).join("");
 document.getElementById("tbn").textContent=`共 ${rows.length} 条明细，当前展示前 ${view.length} 条；`+
  "所有数字与上方 KPI、图表同源，可逐行对账。";
}

["fP","fC","fS","fM0","fM1"].forEach(id=>document.getElementById(id).addEventListener("change",render));
initSelects();render();
</script>
</body></html>
"""

html = HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False))
(OUT / "选品看板.html").write_text(html, encoding="utf-8")
# v1-only 单文件：默认版本切到 v1
html_v1 = html.replace('let version="v2"', 'let version="v1"')
(OUT / "选品看板_v1.html").write_text(html_v1, encoding="utf-8")
print("看板已生成：", OUT / "选品看板.html", "|", (OUT / "选品看板.html").stat().st_size // 1024, "KB")
