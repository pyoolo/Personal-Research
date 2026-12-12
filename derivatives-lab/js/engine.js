/* Derivatives Lab — pricing engine (pure JS, no dependencies).
   Works in the browser (global E) and in Node (module.exports). */
// ===== Derivatives Lab pricing engine (pure JS, no deps) =====
const SQ2PI = 2.5066282746310002;
function npdf(x){ return Math.exp(-0.5*x*x)/SQ2PI; }
function ncdf(x){ // Hart / West double-precision
  const z=Math.abs(x); let c;
  if(z>37) c=0; else { const e=Math.exp(-z*z/2);
    if(z<7.07106781186547){
      const n=((((((0.0352624965998911*z+0.700383064443688)*z+6.37396220353165)*z+33.912866078383)*z+112.079291497871)*z+221.213596169931)*z+220.206867912376);
      const d=(((((((0.0883883476483184*z+1.75566716318264)*z+16.064177579207)*z+86.7807322029461)*z+296.564248779674)*z+637.333633378831)*z+793.826512519948)*z+440.413735824752);
      c=e*n/d;
    } else { let b=z+0.65; b=z+4/b; b=z+3/b; b=z+2/b; b=z+1/b; c=e/b/2.506628274631; }
  }
  return x>0?1-c:c;
}
function ninv(p){ // Acklam
  if(p<=0) return -1e10; if(p>=1) return 1e10;
  const a=[-39.69683028665376,220.9460984245205,-275.9285104469687,138.3577518672690,-30.66479806614716,2.506628277459239],
  b=[-54.47609879822406,161.5858368580409,-155.6989798598866,66.80131188771972,-13.28068155288572],
  c=[-0.007784894002430293,-0.3223964580411365,-2.400758277161838,-2.549732539343734,4.374664141464968,2.938163982698783],
  d=[0.007784695709041462,0.3224671290700398,2.445134137142996,3.754408661907416];
  const pl=0.02425; let q,r;
  if(p<pl){ q=Math.sqrt(-2*Math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1); }
  if(p>1-pl){ q=Math.sqrt(-2*Math.log(1-p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1); }
  q=p-0.5; r=q*q; return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1);
}

// Black-Scholes-Merton with continuous yield q. cp = +1 call, -1 put.
function bs(S,K,T,r,q,v,cp=1){
  if(T<=1e-10||v<=1e-10){ const F=S*Math.exp((r-q)*Math.max(T,0)); return Math.exp(-r*Math.max(T,0))*Math.max(cp*(F-K),0); }
  const sT=v*Math.sqrt(T), d1=(Math.log(S/K)+(r-q+0.5*v*v)*T)/sT, d2=d1-sT;
  return cp*(S*Math.exp(-q*T)*ncdf(cp*d1)-K*Math.exp(-r*T)*ncdf(cp*d2));
}
// Full Greeks (raw units: vega per 1.00 vol, theta per year, rho per 1.00 rate)
function greeks(S,K,T,r,q,v,cp=1){
  T=Math.max(T,1e-8); v=Math.max(v,1e-8);
  const sq=Math.sqrt(T), sT=v*sq, d1=(Math.log(S/K)+(r-q+0.5*v*v)*T)/sT, d2=d1-sT;
  const eq=Math.exp(-q*T), er=Math.exp(-r*T), nd1=npdf(d1);
  const price=cp*(S*eq*ncdf(cp*d1)-K*er*ncdf(cp*d2));
  const delta=cp*eq*ncdf(cp*d1);
  const gamma=eq*nd1/(S*sT);
  const vega=S*eq*nd1*sq;
  const theta=-S*eq*nd1*v/(2*sq) - cp*r*K*er*ncdf(cp*d2) + cp*q*S*eq*ncdf(cp*d1);
  const rho=cp*K*T*er*ncdf(cp*d2);
  const vanna=-eq*nd1*d2/v;
  const volga=vega*d1*d2/v;
  const charm = cp*q*eq*ncdf(cp*d1) - eq*nd1*(2*(r-q)*T-d2*sT)/(2*T*sT);
  return {price,delta,gamma,vega,theta,rho,vanna,volga,charm,d1,d2,Nd1:ncdf(d1),Nd2:ncdf(d2)};
}
function black(F,K,T,v,cp=1,df=1){
  if(T<=1e-10||v<=1e-10) return df*Math.max(cp*(F-K),0);
  const sT=v*Math.sqrt(T), d1=(Math.log(F/K)+0.5*sT*sT)/sT, d2=d1-sT;
  return df*cp*(F*ncdf(cp*d1)-K*ncdf(cp*d2));
}
function impliedVol(price,S,K,T,r,q,cp=1){
  const intr=Math.max(cp*(S*Math.exp(-q*T)-K*Math.exp(-r*T)),0);
  if(!(price>intr+1e-12)) return NaN;
  let lo=1e-4, hi=5;
  if(bs(S,K,T,r,q,hi,cp)<price) return NaN;
  for(let i=0;i<100;i++){ const m=0.5*(lo+hi); if(bs(S,K,T,r,q,m,cp)>price) hi=m; else lo=m; if(hi-lo<1e-8) break; }
  return 0.5*(lo+hi);
}
function blackIV(price,F,K,T,cp=1){
  const intr=Math.max(cp*(F-K),0); if(!(price>intr+1e-14)) return NaN;
  let lo=1e-4,hi=5; if(black(F,K,T,hi,cp)<price) return NaN;
  for(let i=0;i<100;i++){ const m=0.5*(lo+hi); if(black(F,K,T,m,cp)>price) hi=m; else lo=m; if(hi-lo<1e-9) break; }
  return 0.5*(lo+hi);
}

