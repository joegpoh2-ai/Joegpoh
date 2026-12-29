const {CUR,run}=require('./sim.js');
const f=n=>{if(!isFinite(n))return'inf';if(n<1000)return n.toFixed(n<10?1:0);const s=['','K','M','B','T','Qa','Qi','Sx','Sp'];let i=0;while(n>=1000&&i<8){n/=1000;i++}return n.toFixed(1)+s[i]};
const med=a=>{a=a.slice().sort((x,y)=>x-y);return a[a.length>>1]},q=(a,p)=>{a=a.slice().sort((x,y)=>x-y);return a[Math.floor(a.length*p)]};
function table(cfg,opt,N=200,mins=[0,1,2,3,4,5,6,7,8,9,10,12,15,20,25,30,40,50,60,90,120]){
  const rs=[];for(let i=0;i<N;i++)rs.push(run(cfg,1000+i,opt));
  console.log('min | str | coins | inc/s | topZone best | throws | dex | rb | bar auto arm mag luck slot trail | afford | next ETA(s) | zoneETA(s) | events in last interval buy/new');
  let pm=0;for(const m of mins){const s=rs.map(r=>r.snap[m]).filter(Boolean);if(!s.length)continue;const g=k=>med(s.map(x=>x[k]));
    const ne=k=>med(rs.map(r=>r.ev.filter(e=>e.t>pm*60&&e.t<=m*60&&k.includes(e.k)).length));
    console.log([m,f(g('str')),f(g('coins')),f(g('inc')),g('bestz'),g('throws'),g('dex'),g('rb'),['db','auto','arm','mag','luck','slots','trail'].map(g).join(' '),g('aff'),f(g('eta')),f(g('zEta')),ne(['buy'])+'/'+ne(['pet','zone','rebirth'])].join(' | '));pm=m}
  const first=(k,d)=>{const a=rs.map(r=>{const e=r.ev.find(e=>e.k===k&&(d==null||e.d===d));return e?e.t/60:Infinity});return [q(a,.1),med(a),q(a,.9)].map(x=>x.toFixed(1)).join('/')};
  console.log('first pet',first('pet'),' first buy',first('buy'));
  console.log('zones reached (p10/p50/p90 min):',cfg.zn.map((z,i)=>{const a=rs.map(r=>{let e=r.ev.find(e=>e.k==='zone'&&cfg.zn.indexOf(e.d)>=i);return e?e.t/60:Infinity});return z+' '+[q(a,.1),med(a),q(a,.9)].map(x=>x.toFixed(1)).join('/')}).join('; '));
  console.log('share of runs that ever hatch from zone:',cfg.zn.map((z,i)=>z+' '+Math.round(100*rs.filter(r=>[...r.S.dex].some(d=>d<1000&&Math.floor(d/6)===i)).length/N)+'%').join(', '));
  console.log('rebirth times:',[1,2,3,4,5,6,7,8,9,10].map(n=>n+': '+first('rebirth',n)).join('; '));
  // longest gap with nothing new (no buy, new pet, new zone, rebirth, quest)
  for(const [A,B] of [[0,5],[5,10],[10,15],[15,30],[30,60],[60,120]]){const gs=rs.map(r=>{const t=[A*60,...r.ev.filter(e=>e.k!=='dup'&&e.t>=A*60&&e.t<B*60).map(e=>e.t),Math.min(B*60,r.S.t)];let g=0;for(let i=1;i<t.length;i++)g=Math.max(g,t[i]-t[i-1]);return g});
    const dup=rs.map(r=>{const x=r.ev.filter(e=>e.t>=A*60&&e.t<B*60);const d=x.filter(e=>e.k==='dup').length,p=x.filter(e=>e.k==='pet').length;return d/(d+p||1)}); const b=rs.map(r=>r.ev.filter(e=>e.k==='buy'&&e.t>=A*60&&e.t<B*60).length/(B-A));
    console.log(`min ${A}-${B}: longest nothing-new gap median ${med(gs).toFixed(0)}s p90 ${q(gs,.9).toFixed(0)}s; duplicate hatches ${(100*med(dup)).toFixed(0)}%; buys/min ${med(b).toFixed(1)}`)}
  return rs;}
module.exports={table,med,q,f};
if(require.main===module){ console.log('=== CURRENT, casual 3 taps/s, 20 s lift bursts');table(CUR,{horizon:7200});
 console.log('\n=== CURRENT, slow 2 taps/s no pad');table(CUR,{horizon:3600,tap:2,onpad:1,lift:15});}
