import {launch,BASE} from './lib.mjs';
const b=await launch();const ctx=await b.newContext({viewport:{width:320,height:640},isMobile:true,hasTouch:true});const p=await ctx.newPage();
await p.goto(BASE+'prototype/#/alerts/history');await p.waitForTimeout(300);
console.log(await p.evaluate(()=>{const o=[innerWidth,innerHeight,document.documentElement.scrollWidth];const w=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.right>400&&r.width>0}).slice(0,12).map(e=>e.tagName+'.'+e.className+' '+Math.round(e.getBoundingClientRect().right)+' '+getComputedStyle(e).position);return JSON.stringify([o,w])}));
await b.close();
