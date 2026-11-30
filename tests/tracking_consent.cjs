/* Actual controller, shared storage and deterministic interleavings. No network. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const config=JSON.parse(fs.readFileSync('_data/advertising-measurement.json'));
const source=fs.readFileSync('_templates/customer-tracking.js','utf8').replace('/*customer-tracking-config*/null',JSON.stringify(config));
const CONSENT='mrsewing:measurement-consent:v2',PENDING='mrsewing:measurement-pending:v1',ATTR='mrsewing:measurement-attribution:v1';
const choice=(value='accepted',revision='initial',scope='public-activity-v2')=>JSON.stringify({version:2,choice:value,scope,revision});
function page({local=new Map([[CONSENT,choice()]]),session=new Map(),path='/',onPush,delayGoogle=false}={}){
 const listeners={},docListeners={},nodes=[],notifications=[],meta=[],access={readsDenied:false,writesDenied:false,onRead:null};
 const storage=(map,shared=false)=>({getItem(key){if(shared){if(access.readsDenied)throw Error('Synthetic read denial');access.onRead?.(key);}return map.get(key)??null;},setItem(key,value){if(shared&&access.writesDenied)throw Error('Synthetic write denial');map.set(key,value);},removeItem:key=>map.delete(key)});
 const localStorage=storage(local,true),sessionStorage=storage(session),url=new URL('https://mrsewingfashion.com'+path);
 const location={href:url.href,hostname:url.hostname,origin:url.origin,pathname:url.pathname,search:url.search,hash:'',reload(){throw Error('Consent must preserve this page');}};
 const node=tag=>{const item={tag,children:[],listeners:{},setAttribute(){},append(...items){this.children.push(...items);},appendChild(item){this.children.push(item);if(item.src?.includes('googletagmanager.com')&&!delayGoogle)item.onload?.();},addEventListener(k,fn){this.listeners[k]=fn;},remove(){}};nodes.push(item);return item;};
 const document={readyState:'loading',referrer:'',visibilityState:'visible',head:node('head'),body:node('body'),createElement:node,querySelector:()=>null,getElementById:()=>null,addEventListener(k,fn){(docListeners[k]??=[]).push(fn);}};
 class Event{constructor(type,options={}){this.type=type;Object.assign(this,options);}}
 const dataLayer=[];dataLayer.push=function(value){Array.prototype.push.call(this,value);onPush?.(value,local);return this.length;};
 const window={localStorage,sessionStorage,dataLayer,CustomEvent:Event,addEventListener(k,fn){(listeners[k]??=[]).push(fn);},dispatchEvent(event){if(event.type==='mrsewing:tracking-consent')notifications.push(event.detail.granted);if(event.type==='mrsewing:customer-event')meta.push(event.detail);for(const fn of listeners[event.type]||[])fn(event);}};window.top=window;
 let sequence=0;
 vm.runInNewContext(source,{window,document,location,history:{replaceState(){}},crypto:{randomUUID:()=>`synthetic-${++sequence}`},URL,URLSearchParams,CustomEvent:Event,Date,performance:{getEntriesByType:()=>[{name:url.href}]}});
 for(const fn of docListeners.DOMContentLoaded||[])fn();
 const emit=(type,fields={})=>window.dispatchEvent(new Event(type,fields));
 return{local,session,access,window,document,meta,notifications,emit,events:()=>dataLayer.filter(x=>x.event),signal:id=>window.MrCustomerTracking.signal({eventName:'lead_form_success',eventId:id,service:'alterations',kind:'quotation'}),
  storage(value){emit('storage',{key:CONSENT,newValue:value,storageArea:localStorage});},lifecycle(type){if(type==='visibilitychange'){for(const fn of docListeners[type]||[])fn(new Event(type));}else emit(type,{persisted:type==='pageshow'});},
  choose(label){nodes.find(n=>n.tag==='button'&&n.textContent==='Cookie preferences').listeners.click();nodes.filter(n=>n.tag==='button'&&n.textContent===label).at(-1).listeners.click();}};
}
function seed(tab,id='stale-pending'){
 tab.session.set(ATTR,JSON.stringify({time:Date.now(),values:{utm_source:'synthetic'}}));
 tab.session.set(PENDING,JSON.stringify([{time:Date.now(),value:{eventName:'lead_form_success',eventId:id,service:'alterations',kind:'quotation'}}]));
}
function denied(tab){assert.equal(tab.window.MrCustomerTracking.consentGranted(),false);assert(!tab.session.has(PENDING));assert(!tab.session.has(ATTR));assert.equal(tab.notifications.at(-1),false);assert.equal(tab.window.dataLayer.filter(row=>row[0]==='consent'&&row[1]==='update').at(-1)[2].ad_storage,'denied');}

