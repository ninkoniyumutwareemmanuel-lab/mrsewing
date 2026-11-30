/* Synthetic public-activity DOM/observer tests. No SDK or network requests. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('_templates/meta-event-adapter.js','utf8').replace('/*meta-event-config*/null',JSON.stringify({pixelId:'29683883327873735',productionEnabled:true}));
function image(id){
 const card={dataset:{id},closest:()=>null};
 return{complete:true,naturalWidth:400,closest:()=>card,matches:()=>true,querySelectorAll:()=>[],get src(){throw Error('Image URLs must never be read');}};
}
function scenario({host='mrsewingfashion.com',expanded=true,safe=true,granted=true,path='/collections/',publicRoute=true,observers=true}={}){
 const listeners={},docListeners={},scripts=[],intervals=new Map(),grid={},consumed=[];let now=0,sequence=0,images=[image('MS-031')],intersection,mutation;
 const window={innerHeight:1000,scrollY:950,addEventListener(name,fn){(listeners[name]??=[]).push(fn);},MrCustomerTracking:{consentGranted:()=>granted,expandedConsentGranted:()=>expanded,canTrack:()=>safe,publicPageKey:()=>publicRoute?path:null}};window.top=window;
 const document={head:{appendChild:node=>scripts.push(node)},createElement:tag=>({tag}),addEventListener:(name,fn)=>{docListeners[name]=fn;},querySelectorAll:()=>images,getElementById:id=>id==='design-grid'?grid:null,visibilityState:'visible',documentElement:{scrollHeight:2000}};
 class Intersection{constructor(callback){this.callback=callback;this.targets=new Set();this.disconnected=false;intersection=this;}observe(img){this.targets.add(img);}unobserve(img){this.targets.delete(img);}disconnect(){this.disconnected=true;this.targets.clear();}}
 class Mutation{constructor(callback){this.callback=callback;this.disconnected=false;mutation=this;}observe(node,options){assert.equal(node,grid);assert.equal(options.childList,true);assert.equal(options.subtree,true);}disconnect(){this.disconnected=true;}}
 const context={window,document,location:{hostname:host,pathname:path,search:''},crypto:{randomUUID:()=>`activity-${++sequence}`},URLSearchParams,Date:{now:()=>now},setInterval:fn=>{intervals.set(++sequence,fn);return sequence;},clearInterval:id=>intervals.delete(id),...(observers?{IntersectionObserver:Intersection,MutationObserver:Mutation}:{})};
 vm.runInNewContext(source,context);
 function consent(value){granted=value;for(const fn of listeners['mrsewing:tracking-consent']||[])fn({detail:{granted:value}});if(window.fbq&&!window.fbq.callMethod){consumed.push(...Array.from(window.fbq.queue,row=>Array.from(row)));window.fbq.queue.length=0;window.fbq.callMethod=function(){consumed.push(Array.from(arguments));};}}
 const tracks=()=>consumed.filter(row=>row[0]==='trackCustom');
 return{window,document,scripts,tracks,consent,get images(){return images;},get intersection(){return intersection;},get mutation(){return mutation;},setSafe:value=>{safe=value;},setExpanded:value=>{expanded=value;},tick(ms){now+=ms;for(const fn of [...intervals.values()])fn();},intersect(img,ratio=1){if(intersection?.targets.has(img)&&!intersection.disconnected)intersection.callback([{target:img,isIntersecting:ratio>0,intersectionRatio:ratio}]);},replace(next){const old=images;images=next;if(mutation&&!mutation.disconnected)mutation.callback([{removedNodes:old,addedNodes:next}]);}};
}
for(const options of[{expanded:false},{safe:false},{granted:false},{host:'mrsewing-staging.pages.dev'},{publicRoute:false}]){
 const s=scenario(options);s.consent(options.granted!==false);assert.equal(s.tracks().length,0,JSON.stringify(options));assert.equal(s.intersection,undefined);assert.equal(s.mutation,undefined);
}
const active=scenario();active.consent(true);assert.equal(active.scripts.length,1);assert(active.intersection.targets.has(active.images[0]));assert(active.mutation);
active.intersect(active.images[0],0.49);assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,0,'less than half visible does not count');
active.document.visibilityState='hidden';active.intersect(active.images[0]);assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,0,'hidden photographs do not count');
active.document.visibilityState='visible';active.intersect(active.images[0]);
let photos=active.tracks().filter(row=>row[1]==='PhotoView');assert.equal(photos.length,1);assert.equal(photos[0][2].content_ids[0],'MS-031');
const replacement=image('MS-032');active.replace([replacement]);assert(active.intersection.targets.has(replacement),'load-more/replaced public images are observed');active.intersect(replacement);assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,2);
for(let n=0;n<100;n++){const repeated=image('MS-032');active.replace([repeated]);active.intersect(repeated);}assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,2,'replacement DOM does not duplicate design exposure');assert.equal(active.intersection.targets.size,0,'removed/processed images do not accumulate');
const unknown=image('PRIVATE CUSTOMER NAME');active.replace([unknown]);active.intersect(unknown);assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,2,'unapproved identifiers cannot enter events');assert(!JSON.stringify(active.tracks()).includes('PRIVATE'));
active.setSafe(false);const unsafe=image('MS-033');active.replace([unsafe]);assert(!active.intersection.targets.has(unsafe),'unsafe query context cannot start observing new images');active.setSafe(true);active.replace([image('MS-033')]);active.intersect(active.images[0]);assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,3);
const cleanup=scenario();cleanup.consent(true);assert.equal(cleanup.intersection.targets.size,1);cleanup.setSafe(false);cleanup.replace([image('MS-032')]);assert.equal(cleanup.intersection.targets.size,0,'unsafe-context filtering still releases detached observed targets');
active.document.visibilityState='hidden';for(let n=0;n<40;n++)active.tick(1000);assert.equal(active.tracks().filter(row=>row[1]==='PageEngagement').length,0,'background time does not count');active.document.visibilityState='visible';for(let n=0;n<30;n++)active.tick(1000);assert.equal(active.tracks().filter(row=>row[1]==='PageEngagement').length,1);
const before=active.tracks().length;active.consent(false);assert.equal(active.intersection.disconnected,true);assert.equal(active.mutation.disconnected,true);active.replace([image('MS-034')]);active.intersect(active.images[0]);active.tick(1000);assert.equal(active.tracks().length,before,'withdrawal stops dynamic observation and activity');active.consent(true);assert(active.intersection.targets.has(active.images[0]),'fresh grant reattaches observers');active.intersect(active.images[0]);assert.equal(active.tracks().filter(row=>row[1]==='PhotoView').length,4);
const noObserver=scenario({observers:false});noObserver.consent(true);assert(noObserver.tracks().some(row=>row[1]==='PublicPageView'),'missing optional observer APIs do not break public measurement');
console.log('PASS expanded Meta public activity: dynamic grid photos, approved IDs only, half-visible/visible-document gates, bounded exposure dedupe, removed-target cleanup, unchanged unsafe-context suppression, visible-time engagement, revoke/regrant and optional-observer fallback. Synthetic SDK queue only; receipt NOT TESTED.');
