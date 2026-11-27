import fs from 'fs';import {launch,BASE} from './lib.mjs';
const T=JSON.parse(fs.readFileSync('../design/design-tokens.json','utf8'));
const lin=c=>{c/=255;return c<=.03928?c/12.92:((c+.055)/1.055)**2.4};
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));
const L=h=>{const [r,g,b]=rgb(h);return .2126*lin(r)+.7152*lin(g)+.0722*lin(b)};
const cr=(a,b)=>{const x=L(a),y=L(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const text=[['ink','paper'],['ink','surface'],['ink','sunken'],['ink-2','paper'],['ink-2','surface'],['ink-2','sunken'],['on-brand','brand'],['on-brand-soft','brand-soft'],['brand','surface'],['brand','paper'],['on-official','official'],
['guide','surface'],['on-guide-soft','guide-soft'],['guide','guide-soft'],['on-comm-soft','comm-soft'],['comm','surface'],['comm','comm-soft'],
['on-r0-soft','r0-soft'],['r0','surface'],['on-r1','r1'],['on-r2','r2'],['on-r3','r3'],['on-r4','r4'],
['on-r1-soft','r1-soft'],['on-r2-soft','r2-soft'],['on-r3-soft','r3-soft'],['on-r4-soft','r4-soft'],['r1-text','surface'],['r2-text','surface'],['r3-text','surface'],['r4-text','surface'],
['on-stale-soft','stale-soft'],['stale','surface'],['ok','ok-soft'],['bad','bad-soft'],['info','info-soft'],['ok','surface'],['bad','surface']].map(([a,b])=>[a,b,4.5]);
const ui=[['line-strong','surface'],['line-strong','paper'],['focus','surface'],['focus','paper'],['r3','surface'],['r4','surface'],['r0','surface'],['ink','map-land'],['ink','map-water'],['surface','ink'],['chart-now','surface'],['chart-norm','surface'],['chart-dry','surface'],['guide','surface'],['comm','surface'],['official','paper']].map(([a,b])=>[a,b,3]);
const out=[];let fail=0;
for(const th of ['light','dark'])for(const [f,bg,min] of [...text,...ui]){const r=cr(T[th][f],T[th][bg]);const pass=r>=min;if(!pass)fail++;out.push({theme:th,fg:f,bg,ratio:+r.toFixed(2),min,pass})}
console.log('token pairs:',out.length,'fail:',fail);out.filter(o=>!o.pass).forEach(o=>console.log(' FAIL',JSON.stringify(o)));
// colour-blind: simulate deuteranopia/protanopia/tritanopia luminance+hue distinctness of r1..r4 (ΔE-ish in Machado-simulated RGB)
const sims={protan:[[.152286,1.052583,-.204868],[.114503,.786281,.099216],[-.003882,-.048116,1.051998]],deutan:[[.367322,.860646,-.227968],[.280085,.672501,.047413],[-.011820,.042940,.968881]],tritan:[[1.255528,-.076749,-.178779],[-.078411,.930809,.147602],[.004733,.691367,.303900]]};
const sim=(h,m)=>{const c=rgb(h).map(lin);return m.map(r=>Math.max(0,Math.min(1,r[0]*c[0]+r[1]*c[1]+r[2]*c[2])))};
const lab=c=>{const [r,g,b]=c;let X=(.4124*r+.3576*g+.1805*b)/.95047,Y=.2126*r+.7152*g+.0722*b,Z=(.0193*r+.1192*g+.9505*b)/1.08883;const f=t=>t>.008856?Math.cbrt(t):7.787*t+16/116;return[116*f(Y)-16,500*(f(X)-f(Y)),200*(f(Y)-f(Z))]};
const dE=(a,b)=>Math.hypot(...lab(a).map((v,i)=>v-lab(b)[i]));
const cvd=[];
for(const th of ['light','dark'])for(const [n,m] of Object.entries(sims))for(const [a,b] of [['r1','r2'],['r2','r3'],['r3','r4'],['r1','r3'],['r2','r4'],['r1','r4']]){const d=dE(sim(T[th][a],m),sim(T[th][b],m));cvd.push({theme:th,sim:n,pair:a+'/'+b,dE:+d.toFixed(1)})}
const minE=Math.min(...cvd.map(c=>c.dE));console.log('CVD min pairwise ΔE (level colours, simulated):',minE.toFixed(1),'(informational: the UI never relies on colour alone; every level also has a distinct shape, number, word and hatch density)');
cvd.filter(c=>c.dE<10).forEach(c=>console.log('  low-distinct',JSON.stringify(c)));
let dom=[],total=0,bad=[];
if(process.argv[2]!=='tokens'){
 const routes=JSON.parse(fs.readFileSync('routes.json','utf8'));
 const b=await launch();
 for(const scheme of ['light','dark'])for(const [vn,w,h] of [['desktop',1440,900],['mobile',390,844]]){
  const ctx=await b.newContext({viewport:{width:w,height:h},colorScheme:scheme});const p=await ctx.newPage();
  for(const rr of routes){const [r,sc]=rr.split('@');await p.goto(BASE+'prototype/#/'+r);await p.waitForTimeout(150);await p.evaluate(([r,sc])=>{window.__CP.S.scenario=sc||'normal';window.__CP.S.role=r.startsWith('ops')?'operator':'public';window.__CP.render()},[r,sc]);await p.waitForTimeout(150);
   const res=await p.evaluate(()=>{
    const parse=c=>{const m=c.match(/[\d.]+/g).map(Number);return{r:m[0],g:m[1],b:m[2],a:m.length>3?m[3]:1}};
    const lin=c=>{c/=255;return c<=.03928?c/12.92:((c+.055)/1.055)**2.4};const Lm=c=>.2126*lin(c.r)+.7152*lin(c.g)+.0722*lin(c.b);
    const over=(f,b)=>({r:f.r*f.a+b.r*(1-f.a),g:f.g*f.a+b.g*(1-f.a),b:f.b*f.a+b.b*(1-f.a),a:1});
    const bgOf=el=>{const st=[];for(let e=el;e;e=e.parentElement){const c=parse(getComputedStyle(e).backgroundColor);if(c.a>0)st.push(c);if(c.a===1)break}let base=parse(getComputedStyle(document.body).backgroundColor);if(base.a<1)base={r:255,g:255,b:255,a:1};if(st.length&&st[st.length-1].a===1)base=st.pop();for(let i=st.length-1;i>=0;i--)base=over(st[i],base);return base};
    const bad=[];let n=0;
    for(const el of document.querySelectorAll('body *')){if(el.closest('svg')&&!el.matches('text,tspan'))continue;const cs=getComputedStyle(el);if(cs.display==='none'||cs.visibility==='hidden'||+cs.opacity===0)continue;const r0=el.getBoundingClientRect();if(!r0.width||!r0.height)continue;const t=[...el.childNodes].filter(x=>x.nodeType===3&&x.textContent.trim()).length;if(!t)continue;
     const fg=parse(cs.color);const bg=bgOf(el);const f=over(fg,bg);const a=Lm(f),b2=Lm(bg);const ratio=(Math.max(a,b2)+.05)/(Math.min(a,b2)+.05);const fs=parseFloat(cs.fontSize),bold=+cs.fontWeight>=700;const min=(fs>=24||(fs>=18.66&&bold))?3:4.5;n++;if(ratio<min)bad.push({text:el.textContent.trim().slice(0,32),ratio:+ratio.toFixed(2),min,cls:String(el.className.baseVal??el.className)})}
    return{n,bad}});
   total+=res.n;res.bad.forEach(x=>bad.push({...x,scheme,vn,route:rr}))}
  await ctx.close()}
 await b.close();
 console.log('rendered text samples:',total,'below threshold:',bad.length);
 const seen=new Set();bad.forEach(x=>{const k=x.scheme+x.cls+x.text;if(!seen.has(k)){seen.add(k);console.log(' ',x.scheme,x.vn,x.route,JSON.stringify(x.text),x.ratio,'/',x.min,x.cls)}});
}
fs.writeFileSync('../design/screenshots/contrast-results.json',JSON.stringify({tokenPairs:out,tokenFailures:fail,cvd,domSampled:total,domFailures:bad},null,1));
process.exit(fail||bad.length?1:0);
