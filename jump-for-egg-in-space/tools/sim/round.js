const base=require('./final.js');const {table}=require('./base.js');
const T={db:[50,400,3500,3e4,2.5e5,2e6,1.8e7,1.5e8,1.3e9,1.1e10,9e10],auto:[1500,4e4,1e6,2.5e7,6e8,1.5e10],arm:[150,1500,1.4e4,1.3e5,1.2e6,1.2e7,1.1e8,1e9,1e10,9e10,8e11,8e12],slots:[1000,1.5e4,2.2e5,3.5e6,5e7,7.5e8,1.1e10],luck:[1000,9000,8e4,7e5,6.5e6,6e7,5e8,5e9,4.5e10,4e11],magnet:[500,4000,3e4,2.5e5,2e6,1.6e7,1.3e8,1e9,8e9,7e10,5.5e11,4e12]};
const tr=[0,120,900,7500,6e4,4.5e5,3.5e6,2.7e7,2.1e8,1.6e9,1.3e10,1e11];
const cfg=Object.assign({},base,{up:Object.fromEntries(Object.entries(T).map(([k,a])=>[k,{max:a.length,cost:l=>a[l]}])),trails:base.trails.map((t,i)=>({...t,cost:tr[i]}))});
cfg.db=[1,3,8,20,50,130,350,900,2400,6500,18000,50000];
table(cfg,{horizon:7200},100,[1,2,3,5,8,10,15,20,30,45,60,90]);
