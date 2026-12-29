'use strict';
const fs=require('fs'),vm=require('vm');
// ---- pull the real constants out of game.js so nothing is retyped
const src=fs.readFileSync('/home/user/Joegpoh/jump-for-egg-in-space/game.js','utf8');
const a=src.indexOf('const ZONES = ['), b=src.indexOf('const INV_MAX');
const real=vm.runInNewContext(src.slice(a,b)+';({ZONES,RAR,PETS,REBIRTH_PETS,DB,UP,TRAILS})',{});
const lg=h=>Math.log10(Math.max(0,h)+1);
function rng(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const CUR={ name:'current',
  zones:real.ZONES.map(z=>z.h), zn:real.ZONES.map(z=>z.n), db:real.DB.map(d=>d[1]), dbn:real.DB.map(d=>d[0]),
  up:Object.fromEntries(Object.entries(real.UP).map(([k,u])=>[k,{max:u.max,cost:u.cost}])),
  trails:real.TRAILS.map(t=>({m:t.m,cost:t.cost,n:t.n})),
  rarW:real.RAR.map(r=>r.w), rarLp:real.RAR.map(r=>r.lp), rarM:real.RAR.map(r=>r.m), luckStep:.3,
  petBase:2,petG:4, slots0:3, armB:1.3, magB:1.25, hPer:2,
  rbStr:r=>1+r, rbCoin:r=>1+.5*r, rbCan:(S)=>S.str>=1e4*6**S.rb, rbGoalH:null,
  rbPets:{1:4e3,2:6e4,3:8e5,5:1e7,7:1.5e8,10:3e9}, idxSec:30,
  resets:['db','auto','arm','magnet'], pity:0, dupStar:0, select:false, quests:null, startCoins:0, autoRate:1 };
function run(cfg,seed,opt={}){
  const o=Object.assign({tap:3,lift:20,perf:.2,great:.35,horizon:3600*2,walk:1.1,cardRead:1.2,aim:1.0,rebirth:true,smart:false,stopAll:false,step:.25,onpad:2},opt);
  const R=rng(seed), S={t:0,coins:cfg.startCoins,str:0,rb:0,best:0,runBest:0,throws:0,lifts:0,up:{db:0,auto:0,arm:0,slots:0,luck:0,magnet:0},trail:0,trails:[0],inv:[],dex:new Set(),stars:{},dry:{},q:0,qp:{}};
  const ev=[],snap=[]; let nextSnap=0,INC=0;
  const inc=(z,r)=>cfg.petBase*cfg.petG**z*cfg.rarM[r];
  const petInc=id=>id>=1000?cfg.rbPets[id-1000]:inc(Math.floor(id/6),id%6)*(1+cfg.dupStar*Math.min(5,S.stars[id]||0));
  const coinM=()=>cfg.magB**S.up.magnet*cfg.rbCoin(S.rb);
  const refresh=()=>{const T=[...S.inv].sort((x,y)=>petInc(y)-petInc(x)).slice(0,cfg.slots0+S.up.slots);INC=T.reduce((s,i)=>s+petInc(i),0)*coinM();};
  const gain=()=>cfg.db[S.up.db]*cfg.rbStr(S.rb)*cfg.trails[S.trail].m;
  const predH=()=>Math.max(2,S.str*cfg.hPer*cfg.armB**S.up.arm);
  const zoneOf=h=>{let z=0;cfg.zones.forEach((x,i)=>{if(h>=x)z=i});return z};
  const E=(k,d)=>{ev.push({t:S.t,k,d})};
  const items=()=>{const L=[];for(const k in cfg.up){const l=S.up[k];if(l<cfg.up[k].max)L.push({k,l,c:cfg.up[k].cost(l)})}
    const ti=S.trails.length; if(ti<cfg.trails.length)L.push({k:'trail',l:ti,c:cfg.trails[ti].cost});return L.sort((x,y)=>x.c-y.c)};
  const doSnap=()=>{while(S.t>=nextSnap){const it=items();const nx=it.find(i=>i.c>S.coins);const aff=it.filter(i=>i.c<=S.coins).length;
    const z=zoneOf(predH()); const goal=cfg.zones[z+1];
    snap.push({m:nextSnap/60,str:S.str,coins:S.coins,inc:INC,z,bestz:zoneOf(S.best),throws:S.throws,dex:S.dex.size,rb:S.rb,db:S.up.db,auto:S.up.auto,arm:S.up.arm,mag:S.up.magnet,luck:S.up.luck,slots:S.up.slots,trail:S.trail,aff,
      next:nx?nx.k+' '+(nx.l+1):'-',nextC:nx?nx.c:0,eta:nx&&INC?(nx.c-S.coins)/INC:Infinity,zEta:goal?(goal/(cfg.hPer*cfg.armB**S.up.arm)-S.str)/(gain()*(o.tap*1.4*2+S.up.auto*2*cfg.autoRate)):0});nextSnap+=60}};
  const pass=(dt,lifting,pad)=>{let left=dt;while(left>1e-9){const d=Math.min(o.step,left);left-=d;S.t+=d;S.coins+=INC*d;
     const n=S.up.auto*d*cfg.autoRate; S.str+=n*gain()*(pad?2:1);
     if(lifting){const k=o.tap*d;S.str+=k*1.4*gain()*o.onpad;S.lifts+=k} doSnap();}};
  const reward=(c)=>{S.coins+=c};
  const quest=()=>{ if(!cfg.quests)return; while(S.q<cfg.quests.length&&cfg.quests[S.q].done(S,zoneOf)){const q=cfg.quests[S.q];reward(q.r(S,INC));E('quest',q.n);S.q++;} };
  const addPet=(id)=>{const nw=!S.dex.has(id);S.dex.add(id);if(cfg.dupStar){if(nw)S.inv.push(id);else S.stars[id]=(S.stars[id]||0)+1}else{S.inv.push(id);if(S.inv.length>60){S.inv.sort((x,y)=>petInc(y)-petInc(x));S.inv.pop()}}refresh();return nw};
  function throwEgg(tz){
    pass(o.walk+o.aim,false,false);
    const u=R(),q=u<o.perf?1.25:u<o.perf+o.great?1.1:.55+.45*R();
    let h=Math.max(1,Math.round(predH()*q*(.95+R()*.1))); let z=zoneOf(h);
    if(cfg.capNew!=null&&z>zoneOf(S.runBest)+cfg.capNew&&S.throws>0){}
    if(tz!=null&&tz<z){z=tz;}
    const flight=.4+1.9+.5*lg(h)+1.1+1.3+2+1.25; pass(flight,false,false);
    S.throws++; if(h>S.best){if(zoneOf(h)>zoneOf(S.best)||S.throws===1)E('zone',cfg.zn[zoneOf(h)]);S.best=h} S.runBest=Math.max(S.runBest,h);
    const w=cfg.rarW.map((x,i)=>x*(1+cfg.luckStep*S.up.luck)**cfg.rarLp[i]); let r=0,t=R()*w.reduce((x,y)=>x+y);for(let i=0;i<6;i++)if((t-=w[i])<0){r=i;break}
    let id=z*6+r;
    if(cfg.pity&&S.dex.has(id)){S.dry[z]=(S.dry[z]||0)+1;if(S.dry[z]>=cfg.pity){for(let i=0;i<6;i++)if(!S.dex.has(z*6+i)){id=z*6+i;break}S.dry[z]=0}}
    const nw=addPet(id); if(nw){S.coins+=petInc(id)*coinM()*cfg.idxSec;E('pet',cfg.zn[z]+'/'+['C','R','E','L','M','S'][id%6]);} else E('dup',id);
    if(z===0||z===1)S['z'+z]=(S['z'+z]||0)+1;
    pass(o.cardRead,false,false); quest();
  }
  function shop(){ let any=false,n=0; for(;;){const L=items().filter(i=>i.c<=S.coins);if(!L.length||n>=(o.maxBuy||6))break;
      // casual: buys the item it can afford; prefers bar, then trail, else cheapest. Skips nothing.
      const it=L.find(i=>i.k==='db')||L.find(i=>i.k==='trail')||L[0]; if(!any){pass(1.5,false,false);any=true}
      S.coins-=it.c; if(it.k==='trail'){S.trails.push(it.l);S.trail=it.l}else S.up[it.k]++; n++; refresh(); E('buy',it.k+' '+it.l); pass(1.2,false,false);} 
      if(any)pass(1.0,false,false); quest(); return any}
  pass(1.5,false,false); let first=true;
  while(S.t<o.horizon){
    // lift
    let L=0; const startZ=zoneOf(S.runBest); const maxL=first?(cfg.firstLift||o.lift):o.lift;
    let tz=null;
    if(cfg.select&&o.collect){const top=zoneOf(predH());for(let z=0;z<=top;z++){let miss=false;for(let i=0;i<6;i++)if(!S.dex.has(z*6+i))miss=true;if(miss){tz=z;break}} }
    const LL=tz!=null&&o.collect?4:maxL;
    while(L<LL&&S.t<o.horizon){pass(1,true,true);L++; quest(); if(o.rebirth&&cfg.rbCan(S,zoneOf,predH))break; if(!first&&L>=6&&zoneOf(predH())>startZ)break;}
    first=false;
    if(o.rebirth&&cfg.rbCan(S,zoneOf,predH)){ S.rb++;S.coins=cfg.rbKeepCoins?cfg.rbKeepCoins(S):0;S.str=0;S.runBest=0;for(const k of cfg.resets)S.up[k]=0;if(cfg.rbPets[S.rb])addPet(1000+S.rb);refresh();E('rebirth',S.rb);pass(4,false,false);quest(); }
    else throwEgg(tz);
    shop();
    if(o.stopAll&&[...S.dex].filter(i=>i<1000).length>=72){E('all72',S.throws);break}
  }
  return {ev,snap,S};
}
module.exports={CUR,run,real,lg};