// ---------- RNG ----------
function rng(seed){ let a=seed>>>0; return function(){ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }
function gauss(u){ let spare=null; return function(){ if(spare!==null){const s=spare; spare=null; return s;} let x,y,s; do{ x=2*u()-1; y=2*u()-1; s=x*x+y*y; }while(s>=1||s===0); const m=Math.sqrt(-2*Math.log(s)/s); spare=y*m; return x*m; }; }

// ---------- Exotics ----------
function digital(S,K,T,r,q,v,cp=1){ // cash-or-nothing pays 1
  if(T<=1e-10) return (cp*(S-K)>0)?1:0;
  const d2=(Math.log(S/K)+(r-q-0.5*v*v)*T)/(v*Math.sqrt(T));
  return Math.exp(-r*T)*ncdf(cp*d2);
}
// Reiner-Rubinstein (Haug) continuous barrier, no rebate. kind: 'di','ui','do','uo'
function barrier(S,K,H,T,r,q,v,cp,kind){
  const down=kind[0]==='d', isIn=kind[1]==='i';
  const van=bs(S,K,T,r,q,v,cp);
  if((down&&S<=H)||(!down&&S>=H)) return isIn?van:0;
  if(T<=1e-10) return isIn?0:van;
  const b=r-q, sT=v*Math.sqrt(T), mu=(b-v*v/2)/(v*v), phi=cp, eta=down?1:-1;
  const ebr=Math.exp((b-r)*T), er=Math.exp(-r*T);
  const x1=Math.log(S/K)/sT+(1+mu)*sT, x2=Math.log(S/H)/sT+(1+mu)*sT;
  const y1=Math.log(H*H/(S*K))/sT+(1+mu)*sT, y2=Math.log(H/S)/sT+(1+mu)*sT;
  const hs1=Math.pow(H/S,2*(mu+1)), hs2=Math.pow(H/S,2*mu);
  const A=phi*S*ebr*ncdf(phi*x1)-phi*K*er*ncdf(phi*x1-phi*sT);
  const B=phi*S*ebr*ncdf(phi*x2)-phi*K*er*ncdf(phi*x2-phi*sT);
  const C=phi*S*ebr*hs1*ncdf(eta*y1)-phi*K*er*hs2*ncdf(eta*y1-eta*sT);
  const D=phi*S*ebr*hs1*ncdf(eta*y2)-phi*K*er*hs2*ncdf(eta*y2-eta*sT);
  const hi=K>H; let out;
  if(cp===1){
    if(down) out = hi? A-C : B-D;           // down-and-out call
    else     out = hi? 0   : A-B+C-D;       // up-and-out call
  } else {
    if(down) out = hi? A-B+C-D : 0;         // down-and-out put
    else     out = hi? B-D : A-C;           // up-and-out put
  }
  out=Math.max(out,0);
  return isIn? Math.max(van-out,0) : out;
}
function bgkShift(H,S,v,dt){ return H*Math.exp((H>S?1:-1)*0.5826*v*Math.sqrt(dt)); }
// One-touch paying 1 at expiry if barrier hit
function oneTouch(S,H,T,r,q,v){
  if((H>S&&S>=H)||(H<S&&S<=H)) return Math.exp(-r*T);
  const nu=r-q-0.5*v*v, sT=v*Math.sqrt(T); let P;
  if(H>S){ const x=Math.log(H/S); P=ncdf((-x+nu*T)/sT)+Math.exp(2*nu*x/(v*v))*ncdf((-x-nu*T)/sT); }
  else { const x=Math.log(S/H); P=ncdf((-x-nu*T)/sT)+Math.exp(-2*nu*x/(v*v))*ncdf((-x+nu*T)/sT); }
  return Math.exp(-r*T)*Math.min(P,1);
}
// Asian, n equally spaced fixings t_i = iT/n
function asianGeo(S,K,T,r,q,v,n,cp=1){
  const b=r-q, m=Math.log(S)+(b-0.5*v*v)*T*(n+1)/(2*n), V=v*v*T*(n+1)*(2*n+1)/(6*n*n);
  const EG=Math.exp(m+0.5*V);
  return black(EG,K,1,Math.sqrt(V),cp,Math.exp(-r*T));
}
function asianLevy(S,K,T,r,q,v,n,cp=1){
  const b=r-q, t=i=>T*i/n; let M1=0,M2=0;
  for(let i=1;i<=n;i++){ M1+=Math.exp(b*t(i)); for(let j=1;j<=n;j++) M2+=Math.exp(b*(t(i)+t(j))+v*v*Math.min(t(i),t(j))); }
  M1*=S/n; M2*=S*S/(n*n);
  const V=Math.log(M2/(M1*M1));
  return black(M1,K,1,Math.sqrt(V),cp,Math.exp(-r*T));
}
function asianMC(S,K,T,r,q,v,n,P,seed,cp=1){
  const g=gauss(rng(seed)), dt=T/n, dr=(r-q-0.5*v*v)*dt, vs=v*Math.sqrt(dt), df=Math.exp(-r*T);
  const geoExact=asianGeo(S,K,T,r,q,v,n,cp);
  let sa=0,sa2=0,sg=0,sg2=0,sag=0;
  for(let p=0;p<P;p++){
    let x=Math.log(S), A=0, G=0;
    for(let i=0;i<n;i++){ x+=dr+vs*g(); A+=Math.exp(x); G+=x; }
    const a=df*Math.max(cp*(A/n-K),0), gg=df*Math.max(cp*(Math.exp(G/n)-K),0);
    sa+=a; sa2+=a*a; sg+=gg; sg2+=gg*gg; sag+=a*gg;
  }
  const ma=sa/P, mg=sg/P, va=sa2/P-ma*ma, vg=sg2/P-mg*mg, cov=sag/P-ma*mg;
  const beta=vg>0?cov/vg:0, mcv=ma-beta*(mg-geoExact), vcv=Math.max(va-2*beta*cov+beta*beta*vg,0);
  return {plain:ma, sePlain:Math.sqrt(va/P), cv:mcv, seCV:Math.sqrt(vcv/P), beta, corr: cov/Math.sqrt(va*vg||1)};
}
function margrabe(S1,S2,T,q1,q2,v1,v2,rho){
  const v=Math.sqrt(Math.max(v1*v1+v2*v2-2*rho*v1*v2,1e-12));
  return {price: black(S1*Math.exp(-q1*T),S2*Math.exp(-q2*T),T,v,1,1), vol:v};
}
function fwdStart(S,alpha,T1,T2,r,q,v,cp=1){ return S*Math.exp(-q*T1)*bs(1,alpha,T2-T1,r,q,v,cp); }

// ---------- Smile parametrisation for the surface ----------
// sigma(K,T) = atm(T) - skew(T)*ln(K/F) + curv*ln(K/F)^2, clipped
function surfVol(k,T,p){ // k = ln(K/F)
  const atmBase = p.vInf+(p.v0-p.vInf)*Math.exp(-p.kappa*T);
  let w=atmBase*atmBase*T; if(p.evJump>0 && T>p.evT) w+=p.evJump*p.evJump;
  const atm=Math.sqrt(w/T);
  const sk=p.skew*Math.pow(Math.max(T,0.02),-p.alpha);
  return Math.min(p.cap,Math.max(p.floor, atm - sk*k + p.curv*k*k));
}

// ---------- Binomial CRR ----------
function crr(S,K,T,r,q,v,N,cp=1,american=false){
  const dt=T/N, u=Math.exp(v*Math.sqrt(dt)), d=1/u, p=(Math.exp((r-q)*dt)-d)/(u-d), df=Math.exp(-r*dt);
  const pw=new Float64Array(2*N+1); for(let k=-N;k<=N;k++) pw[k+N]=S*Math.pow(u,k);
  const V=new Float64Array(N+1);
  for(let j=0;j<=N;j++) V[j]=Math.max(cp*(pw[2*j-N+N]-K),0);
  for(let i=N-1;i>=0;i--) for(let j=0;j<=i;j++){
    let c=df*(p*V[j+1]+(1-p)*V[j]);
    if(american){ const ex=cp*(pw[2*j-i+N]-K); if(ex>c) c=ex; }
    V[j]=c;
  }
  return V[0];
}

// ---------- Complex helpers + Heston ----------
const C_={
  add:(a,b)=>[a[0]+b[0],a[1]+b[1]], sub:(a,b)=>[a[0]-b[0],a[1]-b[1]],
  mul:(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],
  div:(a,b)=>{const d=b[0]*b[0]+b[1]*b[1]; return [(a[0]*b[0]+a[1]*b[1])/d,(a[1]*b[0]-a[0]*b[1])/d];},
  exp:a=>{const e=Math.exp(a[0]); return [e*Math.cos(a[1]),e*Math.sin(a[1])];},
  log:a=>[Math.log(Math.hypot(a[0],a[1])),Math.atan2(a[1],a[0])],
  sqrt:a=>{const m=Math.hypot(a[0],a[1]); const re=Math.sqrt((m+a[0])/2), im=Math.sign(a[1]||1)*Math.sqrt(Math.max((m-a[0])/2,0)); return [re,im];},
  sc:(a,s)=>[a[0]*s,a[1]*s]
};
// cf of x_T = ln(F_T/F) under Heston, evaluated at complex u
function hestonCF(u,T,p){
  const {kappa,theta,sigma,rho,v0}=p, i=[0,1];
  const iu=C_.mul(i,u);
  const alpha=C_.sub(C_.sc(C_.mul(u,u),-0.5), C_.sc(iu,0.5));
  const beta=C_.sub([kappa,0], C_.sc(iu,rho*sigma));
  const gam=0.5*sigma*sigma;
  const d=C_.sqrt(C_.sub(C_.mul(beta,beta), C_.sc(alpha,4*gam)));
  const rm=C_.sc(C_.sub(beta,d),1/(sigma*sigma)), rp=C_.sc(C_.add(beta,d),1/(sigma*sigma));
  const g=C_.div(rm,rp), edt=C_.exp(C_.sc(d,-T));
  const one=[1,0];
  const D=C_.mul(rm, C_.div(C_.sub(one,edt), C_.sub(one,C_.mul(g,edt))));
  const Cc=C_.sc(C_.sub(C_.sc(rm,T), C_.sc(C_.log(C_.div(C_.sub(one,C_.mul(g,edt)),C_.sub(one,g))),2/(sigma*sigma))),kappa);
  return C_.exp(C_.add(C_.sc(Cc,theta), C_.sc(D,v0)));
}
// Lewis formula, forward-measure calls (undiscounted); cf computed once per maturity
function hestonCalls(F,Ks,T,p){
  const umax=Math.min(1000,Math.max(200,60/T)), h=0.1, N=Math.round(umax/h), ph=new Array(N+1);
  for(let j=0;j<=N;j++) ph[j]=hestonCF([j*h+1e-9,-0.5],T,p);
  return Ks.map(K=>{const k=Math.log(F/K); let s=0;
    for(let j=0;j<=N;j++){const u=j*h+1e-9; s+=(j===0||j===N?.5:1)*(Math.cos(u*k)*ph[j][0]-Math.sin(u*k)*ph[j][1])/(u*u+0.25);}
    return F-Math.sqrt(F*K)/Math.PI*s*h;});
}
function hestonCallFwd(F,K,T,p){ return hestonCalls(F,[K],T,p)[0]; }
function cevIV(F,K,T,sig,beta){ // Hagan-Woodward
  const fav=0.5*(F+K), om=1-beta;
  return sig/Math.pow(fav,om)*(1+om*(2+beta)/24*Math.pow((F-K)/fav,2)+om*om/24*sig*sig*T/Math.pow(fav,2*om));
}

// ---------- Rates ----------
function zeroRate(t,c){ const x=Math.max(t,1e-6)/c.tau; return c.lng+(c.sht-c.lng)*(1-Math.exp(-x))/x + c.hump*((1-Math.exp(-x))/x-Math.exp(-x)); }
function DF(t,c){ return Math.exp(-zeroRate(t,c)*t); }
function parSwap(T,c){ let A=0; for(let j=1;j<=Math.round(T);j++) A+=DF(j,c); return {rate:(1-DF(Math.round(T),c))/A, ann:A}; }
function capFloor(M,K,v,c,cp=1){ // quarterly, first caplet fixes at 0.25
  const d=0.25; let s=0; const n=Math.round(M/d);
  for(let i=1;i<n;i++){ const t=i*d, P1=DF(t,c), P2=DF(t+d,c), F=(P1/P2-1)/d; s+=d*black(F,K,t,v,cp,P2); }
  return s;
}
function swaption(Te,n,K,v,c,cp=1){
  let A=0; for(let j=1;j<=n;j++) A+=DF(Te+j,c);
  const S=(DF(Te,c)-DF(Te+n,c))/A;
  return {price:A*black(S,K,Te,v,cp,1), fwd:S, ann:A};
}
// ---------- Credit ----------
function cds(lam,R,r,M,C){
  const d=0.25, n=Math.round(M/d); let rpv=0;
  for(let i=1;i<=n;i++){ const t=i*d; const Q1=Math.exp(-lam*(t-d)), Q2=Math.exp(-lam*t); rpv+=d*Math.exp(-r*t)*(Q2+0.5*(Q1-Q2)); }
  const prot=(1-R)*lam/(r+lam)*(1-Math.exp(-(r+lam)*M));
  return {rpv01:rpv, prot, par:prot/rpv, mtm: prot-C*rpv};
}

const E={npdf,ncdf,ninv,bs,greeks,black,impliedVol,blackIV,rng,gauss,digital,barrier,bgkShift,oneTouch,asianGeo,asianLevy,asianMC,margrabe,fwdStart,surfVol,crr,hestonCF,hestonCallFwd,hestonCalls,cevIV,zeroRate,DF,parSwap,capFloor,swaption,cds};
if(typeof module!=='undefined') module.exports=E;
