/* Derivatives Lab — user interface: controls, charts, tabs. Requires engine.js and Plotly. */
{
// ================= helpers =================
const $=s=>document.querySelector(s);
const UP=s=>String(s).replace(/(<[^>]*>)|([a-z]+)/g,(m,t)=>t?m:m.toUpperCase());
const lin=(a,b,n)=>Array.from({length:n},(_,i)=>a+(b-a)*i/(n-1));
const f=(x,d=2)=>{if(x==null||!isFinite(x))return '–';if(Math.abs(x)<.5*10**-d)x=0;return (+x).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}).replace('-','−');};
const pc=(x,d=2)=>f(x*100,d)+'%';
const bp=x=>f(x*1e4,1)+' bp';
const money=(x,d=0)=>(x<0?'−':'')+'$'+f(Math.abs(x),d);
const sgn=x=>(x>=0?'+':'−')+f(Math.abs(x));
function th(){const c=getComputedStyle(document.documentElement),g=k=>c.getPropertyValue(k).trim();return{ink:g('--ink'),mute:g('--mute'),line:g('--line'),bg:g('--bg'),hi:g('--hi'),s:[g('--s1'),g('--s2'),g('--s3'),g('--s4'),g('--s5')]};}
function ax(t,o={}){const c=th();return Object.assign({title:{text:t,font:{size:11,color:c.mute}},gridcolor:'#1c1c1c',griddash:'dot',zerolinecolor:'#555',linecolor:'#444',showline:true,mirror:true,tickfont:{size:11,color:'#ffa028'},automargin:true},o);}
function L(x,y,o={}){const c=th();return Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'#000',font:{family:'IBM Plex Mono, ui-monospace, monospace',size:11,color:c.ink},margin:{l:54,r:14,t:16,b:40},xaxis:ax(x),yaxis:ax(y),showlegend:true,legend:{orientation:'h',x:0,y:-0.22,font:{size:11,color:c.mute}},hovermode:'x unified',hoverlabel:{font:{family:'IBM Plex Mono',color:'#fff'},bgcolor:'#111',bordercolor:'#ffa028'}},o);}
const CFG={displayModeBar:false,responsive:true};
function plot(id,tr,lay){const el=document.getElementById(id);if(!el||!window.Plotly)return;Plotly.react(el,tr,lay,CFG);}
const line=(x,y,name,i,o={})=>Object.assign({x,y,name,type:'scatter',mode:'lines',line:{color:th().s[i%5],width:2}},o);
const dash=(x,y,name,col,o={})=>Object.assign({x,y,name,type:'scatter',mode:'lines',line:{color:col||th().mute,width:1.5,dash:'dot'}},o);
const dot=(x,y,name,i,o={})=>({x:[x],y:[y],name,type:'scatter',mode:'markers',marker:{size:9,symbol:'diamond',color:'#fff',line:{color:th().s[i%5],width:2}},showlegend:false,...o});
function kpis(id,arr){document.getElementById(id).innerHTML=arr.map(([b,v,s,h])=>`<div class="kpi${h?' hi':''}"><b>${UP(b)}</b><strong${String(v).startsWith('−')?' class="dn"':''}>${v}</strong>${s?`<small>${s}</small>`:''}</div>`).join('');}
function fig(id,title,desc,cls=''){return `<div class="fig ${cls}"><h3>${UP(title)}</h3>${desc?`<p>${desc}</p>`:''}<div class="ch ${cls.includes('tall')?'tall':''}" id="${id}"></div></div>`;}
function sched(fn){if(fn._p)return;fn._p=1;requestAnimationFrame(()=>{fn._p=0;fn();});}

// controls: defs [{k,l,mn,mx,st,sc,u}] | {t:'sel',k,l,o:[[v,n]]} | {t:'h',l}
function controls(host,pre,defs,st,cb){
  host.innerHTML=defs.map(d=>{
    if(d.t==='h') return `<h4>${d.l}</h4>`;
    if(d.t==='html') return d.h;
    const id=pre+'-'+d.k;
    if(d.t==='sel') return `<div class="row s"><label for="${id}">${d.l}</label><select id="${id}">${d.o.map(([v,n])=>`<option value="${v}"${String(st[d.k])===String(v)?' selected':''}>${n}</option>`).join('')}</select></div>`;
    const sc=d.sc||1, v=+(st[d.k]*sc).toFixed(4);
    return `<div class="row"><label for="${id}n">${d.l}${d.u?` <span>${d.u}</span>`:''}</label><input type="number" id="${id}n" step="${d.st}" value="${v}" aria-label="${d.l}"><input type="range" id="${id}" min="${d.mn}" max="${d.mx}" step="${d.st}" value="${v}" aria-label="${d.l} slider"></div>`;
  }).join('');
  defs.forEach(d=>{
    if(!d.k||d.t==='h'||d.t==='html') return;
    const id=pre+'-'+d.k, el=document.getElementById(id);
    if(d.t==='sel'){ el.addEventListener('change',()=>{const v=el.value; st[d.k]=isNaN(+v)?v:+v; cb(d.k);}); return; }
    const n=document.getElementById(id+'n'), sc=d.sc||1;
    el.addEventListener('input',()=>{n.value=el.value; st[d.k]=+el.value/sc; cb(d.k);});
    n.addEventListener('change',()=>{const v=+n.value; if(!isFinite(v))return; el.value=v; st[d.k]=v/sc; cb(d.k);});
  });
}
const P_=(k,l,mn,mx,st,u='%')=>({k,l,mn,mx,st,sc:100,u}); // percent slider
const N_=(k,l,mn,mx,st,u='')=>({k,l,mn,mx,st,u});
const SEL=(k,l,o)=>({t:'sel',k,l,o});
const H=l=>({t:'h',l});

// ================= tabs =================
const TABS=[];
function tab(id,name,build){TABS.push({id,name,build,built:false});}

// ---------- 1. Black–Scholes & Greeks ----------
tab('black-scholes','Black–Scholes & Greeks',el=>{
  const st={cp:1,S:100,K:100,T:1,v:.2,r:.02,q:0,g:'gamma'};
  const GN={delta:'Delta Δ',gamma:'Gamma Γ',vega:'Vega (per vol pt)',theta:'Theta (per day)',rho:'Rho (per 1%)',vanna:'Vanna',volga:'Volga',charm:'Charm (per day)'};
  const gv=(o,k)=>k==='vega'?o.vega/100:k==='theta'?o.theta/365:k==='rho'?o.rho/100:k==='charm'?o.charm/365:o[k];
  el.innerHTML=`<div class="lay"><aside class="ctl" id="bs-c"></aside><div>
   <div class="kpis" id="bs-k"></div><div class="sub" id="bs-s"></div>
   <div class="grid2">${fig('bs-1','Price against spot','Today, halfway and a week before expiry, with the payoff at expiry. The kink is smoothed out by time and volatility.')}
   ${fig('bs-2','<span id="bs-gt1">Gamma</span> against spot','Same three moments in time. Watch gamma and theta concentrate at the strike as expiry approaches.')}
   ${fig('bs-3','<span id="bs-gt2">Gamma</span> as time passes','Strikes at 90%, 100% and 110% of spot, from 2 years down to 1 day.')}
   ${fig('bs-4','<span id="bs-gt3">Gamma</span> map: spot × time to expiry','Each cell is the Greek at that spot and remaining maturity.')}</div>
   <p class="note"><b>Formulas.</b> C = S e<sup>−qτ</sup>N(d₁) − K e<sup>−rτ</sup>N(d₂), d₁,₂ = [ln(S/K) + (r − q ± σ²/2)τ]/(σ√τ). Vega is per 1 vol point, rho per 1% rate, theta per calendar day (365). Reference values: S = K = 100, T = 1y, r = 2%, σ = 20% gives C = 8.916, Δ = 0.579, Γ = 0.0196, vega 0.391.</p></div></div>`;
  const ctl=document.getElementById('bs-c');
  const defs=[{t:'html',h:`<div class="btns"><button class="btn" data-p="A">ATM 1Y</button><button class="btn" data-p="B">OTM 6M + div</button><button class="btn" data-p="M">ATM 1M</button></div>`},
    SEL('cp','Option',[[1,'Call'],[-1,'Put']]),N_('S','Spot S',40,200,.5),N_('K','Strike K',40,200,.5),N_('T','Maturity T','0.01',3,.01,'years'),
    P_('v','Volatility σ',1,100,.5),P_('r','Rate r',-2,10,.1),P_('q','Dividend yield q',0,10,.1),H('Charts'),SEL('g','Greek to plot',Object.entries(GN))];
  const mk=()=>{controls(ctl,'bs',defs,st,()=>sched(up)); ctl.querySelectorAll('[data-p]').forEach(b=>b.onclick=()=>{
    const p={A:{S:100,K:100,T:1,r:.02,q:0,v:.2,cp:1},B:{S:100,K:105,T:.5,r:.03,q:.01,v:.25,cp:1},M:{S:100,K:100,T:1/12,r:0,q:0,v:.2,cp:1}}[b.dataset.p];
    Object.assign(st,p); mk(); up();});};
  mk();
  function up(){
    const {cp,S,K,T,v,r,q,g}=st, G=E.greeks(S,K,T,r,q,v,cp);
    const intr=Math.max(cp*(S-K),0), par=E.bs(S,K,T,r,q,v,1)-E.bs(S,K,T,r,q,v,-1)-(S*Math.exp(-q*T)-K*Math.exp(-r*T));
    kpis('bs-k',[[cp>0?'Call price':'Put price',f(G.price,3),`intrinsic ${f(intr)} · time ${f(G.price-intr)}`,1],['Delta Δ',f(G.delta,3),`${f(G.delta*100,1)} shares per 100`],['Gamma Γ',f(G.gamma,4),'Δ change per $1'],['Vega',f(G.vega/100,3),'per vol point'],['Theta',f(G.theta/365,4),'per calendar day'],['Rho',f(G.rho/100,3),'per 1% rate'],['Vanna',f(G.vanna,3),'∂Δ/∂σ'],['Volga',f(G.volga/100,3),'∂vega/∂σ, per pt']]);
    document.getElementById('bs-s').textContent=`d₁ = ${f(G.d1,4)} · d₂ = ${f(G.d2,4)} · N(d₁) = ${f(G.Nd1,4)} · N(d₂) = ${f(G.Nd2,4)} · forward F = ${f(S*Math.exp((r-q)*T))} · ATM rule 0.4σ√T·S = ${f(0.4*v*Math.sqrt(T)*S)} · put–call parity error ${f(par,6)}`;
    ['bs-gt1','bs-gt2','bs-gt3'].forEach(i=>document.getElementById(i).textContent=UP(GN[g].replace(/ \(.*\)/,'')));
    const xs=lin(Math.max(1,S*.4),S*1.6,161), taus=[T,T/2,Math.min(7/365,T/4)], names=['τ = '+f(T,2)+'y','τ = '+f(T/2,2)+'y','τ = '+f(taus[2]*365,0)+' days'];
    const tr1=taus.map((t,i)=>line(xs,xs.map(x=>E.bs(x,K,t,r,q,v,cp)),names[i],i));
    tr1.push(dash(xs,xs.map(x=>Math.max(cp*(x-K),0)),'Payoff')); tr1.push(dot(S,G.price,'Now',0));
    plot('bs-1',tr1,L('Spot S','Option value'));
    const tr2=taus.map((t,i)=>line(xs,xs.map(x=>gv(E.greeks(x,K,t,r,q,v,cp),g)),names[i],i)); tr2.push(dot(S,gv(G,g),'Now',0));
    plot('bs-2',tr2,L('Spot S',GN[g]));
    const ts=lin(2,1/365,160), ks=[.9,1,1.1];
    plot('bs-3',ks.map((m,i)=>line(ts,ts.map(t=>gv(E.greeks(S,S*m,t,r,q,v,cp),g)),`K = ${Math.round(m*100)}% of S`,i)),L('Time to expiry (years)',GN[g],{xaxis:ax('Time to expiry (years) — expiry at right',{autorange:'reversed'})}));
    const hx=lin(S*.6,S*1.4,61), hy=lin(Math.max(T,0.1),14/365,50);
    const z=hy.map(t=>hx.map(x=>gv(E.greeks(x,K,t,r,q,v,cp),g)));
    const c=th(), div=['delta','theta','rho','vanna','charm'].includes(g);
    plot('bs-4',[{type:'heatmap',x:hx,y:hy,z,colorscale:div?[[0,'#ff4d4d'],[.5,'#000'],[1,'#4cd964']]:[[0,'#000'],[.5,'#7a4300'],[1,'#ffa028']],zmid:div?0:undefined,colorbar:{thickness:10,outlinewidth:0,tickfont:{size:11}},hovertemplate:'S %{x:.1f}<br>τ %{y:.3f}y<br>'+g+' %{z:.4f}<extra></extra>'}],L('Spot S','Time to expiry (years)',{hovermode:'closest',showlegend:false}));
  }
  return up;
});

