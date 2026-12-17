/* Actual tracking templates in an inert DOM: no SDK execution or network. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const config=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',
 "import json,sys;sys.path.insert(0,'scripts');from tracking_reporting import reporting_config,public_referrer_paths;c=json.load(open('_data/advertising-measurement.json'));c['reporting']=reporting_config();c['publicReferrerPaths']=public_referrer_paths(c['publicReferrerPaths']);print(json.dumps(c))"],
 {encoding:'utf8',env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}}));
const controller=fs.readFileSync('_templates/customer-tracking.js','utf8').replace('/*customer-tracking-config*/null',JSON.stringify(config));
const adapter=fs.readFileSync('_templates/meta-event-adapter.js','utf8').replace('/*meta-event-config*/null',JSON.stringify({pixelId:'29683883327873735',productionEnabled:true}));
const privateText='PRIVATE-CUSTOMER-TEXT@example.invalid';
function scenario({path='/',query='',referrer='',initialURL,expanded=true,host='mrsewingfashion.com',privateDOM=false,choice='accepted'}={}){
 const base=new URL('https://'+host+path+query),location={href:base.href,origin:base.origin,hostname:base.hostname,pathname:base.pathname,search:base.search,hash:base.hash};
 const local=new Map(),session=new Map(),listeners={},docListeners={},nodes=[],intervals=new Map(),observers=[];let seq=0,elapsed=0,images=[],candidates=[];
 if(choice)local.set('mrsewing:measurement-consent:v2',JSON.stringify({version:2,choice,scope:expanded?'public-activity-v2':'original',revision:'readiness-initial'}));
 const storage=map=>({getItem:key=>map.get(key)??null,setItem:(key,value)=>map.set(key,value),removeItem:key=>map.delete(key)});
 function node(tag){const value={tag,children:[],style:{},listeners:{},setAttribute(key,value){this[key]=value;},append(...values){this.children.push(...values);},appendChild(value){this.children.push(value);return value;},remove(){this.removed=true;},addEventListener(name,fn){(this.listeners[name]??=[]).push(fn);}};nodes.push(value);return value;}
 const document={readyState:'loading',referrer,head:node('head'),body:node('body'),visibilityState:'visible',documentElement:{scrollHeight:2000},
  createElement:node,getElementById:()=>null,querySelector:selector=>privateDOM&&selector.includes('[data-quotation-private]')?{}:null,
  querySelectorAll:selector=>selector.startsWith('#design-grid')?[]:selector.includes('faq-')||selector.includes('faq-question')?candidates:images,
  addEventListener(name,fn){(docListeners[name]??=[]).push(fn);}};
 class Event{constructor(type,options={}){this.type=type;Object.assign(this,options);}}
 const window={localStorage:storage(local),sessionStorage:storage(session),location,innerHeight:1000,scrollY:950,
  addEventListener(name,fn){(listeners[name]??=[]).push(fn);},dispatchEvent(event){for(const fn of listeners[event.type]||[])fn(event);}};window.top=window;
 class Intersection{constructor(fn){this.fn=fn;this.targets=new Set();observers.push(this);}observe(img){this.targets.add(img);}unobserve(img){this.targets.delete(img);}disconnect(){this.targets.clear();}}
 const forbidden=()=>{throw Error('External transport forbidden in isolated fixture');};
 const context={window,document,location,URL,URLSearchParams,CustomEvent:Event,Date:class extends Date{static now(){return 1800000000000+elapsed;}},
  crypto:{randomUUID:()=>`readiness-event-${++seq}`},IntersectionObserver:Intersection,
  setInterval:fn=>{intervals.set(++seq,fn);return seq;},clearInterval:key=>intervals.delete(key),fetch:forbidden,XMLHttpRequest:forbidden,
  performance:{getEntriesByType:()=>[{name:initialURL||base.href}]},history:{replaceState(_state,_title,value){setURL(value);}}};
 function setURL(value){const u=new URL(value,location.href);Object.assign(location,{href:u.href,pathname:u.pathname,search:u.search,hash:u.hash});}
 vm.runInNewContext(controller,context);vm.runInNewContext(adapter,context);
 for(const fn of docListeners.DOMContentLoaded||[])fn();
 const emit=(type,detail)=>window.dispatchEvent(new Event(type,{detail}));
 const rows=()=>Array.from(window.fbq?.queue||[],row=>Array.from(row)).filter(row=>['track','trackCustom'].includes(row[0]));
 return{window,document,location,nodes,rows,emit,setURL,tracking:window.MrCustomerTracking,
  candidates:values=>{candidates=values;},click(target,trusted=true){for(const fn of docListeners.click||[])fn({target:{closest:selector=>selector==='a[href]'?null:target},isTrusted:trusted});},
  change(id,trusted=true){for(const fn of docListeners.change||[])fn({target:{id,value:privateText},isTrusted:trusted});},
  scroll(){for(const fn of docListeners.scroll||[])fn();},tick(n){for(let i=0;i<n;i++){elapsed+=1000;for(const fn of [...intervals.values()])fn();}},
  photos(values){images=values;emit('mrsewing:quotation-safe-view');},intersect(img){for(const observer of observers)if(observer.targets.has(img))observer.fn([{target:img,isIntersecting:true,intersectionRatio:1}]);},
  withdraw(){local.set('mrsewing:measurement-consent:v2',JSON.stringify({version:2,choice:'declined',scope:'public-activity-v2',revision:'readiness-withdrawal'}));emit('storage');}};
}
function target(id,selectors,dataset={}){return{id,dataset,parentElement:{open:false},hasAttribute:key=>key==='data-photo'&&dataset.photo!==undefined,matches:selector=>selectors.includes(selector)};}

