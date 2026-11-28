/* ClimatePulse prototype — vanilla JS. Simulated — design prototype. All data synthetic. */
(function(){
'use strict';
const D=window.CP;
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const store={get(k,d){try{const v=localStorage.getItem('cp.'+k);return v===null?d:JSON.parse(v)}catch(e){return d}},set(k,v){try{localStorage.setItem('cp.'+k,JSON.stringify(v))}catch(e){}}};
const S={scenario:'normal',theme:store.get('theme','auto'),lang:store.get('lang','en'),lite:store.get('lite',false),mapHidden:false,role:'public',
 win:'72',layer:'all',placeId:'kisumu',subId:'',sector:'farmer',subs:JSON.parse(JSON.stringify(D.SUBS0)),history:JSON.parse(JSON.stringify(D.HISTORY)),obs:JSON.parse(JSON.stringify(D.OBS0)),audit:JSON.parse(JSON.stringify(D.AUDIT)),
 hist:{place:'kisumu',cmp:'clim'},onb:{step:1,place:'kisumu',sub:'',sector:'farmer',email:''},quiet:{from:'22:00',to:'06:00'},draftObs:null};
const T={en:{map:'Map',sectors:'Sectors',alerts:'Alerts',history:'History',prepare:'Prepare',community:'Community',more:'More',sources:'Sources',settings:'Settings',ops:'Operator',off:'Official warnings',guide:'Forecast guidance',notoff:'Forecast guidance — not an official warning',todo:'What to do'},
 sw:{map:'Ramani',sectors:'Sekta',alerts:'Tahadhari',history:'Historia',prepare:'Jiandae',community:'Jamii',more:'Zaidi',sources:'Vyanzo',settings:'Mipangilio',ops:'Msimamizi',off:'Maonyo rasmi',guide:'Mwongozo wa utabiri',notoff:'Mwongozo wa utabiri — si onyo rasmi',todo:'Cha kufanya'}};
const t=k=>(T[S.lang]||T.en)[k]||T.en[k]||k;
const lvName=n=>S.lang==='sw'?D.LEVELS[n].sw:D.LEVELS[n].en;
const now=()=>D.NOW0;
const tz='Africa/Nairobi';
const fmt=ms=>new Date(ms).toLocaleString('en-GB',{timeZone:tz,weekday:'short',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',hour12:false})+' EAT';
const fmtD=ms=>new Date(ms).toLocaleDateString('en-GB',{timeZone:tz,day:'numeric',month:'short',year:'numeric'});
const ms=s=>new Date(s).getTime();
const dur=h=>{h=Math.abs(h);if(h<1)return Math.max(1,Math.round(h*60))+' min';if(h<48)return Math.round(h)+' h';return Math.round(h/24)+' days'};
const ago=t0=>dur((now()-t0)/36e5)+' ago';
const lv=n=>D.LEVELS[n];

// ---------- scenario / data freshness
function fetchAt(src){const base=ms(D.FETCH[src]||D.FETCH['kmd-cap']);if(S.scenario==='stale'||S.scenario==='down'){if(src==='kmd-cap')return ms('2026-11-26T05:00:00+03:00');if(src==='om')return ms('2026-11-26T14:00:00+03:00')}return base}
function srcState(src){const s=D.SOURCES[src];if(src==='comm')return'ok';const age=(now()-fetchAt(src))/36e5;if(S.scenario==='down'&&(src==='kmd-cap'||src==='om'))return'failing';if(src==='fews')return'failing';return age>s.staleH?'stale':'ok'}
const isStale=r=>{const st=srcState(r.src);return st==='stale'||st==='failing'};
const WIN={'now':0,'24':24,'72':72,'168':168};
function risksFor(placeId,{win=S.win,layer='all',cls}={}){
 if(S.scenario==='quiet'||S.scenario==='loading')return[];
 const w=WIN[win]*36e5;
 return D.RISKS.filter(r=>r.places.includes(placeId)&&ms(r.from)<=now()+w&&ms(r.to)>=now()&&(layer==='all'||r.hazard===layer)&&(!cls||r.cls===cls)).sort((a,b)=>b.level-a.level);
}
const maxLvl=a=>a.reduce((m,r)=>Math.max(m,r.level),0);

// ---------- components
const lvSvg=(n,o={})=>`<svg class="lv lv-${n}${o.hollow?' hollow':''}${o.big?' big':''}" aria-hidden="true"><use href="#i-l${n}"/></svg>`;
const ico=(id,cls='')=>`<svg class="ic ${cls}" aria-hidden="true"><use href="#${id}"/></svg>`;
const lvBadge=(n,hollow)=>`<span class="lvbadge ${hollow?'hollow':'lvb-'+n}"><svg class="lv" aria-hidden="true"><use href="#i-l${n}"/></svg>${hollow?'Indicative level':'Level'} ${n} · ${esc(lvName(n))}</span>`;
const synChip='<span class="chip syn">Synthetic example</span>';
const hazOf=id=>D.HAZARDS.find(h=>h.id===id);
function actionsFor(r,sector){const a=r.actions[sector]||[];return{sector:a,all:r.actions.all}}
function riskCard(r,o={}){
 const s=D.SOURCES[r.src],off=r.cls==='official',stale=isStale(r),h=hazOf(r.hazard);
 const f=ms(r.from),to=ms(r.to);
 const validTxt=`${fmt(f)} → ${fmt(to)}`;
 const rel=to<now()?'expired':(f>now()?`starts in ${dur((f-now())/36e5)}`:`ends in ${dur((to-now())/36e5)}`);
 const acts=actionsFor(r,o.sector);
 const band=off?`${ico('i-seal')}<span>Official warning</span><span style="font-weight:600;text-transform:none;letter-spacing:0">· Kenya Meteorological Department</span>`:`${ico('i-model')}<span>${esc(t('notoff'))}</span>`;
 const checked=ago(fetchAt(r.src));
 return `<article class="card ${off?'official':'guide'}${stale?' is-stale':''}" aria-labelledby="t-${r.id}" data-risk="${r.id}">
  <div class="band">${band}${synChip}</div>
  ${off?`<div class="hatch-strip hs-${r.level}" aria-hidden="true"></div>`:''}
  <div class="body">
   ${stale?`<div class="stalebar" role="note">${ico('i-clock')}<div><strong>Data may be out of date.</strong> ${srcState(r.src)==='failing'?'The last attempt to refresh this source failed. ':''}Last successful check: ${checked} (${esc(fmt(fetchAt(r.src)))}). Expected: ${esc(s.cadence)}. Shown as <em>last known</em>; check the issuer directly: ${esc(s.url)}.</div></div>`:''}
   <div class="lvl">${lvSvg(r.level,{big:true,hollow:!off})}<div><div class="lname">${off?'Level':'Indicative level'} ${r.level} · ${esc(lvName(r.level))}${stale?' <span class="chip stale">'+ico('i-clock')+' last known</span>':''}</div><div class="lsub">${ico(h.icon)} ${esc(h.en)} · ${esc(rel)}</div></div></div>
   <h3 id="t-${r.id}">${esc(r.title)}</h3>
   <dl class="facts">
    <dt>Source</dt><dd>${esc(s.name)} ${off?'':'<span class="chip guide">model / data summary</span>'}</dd>
    <dt>Published</dt><dd>${esc(fmt(ms(r.published)))} (${ago(ms(r.published))})</dd>
    <dt>Valid</dt><dd>${esc(validTxt)}</dd>
    <dt>Coverage</dt><dd>${esc(r.coverage)}</dd>
    <dt>Confidence</dt><dd><strong>${esc(r.certainty)}.</strong> ${esc(r.uncertainty)}</dd>
    <dt>Data class</dt><dd>${esc(s.data)}</dd>
   </dl>
   <p><strong>What this means:</strong> ${esc(r.why)}</p>
   <div class="actions"><h4>${esc(t('todo'))}${o.sector?' — '+esc(o.sector):''}</h4>
    <ul>${(acts.sector.length?acts.sector:acts.all).map(a=>`<li>${esc(a)}</li>`).join('')}</ul>
    ${acts.sector.length?`<details><summary>General precautions</summary><ul>${acts.all.map(a=>`<li>${esc(a)}</li>`).join('')}</ul></details>`:''}</div>
   <div class="row">${r.cap?`<button class="btn sec sm" data-act="cap" data-id="${r.cap}">${ico('i-ext')} View original CAP message</button>`:''}
    <button class="btn sec sm" data-act="sub-from" data-id="${r.id}">${ico('i-bell')} Alert me</button>
    <button class="btn ghost sm" data-act="share" data-id="${r.id}">${ico('i-copy')} Copy text</button></div>
   <p class="disc-note">${off?'Summary by ClimatePulse; the issuer\'s original message governs. Follow official instructions.':'Computer model output or data summary. <strong>Not an official warning</strong>; no authority has issued it. It may be wrong. If an official warning exists it is listed under Official warnings.'}</p>
  </div></article>`}
function obsCard(o){
 const p=D.place(o.place);const st=o.status;
 const chip=st==='verified'?'<span class="chip ok">'+ico('i-check')+' Reviewed by operator</span>':st==='rejected'?'<span class="chip bad">'+ico('i-x')+' Rejected</span>':'<span class="chip comm">Unverified</span>';
 return `<article class="card comm" aria-label="Community observation ${esc(o.id)}"><div class="band">${ico('i-comm')}<span>${st==='verified'?'Community observation — reviewed':'Unverified community observation'}</span>${chip}</div>
 <div class="body"><h3>${esc(o.type)} — ${esc(p.name)}${o.sub?', '+esc(o.sub):''}</h3><p>${esc(o.text)}</p>
 <p class="small muted">${esc(fmt(ms(o.at)))} · ${esc(o.by)}${o.checked?' · '+esc(o.checked):''}</p>
 <p class="disc-note">A community observation is not an official warning and may be wrong.${st==='verified'?' Reviewed means a county operator found it plausible, not that it is an official finding.':''}</p></div></article>`}
const skel=(n=4)=>`<div aria-busy="true" aria-label="Loading">${Array.from({length:n},(_,i)=>`<div class="skel" style="width:${90-i*12}%"></div>`).join('')}<p class="muted small">Loading latest official warnings…</p></div>`;
function scenBanner(){
 if(S.scenario==='offline')return `<div class="banner stale" role="status">${ico('i-wifioff')}<div><h3>You are offline</h3>Showing the copy saved at ${esc(fmt(fetchAt('kmd-cap')))}. New warnings cannot arrive until you reconnect. Alerts by SMS may still reach you.</div></div>`;
 if(S.scenario==='down')return `<div class="banner bad" role="alert">${ico('i-warn')}<div><h3>Could not reach the Kenya Meteorological Department feed</h3>Showing the last known warnings (checked ${ago(fetchAt('kmd-cap'))}). We will keep retrying. For urgent information use official channels (see Prepare → emergency contacts).</div></div>`;
 return '';
}
function levelLegend(){return `<div class="legend" aria-label="Legend">
  ${[0,1,2,3,4].map(n=>`<span>${lvSvg(n)}${n?'L'+n+' ':''}${esc(lvName(n))}</span>`).join('')}
  <span><svg class="lv lv-2 hollow" aria-hidden="true"><use href="#i-l2"/></svg>Dashed hollow = forecast guidance only</span>
  <span><svg width="26" height="14" aria-hidden="true"><rect x="1" y="2" width="24" height="10" fill="none" stroke="var(--official)" stroke-width="3"/></svg>Solid border = official warning area</span>
  <span><svg width="26" height="14" aria-hidden="true"><ellipse cx="13" cy="7" rx="12" ry="5" fill="none" stroke="var(--guide)" stroke-width="2.5" stroke-dasharray="5 3"/></svg>Dashed ellipse = guidance zone</span></div>`}

// ---------- map
const PX=lon=>(lon-33.6)*72,PY=lat=>(5.0-lat)*72;
const OUT=[[33.95,0.15],[34.0,0.4],[34.27,0.63],[34.55,0.95],[35.0,1.6],[34.6,2.5],[34.4,3.4],[33.99,4.2],[34.4,4.62],[35.9,4.62],[36.85,4.45],[37.6,3.8],[38.1,3.6],[39.05,3.53],[39.8,3.9],[40.8,4.2],[41.9,3.98],[41.2,3.0],[41.0,2.8],[41.0,-0.9],[41.55,-1.67],[40.9,-2.1],[40.2,-2.8],[39.9,-3.4],[39.5,-4.0],[39.2,-4.68],[38.6,-4.2],[37.7,-3.4],[37.2,-3.2],[36.8,-2.9],[36.0,-2.4],[35.1,-1.7],[34.05,-1.0],[33.95,-0.9]];
const LAKE=[[33.95,0.2],[34.25,0.05],[34.7,-0.12],[34.95,-0.3],[34.6,-0.5],[34.1,-0.7],[33.95,-0.95],[33.8,-0.5]];
const SEA=[[41.55,-1.67],[40.9,-2.1],[40.2,-2.8],[39.9,-3.4],[39.5,-4.0],[39.2,-4.68],[43,-5],[43,-1.67]];
const pts=a=>a.map(([x,y])=>PX(x).toFixed(1)+','+PY(y).toFixed(1)).join(' ');
const LAB={bungoma:[-16,-8,'end'],kakamega:[-16,6,'end'],'homa-bay':[-16,14,'end'],kisumu:[16,16,'start'],nairobi:[-16,16,'end'],machakos:[16,4,'start'],nyeri:[16,-6,'start'],kilifi:[-16,4,'end'],mombasa:[-16,4,'end'],'tana-river':[16,6,'start']};
function mapSVG(){
 const defs=`<defs>${[1,2,3,4].map(n=>`<pattern id="hp${n}" width="${[0,14,9,6,4][n]}" height="${[0,14,9,6,4][n]}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="100%" height="100%" fill="var(--surface)" fill-opacity=".35"/><line x1="0" y1="0" x2="0" y2="${[0,14,9,6,4][n]}" stroke="var(--r${n})" stroke-width="${[0,3,3.5,4,4][n]}"/></pattern>`).join('')}</defs>`;
 const iso=`<g aria-hidden="true"><path class="iso" d="M20 600 C120 560 160 620 260 600 S420 560 600 610"/><path class="iso" d="M20 640 C130 600 190 660 280 640 S430 600 600 650"/><path class="iso" d="M10 120 C110 90 190 140 290 110 S480 80 610 130"/><path class="iso" d="M10 160 C120 130 200 180 300 150 S490 120 610 170"/><path class="iso" d="M40 260 C90 240 120 300 90 340"/></g>`;
 let polys='',ells='',marks='',tags='';
 if(S.scenario!=='quiet'&&S.scenario!=='loading'){
  D.RISKS.filter(r=>r.cls==='official'&&D.POLY[r.id]&&ms(r.from)<=now()+WIN[S.win]*36e5&&ms(r.to)>=now()&&(S.layer==='all'||r.hazard===S.layer)).forEach(r=>{
   const p=D.POLY[r.id];const ys=p.map(q=>q[1]),xs=p.map(q=>q[0]);const cx=PX(Math.min(...xs))+2,cy=PY(Math.min(...ys))+5;
   polys+=`<polygon class="wpoly" points="${pts(p)}" fill="url(#hp${r.level})"><title>Official warning area, level ${r.level}: ${esc(r.title)}</title></polygon>`;tags+=`<g><rect class="tag" x="${cx}" y="${cy}" width="92" height="18" rx="3"/><text class="wlab" x="${cx+6}" y="${cy+13}">OFFICIAL · L${r.level}</text></g>`});
  D.RISKS.filter(r=>r.cls==='guidance'&&D.GUIDE[r.id]&&ms(r.from)<=now()+WIN[S.win]*36e5&&ms(r.to)>=now()&&(S.layer==='all'||r.hazard===S.layer)).forEach(r=>{
   const [lo,la,rx,ry]=D.GUIDE[r.id];const cx=PX(lo),cy=PY(la);
   ells+=`<g><title>Forecast guidance zone, indicative level ${r.level} (not an official warning)</title><ellipse class="gell" cx="${cx}" cy="${cy}" rx="${rx*72}" ry="${ry*72}"/>${rx>1?`<rect class="gtag" x="${cx-44}" y="${cy+ry*72-9}" width="88" height="17" rx="3"/><text class="gtxt" x="${cx}" y="${cy+ry*72+3}" text-anchor="middle">GUIDANCE · L${r.level}</text>`:''}</g>`})}
 D.PLACES.forEach(p=>{
  const off=risksFor(p.id,{layer:S.layer,cls:'official'}),gd=risksFor(p.id,{layer:S.layer,cls:'guidance'});
  const lo=maxLvl(off),lg=maxLvl(gd);const hollow=!lo&&lg;const L=lo||lg;const x=PX(p.lon),y=PY(p.lat);const sel=p.id===S.placeId;
  const st=off.concat(gd).some(isStale);
  const [dx,dy,an]=LAB[p.id]||[16,4,'start'];const size=L?28:22;
  const lab=`${p.name}: ${L?(hollow?'forecast guidance only, indicative level ':'official level ')+L+' '+lvName(L):'no active warning'}${st?', data may be stale':''}`;
  marks+=`<g class="mk lv-${L} ${hollow?'hollow':''} ${sel?'sel':''}" tabindex="0" role="button" aria-label="${esc(lab)}" data-act="pick" data-id="${p.id}" ${sel?'aria-current="true"':''}>
   <circle cx="${x}" cy="${y}" r="24" fill="transparent"/>${sel?`<circle class="halo" cx="${x}" cy="${y}" r="${size/2+6}"/>`:''}
   <use class="shape" href="#i-l${L}" x="${x-size/2}" y="${y-size/2}" width="${size}" height="${size}"/>
   ${L?`<text class="mkn" x="${x}" y="${y+(L===2?6:4.5)}" text-anchor="middle" style="fill:${hollow?'var(--ink)':'var(--on-r'+L+')'}">${L}</text>`:''}
   ${st?`<circle cx="${x+size/2}" cy="${y-size/2}" r="6" fill="var(--stale-soft)" stroke="var(--stale)" stroke-width="2"/>`:''}
   <text class="lbl" x="${x+dx}" y="${y+dy}" text-anchor="${an}">${esc(p.name)}</text></g>`});
 return `<svg class="map" viewBox="0 0 620 715" role="group" aria-label="Schematic map of Kenya with county risk markers. Use the list below or the search box as an alternative." preserveAspectRatio="xMidYMid meet">${defs}
  <rect width="620" height="715" fill="var(--sunken)"/>${iso}<polygon class="water" points="${pts(SEA)}"/><text x="545" y="640" class="lbl" text-anchor="middle" style="fill:var(--ink-2)">Indian Ocean</text>
  <polygon class="land" points="${pts(OUT)}"/><polygon class="water" points="${pts(LAKE)}"/><text x="14" y="478" class="lbl" style="fill:var(--ink-2)">Lake Victoria</text>
  ${polys}${ells}${tags}${marks}
  <g transform="translate(570,40)" aria-hidden="true"><path d="M0 14V-14M-6-6L0-14L6-6" fill="none" stroke="var(--ink)" stroke-width="2"/><text x="0" y="28" text-anchor="middle" class="mkn">N</text></g></svg>`}
function countyTable(){
 const rows=D.PLACES.map(p=>{const o=risksFor(p.id,{layer:S.layer,cls:'official'}),g=risksFor(p.id,{layer:S.layer,cls:'guidance'});return{p,o,g,l:maxLvl(o)*10+maxLvl(g)}}).sort((a,b)=>b.l-a.l);
 return `<div class="tablewrap"><table><caption class="sr">Counties by highest active level</caption><thead><tr><th>County</th><th>Official warning</th><th>Forecast guidance</th></tr></thead><tbody>${rows.map(({p,o,g})=>`<tr><td><button class="link" data-act="pick" data-id="${p.id}">${esc(p.name)}</button></td><td>${o.length?lvBadge(maxLvl(o))+' <span class="small muted">'+o.length+' active</span>':'<span class="muted">None active</span>'}</td><td>${g.length?lvBadge(maxLvl(g),true):'<span class="muted">—</span>'}</td></tr>`).join('')}</tbody></table></div>`}

function placePanel(){
 const p=D.place(S.placeId);const sub=S.subId;
 if(S.scenario==='loading')return `<h1 tabindex="-1">${esc(p.name)}</h1>${skel(6)}`;
 const off=risksFor(p.id,{cls:'official'}),gd=risksFor(p.id,{cls:'guidance'});
 const anyStale=off.concat(gd).some(isStale);
 const top=maxLvl(off);
 const cur=D.current(p.id),fc=D.forecast(p.id);
 const obs=S.obs.filter(o=>o.place===p.id&&o.status!=='rejected');
 const gaps=[];
 if(p.stationKm>=20)gaps.push(`Nearest weather station about ${p.stationKm} km away; values are mostly from model grids (synthetic distance).`);
 else gaps.push(`Nearest weather station about ${p.stationKm} km (synthetic).`);
 if(!p.subs.length)gaps.push('Subcounty detail is not loaded for this county yet — warnings shown at county level.');
 else if(sub&&p.gapSubs&&p.gapSubs[sub])gaps.push(`${sub}: no station within ${p.gapSubs[sub]} km. Subcounty values are model estimates.`);
 gaps.push('Warning areas come from the issuer\'s polygon; a subcounty near the edge may be inside or outside.');
 return `<div class="crumb">Kenya › ${esc(p.region)} › ${esc(p.name)} County${sub?' › '+esc(sub):''}</div>
 <h1 tabindex="-1" id="place-h1">${esc(p.name)}${sub?' — '+esc(sub):''}</h1>
 <div class="row" style="margin-bottom:12px"><button class="btn sm" data-act="sub-place">${ico('i-bell')} Alert me for here</button><a class="btn sec sm" href="#/sector/${S.sector}">${ico('i-sector')} Sector view</a></div>
 ${scenBanner()}${anyStale&&S.scenario!=='down'&&S.scenario!=='offline'?`<div class="banner stale" role="note">${ico('i-clock')}<div><h3>Some data here is stale</h3>Items marked <em>last known</em> may have changed. We never show stale data as current.</div></div>`:''}
 <div class="banner statusbar ${top?'':'ok'}" role="status">${lvSvg(top,{big:true})}<div><h2 style="margin:0">${top?`Highest official warning: Level ${top} · ${esc(lvName(top))}`:'No active official warning for this area'}</h2>
  <span class="small">${top?`${off.length} official warning${off.length>1?'s':''} in the selected time window.`:'This does <strong>not</strong> mean there is no risk. Check forecast guidance and local conditions.'} Window: ${esc(winLabel())}.</span></div></div>
 <section class="sect" aria-labelledby="h-off"><h2 id="h-off">${ico('i-seal')} ${esc(t('off'))} <span class="chip">${off.length}</span></h2>
  <p class="sub">Issued by an authority. Shown exactly as published, with their level, times and area.</p>
  <div class="cards">${off.length?off.map(r=>riskCard(r,{})).join(''):`<div class="panelbox"><strong>No official warnings active.</strong><p class="small muted" style="margin:4px 0 0">Source checked ${ago(fetchAt('kmd-cap'))}. Official warnings come from the Kenya Meteorological Department CAP feed.</p></div>`}</div></section>
 <section class="sect g" aria-labelledby="h-g"><h2 id="h-g">${ico('i-model')} ${esc(t('guide'))} <span class="chip guide">${gd.length}</span></h2>
  <p class="sub"><strong>Forecast guidance — not an official warning.</strong> Computer-model output and data summaries, with their uncertainty. They never trigger official-style alerts.</p>
  <div class="cards">${gd.length?gd.map(r=>riskCard(r,{})).join(''):`<div class="panelbox"><strong>No guidance items for this window.</strong></div>`}</div></section>
 <section class="sect" aria-labelledby="h-c"><h2 id="h-c">${ico('i-sun')} Current conditions and 7-day outlook</h2>
  <p class="sub">Model data: ${esc(D.SOURCES.om.name)} (mock fixture), updated ${ago(fetchAt('om'))}. ${isStale({src:'om'})?'<span class="chip stale">'+ico('i-clock')+' stale</span>':''} Not an official forecast.</p>
  <div class="grid3" style="margin-bottom:12px"><div class="panelbox"><div class="kpi">${cur.t}°C</div><div class="small muted">Feels ${cur.feels}°C</div></div><div class="panelbox"><div class="kpi">${cur.rain24} mm</div><div class="small muted">Rain, last 24 h</div></div><div class="panelbox"><div class="kpi">${cur.wind} km/h</div><div class="small muted">Wind · humidity ${cur.hum}%</div></div></div>
  <div class="tablewrap"><table><caption class="sr">7-day model outlook</caption><thead><tr><th>Day</th><th>High / low</th><th>Rain</th><th>Chance</th></tr></thead><tbody>${fc.map(d=>`<tr><td>${d.day}</td><td class="num">${d.hi}° / ${d.lo}°</td><td class="num">${d.rain} mm</td><td class="num">${d.pop}%</td></tr>`).join('')}</tbody></table></div></section>
 <section class="sect c" aria-labelledby="h-o"><h2 id="h-o">${ico('i-comm')} Community observations nearby <span class="chip comm">${obs.length}</span></h2>
  <p class="sub">Reported by people, not by an authority. Shown as unverified until a county operator reviews them.</p>
  <div class="cards">${obs.length?obs.slice(0,3).map(obsCard).join(''):'<div class="panelbox">No recent observations here.</div>'}</div>
  <p style="margin-top:12px"><a class="btn sec sm" href="#/community/new">${ico('i-plus')} Report what you see</a></p></section>
 <section class="sect" aria-labelledby="h-d"><h2 id="h-d">${ico('i-info')} Data coverage and gaps</h2><ul>${gaps.map(g=>`<li>${esc(g)}</li>`).join('')}</ul></section>`}
function winLabel(){return {now:'now','24':'next 24 hours','72':'next 3 days','168':'next 7 days'}[S.win]}
function vMap(){
 const layers=[{id:'all',en:'All hazards',icon:'i-layers'},...D.HAZARDS];
 const seg=`<div class="seg" role="group" aria-label="Time window">${[['now','Now'],['24','24 h'],['72','3 days'],['168','7 days']].map(([k,l])=>`<button type="button" data-act="win" data-id="${k}" aria-pressed="${S.win===k}">${l}</button>`).join('')}</div>`;
 const lay=`<div class="layers" role="group" aria-label="Hazard layer">${layers.map(l=>`<button class="chip" type="button" style="min-height:44px;cursor:pointer;${S.layer===l.id?'background:var(--brand);color:var(--on-brand);border-color:var(--brand)':''}" data-act="layer" data-id="${l.id}" aria-pressed="${S.layer===l.id}">${l.icon&&l.icon!=='i-layers'?ico(l.icon):''}${esc(l.en)}</button>`).join('')}</div>`;
 const showMap=!S.lite&&!S.mapHidden;
 return `<div class="mapview"><div class="mapcol"><div class="maptools">${seg}<button class="btn ghost sm" type="button" data-act="togglemap" aria-pressed="${!showMap}">${ico('i-map')} ${showMap?'Hide map (save data)':'Show map'}</button><button class="btn ghost sm" type="button" data-act="lite" aria-pressed="${S.lite}">${S.lite?'Lite mode: on':'Lite mode: off'}</button></div>
 <div class="maptools" style="border-top:0">${lay}</div>
 ${showMap?`<div class="mapbox">${mapSVG()}<span class="mapnote">Schematic map, not to scale · boundaries simplified · drag to pan on phones</span></div>${levelLegend()}`:`<div style="padding:16px"><div class="banner info" role="note">${ico('i-info')}<div><h3>${S.lite?'Lite mode':'Map hidden'}: text list</h3>No map images are loaded. Everything on the map is available in this list.${navigator.connection&&navigator.connection.saveData?' Data Saver detected.':''}</div></div>${countyTable()}</div>`}
 </div><aside class="panel" aria-label="Location risk" id="panel">${placePanel()}</aside></div>`}

// ---------- sector view
function sectorTabs(){return `<div class="tabs" role="navigation" aria-label="Sector">${[['farmer','Farmer',''],['school','School',''],['business','Business',''],['community','Community','']].map(([k,l])=>`<a href="#/sector/${k}" ${S.sector===k?'aria-current="page"':''}>${l}</a>`).join('')}</div>`}
function placePick(){return `<div class="row" style="margin-bottom:16px"><label for="sp"><strong>Location:</strong></label><select id="sp" data-act="sp">${D.PLACES.map(p=>`<option value="${p.id}" ${p.id===S.placeId?'selected':''}>${esc(p.name)}</option>`).join('')}</select><span class="small muted">Showing ${esc(winLabel())}</span></div>`}
function vSector(sec){
 S.sector=sec;const p=D.place(S.placeId);const all=risksFor(p.id);
 const head=`<div class="page"><h1 tabindex="-1">Sector view</h1><p class="muted">Actions turned from the same official warnings and labelled guidance. ${synChip}</p>${scenBanner()}${sectorTabs()}${placePick()}`;
 const cards=(list,empty)=>list.length?`<div class="cards">${list.map(r=>riskCard(r,{sector:sec})).join('')}</div>`:`<div class="panelbox">${empty}</div>`;
 let body='';
 if(S.scenario==='loading')return head+skel(6)+'</div>';
 if(sec==='farmer'){const n=D.SECTOR_NOTES.farmer,o=n.outlook;
  const rel=all.filter(r=>['rain','flood','drought','heat','wind','storm'].includes(r.hazard));
  body=`<div class="grid2"><section class="panelbox"><h2>${ico('i-sprout')} Rainfall outlook (season)</h2><p class="small muted">${esc(o.src)} · issued ${esc(o.issued)} · example region: ${esc(o.place)}. Seasonal outlooks give <em>probabilities</em>, not daily rain.</p>
  <div class="barrow" role="img" aria-label="Probability above normal ${o.above} percent, near normal ${o.near} percent, below normal ${o.below} percent"><div class="b-above" style="width:${o.above}%">Above ${o.above}%</div><div class="b-near" style="width:${o.near}%">Near ${o.near}%</div><div class="b-below" style="width:${o.below}%">Below ${o.below}%</div></div>
  <p class="small" style="margin-top:8px">Most likely: wetter than normal (${o.above}%), but ${o.below}% chance of below-normal rain. Plan for both.</p></section>
  <section class="panelbox"><h2>Planting, harvest, drought</h2><h3>Planting guidance</h3><ul>${n.planting.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><h3>Harvest planning</h3><ul>${n.harvest.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><h3>Drought preparation</h3><ul>${n.drought.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><p class="disc-note">Guidance text is a synthetic placeholder. Production text must come from approved sources (KMD agromet bulletin, county agriculture office) and be cited.</p></section></div>
  <h2 style="margin-top:24px">Warnings and guidance for ${esc(p.name)}</h2>${cards(rel,'No active warnings or guidance for this window.')}`}
 if(sec==='school'){const outdoor=all.filter(r=>['rain','storm','heat','flood'].includes(r.hazard)&&r.cls==='official');const lvl=maxLvl(outdoor);
  const verdict=lvl>=3?['Avoid outdoor activities',3]:lvl>=1?['Take care with outdoor activities',lvl]:['No official outdoor restriction',0];
  const trav=all.filter(r=>['flood','rain'].includes(r.hazard));
  body=`<div class="banner statusbar ${lvl?'':'ok'}" role="status">${lvSvg(verdict[1],{big:true})}<div><h2 style="margin:0">Outdoor activity risk: ${verdict[0]}</h2><span class="small">${esc(D.SECTOR_NOTES.school.ops)}</span></div></div>
  <div class="grid2"><section class="panelbox"><h2>${ico('i-school')} Operational checklist</h2><ul><li>Check the warnings below before assembly and sports.</li><li>Decide closures with your county education office — ClimatePulse does not decide.</li><li>Confirm pickup arrangements if roads may flood.</li><li>Share a short note with parents (copy text available on each card).</li></ul></section>
  <section class="panelbox"><h2>Travel and access</h2>${trav.length?`<ul>${trav.map(r=>`<li><span class="chip ${r.cls==='official'?'official':'guide'}">${r.cls==='official'?'Official':'Guidance'}</span> ${esc(r.title)}</li>`).join('')}</ul>`:'<p>No flood or heavy-rain items for this window.</p>'}
  <h3>Reported by community (unverified)</h3><ul>${S.obs.filter(o=>o.place===p.id&&o.status!=='rejected').map(o=>`<li><span class="chip comm">Unverified</span> ${esc(o.type)}: ${esc(o.text)}</li>`).join('')||'<li>None.</li>'}</ul></section></div>
  <h2 style="margin-top:24px">Warnings and guidance</h2>${cards(all,'No active warnings or guidance for this window.')}`}
 if(sec==='business'){
  body=`<div class="grid2"><section class="panelbox"><h2>${ico('i-brief')} Logistics corridors (example)</h2>${D.SECTOR_NOTES.business.corr.map(c=>`<div class="route"><div><strong>${esc(c.route)}</strong><div class="small muted">${esc(c.risk)}</div></div><div>${lvBadge(c.lvl)}</div></div>`).join('')}<p class="disc-note">Corridor levels are derived only from official warnings whose polygon touches the route. Guidance is shown separately in text, never as a level.</p></section>
  <section class="panelbox"><h2>Facility risk checklist</h2><ul><li>Flood: ground-floor stock, generators, server rooms.</li><li>Wind: roofing, signage, open yards.</li><li>Heat: cold chain, staff outdoor work hours.</li><li>Staff: commute and safe-travel plan.</li></ul><button class="btn sec sm" data-act="sim" data-msg="Simulated — site monitoring (multiple sites, polygons) is a Phase B feature.">${ico('i-plus')} Add a site</button></section></div>
  <h2 style="margin-top:24px">Disruption alerts for ${esc(p.name)}</h2>${cards(all,'No disruption alerts for this window.')}`}
 if(sec==='community'){
  body=`<div class="grid2"><section class="panelbox"><h2>${ico('i-people')} Flood preparedness</h2><ol>${D.GUIDANCE[0].steps.map(x=>`<li>${esc(x)}</li>`).join('')}</ol><a href="#/prepare">All preparedness guidance and emergency contacts</a></section>
  <section class="panelbox"><h2>Emergency contacts</h2>${D.CONTACTS.slice(0,3).map(c=>`<p><strong>${esc(c.name)}:</strong> <span class="num">${esc(c.num)}</span><br><span class="small muted">${esc(c.note)}</span></p>`).join('')}</section></div>
  <h2 style="margin-top:24px">Warnings and guidance for ${esc(p.name)}</h2>${cards(all,'No active warnings or guidance for this window.')}
  <h2 style="margin-top:24px">Observations nearby</h2><div class="cards">${S.obs.filter(o=>o.place===p.id&&o.status!=='rejected').map(obsCard).join('')||'<div class="panelbox">None yet.</div>'}</div><p><a class="btn sec" href="#/community/new">${ico('i-plus')} Report what you see</a></p>`}
 return head+body+'</div>'}

// ---------- alerts
function alertTabs(a){return `<div class="tabs" role="navigation" aria-label="Alerts">${[['alerts','Subscriptions'],['alerts/history','History and delivery'],['alerts/new','New subscription']].map(([h,l])=>`<a href="#/${h}" ${a===h?'aria-current="page"':''}>${l}</a>`).join('')}</div>`}
const stChip=s=>({delivered:'<span class="chip ok">'+ico('i-check')+' Delivered</span>',sent:'<span class="chip info">'+ico('i-check')+' Sent (not confirmed)</span>',queued:'<span class="chip">'+ico('i-clock')+' Queued</span>',failed:'<span class="chip bad">'+ico('i-x')+' Failed</span>',bounced:'<span class="chip bad">'+ico('i-warn')+' Bounced</span>',suppressed:'<span class="chip stale">'+ico('i-clock')+' Not sent / held</span>'})[s]||esc(s);
function vAlerts(){
 const rows=S.subs.map(s=>`<article class="panelbox" style="margin-bottom:12px"><div class="row" style="justify-content:space-between"><h3 style="margin:0">${esc(D.place(s.place).name)}${s.sub?' — '+esc(s.sub):''}</h3><div class="row"><button class="btn ghost sm" data-act="sim" data-msg="Simulated — pause/resume saved.">Pause</button><button class="btn ghost sm" data-act="del-sub" data-id="${s.id}">${ico('i-x')} Remove</button></div></div>
 <p class="small" style="margin:6px 0">${s.hazards.map(h=>`<span class="chip">${esc(hazOf(h).en)}</span>`).join(' ')} · minimum Level ${s.min} (${esc(lvName(s.min))})</p>
 <p class="small muted" style="margin:0">Official warnings: ${s.official?'on':'off'} · Forecast guidance digest: ${s.digest?'on (labelled “not an official warning”)':'off'} · ${s.channels.map(c=>c==='sms'?'SMS (sandbox)':'Email').join(', ')} · ${s.lang==='sw'?'Kiswahili':'English'}</p></article>`).join('');
 return `<div class="page"><h1 tabindex="-1">Alerts</h1>${alertTabs('alerts')}${scenBanner()}
 <div class="banner info" role="note">${ico('i-info')}<div><h3>How alerts work</h3>Alerts are created <strong>only</strong> from validated official messages. Forecast guidance can only be sent as an opt-in <em>digest</em> that says “not an official warning”. SMS in this prototype uses a <strong>sandbox adapter</strong>: nothing is really sent.</div></div>
 ${S.scenario==='loading'?skel(4):(rows||`<div class="panelbox"><h2>No subscriptions yet</h2><p>Choose a place and what to be alerted about. You can unsubscribe at any time.</p></div>`)}
 <a class="btn" href="#/alerts/new">${ico('i-plus')} New subscription</a></div>`}
function vAlertNew(){
 const e=S.draftSub||{};
 return `<div class="page" style="max-width:760px"><h1 tabindex="-1">New alert subscription</h1>${alertTabs('alerts/new')}
 <form id="subform" novalidate>
  <div class="field" data-f="place"><label for="f-place">County</label><select id="f-place" name="place" required><option value="">Choose a county</option>${D.PLACES.map(p=>`<option value="${p.id}" ${p.id===(e.place||S.placeId)?'selected':''}>${esc(p.name)}</option>`).join('')}</select><div class="err">${ico('i-warn')}<span>Choose a county.</span></div></div>
  <div class="field"><label for="f-sub">Subcounty (optional)</label><select id="f-sub" name="sub"></select><div class="hint">Subcounty precision is the most detail we store. We never track continuous GPS.</div></div>
  <fieldset class="field" data-f="hazards"><legend>What should we alert you about?</legend><div class="opts">${D.HAZARDS.map(h=>`<label class="opt"><input type="checkbox" name="hazards" value="${h.id}" ${(e.hazards||['rain','flood']).includes(h.id)?'checked':''}>${ico(h.icon)} ${esc(h.en)}</label>`).join('')}</div><div class="err">${ico('i-warn')}<span>Choose at least one hazard.</span></div></fieldset>
  <div class="field"><label for="f-min">Minimum level</label><select id="f-min" name="min">${[1,2,3,4].map(n=>`<option value="${n}" ${n===2?'selected':''}>Level ${n} · ${esc(lvName(n))} and above</option>`).join('')}</select></div>
  <fieldset class="field"><legend>Message types</legend><div class="opts"><label class="opt"><input type="checkbox" name="official" checked disabled>${ico('i-seal')} Official warnings (always on)</label><label class="opt"><input type="checkbox" name="digest">${ico('i-model')} Forecast guidance digest — “not an official warning”</label></div></fieldset>
  <fieldset class="field" data-f="channels"><legend>How should we reach you?</legend><div class="opts"><label class="opt"><input type="checkbox" name="ch" value="email" checked>${ico('i-mail')} Email</label><label class="opt"><input type="checkbox" name="ch" value="sms">${ico('i-sms')} SMS (sandbox)</label></div><div class="err">${ico('i-warn')}<span>Choose at least one way to reach you.</span></div></fieldset>
  <div class="formgrid"><div class="field" data-f="email"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" inputmode="email" placeholder="you@example.test"><div class="err">${ico('i-warn')}<span>Enter a valid email address, like name@example.com.</span></div></div>
  <div class="field" data-f="phone"><label for="f-phone">Mobile number</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" inputmode="tel" placeholder="+2547XXXXXXXX"><div class="err">${ico('i-warn')}<span>Use a Kenyan mobile number like +254712345678.</span></div></div></div>
  <div class="field"><label for="f-lang">Language</label><select id="f-lang" name="lang"><option value="en">English</option><option value="sw">Kiswahili (draft translation)</option></select></div>
  <div class="field" data-f="consent"><label class="opt" style="display:flex"><input type="checkbox" name="consent"><span>I agree that ClimatePulse stores my contact and county/subcounty to send these alerts. I can unsubscribe or delete my data in Settings at any time. <a href="#/sources#privacy">Privacy summary</a></span></label><div class="err">${ico('i-warn')}<span>Please agree before subscribing.</span></div></div>
  <div class="banner info" role="note">${ico('i-info')}<div>Alerts can be delayed or fail, especially on busy networks. Do not rely on them alone. Follow official channels.</div></div>
  <button class="btn" type="submit">${ico('i-bell')} Subscribe</button> <a class="btn ghost" href="#/alerts">Cancel</a>
 </form></div>`}
function vHistory(){
 const rows=S.history.map(a=>`<tr><td class="num">${esc(a.id)}</td><td>${a.cls==='official'?'<span class="chip official">'+ico('i-seal')+' Official</span>':'<span class="chip guide">'+ico('i-model')+' Guidance digest</span>'}</td><td><strong>${esc(a.subject)}</strong><br>${esc(a.place)} · <span class="small muted">${esc(a.hazard)} · Level ${a.level}</span></td><td>${a.channels.map(c=>`<div>${c.ch==='sms'?'SMS (sandbox)':'Email'}: ${stChip(c.status)}</div>`).join('')}</td><td>${esc(fmt(ms(a.created)))}</td><td><button class="link" data-act="deliv" data-id="${a.id}">Details</button></td></tr>`).join('');
 return `<div class="page"><h1 tabindex="-1">Alert history and delivery status</h1>${alertTabs('alerts/history')}${scenBanner()}
 <div class="banner info" role="note">${ico('i-info')}<div>Every alert is logged with its delivery status per channel. <strong>Sent</strong> means handed to the provider; only <strong>Delivered</strong> is confirmed. ${synChip}</div></div>
 ${S.scenario==='loading'?skel(5):`<div class="tablewrap"><table><caption class="sr">Alerts sent</caption><thead><tr><th>ID</th><th>Type</th><th>For</th><th>Delivery</th><th>Created</th><th><span class="sr">Details</span></th></tr></thead><tbody>${rows}</tbody></table></div>`}</div>`}
function delivDlg(id){
 const a=S.history.find(x=>x.id===id);const body=`<p><span class="chip ${a.cls==='official'?'official':'guide'}">${a.cls==='official'?'Official warning':'Forecast guidance digest — not an official warning'}</span> ${synChip}</p><p><strong>${esc(a.subject)}</strong><br>${esc(a.place)} · ${esc(a.hazard)} · Level ${a.level}</p>
 <ol class="timeline"><li><strong>${esc(fmt(ms(a.created)))}</strong><br>Created from validated input ${esc(a.risk)} (${a.cls==='official'?'official CAP message':'model guidance, digest opt-in'}).</li>
 ${a.channels.map(c=>`<li><strong>${c.ch==='sms'?'SMS via sandbox adapter':'Email'}</strong> ${stChip(c.status)}<br><span class="small muted">${c.at?esc(fmt(ms(c.at)))+' · ':''}${c.attempts} attempt${c.attempts===1?'':'s'}${c.reason?' · '+esc(c.reason):''}</span></li>`).join('')}</ol>
 ${a.channels.some(c=>c.status==='failed'||c.status==='bounced')?'<div class="banner bad" role="note">'+ico('i-warn')+'<div>Delivery problem. Check your phone or mailbox, or use the official channels in Prepare.</div></div><button class="btn sec" data-act="sim" data-msg="Simulated — retry queued.">Retry now</button>':''}`;
 openDlg('Alert '+a.id,body)}

// ---------- history charts
function vHist(){
 const p=D.place(S.hist.place);const cmpKey=S.hist.cmp;const now_=D.rain(p.id,'now');const cmp=cmpKey==='clim'?null:D.rain(p.id,cmpKey);
 const n=now_.obs.length;const sum=a=>a.reduce((x,y)=>x+y,0);
 const sObs=sum(now_.obs),sNorm=sum(now_.clim.slice(0,n)),pct=Math.round(sObs/sNorm*100);
 const W=700,H=300,m={l:44,r:12,t:16,b:44};const iw=W-m.l-m.r,ih=H-m.t-m.b;const mx=Math.max(...now_.p90,...(cmp?cmp.obs:[0]),...now_.obs)*1.1;const bw=iw/9;const Y=v=>m.t+ih-(v/mx)*ih;
 const dek=['Oct 1','Oct 2','Oct 3','Nov 1','Nov 2','Nov 3','Dec 1','Dec 2','Dec 3'];
 const band=`<polygon class="bd" points="${now_.p90.map((v,i)=>`${m.l+bw*(i+.5)},${Y(v)}`).join(' ')} ${now_.p10.map((v,i)=>`${m.l+bw*(8-i+.5)},${Y(now_.p10[8-i])}`).join(' ')}"/>`;
 const ticks=[0,.25,.5,.75,1].map(f=>{const v=Math.round(mx*f);return `<line class="gr" x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${m.l-6}" y="${Y(v)+4}" text-anchor="end">${v}</text>`}).join('');
 const series=cmp?cmp.obs:now_.obs;
 const bars=series.map((v,i)=>`<rect class="ob" x="${m.l+bw*i+bw*.15}" y="${Y(v)}" width="${bw*.7}" height="${m.t+ih-Y(v)}"><title>${dek[i]}: ${v} mm</title></rect>`).join('');
 const partial=!cmp?`<rect class="part" x="${m.l+bw*5+bw*.15}" y="${m.t}" width="${bw*.7}" height="${ih}"/><text x="${m.l+bw*5.5}" y="${m.t+ih-8}" text-anchor="middle" style="font-weight:700">in progress</text>`:'';
 const line=`<polyline class="nm" points="${now_.clim.map((v,i)=>`${m.l+bw*(i+.5)},${Y(v)}`).join(' ')}"/>`;
 const xl=dek.map((d,i)=>`<text x="${m.l+bw*(i+.5)}" y="${H-24}" text-anchor="middle">${d}</text>`).join('');
 const params={dataset:'CHIRPS-v3 rainfall (SYNTHETIC fixture v0)',place:p.id,season:'OND 2026 (dekads 1–5 complete)',compare:cmpKey==='clim'?'1991-2020 climatology':'OND '+cmpKey+' (synthetic)',aggregation:'dekadal sum, mm',baseline:'1991-2020',percentiles:'p10-p90'};
 const json=JSON.stringify(params);const checksum=D.hash(json+JSON.stringify(series)+JSON.stringify(now_.clim)).toString(16).padStart(8,'0');
 const imp=D.IMPACTS.filter(x=>x.place===p.id);
 const anomText=pct>=120?'wetter than the 1991–2020 average':pct<=80?'drier than the 1991–2020 average':'near the 1991–2020 average';
 return `<div class="page"><h1 tabindex="-1">Historical comparison</h1><p class="muted">Compare this season with the long-term average and past years. ${synChip}</p>${scenBanner()}
 <div class="row" style="margin-bottom:16px"><label for="hp"><strong>Place</strong></label><select id="hp" data-act="hp">${D.PLACES.map(x=>`<option value="${x.id}" ${x.id===p.id?'selected':''}>${esc(x.name)}</option>`).join('')}</select>
 <label for="hc"><strong>Compare with</strong></label><select id="hc" data-act="hc"><option value="clim" ${cmpKey==='clim'?'selected':''}>1991–2020 average</option><option value="2023" ${cmpKey==='2023'?'selected':''}>Same season 2023 (synthetic)</option><option value="2019" ${cmpKey==='2019'?'selected':''}>Same season 2019 (synthetic)</option></select></div>
 ${S.scenario==='loading'?skel(6):`<section class="panelbox"><h2>Short-rains rainfall (Oct–Dec), ${esc(p.name)}</h2>
 <p><strong>Season so far: ${sObs} mm — ${pct}% of the average for the same dekads (${anomText}).</strong> <span class="small muted">Dekad = 10-day period. Last bar is still in progress and not counted.</span></p>
 <svg class="climg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Bar chart of dekadal rainfall for ${esc(p.name)}, ${cmp?'comparison year':'this season'}, with dashed line for the 1991 to 2020 average and shaded band for the 10th to 90th percentile. Data table below.">${ticks}${band}${bars}${partial}${line}${xl}<text x="${m.l}" y="${H-6}">mm per dekad · bars = ${cmp?'OND '+cmpKey:'OND 2026'} · dashed line = 1991–2020 average · shaded = typical range (10th–90th percentile)</text></svg>
 <details><summary>Data table</summary><div class="tablewrap"><table><thead><tr><th>Dekad</th><th>${cmp?'OND '+cmpKey:'OND 2026'} (mm)</th><th>Average (mm)</th><th>Typical range</th></tr></thead><tbody>${dek.map((d,i)=>`<tr><td>${d}</td><td class="num">${series[i]!==undefined?series[i]:'in progress'}</td><td class="num">${now_.clim[i]}</td><td class="num">${now_.p10[i]}–${now_.p90[i]}</td></tr>`).join('')}</tbody></table></div></details></section>
 <div class="grid2" style="margin-top:16px"><section class="panelbox"><h2>Reported impacts</h2>${imp.length?`<ul>${imp.map(x=>`<li><strong>${x.year}</strong> — ${esc(x.event)}<br>${esc(x.impact)}<br><span class="small muted">Source: ${esc(x.source)}</span></li>`).join('')}</ul>`:'<p>No reported impacts on file for this place (synthetic data set). Absence of a record is not evidence that nothing happened.</p>'}</section>
 <section class="panelbox"><h2>${ico('i-shield')} Reproducibility</h2><p class="small">Anyone with these parameters and the same data version gets the same numbers.</p><pre class="xml" tabindex="0">${esc(JSON.stringify(params,null,1))}</pre><p class="small">Result checksum: <span class="mono" id="cks">${checksum}</span></p><div class="row"><button class="btn sec sm" data-act="copyq" data-q="${esc(json)}">${ico('i-copy')} Copy query</button><button class="btn sec sm" data-act="export" data-id="${p.id}">${ico('i-download')} Export CSV</button></div></section></div>`}</div>`}

// ---------- prepare, community, sources, settings, start
function vPrepare(){
 return `<div class="page"><h1 tabindex="-1">Prepare</h1><p class="muted">Preparedness guidance and emergency contacts.</p>
 <div class="banner bad" role="note">${ico('i-warn')}<div><h3>Prototype content</h3>Guidance below is a draft placeholder written from general safety practice. Before launch it must be replaced or approved by a named authority (e.g. NDOC, Kenya Red Cross, ministry of health) and cite them. Contact numbers are <strong>unverified</strong>.</div></div>
 <div class="grid2"><section><h2>Safety guidance</h2>${D.GUIDANCE.map((g,i)=>`<details ${i===0?'open':''} class="panelbox" style="margin-bottom:8px"><summary>${esc(g.t)}</summary><ol>${g.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol><p class="small muted">Reviewer: <em>pending</em> · Source: <em>to be cited</em></p></details>`).join('')}</section>
 <section><h2>Emergency contacts</h2>${D.CONTACTS.map(c=>`<div class="panelbox" style="margin-bottom:8px"><strong>${esc(c.name)}</strong> <span class="chip stale">Unverified</span><div class="kpi" style="font-size:1.5rem;margin:4px 0">${esc(c.num)}</div><div class="small muted">${esc(c.note)}</div></div>`).join('')}</section></div></div>`}
function vCommunity(sub){
 if(sub==='new')return vObsForm();
 return `<div class="page"><h1 tabindex="-1">Community observations</h1><p class="muted">What people are seeing on the ground. <strong>Not official.</strong> Each is shown as unverified until a county operator reviews it.</p>${scenBanner()}
 <div class="row" style="margin-bottom:16px"><a class="btn" href="#/community/new">${ico('i-plus')} Report an observation</a></div>
 <div class="cards">${S.scenario==='loading'?skel(4):S.obs.map(obsCard).join('')}</div></div>`}
function vObsForm(){
 return `<div class="page" style="max-width:700px"><h1 tabindex="-1">Report an observation</h1><div class="banner info" role="note">${ico('i-comm')}<div>Your report will be labelled <strong>“Unverified community observation”</strong>. It cannot trigger an official-style alert. Do not include phone numbers, ID numbers or photos of people.</div></div>
 <form id="obsform" novalidate>
 <div class="field" data-f="place"><label for="o-place">County</label><select id="o-place" name="place"><option value="">Choose a county</option>${D.PLACES.map(p=>`<option value="${p.id}" ${p.id===S.placeId?'selected':''}>${esc(p.name)}</option>`).join('')}</select><div class="err">${ico('i-warn')}<span>Choose a county.</span></div></div>
 <div class="field" data-f="type"><label for="o-type">What are you seeing?</label><select id="o-type" name="type"><option value="">Choose one</option>${['Flooded road','River level rising','Heavy rain','Strong wind','Hail','Landslide','Dry water point','Extreme heat'].map(x=>`<option>${x}</option>`).join('')}</select><div class="err">${ico('i-warn')}<span>Choose what you are seeing.</span></div></div>
 <div class="field" data-f="text"><label for="o-text">Describe it (10–280 characters)</label><textarea id="o-text" name="text" maxlength="280"></textarea><div class="hint" id="o-count">0 / 280</div><div class="err">${ico('i-warn')}<span id="o-err">Write at least 10 characters.</span></div></div>
 <div class="field"><label class="opt"><input type="checkbox" name="photo" disabled> Add a photo (not in prototype; production re-encodes images and strips location data)</label></div>
 <button class="btn" type="submit">Submit observation</button> <a class="btn ghost" href="#/community">Cancel</a></form></div>`}
function vSources(){
 const rows=Object.entries(D.SOURCES).map(([k,s])=>{const st=srcState(k);return `<tr><td><strong>${esc(s.name)}</strong><br><span class="small muted">${esc(s.url)}</span></td><td>${s.cls==='official'?'<span class="chip official">Official</span>':s.cls==='guidance'?'<span class="chip guide">Guidance / data</span>':'<span class="chip comm">Community</span>'}</td><td>${esc(s.cadence)}</td><td>${k==='comm'?'—':esc(fmt(fetchAt(k)))}${st!=='ok'&&k!=='comm'?'<br><span class="chip stale">'+ico('i-clock')+' '+st+'</span>':''}</td><td class="small">${esc(s.terms)}</td><td class="small">${esc(s.data)}</td></tr>`}).join('');
 return `<div class="page"><h1 tabindex="-1">Sources and how to read ClimatePulse</h1>${scenBanner()}
 <div class="grid3" style="margin-bottom:16px"><div class="card official"><div class="band">${ico('i-seal')} Official warning</div><div class="body small">Issued by an authority (CAP). Solid filled header, solid border, filled level shape.</div></div><div class="card guide"><div class="band">${ico('i-model')} Forecast guidance</div><div class="body small"><strong>Not an official warning.</strong> Model or data summary. Dashed border, hollow level shape.</div></div><div class="card comm"><div class="band">${ico('i-comm')} Community</div><div class="body small">Unverified report from a person. Dotted border.</div></div></div>
 <h2>Data sources</h2><div class="tablewrap"><table><caption class="sr">Data sources</caption><thead><tr><th>Source</th><th>Voice</th><th>Cadence</th><th>Last checked</th><th>Terms status</th><th>Data class</th></tr></thead><tbody>${rows}</tbody></table></div>
 <p class="small muted">Terms status reflects what was read during research (see design/product-brief.md). “Link-out only” means ClimatePulse does not redistribute until the owner agrees.</p>
 <h2 id="privacy" style="margin-top:24px">Privacy summary (draft)</h2><ul><li>We store the contact details you give and your county or subcounty to send alerts.</li><li>No continuous GPS tracking. “Use my location” is used once to pick a county.</li><li>You can unsubscribe and delete your data in Settings. Retention period to be set with counsel.</li><li>Community observations are public once reviewed; do not include personal details.</li></ul>
 <h2 style="margin-top:24px">Limits and disclaimer</h2><p>ClimatePulse is a decision-support layer. It is not an issuing authority and does not replace the Kenya Meteorological Department, the National Disaster Operations Centre or county disaster teams. Information may be incomplete, delayed or wrong. Alerts by email or SMS can fail.</p></div>`}
function vSettings(){
 return `<div class="page" style="max-width:760px"><h1 tabindex="-1">Settings</h1>
 <section class="panelbox" style="margin-bottom:12px"><h2>Display</h2><div class="row"><label for="s-lang">Language</label><select id="s-lang" data-act="setlang"><option value="en" ${S.lang==='en'?'selected':''}>English</option><option value="sw" ${S.lang==='sw'?'selected':''}>Kiswahili (draft translation — needs native review)</option></select>
 <label for="s-theme">Theme</label><select id="s-theme" data-act="settheme"><option value="auto" ${S.theme==='auto'?'selected':''}>Match device</option><option value="light" ${S.theme==='light'?'selected':''}>Light</option><option value="dark" ${S.theme==='dark'?'selected':''}>Dark</option></select></div>
 <p><label class="opt"><input type="checkbox" id="s-lite" ${S.lite?'checked':''} data-act="lite-check"> Lite mode: no map, text lists only (saves data on slow networks)</label></p></section>
 <section class="panelbox" style="margin-bottom:12px"><h2>Quiet hours for SMS</h2><p class="small muted">Official warnings at Level 3–4 are always sent immediately. Lower levels wait until quiet hours end.</p><div class="row"><label for="q-from">From</label><input type="text" id="q-from" value="${esc(S.quiet.from)}" size="6"><label for="q-to">To</label><input type="text" id="q-to" value="${esc(S.quiet.to)}" size="6"><button class="btn sec sm" data-act="sim" data-msg="Simulated — quiet hours saved.">Save</button></div></section>
 <section class="panelbox"><h2>Your data</h2><p>Export or delete everything ClimatePulse holds about you (subscriptions, contact details, observations you submitted).</p><div class="row"><button class="btn sec" data-act="sim" data-msg="Simulated — a data export would be emailed to you.">${ico('i-download')} Export my data</button><button class="btn danger" data-act="del-all">${ico('i-x')} Delete my data</button></div></section></div>`}
function vStart(){
 const o=S.onb;const steps=['Where are you?','Who are you?','Alerts'];
 const hd=`<ol class="steps" aria-label="Setup steps">${steps.map((s,i)=>`<li ${o.step===i+1?'aria-current="step"':''} class="${o.step>i+1?'done':''}">${i+1}. ${s}</li>`).join('')}</ol>`;
 let b='';
 if(o.step===1){const p=D.place(o.place);b=`<div class="field" data-f="place"><label for="b-place">County</label><select id="b-place">${D.PLACES.map(x=>`<option value="${x.id}" ${x.id===o.place?'selected':''}>${esc(x.name)}</option>`).join('')}</select></div>
  <div class="field"><label for="b-sub">Subcounty</label><select id="b-sub"><option value="">County level</option>${p.subs.map(x=>`<option ${x===o.sub?'selected':''}>${esc(x)}</option>`).join('')}</select>${p.subs.length?'':'<div class="hint">Subcounty detail is not loaded for this county yet.</div>'}</div><p class="small muted">You can also use the search box or “Use my location”. We use location once to pick a county and do not track you.</p>`}
 if(o.step===2){b=`<fieldset class="field"><legend>I mostly need information for</legend><div class="opts">${[['farmer','Farming'],['school','A school'],['business','A business'],['community','My household / community']].map(([k,l])=>`<label class="opt"><input type="radio" name="sec" value="${k}" ${o.sector===k?'checked':''}> ${l}</label>`).join('')}</div></fieldset>`}
 if(o.step===3){b=`<div class="field" data-f="email"><label for="b-email">Email for alerts (optional)</label><input id="b-email" type="email" value="${esc(o.email)}" placeholder="you@example.test" inputmode="email"><div class="hint">Skip to use the app without alerts. You can add SMS later.</div><div class="err">${ico('i-warn')}<span>Enter a valid email address, like name@example.com.</span></div></div><div class="banner info" role="note">${ico('i-info')}<div>Only official warnings are sent as alerts. We store your email and county to do this; you can delete it in Settings.</div></div>`}
 return `<div class="page" style="max-width:640px"><h1 tabindex="-1">Welcome to ClimatePulse</h1><p class="muted">Three quick steps. No account needed to see warnings.</p>${hd}<form id="onbform" novalidate>${b}<div class="row">${o.step>1?'<button class="btn ghost" type="button" data-act="onb-back">Back</button>':''}<button class="btn" type="submit">${o.step<3?'Next':'Finish'}</button>${o.step===3?'<button class="btn ghost" type="button" data-act="onb-skip">Skip alerts</button>':''}</div></form></div>`}

// ---------- ops
function opsGuard(){return S.role==='operator'}
function opsTabs(a){return `<div class="tabs" role="navigation" aria-label="Operator">${[['ops','Source health'],['ops/pipeline','Alert pipeline'],['ops/moderation','Moderation'],['ops/audit','Audit log']].map(([h,l])=>`<a href="#/${h}" ${a===h?'aria-current="page"':''}>${l}</a>`).join('')}<a href="#/ops-out" style="margin-left:auto">Sign out</a></div>`}
function vOpsLogin(){return `<div class="page" style="max-width:460px"><h1 tabindex="-1">Operator sign-in</h1><p class="muted">For county and NGO operators. Prototype accepts: any valid email, password of 12+ characters, code 123456. ${synChip}</p>
 <form id="loginform" novalidate><div class="field" data-f="email"><label for="l-email">Work email</label><input id="l-email" type="email" autocomplete="username" inputmode="email"><div class="err">${ico('i-warn')}<span>Enter a valid email address, like name@example.com.</span></div></div>
 <div class="field" data-f="pw"><label for="l-pw">Password</label><input id="l-pw" type="password" autocomplete="current-password"><div class="err">${ico('i-warn')}<span>Password must be at least 12 characters.</span></div></div>
 <div class="field" data-f="code"><label for="l-code">Authenticator code (MFA)</label><input id="l-code" type="text" inputmode="numeric" maxlength="6" autocomplete="one-time-code"><div class="err">${ico('i-warn')}<span>Enter the 6-digit code. In this prototype the code is 123456.</span></div></div>
 <button class="btn" type="submit">Sign in</button></form></div>`}
function vOps(sub){
 if(!opsGuard())return vOpsLogin();
 let body='';
 const head=`<div class="page" style="max-width:1200px"><h1 tabindex="-1">Operator console</h1><p class="muted">Kisumu County disaster office (synthetic operator) ${synChip}</p>${scenBanner()}${opsTabs(sub?'ops/'+sub:'ops')}`;
 if(!sub){body=`<div class="grid3" style="margin-bottom:16px"><div class="panelbox"><div class="kpi">${Object.keys(D.SOURCES).filter(k=>k!=='comm'&&srcState(k)==='ok').length}/${Object.keys(D.SOURCES).length-1}</div><div class="small muted">Sources healthy</div></div><div class="panelbox"><div class="kpi">${S.obs.filter(o=>o.status==='unverified').length}</div><div class="small muted">Observations awaiting review</div></div><div class="panelbox"><div class="kpi">${S.history.filter(a=>a.channels.some(c=>c.status==='failed'||c.status==='bounced')).length}</div><div class="small muted">Alerts with delivery problems</div></div></div>
  <h2>Source health</h2><div class="tablewrap"><table><caption class="sr">Source health</caption><thead><tr><th>Source</th><th>Status</th><th>Last success</th><th>Expected</th></tr></thead><tbody>${Object.entries(D.SOURCES).filter(([k])=>k!=='comm').map(([k,s])=>{const st=srcState(k);return `<tr><td>${esc(s.name)}</td><td>${st==='ok'?'<span class="chip ok">'+ico('i-check')+' OK</span>':st==='failing'?'<span class="chip bad">'+ico('i-x')+' Failing</span>':'<span class="chip stale">'+ico('i-clock')+' Stale</span>'}</td><td>${esc(fmt(fetchAt(k)))} (${ago(fetchAt(k))})</td><td>${esc(s.cadence)}</td></tr>`}).join('')}</tbody></table></div>
  <h2 style="margin-top:24px">Ingest log</h2><div class="tablewrap"><table><thead><tr><th>Time</th><th>Source</th><th>Event</th></tr></thead><tbody>${D.INGEST.map(i=>`<tr><td>${esc(fmt(ms(i.at)))}</td><td>${esc(D.SOURCES[i.src].short)}</td><td>${i.res==='rejected'||i.res==='failed'?'<span class="chip bad">'+i.res+'</span>':i.res==='accepted'?'<span class="chip ok">accepted</span>':'<span class="chip">ok</span>'} ${esc(i.msg)}</td></tr>`).join('')}</tbody></table></div>`}
 if(sub==='pipeline'){const L={schema:'Valid CAP 1.2 XML',authority:'Sender on authority allow-list',status:'Status is Actual (not Test / Exercise / Draft)',notExpired:'Not expired',area:'Area resolves to counties',notDup:'Not a duplicate'};
  body=`<div class="banner info" role="note">${ico('i-info')}<div>An alert is created <strong>only</strong> if every check passes. Model guidance is never routed here.</div></div><div class="cards">${D.VALIDATION.map(v=>{const ok=Object.values(v.checks).every(Boolean);return `<article class="panelbox"><div class="row" style="justify-content:space-between"><h3 class="mono" style="margin:0">${esc(v.id)}</h3>${ok?'<span class="chip ok">'+ico('i-check')+' Accepted</span>':'<span class="chip bad">'+ico('i-x')+' Rejected</span>'}</div><ul style="list-style:none;padding:0;margin:8px 0">${Object.entries(v.checks).map(([k,val])=>`<li class="checkrow">${val?ico('i-check'):ico('i-x')} <span>${esc(L[k])}: <strong>${val?'pass':'fail'}</strong></span></li>`).join('')}</ul><p class="small"><strong>Result:</strong> ${esc(v.result)}</p></article>`}).join('')}</div>`}
 if(sub==='moderation'){const q=S.obs.filter(o=>o.status==='unverified');
  body=`<p class="muted">Approve means “plausible and not harmful to show”. It does not make an observation official.</p>${q.length?`<div class="cards">${q.map(o=>`<div>${obsCard(o)}<div class="row" style="margin-top:8px"><button class="btn sm" data-act="mod" data-id="${o.id}" data-v="verified">${ico('i-check')} Mark as reviewed</button><button class="btn danger sm" data-act="mod" data-id="${o.id}" data-v="rejected">${ico('i-x')} Reject</button></div></div>`).join('')}</div>`:'<div class="panelbox"><h3>Queue is empty</h3>No observations are waiting for review.</div>'}`}
 if(sub==='audit'){body=`<div class="tablewrap"><table><caption class="sr">Audit log</caption><thead><tr><th>Time</th><th>Who</th><th>What</th></tr></thead><tbody>${S.audit.map(a=>`<tr><td>${esc(fmt(ms(a.at)))}</td><td>${esc(a.who)}</td><td>${esc(a.what)}</td></tr>`).join('')}</tbody></table></div><p class="small muted">Append-only in production; every send, rejection and moderation action is recorded.</p>`}
 return head+body+'</div>'}

// ---------- states gallery
function vStates(){
 const r=D.RISKS[0];
 return `<div class="page"><h1 tabindex="-1">State gallery</h1><p class="muted">Reference for reviewers: how loading, empty, error, stale, offline and success look. Also reachable through the Scenario menu at the top.</p>
 <div class="grid2"><section><h2>Loading</h2>${skel(4)}</section><section><h2>Empty (all clear)</h2><div class="banner statusbar ok">${lvSvg(0,{big:true})}<div><h2 style="margin:0">No active official warning for this area</h2><span class="small">This does <strong>not</strong> mean there is no risk.</span></div></div></section>
 <section><h2>Error</h2><div class="banner bad" role="note">${ico('i-warn')}<div><h3>Could not reach the Kenya Meteorological Department feed</h3>Showing last known warnings. We keep retrying.</div></div></section>
 <section><h2>Offline</h2><div class="banner stale">${ico('i-wifioff')}<div><h3>You are offline</h3>Showing the copy saved earlier today.</div></div></section>
 <section><h2>Success</h2><div class="banner ok">${ico('i-check')}<div><h3>Subscribed</h3>You will get official warnings for Kisumu East at Level 2 and above.</div></div></section>
 <section><h2>Validation error</h2><div class="field invalid"><label for="x1">Mobile number</label><input id="x1" value="0712" aria-invalid="true"><div class="err">${ico('i-warn')}<span>Use a Kenyan mobile number like +254712345678.</span></div></div></section></div>
 <h2 style="margin-top:24px">Stale card</h2><div class="cards" style="max-width:560px">${(()=>{const sc=S.scenario;S.scenario='stale';const h=riskCard(r,{});S.scenario=sc;return h})()}</div>
 <h2 style="margin-top:24px">Warning ladder</h2><div class="row">${[0,1,2,3,4].map(n=>lvBadge(n)).join(' ')} ${lvBadge(2,true)}</div></div>`}

// ---------- dialogs and toast
const dlg=$('#dlg');let lastFocus=null;
function openDlg(title,html){lastFocus=document.activeElement;$('#dlgt').textContent=title;$('#dlgb').innerHTML=html;if(!dlg.open)dlg.showModal();}
$('#dlgx').addEventListener('click',()=>dlg.close());
dlg.addEventListener('close',()=>{if(lastFocus&&document.contains(lastFocus))lastFocus.focus()});
dlg.addEventListener('click',e=>{if(e.target===dlg)dlg.close()});
function toast(msg,bad){const el=document.createElement('div');el.className='toast'+(bad?' bad':'');el.innerHTML=(bad?ico('i-warn'):ico('i-check'))+'<span>'+esc(msg)+'</span>';$('#toast').appendChild(el);setTimeout(()=>el.remove(),4200)}
function capDlg(id){const c=D.CAP[id];openDlg('Original CAP message',`<p><span class="chip official">${ico('i-seal')} Official message</span> ${synChip}</p><p class="small">This is a <strong>synthetic example</strong> in CAP v1.2 structure. In production this would be the issuer's original XML, stored unchanged.</p><pre class="xml" tabindex="0">${esc(c.xml)}</pre><div class="row"><button class="btn sec sm" data-act="copyq" data-q="${esc(c.xml)}">${ico('i-copy')} Copy XML</button></div>`)}

// ---------- nav
const NAV=[['map','i-map'],['sectors','i-sector'],['alerts','i-bell'],['history','i-chart'],['prepare','i-shield'],['community','i-people']];
function navRoot(r){const k=r.split('/')[0];return k==='sector'?'sectors':(k==='ops-login'||k==='ops-out')?'ops':k}
function renderNav(root){
 const items=NAV.map(([k,i])=>`<a href="#/${k==='sectors'?'sector/'+S.sector:k==='map'?'map':k}" ${root===k?'aria-current="page"':''}>${ico(i)}<span>${esc(t(k))}</span></a>`);
 $('#rail').innerHTML=items.join('')+`<div class="sep"></div><a href="#/sources" ${root==='sources'?'aria-current="page"':''}>${ico('i-info')}<span>${esc(t('sources'))}</span></a><a href="#/settings" ${root==='settings'?'aria-current="page"':''}>${ico('i-gear')}<span>${esc(t('settings'))}</span></a><a href="#/ops" ${root==='ops'?'aria-current="page"':''}>${ico('i-people')}<span>${esc(t('ops'))}</span></a>`;
 const tb=['map','sectors','alerts','prepare'].map(k=>{const i=NAV.find(n=>n[0]===k)[1];return `<a href="#/${k==='sectors'?'sector/'+S.sector:k}" ${root===k?'aria-current="page"':''}>${ico(i)}<span>${esc(t(k))}</span></a>`}).join('');
 $('#tabbar').innerHTML=tb+`<button type="button" data-act="more" aria-haspopup="dialog" ${['history','community','sources','settings','ops'].includes(root)?'aria-current="page"':''}>${ico('i-more')}<span>${esc(t('more'))}</span></button>`;
}
function moreDlg(){openDlg(t('more'),`<ul style="list-style:none;padding:0;margin:0">${[['history','i-chart'],['community','i-people'],['sources','i-info'],['settings','i-gear'],['ops','i-people']].map(([k,i])=>`<li><a class="btn ghost" style="width:100%;justify-content:flex-start;margin-bottom:8px" href="#/${k}" data-act="closedlg">${ico(i)} ${esc(t(k))}</a></li>`).join('')}<li><a class="btn ghost" style="width:100%;justify-content:flex-start;margin-bottom:8px" href="#/start" data-act="closedlg">${ico('i-pin')} Setup guide</a></li><li><a class="btn ghost" style="width:100%;justify-content:flex-start" href="#/states" data-act="closedlg">${ico('i-info')} State gallery</a></li></ul>`)}

// ---------- header controls
function fillCounty(){const c=$('#cty'),s=$('#sub');c.innerHTML=D.PLACES.map(p=>`<option value="${p.id}" ${p.id===S.placeId?'selected':''}>${esc(p.name)} County</option>`).join('');const p=D.place(S.placeId);s.innerHTML=`<option value="">${p.subs.length?'All subcounties':'County level only'}</option>`+p.subs.map(x=>`<option ${x===S.subId?'selected':''}>${esc(x)}</option>`).join('');s.disabled=!p.subs.length}
const idx=[];D.PLACES.forEach(p=>{idx.push({label:p.name+' County',place:p.id,sub:'',k:'County'});p.subs.forEach(s=>idx.push({label:s,place:p.id,sub:s,k:p.name}))});
let sugI=-1;
function suggest(){const q=$('#q').value.trim().toLowerCase();const ul=$('#sug');if(!q){ul.hidden=true;$('#q').setAttribute('aria-expanded','false');return}
 const m=idx.filter(x=>x.label.toLowerCase().includes(q)||x.k.toLowerCase().includes(q)).slice(0,8);sugI=-1;
 ul.innerHTML=m.length?m.map((x,i)=>`<li role="option" id="sg${i}" data-place="${x.place}" data-sub="${esc(x.sub)}" aria-selected="false">${ico('i-pin')}${esc(x.label)}<span class="k">${esc(x.k)}</span></li>`).join(''):`<li role="option" aria-selected="false" aria-disabled="true">No match. Try a county name like “Kisumu”.</li>`;ul.hidden=false;$('#q').setAttribute('aria-expanded','true')}
function pickPlace(id,sub){S.placeId=id;S.subId=sub||'';S.hist.place=id;location.hash='#/map/'+id+(sub?'/'+encodeURIComponent(sub):'');$('#sug').hidden=true;$('#q').value='';$('#q').setAttribute('aria-expanded','false');}
$('#q').addEventListener('input',suggest);
$('#q').addEventListener('keydown',e=>{const ul=$('#sug');const li=$$('li[data-place]',ul);if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();if(!li.length)return;sugI=(sugI+(e.key==='ArrowDown'?1:-1)+li.length)%li.length;li.forEach((x,i)=>x.setAttribute('aria-selected',i===sugI));$('#q').setAttribute('aria-activedescendant',li[sugI].id)}
 else if(e.key==='Enter'){e.preventDefault();const x=li[Math.max(sugI,0)];if(x)pickPlace(x.dataset.place,x.dataset.sub);else{suggest()}}
 else if(e.key==='Escape'){ul.hidden=true;$('#q').setAttribute('aria-expanded','false')}});
$('#sug').addEventListener('mousedown',e=>{const x=e.target.closest('li[data-place]');if(x){e.preventDefault();pickPlace(x.dataset.place,x.dataset.sub)}});
document.addEventListener('click',e=>{if(!e.target.closest('.search'))$('#sug').hidden=true});
$('#cty').addEventListener('change',e=>pickPlace(e.target.value,''));
$('#sub').addEventListener('change',e=>pickPlace(S.placeId,e.target.value));
$('#locate').addEventListener('click',()=>openDlg('Use my location',`<p>Simulated — design prototype.</p><p>In the real app your browser would ask permission. We would use your position <strong>once</strong> to pick the nearest county or subcounty, round it, and <strong>not store coordinates</strong>.</p><div class="row"><button class="btn" data-act="geo">Allow once (simulated: picks Kisumu East)</button><button class="btn ghost" data-act="closedlg">Not now</button></div>`));
$('#langbtn').addEventListener('click',()=>{S.lang=S.lang==='en'?'sw':'en';store.set('lang',S.lang);syncChrome();render();toast(S.lang==='sw'?'Kiswahili (draft translation; needs native review)':'English')});
function applyTheme(){const r=document.documentElement;if(S.theme==='auto')r.removeAttribute('data-theme');else r.setAttribute('data-theme',S.theme)}
$('#themebtn').addEventListener('click',()=>{const dark=document.documentElement.getAttribute('data-theme')==='dark'||(S.theme==='auto'&&matchMedia('(prefers-color-scheme:dark)').matches);S.theme=dark?'light':'dark';store.set('theme',S.theme);applyTheme();render()});
$('#scenario').addEventListener('change',e=>{S.scenario=e.target.value;render();if(S.scenario==='loading')setTimeout(()=>{if(S.scenario==='loading'){S.scenario='normal';$('#scenario').value='normal';render();toast('Loaded')}},2500)});
function syncChrome(){$('#langbtn').textContent=S.lang==='sw'?'SW':'EN';$('#langbtn').setAttribute('aria-label',S.lang==='sw'?'Language: Kiswahili. Switch to English':'Language: English. Switch to Kiswahili');document.documentElement.lang=S.lang==='sw'?'sw':'en';document.documentElement.setAttribute('data-lite',S.lite)}

// ---------- router
function route(){const h=location.hash.replace(/^#\/?/,'')||'map';return h.split('?')[0]}
let firstRender=true;
function enhance(){
 document.querySelectorAll('.tablewrap').forEach(w=>{const t=w.querySelector('table');if(!t)return;const cap=t.querySelector('caption');
  w.setAttribute('tabindex','0');w.setAttribute('role','region');w.setAttribute('aria-label',cap?cap.textContent:'Table');
  let h=w.previousElementSibling&&w.previousElementSibling.classList.contains('scrollhint')?w.previousElementSibling:null;const over=w.scrollWidth>w.clientWidth+2;
  if(over&&!h){h=document.createElement('p');h.className='scrollhint';h.textContent='Scroll this table sideways to see every column.';w.parentNode.insertBefore(h,w)}
  if(h)h.classList.toggle('on',over)});
 const top=$('#top'),pt=$('#placetoggle');if(top&&pt){const onMap=location.hash.indexOf('#/map')===0||location.hash===''||location.hash==='#/';const p=D.place(S.placeId);$('.ptl',pt).textContent=(S.subId?S.subId+', ':'')+(p?p.name:'Choose a place')+' County';if(!pt.dataset.keep){top.classList.toggle('pcollapsed',!onMap);pt.setAttribute('aria-expanded',onMap?'true':'false')}}
}
function render(){
 const r=route();const parts=r.split('/');const k=parts[0];let html='';const main=$('#main');main.classList.remove('flush');
 if(k==='map'){if(parts[1]&&D.place(parts[1])){S.placeId=parts[1];S.subId=parts[2]?decodeURIComponent(parts[2]):''}main.classList.add('flush');html=vMap();document.title=`${D.place(S.placeId).name} — ClimatePulse prototype`}
 else if(k==='sector'){html=vSector(parts[1]||S.sector);document.title='Sector view — ClimatePulse prototype'}
 else if(k==='alerts'){html=parts[1]==='new'?vAlertNew():parts[1]==='history'?vHistory():vAlerts();document.title='Alerts — ClimatePulse prototype'}
 else if(k==='history'){html=vHist();document.title='Historical comparison — ClimatePulse prototype'}
 else if(k==='prepare'){html=vPrepare();document.title='Prepare — ClimatePulse prototype'}
 else if(k==='community'){html=vCommunity(parts[1]);document.title='Community observations — ClimatePulse prototype'}
 else if(k==='sources'){html=vSources();document.title='Sources — ClimatePulse prototype'}
 else if(k==='settings'){html=vSettings();document.title='Settings — ClimatePulse prototype'}
 else if(k==='start'){html=vStart();document.title='Setup — ClimatePulse prototype'}
 else if(k==='states'){html=vStates();document.title='State gallery — ClimatePulse prototype'}
 else if(k==='ops-out'){S.role='public';location.hash='#/map';return}
 else if(k==='ops'||k==='ops-login'){html=vOps(parts[1]);document.title='Operator — ClimatePulse prototype'}
 else{html=`<div class="page"><h1 tabindex="-1">Page not found</h1><p>That page does not exist. <a href="#/map">Go to the map</a>.</p></div>`}
 main.innerHTML=html;renderNav(navRoot(r));fillCounty();syncChrome();
 if(k==='alerts'&&parts[1]==='new')fillSubSel();
 if(k==='community'&&parts[1]==='new'){const t=$('#o-text');if(t)t.addEventListener('input',()=>{$('#o-count').textContent=t.value.length+' / 280'})}
 const h1=$('main h1[tabindex]');if(h1&&firstRender===false){h1.focus({preventScroll:true})}firstRender=false;
 if(!(k==='map'&&main.dataset.keepScroll))window.scrollTo(0,0);delete main.dataset.keepScroll;
 enhance();
}
function fillSubSel(){const p=$('#f-place'),s=$('#f-sub');const f=()=>{const pl=D.place(p.value);s.innerHTML=`<option value="">${pl&&pl.subs.length?'Whole county':'County level only'}</option>`+(pl?pl.subs.map(x=>`<option>${esc(x)}</option>`).join(''):'');s.disabled=!(pl&&pl.subs.length)};p.addEventListener('change',f);f()}
window.addEventListener('hashchange',render);

// ---------- form helpers
const bad=(form,f,on=true)=>{const el=$(`[data-f=${f}]`,form);if(el){el.classList.toggle('invalid',on);const i=$('input,select,textarea',el);if(i){if(on)i.setAttribute('aria-invalid','true');else i.removeAttribute('aria-invalid')}}return on};
const EMAIL=/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/,PHONE=/^\+254[17]\d{8}$/;
document.addEventListener('submit',e=>{
 const f=e.target;e.preventDefault();
 if(f.id==='subform'){
  const fd=new FormData(f);const ch=fd.getAll('ch'),hz=fd.getAll('hazards');let err=false;
  err=bad(f,'place',!fd.get('place'))||err;err=bad(f,'hazards',!hz.length)||err;err=bad(f,'channels',!ch.length)||err;
  err=bad(f,'email',ch.includes('email')&&!EMAIL.test(String(fd.get('email')).trim()))||err;
  err=bad(f,'phone',ch.includes('sms')&&!PHONE.test(String(fd.get('phone')).trim()))||err;
  err=bad(f,'consent',!fd.get('consent'))||err;
  if(err){const first=$('.field.invalid input,.field.invalid select',f);if(first)first.focus();toast('Please fix the highlighted fields',true);return}
  const id='S-'+(S.subs.length+1+Math.floor(Math.random()*0));S.subs.push({id,place:fd.get('place'),sub:fd.get('sub')||'',hazards:hz,min:+fd.get('min'),email:fd.get('email'),phone:fd.get('phone'),channels:ch,official:true,digest:!!fd.get('digest'),lang:fd.get('lang')});
  S.history.unshift({id:'A-0413',risk:'TEST',cls:'official',place:D.place(fd.get('place')).name,hazard:'Test message',level:0,subject:'Welcome message (test — not a real warning)',created:new Date(now()).toISOString(),channels:ch.map(c=>({ch:c,status:c==='sms'?'queued':'sent',at:'',attempts:c==='sms'?0:1,reason:c==='sms'?'Sandbox adapter':''}))});
  S.draftSub=null;toast('Subscribed. A test message is queued (sandbox).');location.hash='#/alerts';return}
 if(f.id==='obsform'){
  const fd=new FormData(f);const text=String(fd.get('text')||'').trim();let err=false;
  err=bad(f,'place',!fd.get('place'))||err;err=bad(f,'type',!fd.get('type'))||err;
  const pii=/\d{9,}/.test(text.replace(/[\s-]/g,''));const short=text.length<10;
  $('#o-err').textContent=pii?'Please remove phone or ID numbers.':'Write at least 10 characters.';
  err=bad(f,'text',short||pii)||err;
  if(err){const first=$('.field.invalid input,.field.invalid select,.field.invalid textarea',f);if(first)first.focus();toast('Please fix the highlighted fields',true);return}
  S.obs.unshift({id:'O-'+(32+S.obs.length),place:fd.get('place'),sub:'',type:fd.get('type'),text,at:new Date(now()).toISOString(),status:'unverified',by:'You (just now)'});
  toast('Thanks. Your observation is shown as unverified until a county operator reviews it.');location.hash='#/community';return}
 if(f.id==='loginform'){
  const email=$('#l-email').value.trim(),pw=$('#l-pw').value,code=$('#l-code').value.trim();let err=false;
  err=bad(f,'email',!EMAIL.test(email))||err;err=bad(f,'pw',pw.length<12)||err;err=bad(f,'code',code!=='123456')||err;
  if(err){const first=$('.field.invalid input',f);if(first)first.focus();toast('Sign-in failed. Check the highlighted fields.',true);return}
  S.role='operator';toast('Signed in (simulated)');if(location.hash==='#/ops')render();else location.hash='#/ops';return}
 if(f.id==='onbform'){
  const o=S.onb;
  if(o.step===1){o.place=$('#b-place').value;o.sub=$('#b-sub').value;o.step=2}
  else if(o.step===2){const r=$('input[name=sec]:checked',f);o.sector=r?r.value:'farmer';o.step=3}
  else{const em=$('#b-email').value.trim();if(em&&!EMAIL.test(em)){bad(f,'email',true);$('#b-email').focus();return}o.email=em;finishOnb(!!em);return}
  render();return}
});
function finishOnb(withAlerts){const o=S.onb;S.placeId=o.place;S.subId=o.sub;S.sector=o.sector;if(withAlerts){S.subs.push({id:'S-'+(S.subs.length+1),place:o.place,sub:o.sub,hazards:['rain','flood'],min:2,email:o.email,phone:'',channels:['email'],official:true,digest:false,lang:S.lang})}toast(withAlerts?'All set. Official warnings will be emailed to you (simulated).':'All set. No alerts selected.');S.onb={step:1,place:'kisumu',sub:'',sector:'farmer',email:''};location.hash='#/map/'+o.place+(o.sub?'/'+encodeURIComponent(o.sub):'')}
document.addEventListener('change',e=>{
 const el=e.target;
 if(el.id==='b-place'){S.onb.place=el.value;S.onb.sub='';render()}
 if(el.dataset.act==='sp'){S.placeId=el.value;S.subId='';render()}
 if(el.dataset.act==='hp'){S.hist.place=el.value;render()}
 if(el.dataset.act==='hc'){S.hist.cmp=el.value;render()}
 if(el.dataset.act==='setlang'){S.lang=el.value;store.set('lang',S.lang);syncChrome();render()}
 if(el.dataset.act==='settheme'){S.theme=el.value;store.set('theme',S.theme);applyTheme();render()}
 if(el.dataset.act==='lite-check'){S.lite=el.checked;store.set('lite',S.lite);syncChrome();toast(S.lite?'Lite mode on':'Lite mode off')}
});
// ---------- click delegation
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-act]');if(!b||b.tagName==='SELECT'||b.tagName==='INPUT')return;const a=b.dataset.act,id=b.dataset.id;
 if(a==='pick'){const main=$('#main');main.dataset.keepScroll='1';S.placeId=id;S.subId='';S.hist.place=id;location.hash='#/map/'+id;if(location.hash==='#/map/'+id)render()}
 else if(a==='win'){S.win=id;const main=$('#main');main.dataset.keepScroll='1';render()}
 else if(a==='layer'){S.layer=id;$('#main').dataset.keepScroll='1';render()}
 else if(a==='togglemap'){S.mapHidden=!S.mapHidden;if(S.lite){S.lite=false;store.set('lite',false);syncChrome()}$('#main').dataset.keepScroll='1';render()}
 else if(a==='lite'){S.lite=!S.lite;store.set('lite',S.lite);syncChrome();$('#main').dataset.keepScroll='1';render()}
 else if(a==='cap')capDlg(id);
 else if(a==='deliv')delivDlg(id);
 else if(a==='more')moreDlg();
 else if(a==='closedlg'){dlg.close()}
 else if(a==='sim'){toast(b.dataset.msg||'Simulated — design prototype')}
 else if(a==='share'){const r=D.RISKS.find(x=>x.id===id);const txt=`${r.cls==='official'?'OFFICIAL WARNING':'FORECAST GUIDANCE — NOT AN OFFICIAL WARNING'} (synthetic example): ${r.title}. Valid ${fmt(ms(r.from))} to ${fmt(ms(r.to))}. Source: ${D.SOURCES[r.src].name}.`;copy(txt).then(()=>toast('Copied to clipboard'))}
 else if(a==='copyq'){copy(b.dataset.q).then(()=>toast('Copied'))}
 else if(a==='export'){toast('Simulated — CSV with parameters and checksum would download.')}
 else if(a==='sub-place'){S.draftSub={place:S.placeId};location.hash='#/alerts/new'}
 else if(a==='sub-from'){const r=D.RISKS.find(x=>x.id===id);S.draftSub={place:S.placeId,hazards:[r.hazard]};location.hash='#/alerts/new'}
 else if(a==='del-sub'){openDlg('Remove subscription?',`<p>You will stop receiving alerts for this location. This cannot be undone, but you can subscribe again.</p><div class="row"><button class="btn danger" data-act="del-sub-yes" data-id="${id}">Remove</button><button class="btn ghost" data-act="closedlg">Keep it</button></div>`)}
 else if(a==='del-sub-yes'){S.subs=S.subs.filter(s=>s.id!==id);dlg.close();toast('Subscription removed');render()}
 else if(a==='del-all'){openDlg('Delete all your data?',`<p>This removes your subscriptions, contact details and observations. It cannot be undone. Type <strong>DELETE</strong> to confirm.</p><div class="field" id="delf"><label for="delt">Confirmation</label><input id="delt" type="text" autocomplete="off"><div class="err" style="display:none" id="dele">${ico('i-warn')}<span>Type DELETE exactly.</span></div></div><div class="row"><button class="btn danger" data-act="del-all-yes">Delete everything</button><button class="btn ghost" data-act="closedlg">Cancel</button></div>`)}
 else if(a==='del-all-yes'){if($('#delt').value!=='DELETE'){$('#dele').style.display='flex';$('#delt').setAttribute('aria-invalid','true');$('#delt').focus();return}S.subs=[];S.obs=S.obs.filter(o=>!o.by.startsWith('You'));dlg.close();toast('All your data was deleted (simulated)');render()}
 else if(a==='geo'){dlg.close();S.placeId='kisumu';S.subId='Kisumu East';location.hash='#/map/kisumu/'+encodeURIComponent('Kisumu East');toast('Location used once; not stored.')}
 else if(a==='mod'&&b.dataset.v==='rejected'){openDlg('Reject this report?',`<p>It will not be shown publicly and the reporter is not told. The decision is recorded in the audit log.</p><div class="row"><button class="btn danger" data-act="mod-yes" data-id="${id}">Yes, reject this report</button><button class="btn ghost" data-act="closedlg">Keep it</button></div>`)}
 else if(a==='mod'||a==='mod-yes'){const o=S.obs.find(x=>x.id===id);if(a==='mod-yes'){b.dataset.v='rejected';dlg.close()}o.status=b.dataset.v;o.checked=(b.dataset.v==='verified'?'Reviewed by county operator (synthetic)':'Rejected by operator (synthetic)');S.audit.unshift({at:new Date(now()).toISOString(),who:'operator.kisumu@example.test',what:(b.dataset.v==='verified'?'Reviewed ':'Rejected ')+'observation '+id});toast(b.dataset.v==='verified'?'Marked as reviewed (still not official)':'Observation rejected');render()}
 else if(a==='ptoggle'){const top=$('#top');const open=b.getAttribute('aria-expanded')==='true';top.classList.toggle('pcollapsed',open);b.setAttribute('aria-expanded',open?'false':'true');b.dataset.keep='1';if(!open){const q=$('#q');if(q)q.focus()}}
 else if(a==='onb-back'){S.onb.step--;render()}
 else if(a==='onb-skip'){finishOnb(false)}
});
function copy(txt){try{return navigator.clipboard.writeText(txt).catch(()=>fallback(txt))}catch(e){return fallback(txt)}}
function fallback(txt){const ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();try{document.execCommand('copy')}catch(e){}ta.remove();return Promise.resolve()}
document.addEventListener('keydown',e=>{
 const mk=e.target.closest&&e.target.closest('.mk');if(mk&&(e.key==='Enter'||e.key===' ')){e.preventDefault();mk.dispatchEvent(new MouseEvent('click',{bubbles:true}))}});
// init
if(navigator.connection&&navigator.connection.saveData&&store.get('lite',null)===null){S.lite=true}
applyTheme();syncChrome();
if(!location.hash)location.hash='#/map/kisumu';
render();
window.__CP={S,render};
})();
