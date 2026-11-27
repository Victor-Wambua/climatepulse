import fs from 'fs';import {launch,BASE} from './lib.mjs';
const out='../design/screenshots/';fs.mkdirSync(out,{recursive:true});
const SH=[['map-kisumu','map/kisumu'],['map-stale','map/kisumu@stale'],['map-lite','map/kisumu@lite'],['map-garissa-flood','map/garissa'],['sector-farmer','sector/farmer'],['sector-school','sector/school'],['sector-business','sector/business'],['sector-community','sector/community'],['alerts-subscriptions','alerts'],['alerts-new','alerts/new'],['alerts-history','alerts/history'],['history','history'],['prepare','prepare'],['community','community'],['community-new','community/new'],['sources','sources'],['settings','settings'],['start','start'],['states','states'],['ops-pipeline','ops/pipeline'],['ops-health','ops'],['ops-moderation','ops/moderation'],['map-down','map/kisumu@down'],['map-quiet','map/nairobi@quiet']];
const b=await launch();
for(const [scheme,vn,w,h,mob] of [['light','desktop',1440,900,false],['dark','desktop',1440,900,false],['light','mobile',390,844,true],['dark','mobile',390,844,true]]){
 const ctx=await b.newContext({viewport:{width:w,height:h},colorScheme:scheme,isMobile:mob,hasTouch:mob,deviceScaleFactor:1});const p=await ctx.newPage();
 for(const [n,rr] of SH){if(scheme==='dark'&&!['map-kisumu','map-stale','sector-farmer','alerts-history','history','ops-pipeline'].includes(n))continue;
  const [r,sc0]=rr.split('@');await p.goto(BASE+'prototype/#/'+r);await p.waitForTimeout(150);
  await p.evaluate(([r,sc])=>{const S=window.__CP.S;S.scenario=['stale','down','quiet'].includes(sc)?sc:'normal';S.lite=sc==='lite';S.role=r.startsWith('ops')?'operator':'public';window.__CP.render()},[r,sc0]);await p.waitForTimeout(200);
  const full=['sector-','alerts-','history','prepare','sources','settings','states','ops-','community','start'].some(k=>n.startsWith(k));
  await p.screenshot({path:`${out}${n}-${vn}-${scheme}.png`,fullPage:full&&vn==='desktop'?false:full});}
 await ctx.close()}
await b.close();console.log('screenshots done');
