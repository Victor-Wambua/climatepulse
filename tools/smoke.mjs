import {launch,BASE} from './lib.mjs';
const b=await launch();const errs=[];
const routes=process.argv.slice(2);
for(const [vn,w,h] of [['desktop',1440,900],['mobile',390,844]]){
 const ctx=await b.newContext({viewport:{width:w,height:h}});const p=await ctx.newPage();
 p.on('console',m=>{if(m.type()==='error')errs.push(vn+' '+m.text())});p.on('pageerror',e=>errs.push(vn+' PAGEERR '+e.message));
 for(const r of routes){await p.goto(BASE+'prototype/#/'+r);await p.waitForTimeout(300);await p.screenshot({path:`/tmp/cp_${vn}_${r.replace(/\W+/g,'_')}.png`})}
 await ctx.close()}
await b.close();console.log('errors:',errs);