// ---------- 2. Trader view ----------
tab('trader','Trader P&L & hedging',el=>{
  const st={S:100,K:100,T:2/12,v:.25,r:0,n:1e4,side:1,dS:.02,dv:0,days:1,vi:.2,vr:.25,mu:.05,freq:252,paths:500,seed:7,hd:'imp'};
  el.innerHTML=`<div class="lay"><aside class="ctl" id="tr-c"></aside><div>
   <div class="kpis" id="tr-k"></div>
   <div class="grid2">${fig('tr-1','P&L explain for the scenario','Taylor decomposition against full revaluation. The residual is what the expansion misses.')}
   ${fig('tr-2','Full P&L against the spot move','Full repricing against the delta–gamma approximation, with the chosen vol change and days applied.')}</div>
   <div class="dh">Delta-hedging simulation: realised vs implied volatility</div>
   <div class="kpis" id="tr-k2" style="margin-top:10px"></div>
   <div class="grid2">${fig('tr-3','Hedged P&L along five sample paths','Long one call per unit position, bought at implied vol and delta-hedged at the chosen frequency.')}
   ${fig('tr-4','Distribution of final hedged P&L','Across all simulated paths. The centre moves with σ<sub>real</sub> − σ<sub>imp</sub>; the spread comes from discrete hedging and path dependence.')}</div>
   <p class="note"><b>Trader units</b> (252 trading days): dollar gamma Γ$ = S²Γ/100 per 1% move; gamma P&L for an m% move = Γ$·m²/200; break-even daily move = σ/√252; θ = −½σ²S²Γ when r = 0 ("gamma pays for theta"). Worked example: Γ$ = $10m at 25 vol → θ ≈ $124k per day. <b>Hedged P&L</b> ≈ ½∫Γ S²(σ²<sub>real</sub> − σ²<sub>imp</sub>)dt: positive when the market moves more than you paid for. Hedging with the realised-vol delta makes the P&L almost deterministic: e<sup>rT</sup>[C(σ<sub>real</sub>) − C(σ<sub>imp</sub>)].</p></div></div>`;
  const defs=[H('Position'),SEL('side','Side',[[1,'Long options'],[-1,'Short options']]),N_('n','Number of options',100,100000,100),N_('S','Spot S',50,150,.5),N_('K','Strike K',50,150,.5),N_('T','Maturity','0.02',2,.01,'years'),P_('v','Implied vol σ',5,80,.5),P_('r','Rate r',0,8,.1),
    H('Scenario for P&L explain'),P_('dS','Spot move',-20,20,.5),{k:'dv',l:'Vol change',mn:-10,mx:10,st:.5,sc:100,u:'pts'},N_('days','Days forward',0,30,1),
    H('Hedging simulation'),P_('vi','Implied vol (price & hedge)',5,60,.5),P_('vr','Realised vol (paths)',5,60,.5),P_('mu','Real-world drift μ',-20,30,1),SEL('freq','Re-hedge',[[252,'Daily'],[52,'Weekly'],[12,'Monthly']]),SEL('hd','Hedge with delta at',[['imp','Implied vol'],['real','Realised vol']]),N_('paths','Paths',100,3000,100),N_('seed','Random seed',1,99,1)];
  const simKeys=new Set(['vi','vr','mu','freq','hd','paths','seed','S','K','T','r','n','side']);
  controls(document.getElementById('tr-c'),'tr',defs,st,k=>{sched(up); if(simKeys.has(k)) sched(sim);});
  function up(){
    const {S,K,T,v,r,n,side,dS,dv,days}=st, N=n*side, G=E.greeks(S,K,T,r,0,v,1);
    const gD=N*S*S*G.gamma/100, th252=N*G.theta/252;
    kpis('tr-k',[['Dollar gamma Γ$',money(gD),'per 1% move',1],['Gamma P&L, 1% move',money(gD/2),`2% move: ${money(gD*4/2)}`],['Theta',money(th252),'per trading day'],['Break-even move',pc(v/Math.sqrt(252)),'daily, σ/√252'],['Dollar delta',money(N*G.delta*S),`${f(N*G.delta,0)} shares`],['Vega',money(N*G.vega/100),'per vol point']]);
    const dt=days/365, S1=S*(1+dS), v1=Math.max(v+dv,.01), T1=Math.max(T-dt,1e-6), dSa=S*dS;
    const full=N*(E.bs(S1,K,T1,r,0,v1,1)-G.price);
    const parts=[['Delta',N*G.delta*dSa],['Gamma',N*.5*G.gamma*dSa*dSa],['Vega',N*G.vega*dv],['Theta',N*G.theta*dt],['Vanna',N*G.vanna*dSa*dv],['Volga',N*.5*G.volga*dv*dv]];
    const sum=parts.reduce((a,b)=>a+b[1],0); parts.push(['Residual',full-sum]); parts.push(['Full revaluation',full]);
    const c=th();
    plot('tr-1',[{type:'bar',orientation:'h',y:parts.map(p=>p[0]+'  '+money(p[1])),x:parts.map(p=>p[1]),marker:{color:parts.map((p,i)=>i===parts.length-1?'#ffa028':p[1]>=0?'#4cd964':'#ff4d4d')},hovertemplate:'%{y}<extra></extra>'}],L('P&L ($)','',{showlegend:false,hovermode:'closest',yaxis:ax('',{autorange:'reversed'}),margin:{l:150,r:20,t:8,b:40}}));
    const ms=lin(-.2,.2,81);
    plot('tr-2',[line(ms.map(m=>m*100),ms.map(m=>N*(E.bs(S*(1+m),K,T1,r,0,v1,1)-G.price)),'Full revaluation',0),
      line(ms.map(m=>m*100),ms.map(m=>{const d=S*m;return N*(G.delta*d+.5*G.gamma*d*d+G.vega*dv+G.theta*dt);}),'Δ–Γ–vega–θ approximation',1,{line:{color:c.s[1],width:2,dash:'dash'}}),
      dot(dS*100,full,'Scenario',0)],L('Spot move (%)','P&L ($)'));
  }
  function sim(){
    const {S,K,T,r,vi,vr,mu,freq,paths,seed,hd,n,side}=st, N=n*side, steps=Math.max(2,Math.round(T*freq)), dt=T/steps, hv=hd==='imp'?vi:vr;
    const g=E.gauss(E.rng(seed)), C0=E.bs(S,K,T,r,0,vi,1), fin=new Float64Array(paths), show=[];
    for(let p=0;p<paths;p++){
      let s=S, d=E.greeks(s,K,T,r,0,hv,1).delta, cash=-C0+d*s; const pts=p<5?[0]:null;
      for(let i=1;i<=steps;i++){
        cash*=Math.exp(r*dt); s*=Math.exp((mu-.5*vr*vr)*dt+vr*Math.sqrt(dt)*g());
        const tau=T-i*dt;
        if(i<steps){const nd=E.greeks(s,K,tau,r,0,hv,1).delta; cash+=(nd-d)*s; d=nd; if(pts) pts.push(N*(E.bs(s,K,tau,r,0,vi,1)-d*s+cash));}
        else { const pl=Math.max(s-K,0)-d*s+cash; fin[p]=N*pl; if(pts) pts.push(N*pl); }
      }
      if(pts) show.push(pts);
    }
    let m=0; for(const x of fin) m+=x; m/=paths; let sd=0,pos=0; for(const x of fin){sd+=(x-m)**2; if(x>0)pos++;} sd=Math.sqrt(sd/(paths-1));
    const bench=N*Math.exp(r*T)*(E.bs(S,K,T,r,0,vr,1)-C0);
    kpis('tr-k2',[['Mean hedged P&L',money(m),`± ${money(1.96*sd/Math.sqrt(paths))} (95%)`,1],['Std deviation',money(sd),`${paths} paths, ${steps} hedges`],['Paths with profit',pc(pos/paths,0),''],['Benchmark',money(bench),'e^{rT}[C(σ_real) − C(σ_imp)]'],['Option premium',money(N*C0),`at σ_imp ${pc(vi,1)}`]]);
    const ts=lin(0,T,steps+1);
    plot('tr-3',show.map((y,i)=>line(ts,y,'Path '+(i+1),i,{line:{color:th().s[i],width:1.6}})),L('Time (years)','Cumulative P&L ($)',{showlegend:false}));
    const c=th();
    plot('tr-4',[{type:'histogram',x:Array.from(fin),nbinsx:40,marker:{color:c.s[0],line:{color:c.bg,width:1}},name:'Paths',hovertemplate:'%{x}<br>%{y} paths<extra></extra>'}],L('Final P&L ($)','Paths',{showlegend:false,hovermode:'closest',bargap:.02,shapes:[{type:'line',x0:bench,x1:bench,yref:'paper',y0:0,y1:1,line:{color:c.ink,dash:'dot',width:1.5}}],annotations:[{x:bench,yref:'paper',y:1,text:'benchmark',showarrow:false,yanchor:'bottom',font:{size:11,color:c.mute}}]}));
  }
  return ()=>{up();sim();};
});