// Only fixed published selections/anchors are eligible, under expanded Meta consent.
for(const [key,values]of Object.entries(config.reporting.navigation.queries['/collections/']))for(const value of values){
 const s=scenario({path:'/collections/',query:'?'+new URLSearchParams({[key]:value})});
 assert.equal(s.tracking.canTrack('meta'),true,`${key}=${value}`);assert.equal(s.tracking.canTrack('google'),false,'Google URL policy remains unchanged');
}
const style=config.reporting.navigation.queries['/collections/'].style.find(Boolean);
for(const query of['?q='+encodeURIComponent(privateText),'?style='+encodeURIComponent(privateText),'?style=unknown-style','?style='+style+'&style='+style,'?style='+style+'&gclid=GoogleClick123','?occasion=wedding&email=private','?garment=unpublished']){
 const s=scenario({path:'/collections/',query});assert.equal(s.tracking.canTrack('meta'),false,query);assert.equal(s.rows().length,0,query);
}
assert.equal(scenario({path:'/collections/',query:'?style='+style,expanded:false}).tracking.canTrack('meta'),false);
assert.equal(scenario({initialURL:'https://mrsewingfashion.com/?q='+privateText}).tracking.canTrack('meta'),false,'unsafe original URLs remain blocked after rewrites');
const [faqPath,anchors]=Object.entries(config.reporting.navigation.anchors).find(([,values])=>values.length);
for(const hash of['#'+anchors[0],'#'+encodeURIComponent(anchors[0])]){
 const s=scenario({path:faqPath,query:hash});assert.equal(s.tracking.canTrack('meta'),true);assert.equal(s.tracking.canTrack('google'),false);
}
for(const hash of['#private-customer-text','#%ZZ'])assert.equal(scenario({path:faqPath,query:hash}).tracking.canTrack('meta'),false);
for(const referrer of['https://mrsewingfashion.com/collections/?style='+style,'https://mrsewingfashion.com'+faqPath+'#'+anchors[0]]){
 const s=scenario({referrer});assert.equal(s.tracking.canTrack('meta'),true);assert.equal(s.tracking.canTrack('google'),false);
}
for(const options of[{host:'protected.mrsewing-staging.pages.dev'},{path:'/request/'},{privateDOM:true},{choice:'declined'}])assert.equal(scenario(options).rows().length,0,JSON.stringify(options));

for(const path of['/mensuits/','/womensuits/','/mensuits/single-breasted/','/womensuits/three-piece/','/clothing/mens-trousers/','/uniforms-group-orders/']){
 const s=scenario({path});assert.equal(s.rows().filter(row=>row[1]==='CollectionView').length,1,path);
}
const faq=scenario({path:faqPath}),summary=target('', ['details.faq-question > summary']);faq.candidates([summary]);
faq.click(summary,false);assert.equal(faq.rows().filter(row=>row[1]==='FAQInteraction').length,0);
faq.click(summary);faq.click(summary);assert.equal(faq.rows().filter(row=>row[1]==='FAQInteraction').length,2,'reopened public answer counts another trusted action');
summary.parentElement.open=true;faq.click(summary);assert.equal(faq.rows().filter(row=>row[1]==='FAQInteraction').length,2,'closing an answer is not an open');
const home=scenario(),motion=target('', ['[data-gallery-motion-control]']);motion.closest=()=>({getAttribute:()=> 'men-gallery-heading'});
home.click(motion);home.click(motion);assert.equal(home.rows().filter(row=>row[1]==='GalleryInteraction').length,2);
const showroom=scenario({path:'/collections/'});showroom.setURL('?style='+style);showroom.change('style-filter',false);showroom.change('style-filter');showroom.change('style-filter');
assert.equal(showroom.rows().filter(row=>row[1]==='FilterUse').length,2,'filter changes remain measurable after public URL update');
showroom.setURL('?q='+privateText);showroom.change('style-filter');assert.equal(showroom.rows().filter(row=>row[1]==='FilterUse').length,2);

