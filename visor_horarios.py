"""Visor interactivo de horarios anuales (HTML + JavaScript, sin dependencias).

Uso desde el notebook:  mostrar_horarios(datos, guardar_en="horarios_anuales.html")
`datos` lo prepara el notebook (ver `datos_visor`): fechas, festivos, servicio mínimo por
puesto y día, y, por variante, el código diario de cada trabajador (M, T, N, V, F, C, f, l).
"""
import json
import uuid

from IPython.display import HTML, display

PLANTILLA = r"""
<div id="__ID__" style="font:13px sans-serif;max-width:1250px">
 <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin-bottom:6px">
  <label>Variante <select id="__ID__v"></select></label>
  <label>Puesto <select id="__ID__r"></select></label>
  <label>Vista <select id="__ID__m"></select></label>
  <span id="__ID__lg"></span>
 </div>
 <div style="position:relative">
  <canvas id="__ID__c" style="width:100%;border:1px solid #ccc;background:#fff"></canvas>
  <div id="__ID__t" style="position:absolute;display:none;background:#222;color:#fff;padding:3px 7px;border-radius:3px;pointer-events:none;font-size:12px;white-space:nowrap"></div>
 </div>
 <div id="__ID__d" style="margin-top:8px"></div>
</div>
<script>
(function(){
const ID="__ID__", D=__DATA__;
const $=s=>document.getElementById(ID+s);
const COL={M:"#E69F00",T:"#56B4E9",N:"#332288",V:"#009E73",F:"#F0E442",C:"#D9D9D9",f:"#EDEDED",l:"#FFFFFF"};
const TXT={M:"Mañana 06-14",T:"Tarde 14-22",N:"Noche 22-06",V:"Vacaciones o libre asignación",F:"Festivo con derecho",C:"Servicio cerrado",f:"Libre fijo",l:"Libre rotatorio"};
const MES=["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"];
const DIA=["D","L","M","X","J","V","S"], DIAL=["domingo","lunes","martes","miércoles","jueves","viernes","sábado"];
const L=96, HH=42, RH=20, GAP=14, CH=26, W=1500;
const N=D.dates.length;
let sel=null, cache=null;

function opts(el,items){el.innerHTML=items.map(([v,t])=>`<option value="${v}">${t}</option>`).join("");}
opts($("v"),Object.keys(D.variants).map(k=>[k,k]));
opts($("r"),D.roles.map(k=>[k,k]));
opts($("m"),[[-1,"Año completo"]].concat(MES.map((m,i)=>[i,m])));
$("lg").innerHTML=Object.keys(COL).map(k=>`<span style="margin-right:8px"><span style="display:inline-block;width:12px;height:12px;background:${COL[k]};border:1px solid #888;vertical-align:-2px"></span> ${TXT[k]}</span>`).join("")
 +`<span style="margin-right:8px"><span style="display:inline-block;width:12px;height:12px;background:#D55E00;vertical-align:-2px"></span> falta personal</span>`
 +`<span><span style="display:inline-block;width:12px;height:12px;background:#CC79A7;vertical-align:-2px"></span> sobra personal</span>`;

const list=()=>D.variants[$("v").value].workers.filter(w=>w.role===$("r").value);
const range=()=>{const m=+$("m").value;return m<0?[0,N]:[D.monthStart[m],D.monthStart[m+1]];};

function coverage(ws){
  const need=D.need[$("r").value], gap=[], over=[], got=[];
  for(let d=0;d<N;d++){
    const g=[0,0,0]; for(const w of ws){const k="MTN".indexOf(w.codes[d]); if(k>=0) g[k]++;}
    let a=0,b=0; for(let s=0;s<3;s++){const n=+need[d][s]; a+=Math.max(0,n-g[s]); b+=Math.max(0,g[s]-n);}
    got.push(g); gap.push(a); over.push(b);
  }
  return {gap,over,got};
}

function draw(){
  const ws=list(), [a,b]=range(), n=b-a, cw=(W-L)/n;
  if(!ws.find(w=>w.id===sel)) sel=ws.length?ws[0].id:null;
  cache={ws,a,b,cw,cov:coverage(ws)};
  const cv=$("c"), H=HH+ws.length*RH+GAP+CH+10;
  cv.width=W; cv.height=H;
  const g=cv.getContext("2d"); g.clearRect(0,0,W,H); g.font="12px sans-serif"; g.textBaseline="middle";
  // cabecera: meses o días
  g.fillStyle="#333";
  if(n>40){ for(let m=0;m<12;m++){const x=L+(D.monthStart[m]-a)*cw; g.fillText(MES[m],x+2,26);
            g.fillStyle="#bbb"; g.fillRect(x,18,1,HH-18); g.fillStyle="#333";} }
  else { for(let d=a;d<b;d++){const x=L+(d-a)*cw, dt=new Date(D.dates[d]+"T12:00:00");
            g.textAlign="center"; g.fillText(dt.getDate(),x+cw/2,22); g.fillStyle="#777"; g.fillText(DIA[dt.getDay()],x+cw/2,36); g.fillStyle="#333";}
         g.textAlign="left"; }
  for(const h of D.holidays){ if(h>=a&&h<b){const x=L+(h-a)*cw; g.fillStyle="#D55E00"; g.beginPath(); g.moveTo(x,2); g.lineTo(x+Math.max(cw,6),2); g.lineTo(x+Math.max(cw,6)/2,12); g.fill();} }
  // filas
  ws.forEach((w,i)=>{
    const y=HH+i*RH;
    g.fillStyle=w.id===sel?"#000":"#333"; g.font=(w.id===sel?"bold ":"")+"12px sans-serif";
    g.fillText((w.extra?"+ ":"")+w.id,4,y+RH/2);
    for(let d=a;d<b;d++){
      const c=w.codes[d], x=L+(d-a)*cw;
      g.fillStyle=COL[c]; g.fillRect(x,y,cw+0.6,RH-1);
      if(cw>=18&&"MTNVF".includes(c)){g.fillStyle=c==="N"?"#fff":"#000"; g.textAlign="center"; g.fillText(c,x+cw/2,y+RH/2); g.textAlign="left";}
    }
    if(w.id===sel){g.strokeStyle="#000"; g.lineWidth=1.5; g.strokeRect(L,y,W-L,RH-1); g.lineWidth=1;}
    g.font="12px sans-serif";
  });
  // franja de servicio mínimo
  const y0=HH+ws.length*RH+GAP;
  g.fillStyle="#333"; g.fillText("Servicio",4,y0+7); g.fillText("mínimo",4,y0+19);
  for(let d=a;d<b;d++){
    const x=L+(d-a)*cw, gp=cache.cov.gap[d], ov=cache.cov.over[d];
    g.fillStyle=gp>0?"#D55E00":(ov>0?"#CC79A7":"#009E73"); g.fillRect(x,y0,cw+0.6,CH);
    if(cw>=18&&(gp>0||ov>0)){g.fillStyle="#000"; g.textAlign="center"; g.fillText(gp>0?"-"+gp:"+"+ov,x+cw/2,y0+CH/2); g.textAlign="left";}
  }
  detail();
}

function detail(){
  const w=list().find(x=>x.id===sel); if(!w){$("d").innerHTML="";return;}
  const c=w.codes, cnt=k=>[...c].filter(x=>x===k).length;
  const M=cnt("M"),T=cnt("T"),Nn=cnt("N"), tot=M+T+Nn;
  let racha=0,best=0; for(const x of c){racha="MTN".includes(x)?racha+1:0; best=Math.max(best,racha);}
  const fest=D.holidays.filter(h=>"MTN".includes(c[h])).length;
  const meses=MES.map((m,i)=>{let s=0; for(let d=D.monthStart[i];d<D.monthStart[i+1];d++) if("MTN".includes(c[d])) s++; return s;});
  const mx=Math.max(...meses,1);
  $("d").innerHTML=`<b>${w.id}</b> · ${w.role}${w.extra?" · refuerzo":""} — ${tot} turnos = ${tot*8} h (M ${M} · T ${T} · N ${Nn}) · festivos trabajados ${fest} · días de vacaciones o libre asignación ${cnt("V")} · racha máxima ${best} días seguidos`
   +`<div style="display:flex;gap:4px;align-items:flex-end;height:64px;margin-top:6px">`
   +meses.map((s,i)=>`<div style="text-align:center;font-size:11px"><div style="background:#0072B2;width:34px;height:${Math.round(44*s/mx)}px"></div>${MES[i]} ${s}</div>`).join("")+`</div>`;
}

function pos(e){const cv=$("c"), r=cv.getBoundingClientRect(), k=cv.width/r.width; return {x:(e.clientX-r.left)*k, y:(e.clientY-r.top)*k, px:e.clientX-r.left, py:e.clientY-r.top};}
function where(p){
  if(!cache) return null;
  const {ws,a,b,cw,cov}=cache, i=Math.floor((p.y-HH)/RH), d=a+Math.floor((p.x-L)/cw);
  if(p.x>=L&&d>=a&&d<b){
    if(i>=0&&i<ws.length) return {kind:"cell",w:ws[i],d};
    const y0=HH+ws.length*RH+GAP; if(p.y>=y0&&p.y<=y0+CH) return {kind:"cov",d};
  }
  if(p.x<L&&i>=0&&i<ws.length) return {kind:"label",w:ws[i]};
  return null;
}
const tip=$("t");
$("c").addEventListener("mousemove",e=>{
  const p=pos(e), h=where(p);
  if(!h){tip.style.display="none";return;}
  const dd=h.d!==undefined?new Date(D.dates[h.d]+"T12:00:00"):null, f=dd?`${DIAL[dd.getDay()]} ${dd.getDate()} ${MES[dd.getMonth()]}`:"";
  let t=h.kind==="label"?"Clic para ver el detalle de "+h.w.id
   :h.kind==="cell"?`${h.w.id} · ${f} · ${TXT[h.w.codes[h.d]]}${D.holidays.includes(h.d)?" · FESTIVO":""}`
   :`${f}${D.holidays.includes(h.d)?" · FESTIVO":""} · `+[0,1,2].map(s=>`${"MTN"[s]} ${cache.cov.got[h.d][s]}/${D.need[$("r").value][h.d][s]}`).join(" · ");
  tip.textContent=t; tip.style.display="block"; tip.style.left=(p.px+14)+"px"; tip.style.top=(p.py+14)+"px";
});
$("c").addEventListener("mouseleave",()=>tip.style.display="none");
$("c").addEventListener("click",e=>{const h=where(pos(e)); if(h&&h.w){sel=h.w.id; draw();}});
["v","r","m"].forEach(k=>$(k).addEventListener("change",draw));
draw();
})();
</script>
"""


def mostrar_horarios(datos, guardar_en=None):
    """Muestra el visor en el notebook y, si se indica, lo guarda como HTML independiente."""
    html = PLANTILLA.replace("__ID__", "v" + uuid.uuid4().hex[:8]).replace(
        "__DATA__", json.dumps(datos, ensure_ascii=False))
    if guardar_en:
        with open(guardar_en, "w", encoding="utf-8") as f:
            f.write("<!DOCTYPE html><meta charset='utf-8'><title>Horarios anuales</title>" + html)
    display(HTML(html))
