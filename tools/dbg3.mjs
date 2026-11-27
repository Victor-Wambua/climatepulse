import {launch,BASE} from './lib.mjs';
const b=await launch();const ctx=await b.newContext({viewport:{width:320,height:640},isMobile:true,hasTouch:true});const p=await ctx.newPage();
for(const r of ['alerts/history','map/kisumu','alerts','sector/farmer','history','settings','start','ops-login','sources','prepare','community/new','alerts/new','states']){
await p.goto(BASE+'prototype/#/'+r);await p.waitForTimeout(250);
console.log(r,await p.evaluate(()=>{const cw=document.documentElement.clientWidth;const w=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.right>cw+1&&r.width>0&&!e.closest('.tablewrap,.tabs,.maptools,.mapbox,pre,.layers,.seg')}).slice(0,5).map(e=>e.tagName+'.'+e.className+' '+Math.round(e.getBoundingClientRect().right));return JSON.stringify([innerWidth,w])}));}
await b.close();
