/* Real controller in synthetic documents. No SDK, provider or account traffic. */
'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const config=JSON.parse(fs.readFileSync('_data/advertising-measurement.json'));
config.reporting={services:{'custom-tailoring':'Custom Tailoring','alterations':'Clothing Alterations & Repairs'},pages:{
 '/services/alterations/':{id:'services/alterations',label:'Clothing Alterations & Repairs',section:'services',service:'alterations'},
 '/collections/designs/ms-031/':{id:'collections/designs/ms-031',label:'Approved garment fixture',section:'collections',garment_id:'MS-031',garment_name:'Approved garment fixture'},
 '/faq/custom-tailoring/':{id:'faq/custom-tailoring',label:'Tailoring questions',section:'faq',faq_topic:'custom-tailoring'},
 '/enquiry-received/':{id:'enquiry-received',label:'Request Status',section:'enquiry-status'}
}};
let prefix=fs.readFileSync('tests/tracking_privacy.cjs','utf8').split('for(const host of')[0];
const configLine="const config=JSON.parse(fs.readFileSync('_data/advertising-measurement.json'));";
assert(prefix.includes(configLine));prefix=prefix.replace(configLine,'const config='+JSON.stringify(config)+';');
const query="querySelector:s=>s.startsWith('#customerRequestForm')&&form?form:null";
assert(prefix.includes(query));prefix=prefix.replace(query,"querySelector:s=>(options.receipt&&options.receipt[s])||(s.startsWith('#customerRequestForm')&&form?form:null)");
const shim={exports:{}};new Function('require','module',prefix+'\nmodule.exports={scenario};')(require,shim);
const scenario=shim.exports.scenario,CONSENT='mrsewing:measurement-consent:v2',PENDING='mrsewing:measurement-pending:v1',RECEIPT='mrsewing:measurement-receipt:v1',DELIVERED='mrsewing:measurement-delivered:v1';
const accepted={eventId:'synthetic-provider-accepted',kind:'quotation',service:'custom-tailoring',outcome:'provider_accepted'};
const checks=[];
function scheduled(s){const tasks=[],navigation=[],create=s.context.document.createElement;s.window.setTimeout=fn=>tasks.push(fn);s.context.document.createElement=tag=>{const n=create(tag);if(tag==='a')n.click=()=>navigation.push({href:n.href,referrerPolicy:n.referrerPolicy,rel:n.rel});return n;};return{tasks,navigation,run(){for(const fn of tasks.splice(0))fn();}};}
const form=scenario({path:'/request/',choice:'accepted',scope:'public-activity-v2'}),handoff=scheduled(form);
form.event('mrsewing:enquiry-accepted',accepted);assert.equal(form.events().length,0);assert.equal(handoff.tasks.length,1);assert.equal(JSON.parse(form.session.get(PENDING))[0].value.eventId,accepted.eventId);handoff.run();
assert.deepEqual(handoff.navigation,[{href:'/enquiry-received/',referrerPolicy:'no-referrer',rel:'noreferrer'}]);
assert(!JSON.stringify(Object.fromEntries(form.session)).includes('request/'));
checks.push('provider acceptance creates one minimal consent-bound pending event and referrerless neutral handoff');
const receiptNodes=Object.fromEntries(['heading','message','note'].map(key=>['[data-enquiry-receipt-'+key+']',{textContent:'Direct-entry generic status'}]));
const receipt=scenario({path:'/enquiry-received/',choice:'accepted',scope:'public-activity-v2',session:Object.fromEntries(form.session),receipt:receiptNodes});
assert.equal(receipt.events().filter(e=>e.event==='quote_request_success').length,1);assert.equal(receipt.events().filter(e=>e.event==='lead_form_success').length,0);assert.equal(receipt.events().filter(e=>e.event==='page_view').length,0);
assert.equal(receipt.events().find(e=>e.event==='quote_request_success').event_id,accepted.eventId);assert.equal(receiptNodes['[data-enquiry-receipt-heading]'].textContent,'Request Submitted for Review');assert(receiptNodes['[data-enquiry-receipt-note]'].textContent.includes('not yet confirmed'));assert(!receipt.session.has(PENDING));assert(receipt.session.has(DELIVERED));
checks.push('clean receipt dispatches the original ID once, renders accurate acknowledgement, and is not a PageView/new enquiry');
const refresh=scenario({path:'/enquiry-received/',choice:'accepted',scope:'public-activity-v2',session:Object.fromEntries(receipt.session)});assert.equal(refresh.events().filter(e=>/request_success|lead_form_success/.test(e.event)).length,0);
const replaySession=Object.fromEntries(receipt.session);replaySession[PENDING]=form.session.get(PENDING);
const replay=scenario({path:'/enquiry-received/',choice:'accepted',scope:'public-activity-v2',session:replaySession});assert.equal(replay.events().filter(e=>e.event==='quote_request_success').length,0);assert(!replay.session.has(PENDING));
checks.push('refresh and persisted replay cannot duplicate a previously queued SDK conversion');
const direct=scenario({path:'/enquiry-received/',choice:'accepted',scope:'public-activity-v2'});assert.equal(direct.events().length,0);assert.equal(direct.head.children.filter(n=>n.src).length,0);
const unsafe=scenario({path:'/enquiry-received/',query:'?email=private%40example.invalid',choice:'accepted',session:Object.fromEntries(form.session)});assert.equal(unsafe.events().length,0);assert.equal(unsafe.head.children.filter(n=>n.src).length,0);
const privateRef=scenario({path:'/enquiry-received/',choice:'accepted',session:Object.fromEntries(form.session),referrer:'https://mrsewingfashion.com/request/'});assert.equal(privateRef.events().length,0);
checks.push('direct entry, unsafe query and private referrer never acquire a measurement exception');
for(const choice of [undefined,'declined']){const s=scenario({path:'/request/',choice}),x=scheduled(s);s.event('mrsewing:enquiry-accepted',accepted);x.run();assert.equal(x.navigation.length,0);assert.equal(s.session.size,0);}
const failed=scenario({path:'/request/',choice:'accepted'}),failTimer=scheduled(failed);failed.event('mrsewing:enquiry-accepted',{...accepted,outcome:'failed'});failTimer.run();assert.equal(failTimer.navigation.length,0);assert.equal(failed.session.size,0);
const withdrawn=scenario({path:'/request/',choice:'accepted'}),withdrawTimer=scheduled(withdrawn);withdrawn.event('mrsewing:enquiry-accepted',accepted);withdrawn.nodes.find(n=>n.textContent==='Cookie preferences').listeners.click();withdrawn.choose('Reject');withdrawTimer.run();assert.equal(withdrawTimer.navigation.length,0);assert.equal(withdrawn.session.size,0);
checks.push('failure/no consent/withdrawal before navigation preserves the existing customer flow with no conversion or retained receipt');
const embedded=scenario({path:'/request/',choice:'accepted'}),embeddedTimer=scheduled(embedded);embedded.event('mrsewing:enquiry-accepted',{...accepted,embedded:true});embeddedTimer.run();assert.equal(embeddedTimer.navigation.length,0);assert(!embedded.session.has(RECEIPT));
for(const host of ['mrsewing-staging.pages.dev','localhost','unrelated.example']){const s=scenario({path:'/request/',host,choice:'accepted'}),x=scheduled(s);s.event('mrsewing:enquiry-accepted',accepted);x.run();assert.equal(x.navigation.length,0);assert.equal(s.events().length,0);}
checks.push('embedded dialogue stays in place; staging/unknown hosts remain isolated');
const report=scenario({path:'/services/alterations/',choice:'accepted',scope:'public-activity-v2',query:'?utm_source=google&utm_medium=cpc&utm_campaign=alterations'});report.event('mrsewing:whatsapp-click',{eventId:'synthetic-wa-readable'});const wa=report.events().find(e=>e.event==='whatsapp_contact_click');assert.equal(wa.service,'alterations');assert.equal(wa.service_name,'Clothing Alterations & Repairs');assert.equal(wa.contact_channel,'whatsapp');assert.equal(wa.traffic_source,'google');assert.equal(wa.traffic_medium,'paid_search');assert.equal(wa.campaign_public_id,'alterations');
const unknown=scenario({path:'/services/alterations/',choice:'accepted',query:'?utm_source=Jane&utm_medium=Personal&utm_campaign=PrivateName'});assert.equal(unknown.events().find(e=>e.event==='page_view').campaign_label_status,'unmapped');assert(!JSON.stringify(unknown.events()).match(/Jane|Personal|PrivateName/));
const design=scenario({path:'/collections/designs/ms-031/',choice:'accepted'});assert(design.events().some(e=>e.garment_id==='MS-031'&&e.garment_name==='Approved garment fixture'));
const faq=scenario({path:'/faq/custom-tailoring/',choice:'accepted',scope:'public-activity-v2'});assert.equal(faq.window.MrCustomerTracking.reportingContext().faq_topic,'custom-tailoring');
assert(!report.events().flatMap(e=>Object.keys(e)).some(key=>['gclid','fbclid','user_data','email','phone','measurements','enhanced_conversions'].includes(key)));
checks.push('public labels derive only from the injected approved taxonomy; campaign reporting is finite and never forwards raw identifiers or unknown words');
const result={status:'PASS',checks:checks.map(name=>({name,status:'PASS'})),realAdvertisingEvents:false,realSubmissions:false,scope:'Actual controller in synthetic VM; SDK queues are intent only, not platform receipt'};
if(process.env.REVIEW_ARTIFACTS){fs.mkdirSync(process.env.REVIEW_ARTIFACTS,{recursive:true});fs.writeFileSync(process.env.REVIEW_ARTIFACTS+'/vm-results.json',JSON.stringify(result,null,2)+'\n');}
console.log(JSON.stringify(result,null,2));
