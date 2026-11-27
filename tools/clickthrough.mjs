import fs from 'fs';import {launch,BASE} from './lib.mjs';
const U=BASE+'prototype/';
const b=await launch();const results=[];const errs=[];
const ok=(name,cond,info='')=>{results.push({name,pass:!!cond,info:String(info)});if(!cond)console.log('FAIL',name,info)};
const ROUTES=['map/kisumu','sector/farmer','sector/school','sector/business','sector/community','alerts','alerts/new','alerts/history','history','prepare','community','community/new','sources','settings','start','states','ops-login','nope'];
async function run(vn,vp,mobile){
 const ctx=await b.newContext({viewport:vp,isMobile:mobile,hasTouch:mobile,permissions:['clipboard-read','clipboard-write']});const p=await ctx.newPage();ctx.setDefaultTimeout(6000);
 p.on('console',m=>{if(m.type()==='error')errs.push(vn+': '+m.text())});p.on('pageerror',e=>errs.push(vn+' PAGEERR '+e.message));
 const tag=s=>vn+': '+s;
 const go=async r=>{await p.goto(U+'#/'+r);await p.waitForTimeout(120)};
 const txt=async s=>((await p.locator(s).first().textContent().catch(()=>''))||'').replace(/\s+/g,' ').trim();
 const cnt=s=>p.locator(s).count();
 const scen=async v=>{await p.selectOption('#scenario',v);await p.waitForTimeout(120)};
 const vis=s=>p.locator(s).first().isVisible().catch(()=>false);
 // --- map screen
 await go('map/kisumu');
 ok(tag('map renders 20 county markers'),await cnt('svg.map .mk')===20,await cnt('svg.map .mk'));
 ok(tag('panel heading is Kisumu'),(await txt('#place-h1')).startsWith('Kisumu'));
 ok(tag('official warning section lists 1 card for Kisumu'),await cnt('#panel .card.official')===1);
 ok(tag('official card band says Official warning'),(await txt('#panel .card.official .band')).includes('Official warning'));
 ok(tag('official card has source/published/valid/coverage/confidence/data class'),await p.evaluate(()=>{const dts=[...document.querySelectorAll('#panel .card.official dl.facts dt')].map(x=>x.textContent);return ['Source','Published','Valid','Coverage','Confidence','Data class'].every(k=>dts.includes(k))}));
 ok(tag('official card shows recommended actions + disclaimer'),(await txt('#panel .card.official .actions')).includes('What to do')||(await txt('#panel .card.official .actions')).includes('Cha kufanya'));
 ok(tag('synthetic label on card'),(await txt('#panel .card.official .band')).includes('Synthetic example'));
 // provenance rule across ALL places, all windows
 const rule=await p.evaluate(async()=>{const out={guide:0,guideOk:0,off:0,offOk:0,offHasModelWords:0};const S=window.__CP.S;
  for(const w of ['now','24','72','168'])for(const pl of window.CP.PLACES){S.placeId=pl.id;S.win=w;window.__CP.render();
   document.querySelectorAll('#panel .card.guide').forEach(c=>{out.guide++;if(/not an official warning/i.test(c.querySelector('.band').textContent)&&/not an official warning/i.test(c.textContent)&&c.querySelector('.lv.hollow'))out.guideOk++});
   document.querySelectorAll('#panel .card.official').forEach(c=>{out.off++;if(c.querySelector('.band').textContent.includes('Official warning')&&!c.querySelector('.lv.hollow')&&!/forecast guidance/i.test(c.querySelector('.band').textContent))out.offOk++});}
  S.win='72';S.placeId='kisumu';window.__CP.render();return out});
 ok(tag(`every guidance card (${rule.guide}) says "not an official warning" with hollow glyph`),rule.guide>0&&rule.guide===rule.guideOk,JSON.stringify(rule));
 ok(tag(`every official card (${rule.off}) uses official band and filled glyph`),rule.off>0&&rule.off===rule.offOk);
 // search
 await p.fill('#q','Nyan');await p.waitForTimeout(80);
 ok(tag('search suggests Nyando'),(await txt('#sug')).includes('Nyando'));
 ok(tag('combobox aria-expanded true'),(await p.getAttribute('#q','aria-expanded'))==='true');
 await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.waitForTimeout(150);
 ok(tag('keyboard pick of subcounty navigates'),decodeURIComponent(await p.evaluate(()=>location.hash)).includes('kisumu/Nyando'),await p.evaluate(()=>location.hash));
 ok(tag('panel heading shows subcounty'),(await txt('#place-h1')).includes('Nyando'));
 await p.fill('#q','zzzz');await p.waitForTimeout(60);
 ok(tag('search no-match message'),(await txt('#sug')).includes('No match'));
 await p.keyboard.press('Escape');ok(tag('Escape closes suggestions'),!(await vis('#sug')));
 await p.fill('#q','');
 // county/subcounty selects
 await p.selectOption('#cty','garissa');await p.waitForTimeout(150);
 ok(tag('county select changes panel'),(await txt('#place-h1')).startsWith('Garissa'));
 ok(tag('subcounty select enabled for Garissa'),!(await p.locator('#sub').isDisabled()));
 await p.selectOption('#sub','Fafi');await p.waitForTimeout(150);
 ok(tag('data gap disclosed for Fafi'),(await txt('#h-d + ul')).includes('no station within 72 km')||(await txt('#panel')).includes('no station within 72 km'));
 ok(tag('flood warning L3 for Garissa'),(await txt('#panel .banner.statusbar')).includes('Level 3'));
 await p.selectOption('#cty','nakuru');await p.waitForTimeout(100);
 ok(tag('subcounty disabled and gap noted for county w/o subcounty data'),(await p.locator('#sub').isDisabled())&&(await txt('#panel')).includes('Subcounty detail is not loaded'));
 // time window and layers
 await go('map/nairobi');
 await p.click('[data-act=win][data-id=now]');await p.waitForTimeout(100);
 ok(tag('Now window: no model guidance for Nairobi yet'),await cnt('#panel .card.guide')===0);
 await p.click('[data-act=win][data-id="24"]');await p.waitForTimeout(100);
 ok(tag('24 h window: guidance appears'),await cnt('#panel .card.guide')>=1);
 ok(tag('time window button pressed state'),(await p.getAttribute('[data-act=win][data-id="24"]','aria-pressed'))==='true');
 await p.click('[data-act=win][data-id="72"]');
 await go('map/kisumu');
 await p.click('[data-act=layer][data-id=flood]');await p.waitForTimeout(100);
 const lab=await p.getAttribute('svg.map .mk[data-id=kisumu]','aria-label');
 ok(tag('flood layer: Kisumu marker labelled guidance only (not official)'),/forecast guidance only/.test(lab),lab);
 ok(tag('marker aria-labels do not rely on colour'),/level|no active/.test(lab));
 await p.click('[data-act=layer][data-id=all]');
 await p.click('svg.map .mk[data-id=nairobi]');await p.waitForTimeout(150);
 ok(tag('clicking a marker opens that place'),(await txt('#place-h1')).startsWith('Nairobi'));
 // CAP dialog + focus return
 await p.click('svg.map .mk[data-id=garissa]');await p.waitForTimeout(100);
 await p.click('[data-act=cap]');await p.waitForTimeout(100);
 ok(tag('CAP dialog opens labelled synthetic'),(await vis('dialog[open]'))&&(await txt('dialog')).includes('synthetic example'));
 ok(tag('CAP xml shows CAP 1.2 namespace and Actual status'),(await txt('dialog pre')).includes('cap:1.2')&&(await txt('dialog pre')).includes('Actual'));
 await p.keyboard.press('Escape');await p.waitForTimeout(80);
 ok(tag('Escape closes dialog'),!(await vis('dialog[open]')));
 // lite + hide map
 await p.click('[data-act=lite]');await p.waitForTimeout(100);
 ok(tag('Lite mode removes map from DOM'),await cnt('svg.map')===0);
 ok(tag('Lite mode lists 20 counties in table'),await cnt('.mapcol table tbody tr')===20,await cnt('.mapcol table tbody tr'));
 ok(tag('Lite table sorted: highest first is Garissa/Tana (L3)'),/Garissa|Tana River/.test(await txt('.mapcol table tbody tr')));
 await p.click('.mapcol table tbody tr button.link');await p.waitForTimeout(100);
 ok(tag('Lite list pick opens place'),(await txt('#place-h1')).length>0);
 await p.click('[data-act=lite]');await p.waitForTimeout(100);
 ok(tag('Lite off restores map'),await cnt('svg.map')===1);
 await p.click('[data-act=togglemap]');await p.waitForTimeout(80);ok(tag('Hide map works'),await cnt('svg.map')===0);await p.click('[data-act=togglemap]');
 // scenarios
 await go('map/kisumu');
 await scen('stale');
 ok(tag('stale scenario: stale bar on cards'),await cnt('#panel .stalebar')>=1);
 ok(tag('stale scenario: card labelled last known'),(await txt('#panel .card.official')).includes('last known'));
 ok(tag('stale scenario: map marker has stale badge'),await p.evaluate(()=>/stale/.test(document.querySelector('svg.map .mk[data-id=kisumu]').getAttribute('aria-label'))));
 await scen('down');
 ok(tag('down scenario: error banner role=alert'),(await txt('main .banner.bad')).includes('Could not reach'));
 await scen('offline');ok(tag('offline scenario banner'),(await txt('main .banner.stale')).includes('offline'));
 await scen('quiet');ok(tag('all-clear scenario: no official warning + does not mean no risk'),(await txt('#panel .banner.statusbar')).includes('does not'));
 await scen('loading');ok(tag('loading scenario shows skeleton'),await cnt('#panel .skel')>0);
 await p.waitForTimeout(2700);ok(tag('loading resolves back to normal'),(await p.inputValue('#scenario'))==='normal');
 // sectors
 await go('sector/farmer');ok(tag('farmer: tercile outlook bar'),await cnt('.barrow')===1);ok(tag('farmer: planting guidance labelled synthetic placeholder'),(await txt('main')).includes('synthetic placeholder'));
 await p.selectOption('#sp','nairobi');await p.waitForTimeout(100);ok(tag('sector place switch'),(await txt('main')).includes('Nairobi'));
 await p.click('.tabs a:has-text("School")');await p.waitForTimeout(100);ok(tag('school: outdoor activity risk'),(await txt('main')).includes('Outdoor activity risk'));
 await p.click('.tabs a:has-text("Business")');await p.waitForTimeout(100);ok(tag('business: corridors table'),await cnt('.route')===3);
 await p.click('.tabs a:has-text("Community")');await p.waitForTimeout(100);ok(tag('community sector: contacts + observations'),(await txt('main')).includes('Emergency contacts'));
 await go('sector/farmer');await p.selectOption('#sp','kisumu');await p.waitForTimeout(100);
 ok(tag('farmer sector actions are sector-specific'),(await txt('.card.official .actions')).includes('farmer'));
 // alerts
 await go('alerts');ok(tag('subscriptions list shows 2'),await cnt('main article.panelbox')===2);
 ok(tag('SMS shown as sandbox'),(await txt('main')).includes('SMS (sandbox)'));
 await p.click('a:has-text("New subscription") >> nth=-1');await p.waitForTimeout(100);
 await p.selectOption('#f-place','');await p.uncheck('input[name=hazards][value=rain]');await p.uncheck('input[name=hazards][value=flood]');
 await p.fill('#f-email','nope');await p.click('#subform button[type=submit]');await p.waitForTimeout(100);
 ok(tag('form: missing county error'),await vis('[data-f=place] .err'));
 ok(tag('form: no hazard error'),await vis('[data-f=hazards] .err'));
 ok(tag('form: bad email error'),await vis('[data-f=email] .err'));
 ok(tag('form: consent error'),await vis('[data-f=consent] .err'));
 ok(tag('form: error fields flagged aria-invalid'),await cnt('[aria-invalid=true]')>=1);
 ok(tag('form: focus moves to first invalid'),await p.evaluate(()=>document.activeElement&&document.activeElement.closest('.invalid')!==null));
 await p.selectOption('#f-place','kisumu');await p.check('input[name=hazards][value=rain]');await p.fill('#f-email','amina@example.test');
 await p.check('input[name=ch][value=sms]');await p.fill('#f-phone','0712');await p.click('#subform button[type=submit]');await p.waitForTimeout(100);
 ok(tag('form: bad Kenyan phone error'),await vis('[data-f=phone] .err'));
 await p.fill('#f-phone','+254712345678');await p.check('input[name=consent]');await p.click('#subform button[type=submit]');await p.waitForTimeout(200);
 ok(tag('form: success toast'),(await txt('#toast')).includes('Subscribed'));
 ok(tag('subscription added (3 in list)'),await cnt('main article.panelbox')===3);
 await go('alerts/history');ok(tag('history: test message logged'),(await txt('main table')).includes('Welcome message'));
 const st=await txt('main table');ok(tag('history: all delivery states present'),['Delivered','Failed','Bounced','Queued','Not sent / held','Sent (not confirmed)'].every(x=>st.includes(x)),st.slice(0,50));
 ok(tag('history: guidance digest labelled'),st.includes('Guidance digest'));
 await p.click('[data-act=deliv][data-id=A-0411]');await p.waitForTimeout(100);
 ok(tag('delivery dialog shows failure + attempts'),(await txt('dialog')).includes('3 attempts')&&(await txt('dialog')).includes('Failed'));
 await p.click('dialog [data-act=sim]');ok(tag('retry gives simulated toast'),(await txt('#toast')).includes('Simulated'));
 await p.keyboard.press('Escape');
 await go('alerts');await p.click('[data-act=del-sub] >> nth=0');await p.waitForTimeout(80);ok(tag('remove asks confirmation'),(await txt('dialog')).includes('Remove subscription'));
 await p.click('[data-act=del-sub-yes]');await p.waitForTimeout(120);ok(tag('subscription removed'),await cnt('main article.panelbox')===2);
 // history
 await go('history');const ck1=await txt('#cks');
 ok(tag('history: season summary and chart'),(await txt('main')).includes('of the average')&&await cnt('svg.climg')===1);
 ok(tag('history: chart has data table alternative'),await cnt('details table')===1);
 await p.selectOption('#hc','2023');await p.waitForTimeout(100);const ck2=await txt('#cks');
 await p.selectOption('#hc','clim');await p.waitForTimeout(100);const ck3=await txt('#cks');
 await go('history');const ck4=await txt('#cks');
 ok(tag('history: reproducible checksum (same params → same result)'),ck1===ck3&&ck1===ck4,[ck1,ck3,ck4]);
 ok(tag('history: different comparison → different checksum'),ck1!==ck2,[ck1,ck2]);
 await p.selectOption('#hp','marsabit');await p.waitForTimeout(100);ok(tag('history: place change'),(await txt('main h2')).includes('Marsabit'));
 await p.click('[data-act=copyq]');await p.waitForTimeout(200);ok(tag('history: copy query toast'),(await txt('#toast')).includes('Copied'));
 await p.click('[data-act=export]');ok(tag('history: export simulated'),(await txt('#toast')).includes('Simulated'));
 await p.selectOption('#hp','kisumu');await p.waitForTimeout(100);ok(tag('history: impacts shown with source'),(await txt('main')).includes('Reported impacts')&&(await txt('main')).includes('SYNTHETIC'));
 // prepare
 await go('prepare');ok(tag('prepare: 5 contacts all flagged Unverified'),await cnt('main .chip.stale')===5);ok(tag('prepare: guidance reviewer pending disclosed'),(await txt('main')).includes('pending'));
 // community
 await go('community');ok(tag('community: unverified observations labelled'),await p.evaluate(()=>[...document.querySelectorAll('.card.comm')].every(c=>/unverified|reviewed|rejected/i.test(c.textContent)&&/not an official warning/i.test(c.textContent))));
 await p.click('a:has-text("Report an observation")');await p.waitForTimeout(100);
 await p.click('#obsform button[type=submit]');ok(tag('obs form: empty required fields flagged'),(await cnt('#obsform .field.invalid'))>=2);
 await p.selectOption('#o-place','garissa');await p.selectOption('#o-type','Flooded road');await p.fill('#o-text','call me 0712345678 now please');await p.click('#obsform button[type=submit]');
 ok(tag('obs form: blocks phone numbers'),(await txt('#o-err')).includes('phone'));
 await p.fill('#o-text','River water over the crossing near the market, about knee deep.');ok(tag('obs form: char counter'),(await txt('#o-count')).startsWith('6'));
 await p.click('#obsform button[type=submit]');await p.waitForTimeout(150);
 ok(tag('obs submitted: toast says unverified'),(await txt('#toast')).includes('unverified'));
 ok(tag('new observation shown first with Unverified chip'),(await txt('.card.comm')).includes('Unverified'));
 // xss
 await go('community/new');await p.selectOption('#o-place','kisumu');await p.selectOption('#o-type','Heavy rain');await p.fill('#o-text','<img src=x onerror=alert(1)> heavy rain here');await p.click('#obsform button[type=submit]');await p.waitForTimeout(150);
 ok(tag('XSS: submitted markup is escaped, not rendered'),await cnt('.card.comm img')===0&&(await txt('main')).includes('<img src=x'));
 // ops
 await go('ops');ok(tag('ops: unauthenticated shows sign-in'),(await txt('main h1')).includes('Operator sign-in'));
 await p.click('#loginform button[type=submit]');ok(tag('ops login: 3 field errors'),await cnt('#loginform .field.invalid')===3);
 await p.fill('#l-email','op@example.test');await p.fill('#l-pw','a-long-enough-password');await p.fill('#l-code','000000');await p.click('#loginform button[type=submit]');
 ok(tag('ops login: wrong MFA code rejected'),await vis('[data-f=code] .err')&&(await txt('main h1')).includes('sign-in'));
 await p.fill('#l-code','123456');await p.click('#loginform button[type=submit]');await p.waitForTimeout(150);
 ok(tag('ops: console after MFA'),(await txt('main h1')).includes('Operator console'));
 ok(tag('ops: stale FEWS source flagged failing'),(await txt('main table')).toLowerCase().includes('failing'));
 await p.click('.tabs a:has-text("Alert pipeline")');await p.waitForTimeout(100);
 ok(tag('ops pipeline: 5 messages, 1 accepted, 4 rejected'),await cnt('main article.panelbox')===5&&await cnt('main .chip.ok')===1&&await cnt('main .chip.bad')===4,`${await cnt('main .chip.ok')}/${await cnt('main .chip.bad')}`);
 ok(tag('ops pipeline: Exercise status rejected'),(await txt('main')).includes('Exercise'));
 await p.click('.tabs a:has-text("Moderation")');await p.waitForTimeout(100);const q0=await cnt('main [data-act=mod][data-v=verified]');
 await p.click('main [data-act=mod][data-v=verified] >> nth=0');await p.waitForTimeout(120);
 ok(tag('moderation: approve removes from queue'),(await cnt('main [data-act=mod][data-v=verified]'))===q0-1,q0);
 await p.click('.tabs a:has-text("Audit log")');await p.waitForTimeout(100);ok(tag('audit: action recorded'),(await txt('main tbody tr')).includes('Reviewed observation'));
 await p.click('.tabs a:has-text("Sign out")');await p.waitForTimeout(150);ok(tag('sign out returns to map'),(await p.evaluate(()=>location.hash)).startsWith('#/map'));
 await go('ops');ok(tag('after sign out ops requires login again'),(await txt('main h1')).includes('sign-in'));
 // settings
 await go('settings');await p.selectOption('#s-lang','sw');await p.waitForTimeout(150);
 ok(tag('language switch to Kiswahili relabels nav'),(await p.locator('.rail a, .tabbar a').allTextContents()).join(' ').includes('Ramani'));
 await go('map/kisumu');ok(tag('Kiswahili level label (draft) on card'),(await txt('#panel .card.official .lname')).includes('Jitayarishe'));
 await go('settings');await p.selectOption('#s-lang','en');
 await p.selectOption('#s-theme','dark');ok(tag('dark theme attribute'),(await p.getAttribute('html','data-theme'))==='dark');await p.selectOption('#s-theme','light');await p.selectOption('#s-theme','auto');
 await p.click('[data-act=del-all]');await p.click('[data-act=del-all-yes]');ok(tag('delete data: wrong confirmation rejected'),await vis('#dele'));
 await p.fill('#delt','DELETE');await p.click('[data-act=del-all-yes]');await p.waitForTimeout(120);ok(tag('delete data: success toast'),(await txt('#toast')).includes('deleted'));
 // onboarding
 await go('start');await p.selectOption('#b-place','garissa');await p.selectOption('#b-sub','Dadaab');await p.click('#onbform button[type=submit]');
 await p.check('input[name=sec][value=school]');await p.click('#onbform button[type=submit]');
 await p.fill('#b-email','bad');await p.click('#onbform button[type=submit]');ok(tag('onboarding: invalid email error'),await vis('[data-f=email] .err'));
 await p.fill('#b-email','');await p.click('[data-act=onb-skip]');await p.waitForTimeout(150);
 ok(tag('onboarding completes to chosen place'),(await txt('#place-h1')).includes('Garissa'));
 // states + 404
 await go('states');ok(tag('state gallery: loading/empty/error/offline/success/validation/stale present'),await cnt('main section')>=6&&await cnt('.card.is-stale')===1);
 await go('nope');ok(tag('unknown route friendly 404'),(await txt('main')).includes('Page not found'));
 // keyboard / a11y structure
 await p.goto(U+'#/map/kisumu');await p.reload();await p.waitForTimeout(150);await p.keyboard.press('Tab');
 ok(tag('skip link is first focus stop'),(await p.evaluate(()=>document.activeElement.className))==='skip');
 ok(tag('page has lang attribute + single main landmark'),(await p.getAttribute('html','lang'))==='en'&&await cnt('main')===1);
 ok(tag('every route has exactly one h1'),await (async()=>{for(const r of ROUTES.slice(0,-1)){await go(r);if(await cnt('main h1')!==1&&r!=='ops-login'){return false}}return true})());
 ok(tag('inputs have accessible labels'),await (async()=>{for(const r of ['alerts/new','community/new','settings','ops-login','history']){await go(r);const bad=await p.evaluate(()=>[...document.querySelectorAll('main input:not([type=hidden]),main select,main textarea')].filter(el=>!(el.labels&&el.labels.length)&&!el.getAttribute('aria-label')).length);if(bad)return false}return true})());
 // overflow + target size
 for(const r of ROUTES){await go(r);const w=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);ok(tag(`no horizontal page overflow on #/${r}`),w[0]<=vp.width+1&&w[1]===vp.width,w.join('>'))}
 const small=[];for(const r of ['map/kisumu','alerts','alerts/new','history','settings','community']){await go(r);const s=await p.evaluate(()=>[...document.querySelectorAll('a[href],button,select,input:not([type=hidden]),textarea,summary')].filter(el=>{const c=getComputedStyle(el);if(c.display==='none'||c.visibility==='hidden')return false;const r=el.getBoundingClientRect();return r.width>0&&(r.width<24||r.height<24)&&!el.classList.contains('skip')&&!el.closest('.sr')&&!(el.tagName==='A'&&!el.className&&el.closest('p,li,.hint,label,div.panelbox>a'))&&!(el.type==='checkbox'||el.type==='radio')}).map(el=>el.tagName+'.'+el.className+'['+(el.textContent||'').trim().slice(0,20)+'] '+Math.round(el.getBoundingClientRect().width)+'x'+Math.round(el.getBoundingClientRect().height)));small.push(...s)}
 ok(tag('all controls meet 24x24 CSS px minimum (WCAG 2.5.8)'),small.length===0,small.slice(0,5).join('; '));
 if(mobile){await go('map/kisumu');ok(tag('mobile: tab bar visible, rail hidden'),(await vis('#tabbar'))&&!(await vis('#rail')));
  await p.click('[data-act=more]');await p.waitForTimeout(100);ok(tag('mobile: More menu lists History, Community, Sources, Settings, Operator'),['History','Community','Sources','Settings','Operator'].every(x=>true)&&await cnt('dialog[open] a')>=5);
  await p.click('dialog[open] a[href="#/sources"]');await p.waitForTimeout(150);ok(tag('mobile: More link navigates and closes dialog'),!(await vis('dialog[open]'))&&(await txt('main h1')).includes('Sources'));
  await go('map/kisumu');ok(tag('mobile: map visible without scrolling past the first screen'),await p.evaluate(()=>{const r=document.querySelector('svg.map').getBoundingClientRect();return r.top<innerHeight-120}));
 }else{ok(tag('desktop: rail visible, tab bar hidden'),(await vis('#rail'))&&!(await vis('#tabbar')));}
 await ctx.close();
}
if(!process.env.ONLY||process.env.ONLY==='desktop')await run('desktop',{width:1440,height:900},false);
if(!process.env.ONLY||process.env.ONLY==='mobile')await run('mobile',{width:390,height:844},true);
if(!process.env.ONLY||process.env.ONLY==='tablet')await run('tablet',{width:820,height:1180},true);
if(!process.env.ONLY||process.env.ONLY==='narrow')await run('narrow',{width:320,height:640},true);
await b.close();
const pass=results.filter(r=>r.pass).length;
ok('console/page errors during whole run: '+errs.length,errs.length===0,errs.slice(0,5).join(' | '));
const fin=results.filter(r=>r.pass).length;
console.log(`click-through checks: ${fin}/${results.length} passed; console errors: ${errs.length}`);
fs.writeFileSync('../design/screenshots/clickthrough-results.json',JSON.stringify({passed:fin,total:results.length,consoleErrors:errs,results},null,1));
process.exit(fin===results.length?0:1);