// Both tabs explicitly accept in their page lifetime, reproducing the audit's
// cached-memory failure instead of relying only on preseeded consent.
{
 const shared=new Map(),a=page({local:shared}),b=page({local:shared});a.choose('Accept');b.choose('Accept');
 seed(a);seed(b);const before=a.events().length;b.choose('Reject');
 assert.equal(a.signal('after-shared-withdrawal'),false,'event-time check precedes delayed storage notification');denied(a);denied(b);assert.equal(a.events().length,before);
 a.storage(shared.get(CONSENT));b.choose('Accept');a.storage(shared.get(CONSENT));
 assert.equal(a.events().filter(row=>row.event==='page_view').length,1);assert.equal(a.events().filter(row=>row.event_id==='stale-pending').length,0);
}
for(const mutation of['remove','clear','malformed','wrong-version','unknown-choice']){
 const tab=page();seed(tab);const before=tab.events().length;
 if(mutation==='clear')tab.local.clear();else if(mutation==='remove')tab.local.delete(CONSENT);else tab.local.set(CONSENT,mutation==='malformed'?'{broken':mutation==='wrong-version'?JSON.stringify({version:3,choice:'accepted'}):JSON.stringify({version:2,choice:'unexpected'}));
 assert.equal(tab.signal('after-'+mutation),false);denied(tab);assert.equal(tab.events().length,before);
}
for(const event of['focus','visibilitychange','pageshow']){
 const tab=page();seed(tab);tab.local.set(CONSENT,choice('declined','withdrawn'));tab.lifecycle(event);denied(tab);
}
{
 const tab=page();tab.signal('lead-before-withdrawal');seed(tab);tab.local.set(CONSENT,choice('accepted','reaccepted-after-missed-withdrawal'));tab.lifecycle('pageshow');
 assert.equal(tab.window.MrCustomerTracking.consentGranted(),true);assert(!tab.session.has(PENDING));assert(!tab.session.has(ATTR));
 assert.equal(tab.events().filter(row=>row.event==='page_view').length,1);assert.equal(tab.signal('lead-before-withdrawal'),false);assert.equal(tab.events().filter(row=>row.event==='lead_form_success').length,1);
 assert(tab.notifications.includes(false),'a replaced acceptance invalidates previously loaded transports');
}
{
 const tab=page();seed(tab);const original=tab.local.get(CONSENT);tab.local.set(CONSENT,choice('accepted','new-acceptance'));
 tab.storage(choice('declined','intervening-withdrawal'));tab.storage(tab.local.get(CONSENT));
 assert.notEqual(original,tab.local.get(CONSENT));assert(!tab.session.has(PENDING));assert(!tab.session.has(ATTR));assert.equal(tab.notifications.at(-1),true);assert.equal(tab.events().filter(row=>row.event==='page_view').length,1);
}
{
 const local=new Map([[CONSENT,choice('accepted','before-navigation')]]),session=new Map();
 const privatePage=page({local,session,path:'/request/'});privatePage.signal('pending-before-navigation');
 assert.equal(JSON.parse(session.get(PENDING))[0].consentRevision,'before-navigation');
 session.set(ATTR,JSON.stringify({time:Date.now(),values:{utm_source:'stale-campaign'},consentRevision:'before-navigation'}));
 local.set(CONSENT,choice('accepted','after-withdrawal-and-reacceptance'));
 const restored=page({local,session});
 assert.equal(restored.events().filter(row=>row.event==='lead_form_success').length,0,'a fresh JS context rejects pending events from an earlier consent revision');
 assert(!session.has(PENDING));assert(!session.has(ATTR));
 const validSession=new Map(),sameChoice=new Map([[CONSENT,choice('accepted','same-revision')]]);
 page({local:sameChoice,session:validSession,path:'/request/'}).signal('legitimate-pending-navigation');
 const next=page({local:sameChoice,session:validSession});
 assert.equal(next.events().filter(row=>row.event_id==='legitimate-pending-navigation').length,1,'a normal safe-page continuation under the same choice still works');
 assert.equal(next.signal('legitimate-pending-navigation'),false,'a recovered success cannot be queued again under the same page dedupe');assert(!validSession.has(PENDING));
}
{
 const tab=page();seed(tab);let reads=0;tab.access.onRead=key=>{if(key===CONSENT&&++reads===2)tab.local.set(CONSENT,choice('declined','before-deliver'));};
 const before=tab.events().length;tab.signal('race-before-deliver');assert.equal(tab.events().length,before);denied(tab);
}
{
 let revoke=false;const tab=page({onPush:(value,local)=>{if(revoke&&value.event==='lead_form_success')local.set(CONSENT,choice('declined','between-vendors'));}});seed(tab);revoke=true;
 const before=tab.meta.length;tab.signal('race-between-vendors');assert.equal(tab.meta.length,before,'Meta rechecks after Google intent is queued');denied(tab);
}
{
 const queue=new Map();queue.set(PENDING,JSON.stringify([{time:Date.now(),value:{eventName:'lead_form_success',eventId:'must-never-flush'}}]));
 const tab=page({session:queue,onPush:(value,local)=>{if(value.event==='page_view')local.set(CONSENT,choice('declined','during-initial-recovery'));}});
 denied(tab);assert.equal(tab.events().filter(row=>row.event_id==='must-never-flush').length,0);
}
{
 const tab=page();seed(tab);tab.access.readsDenied=true;assert.equal(tab.signal('after-read-denied'),false);denied(tab);
 tab.access.readsDenied=false;tab.access.writesDenied=true;tab.choose('Accept');assert.equal(tab.signal('after-write-denied'),false);denied(tab);
 tab.access.writesDenied=false;tab.choose('Accept');assert.equal(tab.window.MrCustomerTracking.consentGranted(),true);
}
{
 const tab=page({local:new Map([[CONSENT,choice('accepted','old-scope','older-scope')]])});assert.equal(tab.window.MrCustomerTracking.expandedConsentGranted(),false);
 tab.choose('Accept');assert.equal(tab.window.MrCustomerTracking.expandedConsentGranted(),true);assert.equal(tab.events().filter(row=>row.event==='page_view').length,1);
 tab.choose('Reject');tab.choose('Accept');assert.equal(tab.events().filter(row=>row.event==='page_view').length,1);
}
{
 const tab=page({delayGoogle:true});tab.signal('late-sdk-old-lead');
 assert(tab.events().some(row=>row.event_id==='late-sdk-old-lead'));
 tab.window.dataLayer.push({event:'page_view',unrelated:true});
 tab.choose('Reject');
 assert(!tab.events().some(row=>!row.unrelated&&['page_view','lead_form_success','mr_measurement_ready'].includes(row.event)),'late GTM cannot consume old measurement rows');
 assert(tab.events().some(row=>row.unrelated),'unrelated first-party rows remain untouched');
 assert.equal(tab.events().filter(row=>row.event==='gtm.js').length,1,'bootstrap is retained');
 assert(tab.window.dataLayer.some(row=>row[0]==='consent'&&row[1]==='update'&&row[2].ad_storage==='denied'));
 tab.choose('Accept');assert.equal(tab.signal('late-sdk-old-lead'),false,'discarded rows still retain their sent-ID dedupe');tab.signal('late-sdk-new-lead');
 assert.equal(tab.events().filter(row=>row.event==='page_view'&&!row.unrelated).length,0);assert.equal(tab.events().filter(row=>row.event==='lead_form_success').length,1);
 assert.equal(tab.events().filter(row=>row.event==='gtm.js').length,1);assert.equal(tab.events().filter(row=>row.event==='mr_measurement_ready').length,1);
}
console.log('PASS consent persistence and races: two current-page acceptances, shared withdrawal before storage delivery, clear/remove/malformed/invalid versions, focus/visibility/BFCache-style pageshow, missed withdrawal/reaccept revision, delayed notifications, transport interleavings, stale pending recovery, storage fail-closed, fresh scope and PageView/Lead dedupe. No network or vendor receipt.');