const design=scenario({path:'/collections/designs/ms-005/'});
for(let n=0;n<3;n++)assert.equal(design.tracking.publicDesignContext('MS-005',n).photo_index,n+1);
assert.equal(design.tracking.publicDesignContext('MS-005',3),null);
assert.equal(design.tracking.publicDesignContext('MS-006',0).photo_index,2);assert.equal(design.tracking.publicDesignContext('MS-007',0).photo_index,3);
assert.equal(design.tracking.publicDesignContext('MS-006',1),null);assert.equal(design.tracking.publicDesignContext(privateText,0),null);
const reopened=target('open-photo',['#open-photo,[data-photo]'],{publicPhotoIndex:'2'});design.click(reopened);design.click(reopened);
assert.deepEqual(design.rows().filter(row=>row[1]==='PhotoOpen').map(row=>row[2].photo_index),[3,3]);
const next=target('photo-next',['#photo-previous,#photo-next']);design.click(next);design.click(next);assert.equal(design.rows().filter(row=>row[1]==='GalleryInteraction').length,2);
assert.equal(design.tracking.signal({eventName:'photo_open',eventId:'invalid-angle-123',publicDesignId:'MS-005',publicPhotoIndex:3}),false);
design.tracking.signal({eventName:'photo_open',eventId:'valid-angle-123',publicDesignId:'MS-005',publicPhotoIndex:2,name:privateText,photo:privateText});
assert.equal(design.rows().filter(row=>row[1]==='PhotoOpen').at(-1)[2].photo_index,3);
design.tracking.signal({eventName:'design_view',eventId:'valid-view-123',publicDesignId:'MS-006',publicPhotoIndex:0});
assert.equal(design.rows().filter(row=>row[1]==='ViewContent').at(-1)[2].content_ids[0],'MS-005');

// An already-complete placeholder cannot count as a photograph. Real load and
// repeated observer scans count each canonical angle once across legacy aliases.
function photo(id,index,pending=false){const handlers=[];const card={dataset:{id,publicPhotoIndex:String(index)},closest:()=>null};return{complete:true,naturalWidth:400,dataset:{},pending,
 hasAttribute:key=>key==='data-image-pending'&&pending,closest:()=>card,addEventListener:(name,fn)=>{if(name==='load')handlers.push(fn);},
 loaded(){pending=false;for(const fn of handlers)fn();},get src(){throw Error('Measurement must not read photo URLs');}};}
const visible=photo('MS-005',1,true);showroom.setURL('?style='+style);showroom.photos([visible]);showroom.intersect(visible);
assert.equal(showroom.rows().filter(row=>row[1]==='PhotoView').length,0);visible.loaded();showroom.intersect(visible);
const alias=photo('MS-006',0);showroom.photos([alias]);showroom.intersect(alias);
assert.equal(showroom.rows().filter(row=>row[1]==='PhotoView').length,1,'canonical/legacy angle exposure is one photograph');
const third=photo('MS-007',0);showroom.photos([third]);showroom.intersect(third);assert.equal(showroom.rows().filter(row=>row[1]==='PhotoView').length,2);
home.tick(30);home.scroll();home.scroll();
assert.equal(home.rows().filter(row=>row[1]==='PageEngagement').length,1);assert.equal(home.rows().filter(row=>row[1]==='ScrollDepth').length,4);
const all=[...home.rows(),...showroom.rows(),...design.rows(),...faq.rows()];
for(const name of['PageEngagement','PhotoOpen','PhotoView','PublicPageView','ScrollDepth','ShowroomView','ViewContent']){
 const rows=all.filter(row=>row[1]===name);assert(rows.length,name);assert(rows.every(row=>typeof row[3].eventID==='string'&&row[3].eventID),name+' retains fourth-argument eventID');
}
assert(!JSON.stringify(all).includes(privateText),'private fields, search and arbitrary filter values never reach SDK calls');
showroom.withdraw();showroom.change('style-filter');assert.equal(showroom.rows().length,0,'withdrawal removes delayed optional SDK calls');

// Exercise the maintained viewer's real navigation functions: reopening the
// hero after next/previous must retain the selected local photo ordinal.
const viewer=fs.readFileSync('assets/collection-design.js','utf8'),start=viewer.indexOf('  function photo()'),end=viewer.indexOf("  $('open-photo').addEventListener",start);
const hero={dataset:{},querySelector:()=>null},modal={dataset:{}},buttons={'open-photo':hero,'photo-count':{},'photo-previous':{},'photo-next':{}},events=[];
vm.runInNewContext(viewer.slice(start,end)+'\nnext(1);next(1);photo();',{
 d:{id:'MS-005',images:[0,1,2].map(n=>({src:'/angle-'+n+'.jpg',alt:'Approved photograph',width:500,height:700}))},index:0,
 $:id=>buttons[id],img:modal,document:{querySelector:selector=>selector==='.design-enquiry'?{href:'https://mrsewingfashion.com/request/'}:null},URL,
 window:{dispatchEvent:event=>events.push(event)},CustomEvent:class{constructor(type){this.type=type;}}});
assert.equal(hero.dataset.publicPhotoIndex,'2');assert.equal(modal.dataset.publicPhotoIndex,'2');assert.equal(modal.dataset.publicDesignId,'MS-005');assert.equal(events.length,3);
console.log('PASS final readiness tracking: finite expanded-Meta filters/FAQ anchors with unchanged Google URL rules; approved collection subroutes; repeat trusted interactions; canonical three-angle identities; pending-photo/load visibility; actual viewer ordinal; all seven warning names retain eventIDs; withdrawal/private/staging/PII guards. Inert SDK calls only; external receipt and Browser/Server pairing BLOCKED.');