// ---------- 3. Strategies ----------
tab('strategies','Option strategies',el=>{
  const PRE={
    'Long call':[['C',1,100,.5]],'Long straddle':[['C',1,100,.5],['P',1,100,.5]],'Long strangle':[['C',1,110,.5],['P',1,90,.5]],
    'Bull call spread':[['C',1,95,.5],['C',-1,110,.5]],'Bear put spread':[['P',1,105,.5],['P',-1,90,.5]],'Risk reversal':[['C',1,110,.5],['P',-1,90,.5]],
    'Long butterfly':[['C',1,90,.5],['C',-2,100,.5],['C',1,110,.5]],'Iron condor':[['P',1,80,.5],['P',-1,90,.5],['C',-1,110,.5],['C',1,120,.5]],
    'Calendar spread':[['C',-1,100,.25],['C',1,100,.75]],'Covered call':[['S',1,0,0],['C',-1,110,.5]],'Protective put':[['S',1,0,0],['P',1,95,.5]],'Ratio call spread':[['C',1,100,.5],['C',-2,110,.5]]};
  const st={S:100,v:.2,r:.02,q:0,h:0,dv:0,pre:'Long straddle',g:'delta'}; let legs=PRE[st.pre].map(l=>l.slice());
  el.innerHTML=`<div class="lay"><aside class="ctl"><div id="sg-c"></div><h4>Legs</h4><table class="legs"><thead><tr><th>Type</th><th>Qty</th><th>Strike</th><th>T (y)</th><th></th></tr></thead><tbody id="sg-l"></tbody></table><button class="btn" id="sg-add">Add leg</button></aside><div>
   <div class="kpis" id="sg-k"></div><div class="sub" id="sg-s"></div>
   <div class="grid2">${fig('sg-1','P&L against spot','Today, at your horizon (days forward and vol shift applied) and at the first expiry.','wide tall')}
   ${fig('sg-2','Portfolio <span id="sg-gt">delta</span> against spot','At the horizon. A long straddle is long gamma and vega; a risk reversal trades the skew.')}
   ${fig('sg-3','P&L map: spot × vol shift','At the horizon date. Shows how much of the trade is a volatility bet.')}</div>
   <p class="note"><b>How to read it.</b> P&L = value at the scenario minus today's cost, ignoring carry on the premium. Long vol (straddles, strangles) wins on large moves and loses theta; butterflies and condors are short vol; calendars are long forward vol (long back month, short front month). Stock legs ignore the strike and maturity fields.</p></div></div>`;
  const GN={delta:'Delta',gamma:'Gamma',vega:'Vega (per pt)',theta:'Theta (per day)'};
  const defs=[SEL('pre','Strategy preset',Object.keys(PRE).map(k=>[k,k])),N_('S','Spot S',50,150,.5),P_('v','Volatility σ',5,80,.5),P_('r','Rate r',0,8,.1),P_('q','Dividend yield q',0,8,.1),
    H('Scenario'),N_('h','Days forward',0,365,1),{k:'dv',l:'Vol shift',mn:-15,mx:15,st:.5,sc:100,u:'pts'},SEL('g','Greek to plot',Object.entries(GN))];
  controls(document.getElementById('sg-c'),'sg',defs,st,k=>{if(k==='pre'){legs=PRE[st.pre].map(l=>l.slice());drawLegs();}sched(up);});
  function drawLegs(){
    const tb=document.getElementById('sg-l');
    tb.innerHTML=legs.map((l,i)=>`<tr><td><select data-i="${i}" data-f="0" aria-label="Leg ${i+1} type">${[['C','C'],['P','P'],['S','Stk']].map(([v,n])=>`<option value="${v}"${l[0]===v?' selected':''}>${n}</option>`).join('')}</select></td>
     <td><input type="number" step="1" value="${l[1]}" data-i="${i}" data-f="1" aria-label="Leg ${i+1} quantity"></td><td><input type="number" step="1" value="${l[2]}" data-i="${i}" data-f="2" aria-label="Leg ${i+1} strike"></td><td><input type="number" step=".05" min=".01" value="${l[3]}" data-i="${i}" data-f="3" aria-label="Leg ${i+1} maturity"></td><td><button data-x="${i}" aria-label="Remove leg ${i+1}">×</button></td></tr>`).join('');
    tb.querySelectorAll('[data-f]').forEach(e=>e.addEventListener('change',()=>{const i=+e.dataset.i,fi=+e.dataset.f; legs[i][fi]=fi===0?e.value:+e.value; sched(up);}));
    tb.querySelectorAll('[data-x]').forEach(b=>b.onclick=()=>{legs.splice(+b.dataset.x,1);drawLegs();sched(up);});
  }
  document.getElementById('sg-add').onclick=()=>{legs.push(['C',1,Math.round(st.S),.5]);drawLegs();sched(up);};
  drawLegs();
  const val=(x,h,v,{r,q})=>legs.reduce((a,[t,n,K,T])=>a+n*(t==='S'?x:E.bs(x,K,Math.max(T-h,0),r,q,v,t==='C'?1:-1)),0);
  const grk=(x,h,v,{r,q})=>{const o={delta:0,gamma:0,vega:0,theta:0};legs.forEach(([t,n,K,T])=>{if(t==='S'){o.delta+=n;return;}const tau=T-h;if(tau<=1e-6){o.delta+=n*((t==='C'?x>K:x<K)?(t==='C'?1:-1):0);return;}const G=E.greeks(x,K,tau,r,q,v,t==='C'?1:-1);o.delta+=n*G.delta;o.gamma+=n*G.gamma;o.vega+=n*G.vega/100;o.theta+=n*G.theta/365;});return o;};
  function up(){
    const {S,v,r,q,dv,g}=st, opts=legs.filter(l=>l[0]!=='S'), Tmin=opts.length?Math.min(...opts.map(l=>l[3])):1, h=Math.min(st.h/365,Tmin);
    const V0=val(S,0,v,st), xs=lin(S*.5,S*1.5,201), v1=Math.max(v+dv,.01);
    const exp=xs.map(x=>val(x,Tmin,v,st)-V0), hor=xs.map(x=>val(x,h,v1,st)-V0), now=xs.map(x=>val(x,0,v,st)-V0);
    const be=[]; for(let i=1;i<xs.length;i++) if((exp[i-1]<0)!==(exp[i]<0)) be.push(xs[i-1]+(xs[i]-xs[i-1])*(-exp[i-1])/(exp[i]-exp[i-1]));
    const mx=Math.max(...exp), mn=Math.min(...exp), edge=(a,b)=>Math.abs(a-b)<1e-9;
    const unbU=exp[200]>exp[199]+1e-6&&edge(mx,exp[200])||exp[0]>exp[1]+1e-6&&edge(mx,exp[0]), unbD=exp[200]<exp[199]-1e-6&&edge(mn,exp[200])||exp[0]<exp[1]-1e-6&&edge(mn,exp[0]);
    const G=grk(S,0,v,st);
    kpis('sg-k',[[V0>=0?'Net debit':'Net credit',f(Math.abs(V0),3),'cost of the position today',1],['Delta',f(G.delta,3),''],['Gamma',f(G.gamma,4),''],['Vega',f(G.vega,3),'per vol point'],['Theta',f(G.theta,4),'per day'],['Max profit',unbU?'Unlimited':f(mx),'at first expiry, in range'],['Max loss',unbD?'Unlimited':f(mn),'at first expiry, in range']]);
    document.getElementById('sg-s').textContent='Break-evens at first expiry: '+(be.length?be.map(b=>f(b)).join(' · '):'none in the ±50% range')+` · first expiry ${f(Tmin)}y · horizon ${f(h*365,0)} days, vol ${pc(v1,1)}`;
    const c=th();
    plot('sg-1',[line(xs,now,'Today',2),line(xs,hor,`Horizon (+${f(h*365,0)}d, σ ${pc(v1,0)})`,0),line(xs,exp,'First expiry',1),dot(S,val(S,h,v1,st)-V0,'Spot',0)],L('Spot at scenario','P&L',{shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:0,y1:0,line:{color:c.mute,width:1}}]}));
    document.getElementById('sg-gt').textContent=UP(GN[g].replace(/ \(.*\)/,''));
    plot('sg-2',[line(xs,xs.map(x=>grk(x,h,v1,st)[g]),GN[g],0),dot(S,grk(S,h,v1,st)[g],'Spot',0)],L('Spot','Portfolio '+GN[g],{showlegend:false}));
    const hx=lin(S*.6,S*1.4,41), hv=lin(-.15,.15,31), z=hv.map(d=>hx.map(x=>val(x,h,Math.max(v+d,.01),st)-V0));
    plot('sg-3',[{type:'heatmap',x:hx,y:hv.map(d=>d*100),z,zmid:0,colorscale:[[0,'#ff4d4d'],[.5,'#000'],[1,'#4cd964']],colorbar:{thickness:10,outlinewidth:0},hovertemplate:'S %{x:.1f}<br>vol shift %{y:.1f} pts<br>P&L %{z:.2f}<extra></extra>'}],L('Spot','Vol shift (pts)',{hovermode:'closest',showlegend:false}));
  }
  return up;
});

