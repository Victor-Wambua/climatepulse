import {launch,BASE} from './lib.mjs';
const b=await launch();const ctx=await b.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});const p=await ctx.newPage();
await p.goto(BASE+'prototype/#/alerts/history');await p.waitForTimeout(300);
await p.click('[data-act=deliv][data-id=A-0411]');await p.waitForTimeout(200);
await p.screenshot({path:'/tmp/cp_dbg.png'});
console.log(await p.evaluate(()=>{const d=document.querySelector('dialog');const r=d.getBoundingClientRect();const b=d.querySelector('[data-act=sim]');return JSON.stringify([r.top,r.height,innerHeight,b&&b.getBoundingClientRect().top,d.scrollHeight,d.clientHeight])}));
await b.close();
