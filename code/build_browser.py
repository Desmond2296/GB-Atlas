"""Emit a dependency-free HTML browser over the payload screens, with the payload/target
distinction made explicit on every row."""
import json

DATA = open("handoff/browser_data.json").read()

HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>CD44-locus payload screen — candidate browser</title>
<style>
 :root{--ink:#1a1a1a;--mut:#6b6b6b;--line:#dcdcdc;--accA:#1b6ca8;--acc2:#7a5195;--accB:#b2182b;--accC:#1b7837;--bg:#fbfbfa}
 *{box-sizing:border-box}
 body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
 header{padding:14px 18px 10px;border-bottom:1px solid var(--line);background:#fff}
 h1{margin:0 0 3px;font-size:16px;font-weight:600}
 .sub{color:var(--mut);font-size:11.5px;max-width:1080px}
 .warn{margin-top:7px;padding:7px 10px;border-left:3px solid #c9860a;background:#fff8ec;font-size:11.5px;max-width:1080px}
 .tabs{margin:10px 0 0;display:flex;gap:6px}
 .tab{padding:6px 13px;border:1px solid var(--line);border-bottom:none;border-radius:5px 5px 0 0;cursor:pointer;background:#f2f2f0;font-size:12px}
 .tab.on{background:#fff;font-weight:600;box-shadow:inset 0 2px 0 var(--accA)}
 .tab.on.a2{box-shadow:inset 0 2px 0 var(--acc2)}
 .tab.on.b{box-shadow:inset 0 2px 0 var(--accB)}
 .tab.on.c{box-shadow:inset 0 2px 0 var(--accC)}
 .bar{display:flex;flex-wrap:wrap;gap:9px;align-items:center;padding:10px 18px;background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}
 input[type=search],select{font:12px inherit;padding:4px 7px;border:1px solid var(--line);border-radius:4px;background:#fff}
 input[type=search]{width:210px}
 .chips{display:flex;flex-wrap:wrap;gap:5px;padding:0 18px 9px;background:#fff;border-bottom:1px solid var(--line)}
 .chip{padding:3px 9px;border:1px solid var(--line);border-radius:11px;cursor:pointer;font-size:11.5px;background:#fff;user-select:none}
 .chip.on{background:var(--accA);border-color:var(--accA);color:#fff}
 .meta{color:var(--mut);font-size:11.5px}
 .wrap{overflow:auto;max-height:calc(100vh - 275px);border-top:1px solid var(--line)}
 table{border-collapse:collapse;width:100%;background:#fff;font-variant-numeric:tabular-nums}
 th{position:sticky;top:0;background:#f7f7f5;border-bottom:1.5px solid var(--line);padding:6px 8px;text-align:right;cursor:pointer;white-space:nowrap;font-size:11px;font-weight:600}
 th.l{text-align:left}
 th span.ar{color:var(--accA);margin-left:3px}
 td{padding:4px 8px;border-bottom:1px solid #f0f0ee;text-align:right;white-space:nowrap}
 td.l{text-align:left;white-space:normal;max-width:330px}
 tr:hover{background:#f4f8fb}
 tr.pick{background:#fffbe8}
 .gene{cursor:pointer;color:var(--accA);text-decoration:underline dotted;font-weight:600}
 .bars{display:inline-flex;height:9px;width:100px;border:1px solid #e3e3e0;vertical-align:middle}
 .bars i{display:block;height:100%}
 .tag{display:inline-block;padding:1px 6px;margin:1px 2px 1px 0;border:1px solid var(--line);border-radius:9px;font-size:10px;color:var(--mut);background:#fafafa}
 .f{display:inline-block;padding:1px 7px;border-radius:9px;font-size:10.5px;color:#fff}
 .f-native{background:#1b7837} .f-ecto{background:#1b6ca8} .f-synth{background:#b2182b} .f-none{background:#9a9a9a}
 .f-cis{background:#1b6ca8} .f-trans{background:#c9860a} .f-mixed{background:#7a5195}
 .val{padding:1px 7px;border-radius:9px;font-size:10.5px;color:#fff}
 .v-STIMULATORY{background:#1b7837} .v-INHIBITORY{background:#b2182b} .v-NEUTRAL{background:#8a8a8a} .v-unclassified{background:#c9c9c9;color:#444}
 .btn{padding:4px 10px;border:1px solid var(--line);background:#fff;border-radius:4px;cursor:pointer;font:12px inherit}
 .btn:hover{background:#f2f2f0}
 #detail{position:fixed;right:0;top:0;width:400px;height:100%;background:#fff;border-left:1px solid var(--line);padding:16px 18px;overflow:auto;box-shadow:-3px 0 14px rgba(0,0,0,.07);display:none;z-index:20}
 #detail h2{margin:0 0 2px;font-size:15px}
 #detail .x{position:absolute;right:12px;top:10px;cursor:pointer;color:var(--mut);font-size:16px}
 #detail table{font-size:12px} #detail td{border-bottom:1px solid #f2f2f0;padding:3px 4px;text-align:left;white-space:normal}
 .note{color:var(--mut);font-size:11px;margin-top:12px;line-height:1.5}
 footer{padding:12px 18px 26px;color:var(--mut);font-size:11px;max-width:1000px}
</style></head><body>
<header>
 <h1>CD44-locus payload screen — candidate browser</h1>
 <div class="sub">Four ways a payload can work, kept separate because they are not interchangeable. <b>Class A</b>: a TAM
 target found by the myeloid-restriction screen — the gene named is the <i>target on the macrophage</i>, and the
 <b>payload</b> column says what you would actually knock in to act on it. <b>Class A2</b>: a native ligand the CAR-T can
 express whose receptor is present on TAM — here the gene named <i>is</i> the payload. <b>Class B</b>: a CAR-T-intrinsic
 (cis) payload. <b>Class C</b>: a receptor to install so the CAR-T can sense a ligand already abundant in the tumour.
 Scores are measured evidence only (max 13; Class B max 11) and exclude the memo's two judgement terms.</div>
 <div class="warn"><b>Correction, this version.</b> Earlier versions listed Class A targets as if the gene itself were the
 payload — TLR2 is a receptor <i>on</i> macrophages, so putting TLR2 in a T cell does nothing to them — and left
 trans-acting ligands such as CD40LG in the CAR-T-intrinsic list, where over-expression would in fact act on macrophage
 CD40 rather than on the T cell. Every row now states the payload, where it acts, and the protein format. 355 of 11,340
 Class B rows were trans-acting and are flagged; Class A rows now separate native ectodomain traps and native ligand
 agonists from the targets that need a synthetic binder.</div>
 <div class="tabs"><div class="tab on" id="tabA">Class A — TAM target</div><div class="tab a2" id="tabA2">Class A2 — native ligand payload</div><div class="tab b" id="tabB">Class B — CAR-T-intrinsic (cis)</div><div class="tab c" id="tabC">Class C — receptor to install</div></div>
</header>
<div class="bar">
 <input type="search" id="q" placeholder="gene, protein or pathway…">
 <select id="sort"></select>
 <select id="fmt" style="display:none"><option value="">payload format: any</option><option value="native receptor ectodomain">native receptor ectodomain (trap)</option><option value="native ligand over-expression">native ligand over-expression</option><option value="synthetic binder required">synthetic binder required</option><option value="none">not reachable by a payload</option></select>
 <select id="use" style="display:none"><option value="">usable as a payload: any</option><option value="yes">yes — agonist wanted</option><option value="no">no — antagonist wanted</option><option value="unclear">unclear</option><option value="artefact">database artefact</option></select>
 <select id="site" style="display:none"><option value="">site of action: any</option><option value="CIS">cis — acts on the CAR-T</option><option value="TRANS">trans — acts on another cell (misfiled)</option><option value="cis intervention">cis knockdown of a secreted product</option></select>
 <select id="val" style="display:none"><option value="">expected effect: any</option><option value="STIMULATORY">worth installing</option><option value="INHIBITORY">block instead</option><option value="NEUTRAL">neutral</option><option value="unclassified">unclassified</option></select>
 <label style="font-size:12px"><input type="checkbox" id="gates"> <span id="glab">gates passed only</span></label>
 <button class="btn" id="clear">clear filters</button>
 <button class="btn" id="csv">download this view (CSV)</button>
 <span style="flex:1"></span><span class="meta" id="count"></span>
</div>
<div class="chips" id="chips"></div>
<div class="wrap"><table id="tbl"><thead><tr id="hrow"></tr></thead><tbody id="tb"></tbody></table></div>
<footer id="foot"></footer>
<div id="detail"><span class="x" onclick="document.getElementById('detail').style.display='none'">&times;</span><div id="dbody"></div></div>
<script>
const D = """

TAIL = r"""
;
const LBL={gene:"gene (target)",name:"protein",cls_idx:"functional class",score:"score",format:"payload format",
 payload_protein:"payload you would knock in",acts_on:"acts on",intent:"intent",t1:"restriction / effect / supply",
 t2:"breadth",t3:"CAR-T induction",t4:"spatial",t5:"consistency",myeloid_GBM:"TAM% GBM",myeloid_pHGG:"TAM% pHGG",
 myeloid_NB:"TAM% NB",malig_max:"malignant% max",T_max:"T-cell% max",RI_min:"restriction index",families:"families passed",
 cart_GBM:"log2FC CAR-T GBM",cart_ped:"log2FC CAR-T paed",spatial:"spatial log2 enr",donors:"donor frac",
 topology:"topology",intent_reason:"intent rationale",payload:"payload (the gene you knock in)",receptor:"receptor on TAM",
 usable:"usable as a native payload",payload_topology:"payload topology",rec_myeloid_GBM:"receptor TAM% GBM",
 rec_myeloid_pHGG:"receptor TAM% pHGG",rec_myeloid_NB:"receptor TAM% NB",rec_malig_max:"receptor malignant% max",
 rec_T_max:"receptor T-cell% max",rec_RI_min:"receptor restriction index",rec_fams:"families with receptor",
 rec_spatial:"receptor spatial enr",rec_donors:"receptor donor frac",payload_name:"payload protein",
 receptor_name:"receptor protein",site_of_action:"site of action",intervention:"intervention",direction:"direction",
 log2fc_GBM:"log2FC GBM trial",log2fc_ped:"log2FC paed trial",padj_GBM:"padj GBM",padj_ped:"padj paed",
 pct_tumourT:"% tumour T",pct_product:"% product T",samples:"sample frac",ambient:"ambient?",gates:"gates",
 misclassified:"was misfiled",ligand:"ligand already present",valence:"expected effect",supply_GBM:"supply% GBM",
 supply_pHGG:"supply% pHGG",supply_NB:"supply% NB",fams:"families supplied",recept_product:"receptor on product%",
 recept_tumourT:"receptor on tumour T%",receptor_genes:"receptor genes",ligand_genes:"ligand genes",pathway:"pathway",
 mechanism:"mechanism",caveat:"caveat"};
const SHOW={A:["gene","format","payload_protein","acts_on","score","myeloid_GBM","myeloid_pHGG","myeloid_NB","malig_max","T_max","RI_min","families","cart_GBM","cart_ped","spatial","donors"],
 A2:["payload","receptor","usable","score","rec_myeloid_GBM","rec_myeloid_pHGG","rec_myeloid_NB","rec_malig_max","rec_T_max","rec_RI_min","rec_fams","rec_spatial","payload_topology"],
 B:["gene","site_of_action","cls_idx","score","intervention","t1","t2","t3","t5","log2fc_GBM","log2fc_ped","padj_GBM","padj_ped","pct_tumourT","pct_product","samples"],
 C:["receptor","ligand","valence","score","t1","t2","t3","t4","t5","supply_GBM","supply_pHGG","supply_NB","recept_product","recept_tumourT","pathway"]};
const KEY={A:"gene",A2:"payload",B:"gene",C:"receptor"};
const PICKS={A:"GAS6",A2:"CSF2",B:"TSC22D3",C:"IL18_receptor"};
const MAXS={A:13,A2:13,B:11,C:13};
const ACC={A:"#1b6ca8",A2:"#7a5195",B:"#b2182b",C:"#1b7837"};
let tab="A", sortKey="score", sortDesc=true, active=new Set();
const cols=t=>D["cols"+t], rows=t=>D[t], idx=(t,k)=>cols(t).indexOf(k);
function chips(){const box=document.getElementById("chips");box.innerHTML="";
 D.classes.forEach((c,i)=>{const d=document.createElement("div");d.className="chip"+(active.has(i)?" on":"");
 d.textContent=c;d.onclick=()=>{active.has(i)?active.delete(i):active.add(i);chips();draw();};box.appendChild(d);});}
function fmtClass(v){const s=String(v||"");
 if(s.indexOf("ectodomain")>=0)return "f-ecto"; if(s.indexOf("native ligand")>=0)return "f-native";
 if(s.indexOf("synthetic")>=0)return "f-synth"; return "f-none";}
function siteClass(v){const s=String(v||"");
 if(s.indexOf("TRANS")===0)return "f-trans"; if(s.indexOf("CIS")===0)return "f-cis"; return "f-mixed";}
function filtered(){const t=tab,R=rows(t),q=document.getElementById("q").value.trim().toLowerCase();
 const onlyG=document.getElementById("gates").checked;
 const fsel=document.getElementById("fmt").value,usel=document.getElementById("use").value,
       ssel=document.getElementById("site").value,vsel=document.getElementById("val").value;
 const ci=idx(t,"cls_idx");
 return R.filter(r=>{
  if(q){const hay=cols(t).map((k,i)=>(k==="cls_idx"?"":String(r[i]===null?"":r[i]))).join(" ").toLowerCase();
        if(hay.indexOf(q)<0) return false;}
  if(ci>=0 && active.size && !(r[ci]||[]).some(x=>active.has(x))) return false;
  if(t==="A"){ if(fsel && r[idx(t,"format")]!==fsel) return false; if(onlyG && r[idx(t,"families")]<3) return false; }
  if(t==="A2"){ if(usel && String(r[idx(t,"usable")]||"").indexOf(usel)!==0) return false;
                if(onlyG && r[idx(t,"rec_fams")]<3) return false; }
  if(t==="B"){ if(ssel && String(r[idx(t,"site_of_action")]||"").indexOf(ssel)!==0) return false;
               if(onlyG && !r[idx(t,"gates")]) return false; }
  if(t==="C"){ if(vsel && r[idx(t,"valence")]!==vsel) return false; if(onlyG && r[idx(t,"fams")]<3) return false; }
  return true;});}
function bar(v,max,col){const w=Math.max(0,Math.min(1,v/max))*98;return `<span class="bars"><i style="width:${w}px;background:${col}"></i></span>`;}
function draw(){const t=tab,keys=SHOW[t],si=idx(t,sortKey);
 let R=filtered().slice().sort((a,b)=>{let x=a[si],y=b[si];
  if(Array.isArray(x)){x=x.length;y=y.length;}
  if(x===null||x===undefined)x=-1e9; if(y===null||y===undefined)y=-1e9;
  if(typeof x==="string")return sortDesc?String(y).localeCompare(String(x)):String(x).localeCompare(String(y));
  return sortDesc?y-x:x-y;});
 document.getElementById("count").textContent=R.length.toLocaleString()+" of "+rows(t).length.toLocaleString()+" rows";
 const hr=document.getElementById("hrow");hr.innerHTML="";
 keys.forEach(k=>{const th=document.createElement("th");
  th.className=["gene","payload","receptor","ligand","format","payload_protein","acts_on","usable","site_of_action","cls_idx","intervention","valence","pathway","payload_topology"].indexOf(k)>=0?"l":"";
  th.innerHTML=(LBL[k]||k)+(sortKey===k?`<span class="ar">${sortDesc?"▼":"▲"}</span>`:"");
  th.onclick=()=>{if(sortKey===k)sortDesc=!sortDesc;else{sortKey=k;sortDesc=true;}draw();};hr.appendChild(th);});
 const tb=document.getElementById("tb");tb.innerHTML="";
 R.slice(0,600).forEach(r=>{const tr=document.createElement("tr");
  if(r[idx(t,KEY[t])]===PICKS[t])tr.className="pick";
  keys.forEach(k=>{const td=document.createElement("td");const v=r[idx(t,k)];
   if(k===KEY[t]){td.className="l";td.innerHTML=`<span class="gene">${v}</span>`;td.onclick=()=>detail(r);}
   else if(k==="cls_idx"){td.className="l";td.innerHTML=(v||[]).map(i=>`<span class="tag">${D.classes[i]}</span>`).join("");}
   else if(k==="score"){td.innerHTML=`${Number(v).toFixed(2)} ${bar(v,MAXS[t],ACC[t])}`;}
   else if(k==="format"){td.className="l";td.innerHTML=`<span class="f ${fmtClass(v)}">${v}</span>`;}
   else if(k==="site_of_action"){td.className="l";td.innerHTML=`<span class="f ${siteClass(v)}">${String(v).split(" —")[0]}</span>`;}
   else if(k==="valence"){td.className="l";td.innerHTML=`<span class="val v-${v}">${v==="STIMULATORY"?"install":(v==="INHIBITORY"?"block instead":v)}</span>`;}
   else if(k==="usable"){td.className="l";td.innerHTML=`<span class="f ${String(v).indexOf("yes")===0?"f-native":(String(v).indexOf("no")===0?"f-synth":"f-none")}">${String(v).split(" —")[0]}</span>`;}
   else if(["payload_protein","acts_on","intervention","pathway","receptor","ligand","payload_topology"].indexOf(k)>=0){td.className="l";td.textContent=(v===null||v===undefined||v==="")?"—":v;}
   else td.textContent=(v===null||v===undefined)?"—":v;
   tr.appendChild(td);});
  tb.appendChild(tr);});
 document.getElementById("foot").textContent=R.length>600?"Showing the top 600 rows — narrow the filters or download the CSV for the rest.":"";}
function detail(r){const t=tab,C=cols(t);
 let h=`<h2>${r[idx(t,KEY[t])]}</h2><table>`;
 C.forEach((k,i)=>{let v=r[i];
  if(k==="cls_idx")v=(v||[]).map(x=>D.classes[x]).join(", ");
  if(v===null||v===undefined||v==="")v="—";
  h+=`<tr><td style="color:#6b6b6b;width:42%">${LBL[k]||k}</td><td><b>${v}</b></td></tr>`;});
 h+="</table><div class='note'>"+({
  A:"The gene here is the TARGET on the macrophage, found by the myeloid-restriction screen. The payload column says what would actually be knocked into the CAR-T to act on it: a native receptor ectodomain used as a ligand trap, a native ligand used as an agonist, or — where neither exists — a synthetic binder, which is no longer a native protein. Intent (agonise or antagonise) is a knowledge-based call, hand-reviewed only for the pan-brain receptors.",
  A2:"Here the gene IS the payload: a native human ligand the CAR-T can secrete or display, paired with the TAM receptor it engages and that receptor's measured detection in the three tumour families. A row is only usable if agonising that receptor is what you want; where the intent is antagonism, supplying its ligand would make the macrophage worse, and the correct payload is a trap or binder instead (see Class A).",
  B:"Class B is meant to be cis — the payload acts inside or on the CAR-T itself. Rows flagged TRANS are secreted or ligand proteins whose over-expression would act on another cell; they were misfiled in earlier versions and should be read against Class A2 instead. A knockdown of a secreted gene is a cis intervention with a trans consequence and is labelled as such.",
  C:"Class C installs a receptor so the CAR-T can sense a ligand the tumour already supplies. Gate: the cognate receptor on under 20% of CAR-T product cells. Expected effect is a knowledge-based call, hand-reviewed for the shortlisted candidates only."}[t])+"</div>";
 document.getElementById("dbody").innerHTML=h;document.getElementById("detail").style.display="block";}
function csv(){const t=tab,C=cols(t),R=filtered();
 const lines=[C.join(",")].concat(R.map(r=>C.map((k,i)=>{let v=r[i];
  if(Array.isArray(v))v='"'+v.map(x=>D.classes[x]).join("; ")+'"';
  else if(typeof v==="string")v='"'+v.replace(/"/g,'""')+'"';
  else if(v===null||v===undefined)v="";return v;}).join(",")));
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([lines.join("\n")],{type:"text/csv"}));
 a.download="payload_screen_"+t+"_view.csv";a.click();}
function setTab(t){tab=t;sortKey="score";sortDesc=true;
 ["A","A2","B","C"].forEach(x=>document.getElementById("tab"+x).classList.toggle("on",t===x));
 document.getElementById("fmt").style.display=t==="A"?"inline":"none";
 document.getElementById("use").style.display=t==="A2"?"inline":"none";
 document.getElementById("site").style.display=t==="B"?"inline":"none";
 document.getElementById("val").style.display=t==="C"?"inline":"none";
 document.getElementById("chips").style.display=(t==="A"||t==="B")?"flex":"none";
 document.getElementById("glab").textContent={A:"pan-brain targets only",A2:"receptor in all 3 families",
   B:"gates passed only",C:"ligand supplied in all 3 families"}[t];
 const s=document.getElementById("sort");s.innerHTML="";
 SHOW[t].filter(k=>k!=="cls_idx").forEach(k=>{const o=document.createElement("option");o.value=k;o.textContent="sort: "+(LBL[k]||k);s.appendChild(o);});
 s.value="score";chips();draw();}
["A","A2","B","C"].forEach(x=>document.getElementById("tab"+x).onclick=()=>setTab(x));
["q"].forEach(i=>document.getElementById(i).oninput=draw);
["gates","fmt","use","site","val"].forEach(i=>document.getElementById(i).onchange=draw);
document.getElementById("sort").onchange=e=>{sortKey=e.target.value;sortDesc=true;draw();};
document.getElementById("clear").onclick=()=>{active.clear();document.getElementById("q").value="";
 ["gates"].forEach(i=>document.getElementById(i).checked=false);
 ["fmt","use","site","val"].forEach(i=>document.getElementById(i).value="");chips();draw();};
document.getElementById("csv").onclick=csv;
setTab("A");
</script></body></html>"""

open("payload_browser.html", "w").write(HEAD + DATA + TAIL)
print(round(len(HEAD + DATA + TAIL) / 1e6, 2), "MB written")