// ---------- 4. Vol surface ----------
tab('vol-surface','Volatility surface',el=>{
  const st={v0:.2,vInf:.2,kappa:1.5,skew:.25,alpha:0,curv:0,floor:.12,cap:.45,evT:.1,evJump:0,T:.5};
  el.innerHTML=`<div class="lay"><aside class="ctl" id="vs-c"></aside><div>
   <div class="kpis" id="vs-k"></div>
   <div class="grid2">${fig('vs-1','Implied volatility surface σ(K, T)','Drag to rotate. Strike dimension = smile/skew; maturity dimension = term structure.','wide tall')}
   ${fig('vs-2','Smile at three maturities','Implied vol against strike. Negative skew: low strikes cost more (crash protection).')}
   ${fig('vs-3','ATM term structure and forward vol','Forward vol from additive total variance: σ²(T₁,T₂) = [σ₂²T₂ − σ₁²T₁]/(T₂ − T₁). An event adds a lump of variance on its date.')}
   ${fig('vs-4','Risk-neutral density at the selected maturity','Breeden–Litzenberger: f(K) = e^{rT}∂²C/∂K². The skew fattens the left tail against the flat-vol lognormal.')}
   ${fig('vs-5','Total implied variance w = σ²T at the money','Must not decrease with maturity: a dip would be calendar arbitrage.')}</div>
   <p class="note"><b>Parametrisation.</b> σ(K,T) = σ<sub>ATM</sub>(T) − skew·T<sup>−α</sup>·ln(K/F) + curvature·ln²(K/F), clipped to [floor, cap], with σ<sub>ATM</sub>(T) moving from σ₀ to σ<sub>∞</sub> at speed κ. The "Equity skew" preset is σ(K) = 20% − 25%·ln(K/S), floored at 12% and capped at 45% (gives 25.6% at K = 80 and 15.4% at K = 120). Spot 100, r = q = 0. The "Earnings" preset: 25% base vol and a 6% move in one week, which lifts the 1-week ATM vol to about 49%.</p></div></div>`;
  const defs=[{t:'html',h:`<div class="btns"><button class="btn" data-p="c">Equity skew</button><button class="btn" data-p="e">Earnings event</button><button class="btn" data-p="i">Inverted term</button></div>`},
    H('Term structure'),P_('v0','Short-dated ATM vol σ₀',5,80,.5),P_('vInf','Long-dated ATM vol σ∞',5,80,.5),N_('kappa','Mean-reversion speed κ',.1,10,.1),
    H('Smile'),N_('skew','Skew slope (at 1y)',-.3,1,.01),N_('alpha','Skew decay exponent α',0,1,.05),N_('curv','Curvature',0,2,.05),P_('floor','Vol floor',1,30,.5),P_('cap','Vol cap',20,150,1),
    H('Event'),N_('evT','Event date',.01,1,.01,'years'),P_('evJump','Event move (1 sd)',0,15,.5),H('Slice'),N_('T','Selected maturity',.02,2,.01,'years')];
  const ctl=document.getElementById('vs-c');
  const mk=()=>{controls(ctl,'vs',defs,st,()=>sched(up));ctl.querySelectorAll('[data-p]').forEach(b=>b.onclick=()=>{Object.assign(st,{c:{v0:.2,vInf:.2,kappa:1.5,skew:.25,alpha:0,curv:0,floor:.12,cap:.45,evJump:0,T:.5},e:{v0:.25,vInf:.25,skew:.1,alpha:.5,curv:.2,floor:.05,cap:1.2,evT:7/365,evJump:.06,T:.02},i:{v0:.45,vInf:.22,kappa:2,skew:.15,alpha:.5,curv:.3,floor:.05,cap:1.5,evJump:0,T:.25}}[b.dataset.p]);mk();up();});};
  mk();
  function up(){
    const S=100, sv=(K,T)=>E.surfVol(Math.log(K/S),T,st), T=st.T, c=th();
    const ks=lin(60,140,41), ts=lin(.02,2,40);
    plot('vs-1',[{type:'surface',x:ks,y:ts,z:ts.map(t=>ks.map(k=>sv(k,t)*100)),colorscale:[[0,'#0b3a5c'],[.45,'#3ec5ff'],[.75,'#ffa028'],[1,'#ff4d4d']],showscale:false,contours:{z:{show:true,usecolormap:false,color:'#000',width:1}},hovertemplate:'K %{x:.0f}<br>T %{y:.2f}y<br>σ %{z:.1f}%<extra></extra>'}],
      L('','',{margin:{l:0,r:0,t:0,b:0},scene:{bgcolor:'#000',xaxis:{title:{text:'Strike'},gridcolor:'#2a2a2a',color:'#ffa028',backgroundcolor:'#000'},yaxis:{title:{text:'Maturity (y)'},gridcolor:'#2a2a2a',color:'#ffa028',backgroundcolor:'#000'},zaxis:{title:{text:'Vol (%)'},gridcolor:'#2a2a2a',color:'#ffa028',backgroundcolor:'#000'},camera:{eye:{x:1.6,y:-1.5,z:.8}}}}));
    const sl=[T,.25,2].map(x=>+x.toFixed(3));
    plot('vs-2',sl.map((t,i)=>line(ks,ks.map(k=>sv(k,t)*100),i?`T = ${t}y`:`T = ${t}y (selected)`,i)),L('Strike K','Implied vol (%)'));
    const tg=lin(1/52,2,104), atm=tg.map(t=>sv(S,t)), fw=tg.map((t,i)=>i?Math.sqrt(Math.max((atm[i]**2*t-atm[i-1]**2*tg[i-1])/(t-tg[i-1]),0)):atm[0]);
    plot('vs-3',[line(tg,atm.map(x=>Math.round(x*1e6)/1e4),'Spot ATM vol',0),line(tg,fw.map(x=>Math.round(x*1e6)/1e4),'Forward vol (1-week steps)',1,{line:{color:c.s[1],width:1.6,shape:'hv'}})],L('Maturity (years)','Vol (%)',{yaxis:ax('Vol (%)',{tickformat:'.1f'})}));
    const w=tg.map((t,i)=>atm[i]**2*t), arb=w.some((x,i)=>i&&x<w[i-1]-1e-12);
    plot('vs-5',[line(tg,w,'w(T)',0,{fill:'tozeroy',fillcolor:'rgba(255,160,40,.10)'})],L('Maturity (years)','σ²T',{showlegend:false}));
    // density
    const sA=Math.max(sv(S,T),.05)*Math.sqrt(T), kk=lin(S*Math.exp(-4.5*sA),S*Math.exp(3.5*sA),301), h=kk[1]-kk[0];
    const call=K=>E.bs(S,K,T,0,0,sv(K,T),1), vA=sv(S,T);
    const dens=kk.map(K=>(call(K+h)-2*call(K)+call(K-h))/(h*h)), logn=kk.map(K=>{const s=vA*Math.sqrt(T);return E.npdf((Math.log(K/S)+.5*s*s)/s)/(K*s);});
    plot('vs-4',[line(kk,dens,'Implied by the smile',0,{fill:'tozeroy',fillcolor:'rgba(255,160,40,.10)'}),line(kk,logn,'Lognormal at ATM vol',1,{line:{color:c.s[1],width:2,dash:'dash'}})],L('S at maturity','Density'));
    const pS=K=>1+(call(K+.01)-call(K-.01))/.02, pL=K=>E.ncdf((Math.log(K/S)+.5*vA*vA*T)/(vA*Math.sqrt(T)));
    kpis('vs-k',[['ATM vol, selected T',pc(sv(S,T),1),`T = ${f(T)}y`,1],['σ at K = 80',pc(sv(80,T),1),''],['σ at K = 120',pc(sv(120,T),1),''],['Skew 90 − 110',f((sv(90,T)-sv(110,T))*100,2)+' pts',''],['P(S_T < 80)',pc(pS(80),1),`flat vol: ${pc(pL(80),1)}`],['Calendar arbitrage',arb?'Yes':'None','ATM total variance']]);
  }
  return up;
});

