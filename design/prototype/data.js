/* ClimatePulse prototype fixtures. ALL SYNTHETIC. Not real warnings, not real observations.
   Fixed prototype clock so stale/expiry logic is deterministic. Simulated — design prototype. */
(function(){
const D={};
D.NOW0=new Date('2026-11-27T09:00:00+03:00').getTime();
D.LEVELS=[
 {n:0,key:'r0',en:'No warning',sw:'Hakuna onyo',shape:'ring',hatch:0,short:'None'},
 {n:1,key:'r1',en:'Be aware',sw:'Fahamu',shape:'circle',hatch:1,short:'1'},
 {n:2,key:'r2',en:'Be prepared',sw:'Jitayarishe',shape:'triangle',hatch:2,short:'2'},
 {n:3,key:'r3',en:'Take action',sw:'Chukua hatua',shape:'diamond',hatch:3,short:'3'},
 {n:4,key:'r4',en:'Act now',sw:'Chukua hatua sasa',shape:'octagon',hatch:4,short:'4'}];
D.HAZARDS=[
 {id:'rain',en:'Heavy rain',icon:'i-rain'},{id:'flood',en:'Flood',icon:'i-flood'},{id:'drought',en:'Drought / dry spell',icon:'i-drought'},
 {id:'heat',en:'Extreme heat',icon:'i-heat'},{id:'wind',en:'Strong winds',icon:'i-wind'},{id:'storm',en:'Severe storm',icon:'i-storm'}];
// class: official | guidance ; staleHours = max age of last successful fetch / model run before "stale"
D.SOURCES={
 'kmd-cap':{name:'Kenya Meteorological Department — CAP alerts',short:'KMD CAP',cls:'official',url:'meteo.go.ke',cadence:'As issued; feed polled every 10 min',staleH:1,terms:'Feed metadata says "public domain"; written confirmation from KMD still required',data:'officially published (synthetic example in prototype)'},
 'kmd-county':{name:'KMD — county forecast bulletins',short:'KMD county',cls:'official',url:'meteo.go.ke/our-products/county-forecasts',cadence:'Weekly bulletin',staleH:200,terms:'Terms not found — link-out only until agreed',data:'officially published (synthetic example in prototype)'},
 'om':{name:'Open-Meteo model forecast',short:'Open-Meteo',cls:'guidance',url:'open-meteo.com',cadence:'Model run every 6 h; fetched hourly',staleH:12,terms:'CC BY 4.0; free tier non-commercial only — paid plan needed for subscriptions',data:'mock integration (fixture)'},
 'chirps':{name:'CHIRPS v3 rainfall (UCSB CHC)',short:'CHIRPS',cls:'guidance',url:'chc.ucsb.edu/data/chirps',cadence:'Pentad (5-day)',staleH:240,terms:'Public domain; v2 production ends after Dec 2026',data:'verified historical (fixture)'},
 'fews':{name:'FEWS NET agroclimatology outlook',short:'FEWS NET',cls:'guidance',url:'fews.net',cadence:'Roughly fortnightly',staleH:336,terms:'Attribution policy not yet read',data:'mock integration (fixture)'},
 'icpac':{name:'ICPAC seasonal outlook',short:'ICPAC',cls:'official',url:'icpac.net',cadence:'Seasonal',staleH:2200,terms:'No terms found — link-out only',data:'officially published (synthetic example in prototype)'},
 'comm':{name:'Community observation',short:'Community',cls:'community',url:'',cadence:'User-submitted',staleH:48,terms:'User-submitted; unverified until reviewed',data:'user-submitted'}};
// last successful fetch per source (baseline scenario)
D.FETCH={'kmd-cap':'2026-11-27T08:52:00+03:00','kmd-county':'2026-11-23T06:00:00+03:00','om':'2026-11-27T08:10:00+03:00','chirps':'2026-11-25T12:00:00+03:00','fews':'2026-11-12T10:00:00+03:00','icpac':'2026-09-02T10:00:00+03:00'};

D.PLACES=[
 {id:'nairobi',name:'Nairobi',lat:-1.29,lon:36.82,region:'Central',subs:['Westlands','Kasarani','Embakasi East','Kibra','Starehe','Langata'],stationKm:5},
 {id:'mombasa',name:'Mombasa',lat:-4.05,lon:39.67,region:'Coast',subs:['Mvita','Nyali','Likoni','Changamwe'],stationKm:4},
 {id:'kisumu',name:'Kisumu',lat:-0.09,lon:34.76,region:'Western',subs:['Kisumu East','Kisumu West','Nyando','Muhoroni','Seme','Nyakach'],stationKm:6},
 {id:'nakuru',name:'Nakuru',lat:-0.30,lon:36.07,region:'Rift Valley',subs:[],stationKm:12},
 {id:'uasin-gishu',name:'Uasin Gishu',lat:0.52,lon:35.27,region:'Rift Valley',subs:[],stationKm:9},
 {id:'garissa',name:'Garissa',lat:-0.45,lon:39.65,region:'North Eastern',subs:['Garissa Township','Balambala','Dadaab','Fafi','Ijara','Lagdera'],stationKm:7,gapSubs:{'Fafi':72,'Dadaab':65,'Lagdera':58}},
 {id:'turkana',name:'Turkana',lat:3.12,lon:35.6,region:'Northern',subs:[],stationKm:25},
 {id:'marsabit',name:'Marsabit',lat:2.33,lon:37.99,region:'Northern',subs:[],stationKm:30},
 {id:'mandera',name:'Mandera',lat:3.94,lon:41.86,region:'North Eastern',subs:[],stationKm:40},
 {id:'wajir',name:'Wajir',lat:1.75,lon:40.06,region:'North Eastern',subs:[],stationKm:35},
 {id:'kitui',name:'Kitui',lat:-1.37,lon:38.01,region:'Eastern',subs:[],stationKm:15},
 {id:'machakos',name:'Machakos',lat:-1.52,lon:37.26,region:'Eastern',subs:[],stationKm:10},
 {id:'kilifi',name:'Kilifi',lat:-3.63,lon:39.85,region:'Coast',subs:[],stationKm:11},
 {id:'kakamega',name:'Kakamega',lat:0.28,lon:34.75,region:'Western',subs:[],stationKm:10},
 {id:'bungoma',name:'Bungoma',lat:0.57,lon:34.56,region:'Western',subs:[],stationKm:14},
 {id:'homa-bay',name:'Homa Bay',lat:-0.53,lon:34.46,region:'Lake Victoria',subs:[],stationKm:16},
 {id:'nyeri',name:'Nyeri',lat:-0.42,lon:36.95,region:'Central',subs:[],stationKm:8},
 {id:'narok',name:'Narok',lat:-1.08,lon:35.87,region:'Rift Valley',subs:[],stationKm:20},
 {id:'tana-river',name:'Tana River',lat:-1.5,lon:40.03,region:'Coast',subs:[],stationKm:48},
 {id:'lamu',name:'Lamu',lat:-2.27,lon:40.9,region:'Coast',subs:[],stationKm:18}];
D.place=id=>D.PLACES.find(p=>p.id===id);

const act=(all,extra)=>Object.assign({all},extra||{});
D.RISKS=[
 {id:'R-001',cls:'official',hazard:'rain',level:2,src:'kmd-cap',cap:'CAP-1',title:'Heavy rainfall advisory — Lake Victoria basin and Western Kenya',
  places:['kisumu','homa-bay','kakamega','bungoma'],coverage:'Kisumu, Homa Bay, Kakamega and Bungoma counties (polygon in the CAP message)',
  published:'2026-11-26T15:30:00+03:00',from:'2026-11-26T18:00:00+03:00',to:'2026-11-28T18:00:00+03:00',certainty:'Likely',
  uncertainty:'Issuer rates this "Likely". Totals above 50 mm in 24 h are expected in places; exact locations may shift.',
  why:'Rain falling faster than the ground and drains can absorb. Low-lying areas near rivers and the lake shore can flood quickly, and murram roads can become impassable.',
  actions:act(['Move valuables and documents above floor level.','Avoid crossing flowing water on foot or in a vehicle.','Charge phones and keep emergency contacts handy.'],{
   farmer:['Delay fertiliser and pesticide application until the rain has passed.','Open field drainage channels; protect seed and harvested grain from wetting.','Move livestock away from river banks.'],
   school:['Move outdoor activities indoors during rain.','Check routes and bridges before dismissal; keep children until water recedes.','Brief boarding staff on the school flood plan.'],
   business:['Reschedule non-urgent deliveries on murram and lowland routes.','Raise stock and electrical equipment off floors at ground-level premises.','Confirm staff travel arrangements for the evening.'],
   community:['Know your nearest higher ground and agree a family meeting point.','Do not shelter in dry riverbeds or drainage lines.','Report flooded roads through the app (unverified until reviewed).']})},
 {id:'R-002',cls:'official',hazard:'flood',level:3,src:'kmd-cap',cap:'CAP-2',title:'Riverine flood warning — lower Tana River basin',
  places:['tana-river','garissa'],coverage:'Tana River County and Ijara/Garissa riverine areas (polygon in the CAP message)',
  published:'2026-11-27T06:10:00+03:00',from:'2026-11-27T06:00:00+03:00',to:'2026-11-30T12:00:00+03:00',certainty:'Likely',
  uncertainty:'Issuer rates this "Likely". River levels depend on upstream rain; peak timing is uncertain by roughly a day.',
  why:'River water upstream is rising and is expected to spill over banks downstream. Villages, farms and roads on the floodplain are at risk even where it is not raining.',
  actions:act(['Move to higher ground if you live on the floodplain.','Never walk or drive through floodwater.','Follow instructions from county disaster officers and chiefs.'],{
   farmer:['Harvest what you can safely harvest now; move livestock and tools to higher ground.','Store seed and grain above expected water level.'],
   school:['Confirm with the county education office before opening; prepare to close if access roads flood.'],
   business:['Plan alternative routes; expect closures on floodplain roads and ferry crossings.','Move stock above floor level; shut off power at the mains if water enters.'],
   community:['Prepare a go-bag: documents, water, medicines, torch, phone charger.','Agree who looks after children, elders and people with disabilities.','Report rising water through the app (unverified until reviewed).']})},
 {id:'R-003',cls:'official',hazard:'wind',level:1,src:'kmd-cap',cap:'CAP-3',title:'Strong winds advisory — Coastal region',
  places:['mombasa','kilifi','lamu'],coverage:'Mombasa, Kilifi and Lamu coast and nearshore waters',
  published:'2026-11-26T12:00:00+03:00',from:'2026-11-26T12:00:00+03:00',to:'2026-11-27T12:00:00+03:00',certainty:'Likely',
  uncertainty:'Issuer rates this "Likely". Gusts vary locally; exposed headlands see the strongest winds.',
  why:'Strong gusts can topple signs, trees and lightweight roofing, and make small boats unsafe.',
  actions:act(['Secure loose items and roofing sheets.','Stay away from trees and hoardings.'],{community:['Fishers and boat operators: do not launch small boats while the advisory is active.']})},
 {id:'R-004',cls:'official',hazard:'storm',level:1,src:'kmd-cap',cap:null,title:'Thunderstorm and lightning advisory — Rift Valley highlands',
  places:['uasin-gishu','nakuru','narok'],coverage:'Uasin Gishu, Nakuru and Narok counties',
  published:'2026-11-27T05:45:00+03:00',from:'2026-11-27T12:00:00+03:00',to:'2026-11-27T21:00:00+03:00',certainty:'Possible',
  uncertainty:'Issuer rates this "Possible". Storms are scattered; some places will stay dry.',
  why:'Afternoon thunderstorms can bring lightning, hail and sudden heavy rain over small areas.',
  actions:act(['Shelter in a building or hard-topped vehicle; avoid open fields and lone trees.','Unplug sensitive electronics during storms.'],{school:['Hold outdoor sports before noon or move indoors; keep children away from windows and metal fences during lightning.']})},
 {id:'R-005',cls:'official',hazard:'heat',level:1,src:'kmd-cap',cap:null,title:'Extreme heat advisory — Turkana and Marsabit lowlands',
  places:['turkana','marsabit'],coverage:'Lowland areas of Turkana and Marsabit',
  published:'2026-11-25T09:00:00+03:00',from:'2026-11-25T09:00:00+03:00',to:'2026-11-28T18:00:00+03:00',certainty:'Likely',
  uncertainty:'Issuer rates this "Likely". Daytime maxima above 38 °C are expected.',
  why:'Very hot days raise the risk of heat illness, especially for children, older people, and people working outdoors.',
  actions:act(['Drink water regularly; avoid heavy work between 11:00 and 16:00.','Never leave children or animals in parked vehicles.'])},
 {id:'R-006',cls:'official',hazard:'wind',level:2,src:'kmd-cap',cap:null,title:'Large waves advisory — Lake and coastal waters',
  places:['mombasa','lamu','kilifi'],coverage:'Nearshore waters of the Indian Ocean coast',
  published:'2026-11-26T12:10:00+03:00',from:'2026-11-26T12:00:00+03:00',to:'2026-11-27T12:00:00+03:00',certainty:'Likely',
  uncertainty:'Issuer rates this "Likely".',why:'Rough seas make small craft and beach activities dangerous.',actions:act(['Stay off the water and away from exposed jetties and rocks.'])},
 {id:'G-101',cls:'guidance',hazard:'rain',level:2,src:'om',title:'Model guidance: heavy rain possible Saturday–Sunday around Nairobi and Machakos',
  places:['nairobi','machakos','kitui'],coverage:'Model grid cells over Nairobi, Machakos, Kitui (about 11 km grid — local detail is not resolved)',
  published:'2026-11-27T06:00:00+03:00',from:'2026-11-28T06:00:00+03:00',to:'2026-11-29T18:00:00+03:00',certainty:'Model spread: wide',
  uncertainty:'Low to medium. Ensemble members range from about 15 mm to 80 mm. No official warning has been issued for this area.',
  why:'Computer weather models suggest wetter weather this weekend. Models can be wrong on timing and amount. This is a "heads-up", not a warning.',
  actions:act(['Check back Friday evening and watch for an official advisory from KMD.','If you plan travel or events outdoors this weekend, keep an indoor option.'],{farmer:['Hold off on spreading fertiliser until the forecast firms up.'],business:['Consider contingency for Saturday deliveries and events.']})},
 {id:'G-102',cls:'guidance',hazard:'flood',level:1,src:'om',title:'Model guidance: localised flooding possible near Nyando River',
  places:['kisumu'],coverage:'Model grid cells near Nyando (about 11 km grid)',
  published:'2026-11-27T06:00:00+03:00',from:'2026-11-27T18:00:00+03:00',to:'2026-11-28T18:00:00+03:00',certainty:'Model spread: medium',
  uncertainty:'Medium to low. River routing is not modelled; this is rainfall-based only.',
  why:'Rain forecast on already wet ground may push small rivers out of their banks. Models do not see local drainage.',
  actions:act(['Treat the official heavy-rain advisory (if shown above) as the authority.','Avoid river crossings if it rains hard upstream.'])},
 {id:'G-103',cls:'guidance',hazard:'drought',level:2,src:'chirps',title:'Rainfall-deficit guidance: dry spell building across northern Kenya',
  places:['marsabit','mandera','wajir','turkana'],coverage:'Northern and north-eastern counties (satellite-station merged rainfall, 0.05° grid)',
  published:'2026-11-25T12:00:00+03:00',from:'2026-11-01T00:00:00+03:00',to:'2026-12-10T00:00:00+03:00',certainty:'Observed deficit; outlook uncertain',
  uncertainty:'Observed rainfall to date is below the 1991–2020 average. Whether the rains improve is uncertain. This is a data summary, not an official drought declaration.',
  why:'Less rain than usual has fallen this season, so pasture and water points may be drying up earlier than normal.',
  actions:act(['Check official drought bulletins from the county and NDMA.'],{farmer:['Plan water and fodder for animals; consider destocking early if advised by county officers.','Avoid planting rain-fed crops without reliable follow-up rain.'],community:['Share water-point status through the app (unverified until reviewed).']})},
 {id:'G-104',cls:'guidance',hazard:'drought',level:1,src:'fews',title:'Agroclimatology context: below-average vegetation in lower Eastern',
  places:['kitui','machakos'],coverage:'Lower Eastern counties',
  published:'2026-11-12T10:00:00+03:00',from:'2026-11-12T10:00:00+03:00',to:'2026-12-12T00:00:00+03:00',certainty:'Context only',
  uncertainty:'Context summary. Not a forecast.',why:'Crops and pasture may be doing worse than normal. Check local extension advice.',
  actions:act(['Ask your ward agriculture officer for planting advice before sowing.'])}
];
D.CAP={
 'CAP-1':{riskId:'R-001',status:'Actual',xml:`<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC EXAMPLE — not a real warning. Structure modelled on CAP v1.2. -->
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>SYNTHETIC-EXAMPLE-0001</identifier>
  <sender>example-issuer@climatepulse.invalid</sender>
  <sent>2026-11-26T15:30:00+03:00</sent>
  <status>Actual</status><msgType>Alert</msgType><scope>Public</scope>
  <info>
    <language>en</language><category>Met</category>
    <event>Heavy rainfall</event>
    <urgency>Expected</urgency><severity>Moderate</severity><certainty>Likely</certainty>
    <effective>2026-11-26T15:30:00+03:00</effective>
    <onset>2026-11-26T18:00:00+03:00</onset>
    <expires>2026-11-28T18:00:00+03:00</expires>
    <senderName>Example Issuing Authority (synthetic)</senderName>
    <headline>Heavy rainfall advisory — Western Kenya</headline>
    <description>Synthetic text: heavy rainfall of more than 50 mm in 24 hours is expected over parts of the Lake Victoria basin.</description>
    <instruction>Synthetic text: avoid flooded roads and move to higher ground if water rises.</instruction>
    <area><areaDesc>Kisumu, Homa Bay, Kakamega, Bungoma (synthetic polygon)</areaDesc>
      <polygon>0.80,34.20 0.80,35.00 -0.80,35.00 -0.80,34.20 0.80,34.20</polygon></area>
  </info>
</alert>`},
 'CAP-2':{riskId:'R-002',status:'Actual',xml:`<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC EXAMPLE — not a real warning. -->
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>SYNTHETIC-EXAMPLE-0002</identifier>
  <sender>example-issuer@climatepulse.invalid</sender>
  <sent>2026-11-27T06:10:00+03:00</sent>
  <status>Actual</status><msgType>Alert</msgType><scope>Public</scope>
  <info>
    <language>en</language><category>Met</category>
    <event>Riverine flood</event>
    <urgency>Immediate</urgency><severity>Severe</severity><certainty>Likely</certainty>
    <onset>2026-11-27T06:00:00+03:00</onset>
    <expires>2026-11-30T12:00:00+03:00</expires>
    <senderName>Example Issuing Authority (synthetic)</senderName>
    <headline>Riverine flood warning — lower Tana basin</headline>
    <description>Synthetic text: river levels are rising and are expected to overtop banks downstream.</description>
    <instruction>Synthetic text: move to higher ground and follow county instructions.</instruction>
    <area><areaDesc>Tana River, Ijara (synthetic polygon)</areaDesc>
      <polygon>-0.60,39.40 -0.60,40.60 -2.20,40.60 -2.20,39.40 -0.60,39.40</polygon></area>
  </info>
</alert>`},
 'CAP-3':{riskId:'R-003',status:'Actual',xml:`<?xml version="1.0" encoding="UTF-8"?>
<!-- SYNTHETIC EXAMPLE — not a real warning. -->
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>SYNTHETIC-EXAMPLE-0003</identifier>
  <sender>example-issuer@climatepulse.invalid</sender>
  <sent>2026-11-26T12:00:00+03:00</sent>
  <status>Actual</status><msgType>Alert</msgType><scope>Public</scope>
  <info>
    <language>en</language><category>Met</category>
    <event>Strong winds</event>
    <urgency>Expected</urgency><severity>Minor</severity><certainty>Likely</certainty>
    <expires>2026-11-27T12:00:00+03:00</expires>
    <senderName>Example Issuing Authority (synthetic)</senderName>
    <headline>Strong winds advisory — Coast</headline>
    <instruction>Synthetic text: secure loose items.</instruction>
    <area><areaDesc>Mombasa, Kilifi, Lamu coast (synthetic polygon)</areaDesc>
      <polygon>-2.00,39.40 -2.00,41.20 -4.60,41.20 -4.60,39.40 -2.00,39.40</polygon></area>
  </info>
</alert>`}};

// Official warning polygons for the schematic map (lon,lat), same synthetic shapes
D.POLY={'R-001':[[34.2,0.8],[35.0,0.8],[35.0,-0.8],[34.2,-0.8]],'R-002':[[39.4,-0.6],[40.6,-0.6],[40.6,-2.2],[39.4,-2.2]],'R-003':[[39.4,-2.0],[41.2,-2.0],[41.2,-4.6],[39.4,-4.6]]};
// Forecast guidance footprints (ellipses) lon,lat,rx,ry deg
D.GUIDE={'G-101':[37.3,-1.4,1.3,0.9],'G-103':[39.3,2.4,2.4,1.6],'G-102':[34.9,-0.2,0.5,0.4]};

D.STATIONS={'nairobi':{t:24,feels:25,rain24:0.4,wind:14,hum:62},'default':{t:27,feels:29,rain24:1.2,wind:11,hum:58}};
function rnd(seed){let s=seed>>>0||1;return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296}}
const hash=s=>{let h=2166136261;for(const c of s){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0};
D.hash=hash;
D.climate=id=>{const p=D.place(id);const r=rnd(hash(id));const arid=['turkana','marsabit','mandera','wajir','garissa','tana-river','kitui'].includes(id);
 const base=arid?27+r()*5:(p.lat>0.3&&p.lon<36?24:(id==='mombasa'||id==='kilifi'||id==='lamu'?30:23))+r()*2;return{base:+base.toFixed(1),arid}};
D.forecast=(id,offsetH)=>{const c=D.climate(id);const r=rnd(hash(id+'f'));const days=['Fri','Sat','Sun','Mon','Tue','Wed','Thu'];
 return days.map((d,i)=>{const wet=c.arid?0.15:0.55;const rain=Math.round((r()<wet?r()*38:r()*3)*10)/10;return{day:d,hi:Math.round(c.base+2+r()*3),lo:Math.round(c.base-9+r()*3),rain,pop:Math.min(95,Math.round(rain*2+r()*25))}})};
D.current=id=>{const c=D.climate(id);const r=rnd(hash(id+'c'));return{t:Math.round(c.base+r()*3-1),feels:Math.round(c.base+r()*3+1),rain24:Math.round((c.arid?r()*2:r()*14)*10)/10,wind:Math.round(8+r()*18),hum:Math.round(45+r()*40)}};
// OND dekadal rainfall (mm) deterministic: 9 dekads. year key 'now' | '2023' | '2019'; clim baseline 1991-2020 + p10/p90
D.rain=(id,key)=>{const c=D.climate(id);const rb=rnd(hash(id+'clim'));const clim=[],p10=[],p90=[];
 for(let i=0;i<9;i++){const peak=c.arid?18:38;const shape=Math.sin((i+.5)/9*Math.PI)*.6+.4;const m=Math.round(peak*shape*(0.8+rb()*.4));clim.push(m);p10.push(Math.round(m*.35));p90.push(Math.round(m*1.8))}
 const rk=rnd(hash(id+key));const mult={now:id==='kisumu'||id==='homa-bay'||id==='kakamega'||id==='bungoma'?1.35:(c.arid?.55:.95),'2023':1.6,'2019':1.25}[key]||1;
 const obs=clim.map((m,i)=>Math.round(m*mult*(0.6+rk()*.9)));
 return{clim,p10,p90,obs:key==='now'?obs.slice(0,5):obs,partial:key==='now'}};
D.IMPACTS=[
 {year:2023,place:'kisumu',event:'Example: lakeshore and river flooding (SYNTHETIC record)',impact:'Synthetic: households displaced; two feeder roads cut for 4 days.',source:'Placeholder — real entries would cite the original report (e.g. ReliefWeb item with source credited)'},
 {year:2019,place:'kisumu',event:'Example: heavy short-rains season (SYNTHETIC record)',impact:'Synthetic: crop losses reported in low-lying wards.',source:'Placeholder — would cite original report'},
 {year:2023,place:'tana-river',event:'Example: Tana floodplain inundation (SYNTHETIC record)',impact:'Synthetic: farms flooded; ferry crossing suspended.',source:'Placeholder — would cite original report'},
 {year:2019,place:'marsabit',event:'Example: delayed onset of rains (SYNTHETIC record)',impact:'Synthetic: water-point stress reported.',source:'Placeholder — would cite original report'}];
D.SECTOR_NOTES={
 farmer:{outlook:{place:'Western Kenya (example)',above:45,near:35,below:20,src:'ICPAC-style seasonal outlook — SYNTHETIC EXAMPLE',issued:'2026-09-02'},
  planting:['Short-rains planting guidance from the approved source applies only to your agro-ecological zone: ask your ward agriculture officer.','Example rule (synthetic): sow after two consecutive dekads with over 40 mm and a forecast without a long dry spell.'],
  harvest:['Plan harvesting and drying around the heavy-rain advisory; keep grain off the ground and covered.'],
  drought:['Where a dry spell is building, plan water and fodder early; follow NDMA / county drought bulletins.']},
 school:{ops:'Check the official advisories below, then decide with your county education office. ClimatePulse does not decide closures.',travel:[{route:'Kisumu–Ahero road (example)',status:'Possible flooding at low points',cls:'community'}]},
 business:{corr:[{route:'Nairobi–Mombasa (A109)',risk:'No official warning on route; model guidance wet near Machakos on Sat–Sun',lvl:0},{route:'Kisumu–Kakamega (A1 / C39)',risk:'Heavy-rain advisory active (Level 2)',lvl:2},{route:'Garissa–Hola road (example)',risk:'Flood warning active near Tana (Level 3)',lvl:3}]}};
D.CONTACTS=[
 {name:'National emergency number',num:'112',note:'Listed as widely published national emergency number — VERIFY with NDOC / Communications Authority before launch',verified:false},
 {name:'Police / emergency',num:'999',note:'VERIFY against official source before launch',verified:false},
 {name:'Kenya Red Cross Society',num:'1199',note:'Toll-free line commonly published — VERIFY on krcs.org before launch',verified:false},
 {name:'County disaster management office',num:'—',note:'Enter from the county government\'s own official page, per county. Not filled in the prototype.',verified:false},
 {name:'Kenya Meteorological Department',num:'—',note:'Use the contact on each CAP message (<contact> element) and meteo.go.ke',verified:false}];
D.GUIDANCE=[
 {id:'flood',t:'Before, during and after a flood',steps:['Know your nearest higher ground and a second route.','Keep a go-bag: ID copies, water, medicines, torch, charged power bank.','Never walk, swim or drive through floodwater — 15 cm of fast water can knock a person down (general safety guidance; cite reviewer).','After the flood: boil or treat water, avoid wet electrical equipment, watch for cholera and malaria risk.']},
 {id:'lightning',t:'Lightning and thunderstorms',steps:['Go indoors or into a hard-topped vehicle.','Stay away from open ground, lone trees and metal fences.','Wait 30 minutes after the last thunder before going back out (general guidance).']},
 {id:'heat',t:'Extreme heat',steps:['Drink water before you feel thirsty; avoid heavy work at midday.','Check on infants, older people and anyone who works outdoors.','Signs of heat stroke (confusion, hot dry skin) need urgent medical help.']},
 {id:'wind',t:'Strong winds and large waves',steps:['Secure roofing sheets and loose objects.','Stay clear of trees, billboards and power lines.','Do not launch small boats; stay off exposed jetties.']},
 {id:'drought',t:'Drought and dry spells',steps:['Store water safely and use it first for people, then animals.','Follow county and NDMA bulletins for destocking, water trucking and feed support.','Avoid rain-fed planting without reliable rain.']}];
D.SUBS0=[
 {id:'S-1',place:'kisumu',sub:'Kisumu East',hazards:['rain','flood'],min:2,email:'amina@example.test',phone:'+254700000001',channels:['email','sms'],official:true,digest:false,lang:'en'},
 {id:'S-2',place:'nairobi',sub:'Westlands',hazards:['rain','storm'],min:1,email:'amina@example.test',phone:'',channels:['email'],official:true,digest:true,lang:'en'}];
const ch=(c,st,at,att,why)=>({ch:c,status:st,at,attempts:att,reason:why||''});
D.HISTORY=[
 {id:'A-0412',risk:'R-002',cls:'official',place:'Garissa',hazard:'Flood',level:3,subject:'Riverine flood warning — lower Tana River basin',created:'2026-11-27T06:14:00+03:00',channels:[ch('email','delivered','2026-11-27T06:14:40+03:00',1),ch('sms','delivered','2026-11-27T06:14:52+03:00',1,'Sandbox adapter')]},
 {id:'A-0411',risk:'R-001',cls:'official',place:'Kisumu East',hazard:'Heavy rain',level:2,subject:'Heavy rainfall advisory — Lake Victoria basin and Western Kenya',created:'2026-11-26T15:34:00+03:00',channels:[ch('email','delivered','2026-11-26T15:34:30+03:00',1),ch('sms','failed','2026-11-26T15:36:10+03:00',3,'Sandbox adapter: number unreachable after 3 attempts')]},
 {id:'A-0410',risk:'G-101',cls:'guidance',place:'Nairobi — Westlands',hazard:'Heavy rain',level:2,subject:'Forecast guidance digest — NOT an official warning',created:'2026-11-27T07:00:00+03:00',channels:[ch('email','sent','2026-11-27T07:00:20+03:00',1)]},
 {id:'A-0409',risk:'R-004',cls:'official',place:'Nairobi — Westlands',hazard:'Severe storm',level:1,subject:'Thunderstorm and lightning advisory',created:'2026-11-27T05:50:00+03:00',channels:[ch('email','bounced','2026-11-27T05:50:25+03:00',2,'Mailbox full (soft bounce); retry scheduled')]},
 {id:'A-0408',risk:'R-003',cls:'official',place:'Kisumu East',hazard:'Strong winds',level:1,subject:'Strong winds advisory — Coastal region',created:'2026-11-26T12:05:00+03:00',channels:[ch('email','suppressed','',0,'Not sent: below your minimum level (2) and outside your area')]},
 {id:'A-0407',risk:'R-001',cls:'official',place:'Kisumu East',hazard:'Heavy rain',level:2,subject:'(Queued) Update to heavy rainfall advisory',created:'2026-11-27T08:55:00+03:00',channels:[ch('email','queued','',0),ch('sms','queued','',0,'Sandbox adapter')]},
 {id:'A-0406',risk:'R-005',cls:'official',place:'Kisumu East',hazard:'Extreme heat',level:1,subject:'Extreme heat advisory — Turkana and Marsabit',created:'2026-11-25T09:05:00+03:00',channels:[ch('sms','suppressed','2026-11-25T09:05:00+03:00',0,'Held: quiet hours 22:00–06:00 (released 06:00 next day)')]}];
D.OBS0=[
 {id:'O-31',place:'kisumu',sub:'Nyando',type:'Flooded road',text:'Road near the Ahero junction has water over it, knee deep. Vehicles turning back.',at:'2026-11-27T07:40:00+03:00',status:'unverified',by:'Resident (anonymous)'},
 {id:'O-30',place:'kisumu',sub:'Kisumu East',type:'Heavy rain',text:'Steady heavy rain for 3 hours, drains blocked near the market.',at:'2026-11-26T21:10:00+03:00',status:'verified',by:'Resident',checked:'Reviewed by county operator (synthetic): consistent with official rain advisory'},
 {id:'O-29',place:'garissa',sub:'Ijara',type:'River level rising',text:'River at the crossing is higher than yesterday, farms at the edge are wet.',at:'2026-11-27T06:55:00+03:00',status:'unverified',by:'Chief\'s office (unconfirmed)'},
 {id:'O-28',place:'marsabit',sub:'',type:'Dry water point',text:'The water pan near our village is dry; animals walking 12 km to water.',at:'2026-11-26T13:30:00+03:00',status:'unverified',by:'Resident (anonymous)'},
 {id:'O-27',place:'mombasa',sub:'Likoni',type:'Strong wind',text:'Roof sheets blown off a kiosk near the ferry.',at:'2026-11-26T18:00:00+03:00',status:'rejected',by:'Resident',checked:'Rejected by operator (synthetic): duplicate of O-26'}];
D.INGEST=[
 {at:'2026-11-27T08:52:00+03:00',src:'kmd-cap',msg:'Fetched RSS (5 items). 0 new.',res:'ok'},
 {at:'2026-11-27T06:12:00+03:00',src:'kmd-cap',msg:'New item SYNTHETIC-EXAMPLE-0002 — validated and accepted.',res:'accepted'},
 {at:'2026-11-27T06:12:00+03:00',src:'kmd-cap',msg:'New item SYNTHETIC-EXAMPLE-0007 rejected: status = Exercise.',res:'rejected'},
 {at:'2026-11-26T15:31:00+03:00',src:'kmd-cap',msg:'New item SYNTHETIC-EXAMPLE-0001 — validated and accepted.',res:'accepted'},
 {at:'2026-11-26T11:02:00+03:00',src:'kmd-cap',msg:'Item SYNTHETIC-EXAMPLE-0005 rejected: sender not on authority allow-list.',res:'rejected'},
 {at:'2026-11-27T08:10:00+03:00',src:'om',msg:'Fetched model run 2026-11-27 00Z for 20 grid points.',res:'ok'},
 {at:'2026-11-25T12:00:00+03:00',src:'chirps',msg:'Fetched pentad 2026-11-21…25.',res:'ok'},
 {at:'2026-11-12T10:00:00+03:00',src:'fews',msg:'Last successful fetch. Subsequent 5 attempts: HTTP 503.',res:'failed'}];
D.VALIDATION=[
 {id:'SYNTHETIC-EXAMPLE-0002',checks:{schema:true,authority:true,status:true,notExpired:true,area:true,notDup:true},result:'Accepted → risk R-002 created, 2 subscribers matched'},
 {id:'SYNTHETIC-EXAMPLE-0007',checks:{schema:true,authority:true,status:false,notExpired:true,area:true,notDup:true},result:'Rejected: status "Exercise" is never published or sent'},
 {id:'SYNTHETIC-EXAMPLE-0005',checks:{schema:true,authority:false,status:true,notExpired:true,area:true,notDup:true},result:'Rejected: sender not on the allow-list (WMO Register of Alerting Authorities + KMD sender)'},
 {id:'SYNTHETIC-EXAMPLE-0006',checks:{schema:true,authority:true,status:true,notExpired:false,area:true,notDup:true},result:'Rejected: expires time already in the past'},
 {id:'SYNTHETIC-EXAMPLE-0008',checks:{schema:false,authority:true,status:true,notExpired:true,area:false,notDup:true},result:'Rejected: invalid XML — unclosed <info> element; no area'}];
D.AUDIT=[
 {at:'2026-11-27T08:41:00+03:00',who:'operator.kisumu@example.test',what:'Verified observation O-30'},
 {at:'2026-11-27T08:20:00+03:00',who:'system',what:'Alert A-0407 queued for 1 subscriber (update to R-001)'},
 {at:'2026-11-27T06:14:00+03:00',who:'system',what:'Alert A-0412 sent for R-002 to 2 subscribers (sandbox SMS)'},
 {at:'2026-11-26T22:00:00+03:00',who:'operator.kisumu@example.test',what:'Rejected observation O-27 (duplicate)'},
 {at:'2026-11-26T09:12:00+03:00',who:'admin@example.test',what:'Enabled source "ICPAC seasonal outlook" (link-out only)'}];
window.CP=D;
})();