// ---------- 5. Exotics ----------
tab('exotics','Exotic options',el=>{
  const st={prod:'barrier',S:100,K:100,T:1,v:.25,r:.03,q:0,cp:1,H:85,kind:'do',mon:0,skw:.25,eps:2,n:12,paths:20000,S2:100,v2:.3,rho:.5,q2:0,alpha:1,T1:.5,nres:4,vsk:.25,vcurv:0};
  el.innerHTML=`<div class="lay"><aside class="ctl" id="ex-c"></aside><div>
   <div class="kpis" id="ex-k"></div><div class="sub" id="ex-s"></div>
   <div class="grid2">${fig('ex-1','<span id="ex-t1"></span>','<span id="ex-d1"></span>')}${fig('ex-2','<span id="ex-t2"></span>','<span id="ex-d2"></span>')}</div>
   <p class="note" id="ex-n"></p></div></div>`;
  const PR=[['barrier','Barrier (knock-in / knock-out)'],['digital','Digital (cash-or-nothing)'],['touch','One-touch'],['asian','Asian (average price)'],['margrabe','Exchange option (Margrabe)'],['fwd','Forward start & cliquet'],['vswap','Variance swap']];
  const base=[SEL('prod','Product',PR),N_('S','Spot S',50,150,.5),N_('K','Strike K',50,150,.5),N_('T','Maturity T',.05,3,.05,'years'),P_('v','Volatility σ',5,80,.5),P_('r','Rate r',0,8,.1),P_('q','Dividend yield q',0,8,.1)];
  const cp=SEL('cp','Call or put',[[1,'Call'],[-1,'Put']]);
  const extra={barrier:[cp,H('Barrier'),SEL('kind','Type',[['do','Down-and-out'],['di','Down-and-in'],['uo','Up-and-out'],['ui','Up-and-in']]),N_('H','Barrier level H',50,160,.5),SEL('mon','Monitoring',[[0,'Continuous'],[252,'Daily'],[52,'Weekly'],[12,'Monthly']])],
    digital:[cp,H('Hedging and smile'),N_('eps','Call-spread width',.5,10,.5),N_('skw','Skew slope −∂σ/∂ln K',0,1,.01)],
    touch:[H('Barrier'),N_('H','Touch level H',50,160,.5)],
    asian:[cp,H('Averaging'),N_('n','Number of fixings',2,260,1),N_('paths','Monte Carlo paths',1000,100000,1000)],
    margrabe:[H('Second asset'),N_('S2','Asset 2 price S₂',50,150,.5),P_('v2','Asset 2 vol σ₂',5,80,.5),N_('rho','Correlation ρ',-1,1,.05),P_('q2','Asset 2 yield q₂',0,8,.1)],
    fwd:[cp,H('Forward start'),N_('alpha','Strike as % of S(T₁)',.7,1.3,.01),N_('T1','Strike set at T₁',0,2.9,.05,'years'),N_('nres','Cliquet resets',1,24,1)],
    vswap:[H('Smile used for the strip'),N_('vsk','Skew slope',0,1,.01),N_('vcurv','Curvature',0,2,.05)]};
  const ctl=document.getElementById('ex-c');
  const mk=()=>controls(ctl,'ex',[...base.slice(0,1),...base.slice(1).filter(d=>!(st.prod==='vswap'&&(d.k==='K'))&&!(st.prod==='margrabe'&&d.k==='K')),...extra[st.prod]],st,k=>{if(k==='prod'){if(st.prod==='barrier'&&st.kind[0]==='d'&&st.H>=st.S)st.H=85;mk();}sched(up);});
  mk();
  const T_=(a,b,c,d,n)=>{document.getElementById('ex-t1').innerHTML=UP(a);document.getElementById('ex-d1').innerHTML=b;document.getElementById('ex-t2').innerHTML=UP(c);document.getElementById('ex-d2').innerHTML=d;document.getElementById('ex-n').innerHTML=n;document.getElementById('ex-s').textContent='';};
  function up(){
    const s=st,{S,K,T,v,r,q}=s, c=th(), xs=lin(S*.5,S*1.5,161);
    if(s.prod==='barrier'){
      const Hx=s.mon?E.bgkShift(s.H,S,v,1/s.mon):s.H, comp=s.kind[0]+(s.kind[1]==='i'?'o':'i');
      const b=x=>E.barrier(x,K,Hx,T,r,q,v,s.cp,s.kind), bc=x=>E.barrier(x,K,Hx,T,r,q,v,s.cp,comp), van=E.bs(S,K,T,r,q,v,s.cp);
      const nm={do:'Down-and-out',di:'Down-and-in',uo:'Up-and-out',ui:'Up-and-in'};
      kpis('ex-k',[[nm[s.kind]+(s.cp>0?' call':' put'),f(b(S),3),`${pc(1-b(S)/van,1)} cheaper than vanilla`,1],['Vanilla',f(van,3),''],[nm[comp],f(bc(S),3),'complementary barrier'],['In + out − vanilla',f(b(S)+bc(S)-van,6),'in–out parity'],['Effective barrier',f(Hx,2),s.mon?'BGK shift for discrete monitoring':'continuous']]);
      T_('Price against spot','Barrier option, its complement and the vanilla. They always add up: in + out = vanilla.','Delta of the barrier option','Near the barrier delta can jump or flip sign: the hedging problem dealers charge for.',
        '<b>Pricing.</b> Reiner–Rubinstein closed forms (continuous monitoring, no rebate). Discrete monitoring uses the Broadie–Glasserman–Kou shift H·e<sup>±0.5826σ√Δt</sup>. Knock-outs are cheaper because they can die; reverse knock-outs (barrier in the money, e.g. up-and-out call) have the nastiest gamma. Gap risk: a jump through the barrier (CHF, January 2015) cannot be hedged.');
      plot('ex-1',[line(xs,xs.map(b),nm[s.kind],0),line(xs,xs.map(bc),nm[comp],1),dash(xs,xs.map(x=>E.bs(x,K,T,r,q,v,s.cp)),'Vanilla',c.ink),dot(S,b(S),'Now',0)],L('Spot S','Value',{shapes:[{type:'line',x0:Hx,x1:Hx,yref:'paper',y0:0,y1:1,line:{color:c.s[4],width:1.5,dash:'dot'}}],annotations:[{x:Hx,yref:'paper',y:1,text:'barrier',showarrow:false,yanchor:'bottom',font:{size:11,color:c.mute}}]}));
      const dl=xs.map(x=>(b(x+.01)-b(x-.01))/.02);
      plot('ex-2',[line(xs,dl,'Barrier delta',0),line(xs,xs.map(x=>E.greeks(x,K,T,r,q,v,s.cp).delta),'Vanilla delta',1,{line:{color:c.s[1],width:2,dash:'dash'}})],L('Spot S','Delta'));
    } else if(s.prod==='digital'){
      const d0=E.digital(S,K,T,r,q,v,s.cp), vg=E.greeks(S,K,T,r,q,v,1).vega, adj=d0+s.cp*vg*s.skw/K, e=s.eps;
      const cs=x=>s.cp>0?(E.bs(x,K-e/2,T,r,q,v,1)-E.bs(x,K+e/2,T,r,q,v,1))/e:(E.bs(x,K+e/2,T,r,q,v,-1)-E.bs(x,K-e/2,T,r,q,v,-1))/e;
      kpis('ex-k',[['Digital, flat vol',f(d0,4),'e^{−rT}N(±d₂)',1],['With skew',f(adj,4),'− vega·∂σ/∂K'],['Call-spread replica',f(cs(S),4),`width ${f(e,1)}, scaled 1/width`],['Digital delta',f((E.digital(S+.01,K,T,r,q,v,s.cp)-E.digital(S-.01,K,T,r,q,v,s.cp))/.02,4),'per $1'],['Vanilla vega at K',f(vg/100,3),'per vol pt']]);
      T_('Price against spot','Digital against its call-spread replication. The spread is the practical hedge and over-hedges the payoff.','Digital delta as expiry approaches','The spike at the strike is pin risk: a tiny move flips a full payout.',
        '<b>Pricing.</b> Cash-or-nothing pays 1 if in the money: e<sup>−rT</sup>N(d₂). With a smile, digital = −∂C/∂K = flat price − vega·∂σ/∂K, so a negative equity skew makes digital calls dearer than the flat-vol price. Dealers hedge with a tight call spread and charge for the width.');
      plot('ex-1',[line(xs,xs.map(x=>E.digital(x,K,T,r,q,v,s.cp)),'Digital (flat vol)',0),line(xs,xs.map(cs),'Call-spread replica',1,{line:{color:c.s[1],width:2,dash:'dash'}}),dash(xs,xs.map(x=>(s.cp*(x-K)>0)?1:0),'Payoff',c.ink),dot(S,d0,'Now',0)],L('Spot S','Value'));
      const tt=[T,T/4,7/365].filter((x,i,a)=>a.indexOf(x)===i);
      plot('ex-2',tt.map((t,i)=>line(xs,xs.map(x=>(E.digital(x+.01,K,t,r,q,v,s.cp)-E.digital(x-.01,K,t,r,q,v,s.cp))/.02),`τ = ${t<.05?f(t*365,0)+' days':f(t)+'y'}`,i)),L('Spot S','Delta'));
    } else if(s.prod==='touch'){
      const ot=E.oneTouch(S,s.H,T,r,q,v), dg=E.digital(S,s.H,T,r,q,v,s.H>S?1:-1);
      kpis('ex-k',[['One-touch',f(ot,4),'pays 1 at expiry if H is hit',1],['Digital at H',f(dg,4),'European, same level'],['2 × digital',f(2*dg,4),'reflection rule of thumb'],['Ratio touch / digital',f(ot/dg,2),'≈ 2 when drift is small']]);
      T_('Price against spot','One-touch against the European digital struck at the barrier and twice that digital.','Price against maturity','Longer time gives more chances to touch.',
        '<b>Reflection principle.</b> Without drift, P(max of W over [0,T] ≥ A) = 2·P(W<sub>T</sub> ≥ A): every path that touches and ends below has a mirror path that ends above. So a one-touch is worth about two digitals. With drift the closed form adds a correction term e<sup>2νx/σ²</sup>.');
      const xx=s.H>S?lin(S*.5,s.H,120):lin(s.H,S*1.5,120);
      plot('ex-1',[line(xx,xx.map(x=>E.oneTouch(x,s.H,T,r,q,v)),'One-touch',0),line(xx,xx.map(x=>2*E.digital(x,s.H,T,r,q,v,s.H>S?1:-1)),'2 × digital',1),line(xx,xx.map(x=>E.digital(x,s.H,T,r,q,v,s.H>S?1:-1)),'Digital',2),dot(S,ot,'Now',0)],L('Spot S','Value'));
      const tt=lin(.02,3,100);
      plot('ex-2',[line(tt,tt.map(t=>E.oneTouch(S,s.H,t,r,q,v)),'One-touch',0),line(tt,tt.map(t=>E.digital(S,s.H,t,r,q,v,s.H>S?1:-1)),'Digital',2)],L('Maturity (years)','Value'));
    } else if(s.prod==='asian'){
      const n=Math.round(s.n), geo=E.asianGeo(S,K,T,r,q,v,n,s.cp), lev=E.asianLevy(S,K,T,r,q,v,n,s.cp), van=E.bs(S,K,T,r,q,v,s.cp);
      const mc=E.asianMC(S,K,T,r,q,v,n,Math.round(s.paths),11,s.cp);
      kpis('ex-k',[['Arithmetic Asian (MC + control)',f(mc.cv,4),`± ${f(1.96*mc.seCV,4)} (95%)`,1],['Plain Monte Carlo',f(mc.plain,4),`± ${f(1.96*mc.sePlain,4)}`],['Geometric (Kemna–Vorst)',f(geo,4),'exact, the control variate'],['Moment-matching approx.',f(lev,4),'lognormal fit (Lévy)'],['Vanilla',f(van,4),''],['Variance reduction',f((mc.sePlain/mc.seCV)**2,0)+'×',`correlation ${f(mc.corr,4)}`]]);
      T_('Price against volatility','The average is less volatile than the final price, so Asians are cheaper: effective vol ≈ σ/√3 for continuous averaging.','Monte Carlo: plain against control variate','95% intervals as the number of paths grows. The geometric Asian, priced exactly, absorbs almost all the noise.',
        '<b>Kemna–Vorst.</b> The geometric average of lognormals is lognormal, with mean ln S + (b − σ²/2)T(n+1)/(2n) and variance σ²T(n+1)(2n+1)/(6n²). By AM–GM, geometric ≤ arithmetic path by path, so the geometric call is a lower bound. Control variate: estimate = MC<sub>arith</sub> − β(MC<sub>geo</sub> − exact<sub>geo</sub>).');
      const vv=lin(.05,.8,40);
      plot('ex-1',[line(vv.map(x=>x*100),vv.map(x=>E.bs(S,K,T,r,q,x,s.cp)),'Vanilla',2),line(vv.map(x=>x*100),vv.map(x=>E.asianLevy(S,K,T,r,q,x,n,s.cp)),'Arithmetic (approx.)',0),line(vv.map(x=>x*100),vv.map(x=>E.asianGeo(S,K,T,r,q,x,n,s.cp)),'Geometric',1),dot(v*100,mc.cv,'MC',0)],L('Volatility (%)','Value'));
      const Ps=[500,1000,2000,5000,10000,20000].filter(p=>p<=s.paths*1.01); const res=Ps.map((p,i)=>E.asianMC(S,K,T,r,q,v,n,p,100+i,s.cp));
      plot('ex-2',[{x:Ps,y:res.map(o=>o.plain),name:'Plain MC',type:'scatter',mode:'markers+lines',line:{color:c.s[1],width:1.5},marker:{size:8},error_y:{type:'data',array:res.map(o=>1.96*o.sePlain),color:c.s[1]}},{x:Ps,y:res.map(o=>o.cv),name:'Control variate',type:'scatter',mode:'markers+lines',line:{color:c.s[0],width:1.5},marker:{size:8},error_y:{type:'data',array:res.map(o=>1.96*o.seCV),color:c.s[0]}}],L('Paths','Estimate',{xaxis:ax('Paths',{type:'log'})}));
    } else if(s.prod==='margrabe'){
      const m=E.margrabe(S,s.S2,T,q,s.q2,v,s.v2,s.rho);
      kpis('ex-k',[['Exchange option',f(m.price,4),'right to swap S₂ for S₁',1],['Spread vol σ_Y',pc(m.vol,1),'√(σ₁² + σ₂² − 2ρσ₁σ₂)'],['Option on S₁ struck at S₂',f(E.bs(S,s.S2,T,r,q,v,1),4),'if S₂ were fixed'],['Rate r',pc(r,1),'drops out of the price']]);
      T_('Price against correlation','High correlation makes the two assets move together, so the option to swap them is cheap.','Price against S₁ / S₂','Homogeneous of degree one: only the ratio and the spread vol matter.',
        '<b>Change of numeraire.</b> Using S₂ as numeraire, Y = S₁/S₂ is a martingale, so V = S₁e<sup>−q₁T</sup>N(d₊) − S₂e<sup>−q₂T</sup>N(d₋) with σ<sub>Y</sub>. The interest rate disappears entirely.');
      const rr=lin(-1,1,81);
      plot('ex-1',[line(rr,rr.map(x=>E.margrabe(S,s.S2,T,q,s.q2,v,s.v2,x).price),'Exchange option',0),dot(s.rho,m.price,'Now',0)],L('Correlation ρ','Value',{showlegend:false}));
      const rs=lin(.5,1.5,81);
      plot('ex-2',[line(rs,rs.map(x=>E.margrabe(x*s.S2,s.S2,T,q,s.q2,v,s.v2,s.rho).price),'Value',0),dash(rs,rs.map(x=>Math.max(x*s.S2-s.S2,0)),'Payoff',c.ink)],L('S₁ / S₂','Value'));
    } else if(s.prod==='fwd'){
      const T1=Math.min(s.T1,T-.01), fs=E.fwdStart(S,s.alpha,T1,T,r,q,v,s.cp), nr=Math.round(s.nres), dT=T/nr;
      let cl=0; for(let i=0;i<nr;i++) cl+=E.fwdStart(S,s.alpha,i*dT,(i+1)*dT,r,q,v,s.cp);
      kpis('ex-k',[['Forward-start option',f(fs,4),`strike ${pc(s.alpha,0)} of S at T₁ = ${f(T1)}y`,1],['Equivalent today',f(E.bs(S,S*s.alpha,T-T1,r,q,v,s.cp),4),'same tenor starting now'],['Cliquet, '+nr+' resets',f(cl,4),'sum of forward starts'],['Vanilla to T',f(E.bs(S,S*s.alpha,T,r,q,v,s.cp),4),'']]);
      T_('Price against strike-setting date','Value of the forward start falls as T₁ approaches T: less option tenor remains.','Cliquet value against number of resets','More resets = more short options summed. Each one depends on forward vol and forward skew.',
        '<b>Homogeneity.</b> A forward-start option struck at αS(T₁) is worth S(0)e<sup>−qT₁</sup>·c<sup>BS</sup>(1, α, T − T₁): it is S(T₁) units of an option with spot 1. Under Black–Scholes it only needs the forward vol σ(T₁,T); in practice it also needs the forward skew, which today\'s surface does not pin down.');
      const tt=lin(0,T-.01,80);
      plot('ex-1',[line(tt,tt.map(t=>E.fwdStart(S,s.alpha,t,T,r,q,v,s.cp)),'Forward start',0),dot(T1,fs,'Now',0)],L('T₁ (years)','Value',{showlegend:false}));
      const nn=Array.from({length:24},(_,i)=>i+1);
      plot('ex-2',[{type:'bar',x:nn,y:nn.map(k=>{let a=0;for(let i=0;i<k;i++)a+=E.fwdStart(S,s.alpha,i*T/k,(i+1)*T/k,r,q,v,s.cp);return a;}),marker:{color:nn.map(k=>k===nr?c.ink:c.s[0])},hovertemplate:'%{x} resets: %{y:.3f}<extra></extra>'}],L('Number of resets','Cliquet value',{showlegend:false,hovermode:'closest',bargap:.25}));
    } else if(s.prod==='vswap'){
      const F=S*Math.exp((r-q)*T), vol=K=>Math.max(.01,v-s.vsk*Math.log(K/F)+s.vcurv*Math.log(K/F)**2);
      const kvar=(sk,cu)=>{const lo=F*Math.exp(-7*v*Math.sqrt(T)-.5),hi=F*Math.exp(7*v*Math.sqrt(T)+.5),n=800,h=(hi-lo)/n;let a=0;for(let i=0;i<=n;i++){const K=lo+i*h,vv=Math.max(.01,v-sk*Math.log(K/F)+cu*Math.log(K/F)**2),o=K<F?E.bs(S,K,T,r,q,vv,-1):E.bs(S,K,T,r,q,vv,1);a+=(i===0||i===n?.5:1)*o/(K*K);}return 2*Math.exp(r*T)/T*a*h;};
      const kv=kvar(s.vsk,s.vcurv);
      kpis('ex-k',[['Fair variance strike',f(Math.sqrt(kv)*100,2)+' vol',`K_var = ${f(kv,5)}`,1],['ATM implied vol',f(v*100,2)+' vol',''],['Convexity gap',f((Math.sqrt(kv)-v)*100,2)+' pts','strike above ATM because of skew'],['Variance notional',f(1e5/(2*Math.sqrt(kv)*100),0),'for $100k vega notional']]);
      T_('Replicating strip: OTM option weights','Each strike contributes its OTM option price divided by K². Low strikes weigh more, so the skew lifts the strike.','Variance-swap strike against skew','Without skew the fair strike sits at ATM vol (plus a small curvature term).',
        '<b>Carr–Madan.</b> σ²<sub>real</sub>T = 2[∫dS/S − ln(S<sub>T</sub>/S₀)]: a log contract plus a delta hedge. The log contract is a strip of OTM options weighted 1/K², giving K<sub>var</sub> = (2e<sup>rT</sup>/T)[∫₀<sup>F</sup>P(K)/K² dK + ∫<sub>F</sub><sup>∞</sup>C(K)/K² dK]. Vega notional = 2·K<sub>vol</sub>·variance notional.');
      const kk=lin(F*Math.exp(-3*v*Math.sqrt(T)),F*Math.exp(3*v*Math.sqrt(T)),70);
      plot('ex-1',[{type:'bar',x:kk,y:kk.map(K=>(K<F?E.bs(S,K,T,r,q,vol(K),-1):E.bs(S,K,T,r,q,vol(K),1))/(K*K)*1e4),marker:{color:kk.map(K=>K<F?c.s[1]:c.s[0])},hovertemplate:'K %{x:.1f}: %{y:.3f}<extra></extra>'}],L('Strike K','OTM price / K² (×10⁴)',{showlegend:false,hovermode:'closest',bargap:.1}));
      const sk=lin(0,.8,30);
      plot('ex-2',[line(sk,sk.map(x=>Math.sqrt(kvar(x,s.vcurv))*100),'√K_var',0),dash(sk,sk.map(()=>v*100),'ATM vol',c.ink),dot(s.vsk,Math.sqrt(kv)*100,'Now',0)],L('Skew slope','Vol points'));
    }
  }
  return up;
});

// ---------- 6. Models & numerics ----------
tab('models','Models & numerics',el=>{
  const st={sec:'bin',S:100,K:100,T:1,v:.2,r:.05,q:0,cp:-1,Nmax:200,Pmax:50000,anti:0,seed:3,kappa:1.5,theta:.04,sv:.6,rho:-.7,v0:.04,HT:1,beta:.5,atm:.2,dd:.5};
  el.innerHTML=`<div class="lay"><aside class="ctl" id="md-c"></aside><div><div class="kpis" id="md-k"></div>
   <div class="grid2">${fig('md-1','<span id="md-t1"></span>','<span id="md-d1"></span>')}${fig('md-2','<span id="md-t2"></span>','<span id="md-d2"></span>')}</div><p class="note" id="md-n"></p></div></div>`;
  const sec=SEL('sec','Topic',[['bin','Binomial tree (CRR)'],['mc','Monte Carlo convergence'],['hes','Heston stochastic vol'],['cev','CEV & displaced diffusion']]);
  const bs=[N_('S','Spot S',50,150,.5),N_('K','Strike K',50,150,.5),N_('T','Maturity',.1,3,.05,'years'),P_('v','Volatility σ',5,80,.5),P_('r','Rate r',0,10,.1)];
  const D={bin:[sec,SEL('cp','Option',[[1,'Call'],[-1,'Put']]),...bs,P_('q','Dividend yield q',0,10,.1),N_('Nmax','Max steps N',10,400,10)],
    mc:[sec,...bs,N_('Pmax','Max paths',1000,200000,1000),SEL('anti','Antithetic variates',[[0,'Off'],[1,'On']]),N_('seed','Random seed',1,99,1)],
    hes:[sec,H('Heston parameters'),N_('kappa','Mean reversion κ',.1,6,.1),P_('theta','Long-run variance θ',.5,25,.1,'(σ² in %)'),N_('sv','Vol of vol σ_v',.05,1.5,.05),N_('rho','Correlation ρ',-.95,.95,.05),P_('v0','Initial variance v₀',.5,25,.1,'(σ² in %)'),N_('HT','Selected maturity',.1,3,.1,'years')],
    cev:[sec,P_('atm','Target ATM vol',5,60,.5),N_('beta','CEV exponent β',0,1,.05),N_('dd','Displacement d / F',0,2,.05),N_('T','Maturity',.1,3,.05,'years')]};
  const ctl=document.getElementById('md-c'); const mk=()=>controls(ctl,'md',D[st.sec],st,k=>{if(k==='sec')mk();sched(up);}); mk();
  const T_=(a,b,c,d,n)=>{['md-t1','md-d1','md-t2','md-d2','md-n'].forEach((id,i)=>document.getElementById(id).innerHTML=(i===0||i===2)?UP([a,b,c,d,n][i]):[a,b,c,d,n][i]);};
  function up(){
    const s=st, c=th();
    if(s.sec==='bin'){
      const {S,K,T,v,r,q,cp}=s, Nm=Math.round(s.Nmax), b=E.bs(S,K,T,r,q,v,cp), Ns=[]; for(let n=2;n<=Nm;n++) Ns.push(n);
      const eu=Ns.map(n=>E.crr(S,K,T,r,q,v,n,cp,false)), am=Ns.map(n=>E.crr(S,K,T,r,q,v,n,cp,true)), e=eu[eu.length-1], a=am[am.length-1];
      kpis('md-k',[['American (CRR)',f(a,4),`N = ${Nm}`,1],['European (CRR)',f(e,4),''],['Black–Scholes',f(b,4),'closed form'],['Tree error',f(e-b,5),'oscillates, shrinks like 1/N'],['Early-exercise premium',f(a-e,4),cp>0&&q===0?'zero: never exercise a call early without dividends':'']]);
      T_('Price against number of steps','The tree zig-zags towards Black–Scholes as N grows (odd/even oscillation).','Early-exercise premium against spot','American − European with N = 150. Deep ITM puts are worth exercising early to earn interest on K.',
        '<b>Cox–Ross–Rubinstein.</b> u = e<sup>σ√Δt</sup>, d = 1/u, q = (e<sup>(r−q)Δt</sup> − d)/(u − d). Price backwards: f = e<sup>−rΔt</sup>[q f<sub>u</sub> + (1 − q) f<sub>d</sub>]; American: max(continuation, exercise) at each node. Delta at each node is (f<sub>u</sub> − f<sub>d</sub>)/(S<sub>u</sub> − S<sub>d</sub>), the discrete parent of ∂C/∂S.');
      plot('md-1',[line(Ns,eu,'European tree',0),line(Ns,am,'American tree',1),dash(Ns,Ns.map(()=>b),'Black–Scholes',c.ink)],L('Steps N','Price'));
      const xs=lin(S*.6,S*1.4,33);
      plot('md-2',[line(xs,xs.map(x=>E.crr(x,K,T,r,q,v,150,cp,true)-E.crr(x,K,T,r,q,v,150,cp,false)),'Premium',0,{fill:'tozeroy',fillcolor:'rgba(255,160,40,.12)'})],L('Spot S','American − European',{showlegend:false}));
    } else if(s.sec==='mc'){
      const {S,K,T,v,r}=s, P=Math.round(s.Pmax), g=E.gauss(E.rng(s.seed)), b=E.bs(S,K,T,r,0,v,1), df=Math.exp(-r*T), dr=(r-.5*v*v)*T, vs=v*Math.sqrt(T);
      let sm=0,s2=0; const xs=[],ys=[],lo=[],hi=[],er=[],se=[]; let next=100;
      for(let i=1;i<=P;i++){ const z=g(); let y=df*Math.max(S*Math.exp(dr+vs*z)-K,0); if(s.anti) y=.5*(y+df*Math.max(S*Math.exp(dr-vs*z)-K,0)); sm+=y; s2+=y*y;
        if(i>=next||i===P){const m=sm/i, sd=Math.sqrt(Math.max(s2/i-m*m,0)/i); xs.push(i);ys.push(m);lo.push(m-1.96*sd);hi.push(m+1.96*sd);er.push(Math.abs(m-b));se.push(sd); next=Math.ceil(next*1.15);} }
      const m=ys[ys.length-1], sd=se[se.length-1];
      kpis('md-k',[['Monte Carlo estimate',f(m,4),`± ${f(1.96*sd,4)} (95%)`,1],['Black–Scholes',f(b,4),''],['Error',f(m-b,4),`${f((m-b)/sd,2)} standard errors`],['Standard error',f(sd,4),`${P.toLocaleString()} ${s.anti?'antithetic pairs':'paths'}`]]);
      T_('Running estimate with 95% band','The band narrows like 1/√P: four times the paths to halve the error.','Error and standard error against paths','Log–log scale. The dashed reference line has slope −½.',
        '<b>Monte Carlo.</b> Price = e<sup>−rT</sup>·average payoff over simulated S<sub>T</sub> = S₀exp((r − σ²/2)T + σ√T·Z). Standard error = sd/√P, so accuracy is bought with paths, not time steps (for a European payoff one step is exact). Antithetic variates pair Z with −Z to cancel part of the noise.');
      plot('md-1',[{x:xs,y:hi,type:'scatter',mode:'lines',line:{width:0},showlegend:false,hoverinfo:'skip'},{x:xs,y:lo,type:'scatter',mode:'lines',line:{width:0},fill:'tonexty',fillcolor:'rgba(255,160,40,.16)',name:'95% band',hoverinfo:'skip'},line(xs,ys,'Estimate',0),dash(xs,xs.map(()=>b),'Black–Scholes',c.ink)],L('Paths','Price',{xaxis:ax('Paths',{type:'log'})}));
      plot('md-2',[line(xs,er,'|Error|',1,{line:{color:c.s[1],width:1.2}}),line(xs,se,'Standard error',0),dash(xs,xs.map(x=>se[0]*Math.sqrt(xs[0]/x)),'1/√P reference',c.mute)],L('Paths','Error',{xaxis:ax('Paths',{type:'log'}),yaxis:ax('Error',{type:'log'})}));
    } else if(s.sec==='hes'){
      const p={kappa:s.kappa,theta:s.theta,sigma:s.sv,rho:s.rho,v0:s.v0}, F=100, ks=lin(65,140,31), Ts=[s.HT,.25,2].map(x=>+x.toFixed(2));
      const sm=t=>{const cc=E.hestonCalls(F,ks,t,p);return ks.map((K,i)=>E.blackIV(cc[i],F,K,t,1)*100);};
      const sms=Ts.map(sm), iv=t=>E.blackIV(E.hestonCallFwd(F,F,t,p),F,F,t,1);
      const fel=2*s.kappa*s.theta>=s.sv*s.sv, c3=E.hestonCalls(F,[90,110],s.HT,p), i90=E.blackIV(c3[0],F,90,s.HT,1), i110=E.blackIV(c3[1],F,110,s.HT,1);
      kpis('md-k',[['ATM implied vol',pc(iv(s.HT),2),`T = ${s.HT}y`,1],['Skew 90 − 110',f((i90-i110)*100,2)+' pts','negative ρ tilts it'],['√θ, √v₀',`${pc(Math.sqrt(s.theta),1)}, ${pc(Math.sqrt(s.v0),1)}`,'long-run and spot vol'],['Feller 2κθ ≥ σ_v²',fel?'Satisfied':'Violated',`${f(2*s.kappa*s.theta,3)} vs ${f(s.sv*s.sv,3)}`]]);
      T_('Heston implied-vol smile','Priced by Fourier inversion (Lewis formula) and inverted to Black vols. Forward = 100.','ATM implied vol term structure','Moves from √v₀ towards √θ at speed κ; vol of vol lowers ATM vol through convexity.',
        '<b>Heston.</b> dS/S = r dt + √V dW₁, dV = κ(θ − V)dt + σ<sub>v</sub>√V dW₂, corr(dW₁,dW₂) = ρ. ρ tilts the smile (negative ρ: equity skew, the leverage effect); σ<sub>v</sub> bends it (fatter wings); κ controls how fast this fades with maturity. The characteristic function is closed-form; vanillas come from one integral.');
      plot('md-1',Ts.map((t,i)=>line(ks,sms[i],`T = ${t}y${i?'':' (selected)'}`,i)),L('Strike K','Implied vol (%)'));
      const tt=[.1,.25,.5,.75,1,1.5,2,3];
      plot('md-2',[line(tt,tt.map(t=>iv(t)*100),'ATM vol',0,{mode:'lines+markers'}),dash(tt,tt.map(()=>Math.sqrt(s.theta)*100),'√θ',c.ink)],L('Maturity (years)','Implied vol (%)'));
    } else {
      const F=100, T=s.T, ks=lin(50,150,51), sc=s.atm*Math.pow(F,1-s.beta), d=s.dd*F, sdd=s.atm*F/(F+d);
      const cev=(K,b)=>E.cevIV(F,K,T,s.atm*Math.pow(F,1-b),b)*100, ddv=K=>E.blackIV(E.black(F+d,K+d,T,sdd),F,K,T,1)*100;
      kpis('md-k',[['CEV vol at K = 80',f(cev(80,s.beta),2)+'%',`β = ${s.beta}`,1],['CEV vol at K = 120',f(cev(120,s.beta),2)+'%',''],['Displaced at K = 80',f(ddv(80),2)+'%',`d = ${f(d,0)}`],['Displaced at K = 120',f(ddv(120),2)+'%','']]);
      T_('Local-vol style smiles','CEV (β) and displaced diffusion, both calibrated to the same ATM vol.','CEV smile for β = 0, ½, 1','β = 1 is lognormal (flat); β = 0 is normal (Bachelier): steepest skew.',
        '<b>CEV:</b> dF = σF<sup>β</sup>dW. Local vol σF<sup>β−1</sup> rises as F falls, so low strikes get higher implied vols (Hagan–Woodward approximation used here). <b>Displaced diffusion:</b> F + d is lognormal, which interpolates between lognormal (d = 0) and normal (d → ∞). Both produce a skew with one source of randomness, but the smile moves with spot in a way that differs from stochastic vol.');
      plot('md-1',[line(ks,ks.map(K=>cev(K,s.beta)),`CEV β = ${s.beta}`,0),line(ks,ks.map(ddv),`Displaced d/F = ${s.dd}`,1),dash(ks,ks.map(()=>s.atm*100),'Black (flat)',c.ink)],L('Strike K','Implied vol (%)'));
      plot('md-2',[0,.5,1].map((b,i)=>line(ks,ks.map(K=>cev(K,b)),`β = ${b}`,i)),L('Strike K','Implied vol (%)'));
    }
  }
  return up;
});

// ---------- 7. FX, rates, credit ----------
tab('fx-rates-credit','FX, rates & credit',el=>{
  const st={sec:'fx',S:1.10,K:1.10,T:.5,v:.08,rd:.04,rf:.025,cp:1,rr:-.01,bf:.003,sht:.025,lng:.035,hump:0,M:5,Kc:.03,vc:.25,Te:1,ten:5,vs:.2,lam:.02,R:.4,rc:.03,Mc:5,cpn:.01,ee:'swap',sig:.01};
  el.innerHTML=`<div class="lay"><aside class="ctl" id="fx-c"></aside><div><div class="kpis" id="fx-k"></div><div class="sub" id="fx-s"></div>
   <div class="grid2">${fig('fx-1','<span id="fx-t1"></span>','<span id="fx-d1"></span>')}${fig('fx-2','<span id="fx-t2"></span>','<span id="fx-d2"></span>')}<div class="fig wide" id="fx-w3"><h3 id="fx-t3"></h3><p id="fx-d3"></p><div class="ch" id="fx-3"></div></div></div><p class="note" id="fx-n"></p></div></div>`;
  const sec=SEL('sec','Market',[['fx','FX options (Garman–Kohlhagen)'],['ir','Rates: curve, caps, swaptions'],['cr','Credit: CDS & CVA']]);
  const D={fx:[sec,SEL('cp','Option',[[1,'EUR call / USD put'],[-1,'EUR put / USD call']]),N_('S','Spot EURUSD',.8,1.5,.0025),N_('K','Strike',.8,1.5,.0025),N_('T','Maturity',.05,3,.05,'years'),P_('rd','USD rate r_d',-1,8,.05),P_('rf','EUR rate r_f',-1,8,.05),H('Smile quotes'),P_('v','ATM vol',2,30,.1),{k:'rr',l:'25Δ risk reversal',mn:-5,mx:5,st:.05,sc:100,u:'vol pts'},{k:'bf',l:'25Δ butterfly',mn:0,mx:3,st:.05,sc:100,u:'vol pts'}],
    ir:[sec,H('Zero curve'),P_('sht','Short rate',-1,8,.05),P_('lng','Long rate',-1,8,.05),P_('hump','Hump',-3,3,.05),H('Cap / floor (quarterly)'),N_('M','Cap maturity',1,15,1,'years'),P_('Kc','Cap strike',.25,8,.05),P_('vc','Caplet vol (Black)',5,80,.5),H('Swaption (annual fixed)'),N_('Te','Option expiry',.25,10,.25,'years'),N_('ten','Swap tenor',1,20,1,'years'),P_('vs','Swaption vol (Black)',5,80,.5)],
    cr:[sec,P_('lam','Hazard rate λ',.1,15,.1),P_('R','Recovery R',0,90,1),P_('rc','Risk-free rate',0,8,.1),N_('Mc','CDS maturity',1,10,1,'years'),SEL('cpn','Standard coupon',[[.01,'100 bp'],[.05,'500 bp']]),H('CVA on a trade'),SEL('ee','Exposure profile',[['swap','Interest-rate swap'],['fwd','FX forward']]),P_('sig','Underlying vol (abs.)',.2,5,.1)]};
  const ctl=document.getElementById('fx-c'); const mk=()=>controls(ctl,'fx',D[st.sec],st,k=>{if(k==='sec')mk();sched(up);}); mk();
  const T_=(arr)=>['fx-t1','fx-d1','fx-t2','fx-d2','fx-t3','fx-d3','fx-n'].forEach((id,i)=>document.getElementById(id).innerHTML=[0,2,4].includes(i)?UP(arr[i]||''):(arr[i]||''));
  function up(){
    const s=st, c=th(); document.getElementById('fx-w3').hidden=s.sec==='fx'; document.getElementById('fx-s').textContent='';
    if(s.sec==='fx'){
      const {S,K,T,v,rd,rf,cp}=s, Fw=S*Math.exp((rd-rf)*T), G=E.greeks(S,K,T,rd,rf,v,cp);
      const smile=x=>v+2*s.rr*(.5-x)+16*s.bf*(x-.5)**2; // x=.25 → v+rr/2+bf ; x=.75 → v−rr/2+bf
      const Kx=x=>{const sg=smile(x);return Fw*Math.exp(-E.ninv(x)*sg*Math.sqrt(T)+.5*sg*sg*T);};
      const Katm=Fw*Math.exp(.5*v*v*T);
      kpis('fx-k',[['Option price',f(G.price*1e4,1)+' pips',`${pc(G.price/S,3)} of EUR notional`,1],['Forward',f(Fw,5),`${f((Fw-S)*1e4,1)} forward points`],['Spot delta',f(G.delta,4),'e^{−r_f T}N(d₁)'],['Forward delta',f(cp*E.ncdf(cp*G.d1),4),'N(d₁)'],['Premium-adjusted Δ',f(G.delta-G.price/S,4),'spot delta − premium/S'],['ATM strike (DNS)',f(Katm,5),'F·e^{σ²T/2}']]);
      document.getElementById('fx-s').textContent=`25Δ call vol ${pc(smile(.25),2)} at K ≈ ${f(Kx(.25),4)} · ATM ${pc(v,2)} · 25Δ put vol ${pc(smile(.75),2)} at K ≈ ${f(Kx(.75),4)}`;
      T_(['Price against spot (pips)','Garman–Kohlhagen: Black–Scholes with the foreign rate as dividend yield.','Smile built from ATM, risk reversal and butterfly','σ<sub>25C</sub> = ATM + BF + RR/2, σ<sub>25P</sub> = ATM + BF − RR/2. Markers at the three quoted points.','','',
        '<b>FX conventions.</b> Forward F = S·e<sup>(r<sub>d</sub>−r<sub>f</sub>)T</sup> (covered interest parity). The market quotes vols by delta, not strike: ATM (delta-neutral straddle), 25Δ risk reversal (skew: which side is bid) and 25Δ butterfly (wings). Strike from forward delta: K = F·exp(−N<sup>−1</sup>(Δ)σ√T + σ²T/2). Premium-adjusted deltas apply when the premium is paid in the foreign currency.']);
      const xs=lin(S*.85,S*1.15,121);
      plot('fx-1',[line(xs,xs.map(x=>E.bs(x,K,T,rd,rf,v,cp)*1e4),'Value',0),dash(xs,xs.map(x=>Math.max(cp*(x-K),0)*1e4),'Payoff',c.ink),dot(S,G.price*1e4,'Now',0)],L('Spot EURUSD','Pips'));
      const xg=lin(.05,.95,60);
      plot('fx-2',[line(xg.map(Kx),xg.map(x=>smile(x)*100),'Smile',0),{x:[.25,.5,.75].map(Kx),y:[.25,.5,.75].map(x=>smile(x)*100),text:['25Δ call','ATM','25Δ put'],mode:'markers+text',textposition:'top center',type:'scatter',marker:{size:10,color:c.s[1]},showlegend:false}],L('Strike','Implied vol (%)',{showlegend:false}));
    } else if(s.sec==='ir'){
      const cv={sht:s.sht,lng:s.lng,hump:s.hump,tau:2}, ps=E.parSwap(s.M,cv);
      const cap=E.capFloor(s.M,s.Kc,s.vc,cv,1), flo=E.capFloor(s.M,s.Kc,s.vc,cv,-1), sp=E.swaption(s.Te,s.ten,ps.rate,s.vs,cv,1);
      const swF=E.swaption(s.Te,s.ten,0,s.vs,cv,1).fwd, pay=E.swaption(s.Te,s.ten,swF,s.vs,cv,1), rec=E.swaption(s.Te,s.ten,swF,s.vs,cv,-1);
      kpis('fx-k',[[`${s.M}y par swap rate`,pc(ps.rate,3),`annuity ${f(ps.ann,3)}`,1],['Cap',bp(cap),`strike ${pc(s.Kc,2)}`],['Floor',bp(flo),''],['Cap − floor',bp(cap-flo),'= payer swap at strike'],['ATM payer swaption',bp(pay.price),`${s.Te}y × ${s.ten}y, fwd ${pc(swF,3)}`],['ATM receiver',bp(rec.price),'equal at the money']]);
      document.getElementById('fx-s').textContent='Prices in basis points of notional. Black (lognormal) model; rates must stay positive for it.';
      T_(['Zero curve, forwards and par swap rates','Discount factors P(t) = e<sup>−z(t)t</sup>; 3-month forwards F = [P(t)/P(t+¼) − 1]/¼.','Cap and floor against strike','Sum of caplets priced with Black on each forward. Their difference is a payer swap, whatever the vol.',`Swaption ${s.Te}y × ${s.ten}y against strike`,'Payer and receiver, Black on the forward swap rate times the annuity. The marker shows the ATM forward.',
        '<b>Rates toolkit.</b> Par swap rate = (1 − P(T))/Σ P(t<sub>j</sub>). Caplet = δ·P(t+δ)·Black(F, K, σ, t). Cap − floor = payer swap (parity). Payer swaption = A·Black(S<sub>fwd</sub>, K, σ, T<sub>e</sub>) with annuity A = Σ P(T<sub>e</sub>+j): the annuity is the numeraire, so the swap rate is a martingale under the swap measure. Curve: Nelson–Siegel-style with short, long and hump factors.']);
      const tt=lin(.25,30,120);
      plot('fx-1',[line(tt,tt.map(t=>E.zeroRate(t,cv)*100),'Zero rate',0),line(tt,tt.map(t=>((E.DF(t,cv)/E.DF(t+.25,cv)-1)/.25)*100),'3m forward',1),line(Array.from({length:30},(_,i)=>i+1),Array.from({length:30},(_,i)=>E.parSwap(i+1,cv).rate*100),'Par swap',2,{mode:'lines+markers',marker:{size:5}})],L('Maturity (years)','Rate (%)'));
      const kk=lin(.0025,.08,60);
      plot('fx-2',[line(kk.map(k=>k*100),kk.map(k=>E.capFloor(s.M,k,s.vc,cv,1)*1e4),'Cap',0),line(kk.map(k=>k*100),kk.map(k=>E.capFloor(s.M,k,s.vc,cv,-1)*1e4),'Floor',1),dot(s.Kc*100,cap*1e4,'Cap',0)],L('Strike (%)','Price (bp)'));
      plot('fx-3',[line(kk.map(k=>k*100),kk.map(k=>E.swaption(s.Te,s.ten,k,s.vs,cv,1).price*1e4),'Payer',0),line(kk.map(k=>k*100),kk.map(k=>E.swaption(s.Te,s.ten,k,s.vs,cv,-1).price*1e4),'Receiver',1),dot(swF*100,pay.price*1e4,'ATM',2,{marker:{size:11,color:c.ink}})],L('Strike (%)','Price (bp)'));
    } else {
      const {lam,R,rc,Mc,cpn,sig}=s, cd=E.cds(lam,R,rc,Mc,cpn);
      const dt=.25, n=Math.round(Mc/dt), ts=Array.from({length:n+1},(_,i)=>i*dt);
      const EE=t=>s.ee==='swap'?.3989*sig*Math.sqrt(t)*(Mc-t)/1:.3989*sig*10*Math.sqrt(t); // swap: duration-weighted; fwd: 10% vol scale
      let cva=0; for(let i=1;i<=n;i++){const t=ts[i]; cva+=(1-R)*EE(t-dt/2)*Math.exp(-rc*t)*(Math.exp(-lam*(t-dt))-Math.exp(-lam*t));}
      kpis('fx-k',[['Par CDS spread',bp(cd.par),`credit triangle λ(1−R) = ${bp(lam*(1-R))}`,1],['Risky annuity RPV01',f(cd.rpv01,3),'years'],['Upfront (buyer pays)',pc(cd.mtm,2),`at ${f(cpn*1e4,0)} bp coupon`],[`${Mc}y survival`,pc(Math.exp(-lam*Mc),1),`default prob. ${pc(1-Math.exp(-lam*Mc),1)}`],['CVA',bp(cva),`≈ ${bp(cva/cd.rpv01)} running`]]);
      T_(['Survival curve and default density','Flat hazard rate: Q(t) = e<sup>−λt</sup>.','Upfront against the market spread','Protection buyer\'s mark-to-market with a fixed standard coupon. Zero where par spread = coupon.','Expected exposure and CVA contributions','CVA = (1 − R)·Σ EE(t)·P(t)·[Q(t<sub>i−1</sub>) − Q(t<sub>i</sub>)]: exposure times discounting times the probability of default in each period.',
        '<b>CDS.</b> Protection leg = (1 − R)∫λe<sup>−(r+λ)t</sup>dt; premium leg = spread × RPV01. Par spread ≈ λ(1 − R), the credit triangle. Since 2009 contracts trade with standard 100 or 500 bp coupons plus an upfront. <b>CVA</b> is the price of counterparty default risk on a trade; exposure is approximated as 0.4·σ√t times the remaining duration for a swap (humped profile) or 0.4·σ√t for a forward (growing profile), per unit notional.']);
      const tt=lin(0,Mc,80);
      plot('fx-1',[line(tt,tt.map(t=>Math.exp(-lam*t)*100),'Survival Q(t) %',0),line(tt,tt.map(t=>lam*Math.exp(-lam*t)*100),'Default density (% per year)',1)],L('Years','%'));
      const sp=lin(.001,.12,60), mtm=x=>{const l=x/(1-R)*1.0; const o=E.cds(l,R,rc,Mc,cpn); return o.mtm;};
      plot('fx-2',[line(sp.map(x=>x*1e4),sp.map(x=>mtm(x)*100),`Coupon ${f(cpn*1e4,0)} bp`,0),line(sp.map(x=>x*1e4),sp.map(x=>{const o=E.cds(x/(1-R),R,rc,Mc,cpn===.01?.05:.01);return o.mtm*100;}),`Coupon ${cpn===.01?500:100} bp`,1),dot(cd.par*1e4,cd.mtm*100,'Now',0)],L('Market spread (bp)','Upfront (% of notional)'));
      plot('fx-3',[line(ts,ts.map(t=>EE(t)*1e4),'Expected exposure (bp of notional)',0,{fill:'tozeroy',fillcolor:'rgba(255,160,40,.12)'}),{type:'bar',x:ts.slice(1),y:ts.slice(1).map(t=>(1-R)*EE(t-dt/2)*Math.exp(-rc*t)*(Math.exp(-lam*(t-dt))-Math.exp(-lam*t))*1e4*10),name:'CVA contribution (×10)',marker:{color:c.s[1]}}],L('Years','bp'));
    }
  }
  return up;
});


const BRIEF={
'black-scholes':['The value of an option is the discounted risk-neutral expectation of its payoff. The Greeks measure how that value moves with each input: they are the risks a dealer must hedge.',
 ['Cut maturity to 0.05y: gamma becomes a spike at the strike. This is pin risk.','Raise volatility: the price curve lifts and the payoff kink disappears. Vega is largest at the money.','Plot Theta: time decay is fastest for at-the-money options close to expiry.','Change r and q: put–call parity still holds exactly (see the line under the tiles).']],
'trader':['A delta-hedged option is a bet on realised against implied volatility. Gamma earns money on every move, theta pays for it every day, and the hedger keeps the difference.',
 ['Set realised = implied: average P&L is about zero, and only hedging noise is left.','Realised 30%, implied 20%: the whole distribution shifts into profit.','Re-hedge weekly instead of daily: the average stays the same, but the spread widens.','Hedge with the realised-vol delta: the P&L becomes almost certain.']],
'strategies':['Strategies combine vanillas to isolate one view: direction, volatility, skew or the passage of time. The P&L map shows which of these the position really owns.',
 ['Long straddle: the map is green at both edges, so it is long volatility and long gamma.','Long butterfly: the mirror image, short volatility, paid for by theta.','Calendar spread: move Days forward to the front expiry to see the tent shape appear.','Risk reversal: little vega at the money, but a strong directional and skew exposure.']],
'vol-surface':['Implied volatility is a quoting convention. The surface encodes the distribution the market prices: the skew is the price of crash protection, and the term structure prices events.',
 ['Equity skew: compare the fat left tail of the density with the lognormal.','Earnings event: 1-week ATM vol jumps and forward vol spikes on the event date.','Set skew to 0 and raise curvature: a symmetric smile with fat tails on both sides.','Inverted term: short-dated vols above long-dated vols, as in a market stress.']],
'exotics':['Every exotic feature changes two things: the price (usually cheaper for the client) and the hedge (usually harder for the dealer). The second chart shows the hedging problem.',
 ['Barrier: move spot towards the barrier and watch delta jump. In + out always equals the vanilla.','Digital: shorten maturity. The delta spike shows why digitals are hedged with call spreads.','Asian: compare plain Monte Carlo with the control variate. The error falls by orders of magnitude.','Variance swap: raise the skew. The fair strike moves above ATM vol.']],
'models':['When no closed form exists, prices come from trees or simulation. When the smile matters, the model itself has to generate it.',
 ['Binomial: watch the odd/even zig-zag converge to Black–Scholes as N grows.','Monte Carlo: turn antithetic variates on and compare the standard error.','Heston: set ρ to 0 for a symmetric smile; raise vol of vol to lift both wings.','CEV: lower β towards 0, the normal model, for the steepest skew.']],
'fx-rates-credit':['It is the same Black machinery with different numeraires: the foreign rate acts as a dividend in FX, the annuity is the numeraire for swaptions, and a survival-weighted annuity prices CDS.',
 ['FX: make the risk reversal more negative. The put wing gets richer and the 25Δ put strike moves.','Rates: change the cap vol. Cap − floor stays equal to the swap value.','Swaptions: payer and receiver are equal at the money (put–call parity on the swap rate).','Credit: compare the par spread with λ(1 − R), the credit triangle. Then raise the recovery rate.']]};
function brief(id){const b=BRIEF[id];return `<div class="brief"><div><h5>KEY IDEA</h5><p>${b[0]}</p></div><div><h5>TRY THIS</h5><ol>${b[1].map(x=>`<li>${x}</li>`).join('')}</ol></div></div>`;}

// ================= routing =================
const nav=document.getElementById('nav'), host=document.getElementById('tabs');
nav.innerHTML=TABS.map((t,i)=>`<a href="#${t.id}" data-t="${t.id}"><b>${i+1})</b>${t.name}</a>`).join('');
{const ck=document.getElementById('clock');const tick=()=>{ck.textContent=new Date().toLocaleString('en-GB',{weekday:'short',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'}).toUpperCase();};tick();setInterval(tick,1000);}
host.innerHTML=TABS.map(t=>`<section id="sec-${t.id}" hidden></section>`).join('');
let cur=null;
function show(){
  const id=(location.hash||'').slice(1), t=TABS.find(x=>x.id===id)||TABS[0];
  TABS.forEach(x=>{document.getElementById('sec-'+x.id).hidden=x!==t; nav.querySelector(`[data-t="${x.id}"]`).toggleAttribute('aria-current',x===t); if(x===t) nav.querySelector(`[data-t="${x.id}"]`).setAttribute('aria-current','page');});
  if(!window.Plotly) return;
  if(!t.built){ const sec=document.getElementById('sec-'+t.id); t.up=t.build(sec); sec.querySelector('.lay > div').insertAdjacentHTML('afterbegin',brief(t.id)); t.built=true; }
  cur=t; t.up();
}
window.addEventListener('hashchange',show);
function start(){ const l=document.getElementById('loading'); if(l) l.remove(); show(); }
function redraw(){ if(cur) cur.up(); }
new MutationObserver(redraw).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',redraw);
if(window.Plotly) start(); else window.addEventListener('load',()=>{ if(window.Plotly) start(); else document.getElementById('loading').textContent='The charting library could not load. Reload the page to try again.'; });
show();
}
