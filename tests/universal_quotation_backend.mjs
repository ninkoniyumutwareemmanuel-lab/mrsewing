import {acceptedTerms} from './terms-fixture.mjs';
/* Isolated existing-endpoint verification; every provider call is injected. */
import assert from 'node:assert/strict';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {prepareUniversalQuotation} from '../functions/_lib/universal-quotation.js';
import {quotationCatalogue as catalogue} from '../functions/_lib/universal-quotation-data.js';
import {effectiveTerms} from '../functions/_lib/terms-consent-data.js';
import {publicIntake} from '../functions/_lib/public-api-cors.js';

globalThis.fetch=async()=>{throw Error('An unmocked external transport is forbidden.');};
const HOST='http://127.0.0.1:8010',NOW=Date.parse('2026-12-03T12:00:00Z');
const clone=value=>JSON.parse(JSON.stringify(value));
const design=catalogue.designs.find(row=>row.categoryIds.includes('mens-suits'));
const garment={id:'garment-one',kind:'garment',designSource:'catalogue',designId:design.id,categoryId:'mens-suits',quantity:1,fabric:{choice:'advice'},options:{priority:'standard'},requirements:'Synthetic garment requirement; never send.'};
const alteration={id:'alteration-one',kind:'alterations',categoryId:'trousers',quantity:2,options:{workCodes:['shortening','seams'],careCodes:['pressing'],checkFix:true},requirements:'Synthetic hem assessment.'};
const care={id:'care-one',kind:'garment-care',categoryId:'jacket',quantity:1,options:{careCodes:['assessment'],delivery:true},requirements:'Synthetic suitability assessment.'};
const appointment={id:'appointment-one',kind:'onsite',quantity:1,appointment:{purpose:'independent',region:'kigali',duration:1,date:'2027-01-15',startTime:'10:00',address:'Synthetic appointment address',participants:4,workload:'Synthetic workload',activities:['measurements']}};
const fields={'Full Name':'Synthetic Universal QA','Phone Number':'+250780000000','Email Address':'synthetic@example.invalid',Country:'Rwanda',Location:'Synthetic Kigali','Customer Message':'Synthetic private message; never send.'};
const body=(items=[garment,alteration,care,appointment])=>({universalQuotation:{version:1,items:clone(items)},fields:clone(fields),termsAccepted:acceptedTerms,botcheck:'',requestId:crypto.randomUUID()});
const request=(value,host=HOST,headers={})=>new Request(host+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:host,...headers},body:JSON.stringify(value)});
let calls=0,sent;
const provider=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');assert.equal(options.method,'POST');calls++;sent=JSON.parse(options.body);return new Response('{"success":true}');};
async function pass(value=body(),{host=HOST,context,now=NOW,transport=provider}={}){const response=await handleSelected(request(value,host),'synthetic-only-key',transport,now,context);assert.equal(response.status,200,await response.clone().text());return response.json();}
async function reject(value,status=400){const before=calls,response=await handleSelected(request(value),'synthetic-only-key',provider,NOW);assert.equal(response.status,status,await response.clone().text());assert.equal(calls,before,'Invalid input must not reach the provider.');assert.equal((await response.json()).success,false);}

const accepted=await pass();
assert.match(accepted.reference,/^MSQ-20261203-[0-9A-F-]{36}$/);assert.equal(sent['Request Reference'],accepted.reference);
assert.equal(sent.subject,'My Quotation Request - Mr Sewing');assert.equal(sent.Service,'Universal Service Quotation');assert.equal(sent.replyto,fields['Email Address']);
assert.equal(sent['Quotation Entry Count'],'4');assert.equal(sent.Quantity,'4');assert.equal(sent['Newly Manufactured Garments'],'1');
assert(sent['Quotation Selection Matrix'].includes(design.name));assert(sent['Quotation Selection Matrix'].includes('https://mrsewingfashion.com'+design.route));assert(sent['Quotation Selection Matrix'].includes(design.images[0].src));
assert(sent['Quotation Selection Matrix'].includes('Shortening; Seam & Stitch Repairs'));assert(sent['Quotation Selection Matrix'].includes('Special fabric and garment suitability assessment'));
assert(sent['Quotation Selection Matrix'].includes('no chargeable repairs authorized'));assert(sent['Quotation Selection Matrix'].includes('Synthetic appointment address'));assert(sent['Quotation Selection Matrix'].includes('Synthetic workload'));
for(const activity of catalogue.onsite.activities)assert(sent['Quotation Selection Matrix'].includes(activity.name));
assert.equal(accepted.quotation.knownSubtotal,100000);assert.equal(accepted.quotation.amount,null);assert.equal(accepted.quotation.status,'quotation-required');assert.equal(accepted.quotation.paymentEnabled,false);assert.equal(accepted.quotation.appointmentConfirmed,false);
assert.equal(sent['Terms Version'],effectiveTerms.id);assert.equal(sent['Terms Document SHA256'],effectiveTerms.sha256);assert(sent.Consent.includes('Privacy Policy'));
for(const privateValue of [fields['Full Name'],fields['Phone Number'],fields['Email Address'],fields['Customer Message'],appointment.appointment.address,appointment.appointment.workload])assert(!JSON.stringify(accepted).includes(privateValue),'Acknowledgement must not echo personal information.');
assert(!('access_key' in accepted));assert(!('paid' in accepted));

// All twelve approved base rates depend only on region and duration; tax remains unknown.
for(const region of ['kigali','outside'])for(let duration=1;duration<=6;duration++){
 const item=clone(appointment);item.appointment.region=region;item.appointment.duration=duration;item.appointment.participants=9999;
 const result=await pass(body([item]));assert.equal(result.quotation.knownSubtotal,catalogue.onsite.rates[region][duration-1]);assert.equal(result.quotation.amount,null);assert.equal(result.quotation.garmentQuantity,0);assert.equal(result.quotation.journey,'ordinary');
 assert.equal(sent.Quantity,'0');assert(sent['Quotation Selection Matrix'].includes('Participants: 9999'));assert(!sent['Quotation Selection Matrix'].includes('personnel surcharge'));assert(!sent['Quotation Selection Matrix'].includes('35,000'));
}
for(const purpose of ['independent','custom-tailoring','alterations','garment-care']){
 const item=clone(appointment);item.appointment.purpose=purpose;item.appointment.orderReference='Synthetic unverified order';
 const result=await pass(body([item]));assert.equal(result.quotation.knownSubtotal,0);assert.equal(result.quotation.amount,null);assert(result.quotation.unknowns.some(value=>value.includes('staff verification')));assert(sent['Quotation Selection Matrix'].includes('No complimentary'));
}
for(const item of [alteration,care]){
 const express=clone(item);express.options.priority='express';const before=calls,result=await pass(body([express]));
 assert.equal(calls,before+1);assert.equal(result.success,true);assert.match(result.reference,/^MSQ-/);assert.equal(result.quotation.amount,null);assert.equal(result.quotation.status,'quotation-required');assert.equal(result.quotation.paymentEnabled,false);assert(result.quotation.unknowns.some(value=>value.includes('prices require individual quotation')));
 assert(sent['Quotation Selection Matrix'].includes('Express requested for staff assessment'));assert(sent['Quotation Selection Matrix'].includes('No completion deadline or turnaround is guaranteed'));assert(!sent['Quotation Selection Matrix'].includes('Known item subtotal: 0 RWF'));
 assert(sent['Express Assessment Status'].includes('before acceptance or payment'));assert(sent['Express Assessment Status'].includes('confirm availability, final pricing and completion'));assert(sent['Estimated Payable Amount'].includes('unknown charge is not a zero charge'));assert(sent['Payment Status'].startsWith('Payment disabled'));
 await reject(body([{...express,price:0}]));await reject(body([{...express,options:{...express.options,finalPrice:0}}]));
 const knownMaterial=await pass(body([{...express,serviceFabric:{choice:'known',id:catalogue.fabrics[0].id}}]));assert.equal(knownMaterial.quotation.amount,null);assert(sent['Quotation Selection Matrix'].includes('information reference only; composition and treatment suitability require assessment'));
 const educational=catalogue.educationalFabrics.find(row=>!catalogue.fabrics.some(f=>f.id===row.id));assert(educational);const educationalMaterial=await pass(body([{...express,serviceFabric:{choice:'known',id:educational.id}}]));assert.equal(educationalMaterial.quotation.amount,null);assert(sent['Quotation Selection Matrix'].includes(educational.name+' ['+educational.id+'] — information reference only'));
 const unknownMaterial=await pass(body([{...express,serviceFabric:{choice:'unknown',description:'Synthetic private material description'}}]));assert(sent['Quotation Selection Matrix'].includes('Not Sure; material assessment requested'));assert(sent['Quotation Selection Matrix'].includes('Synthetic private material description'));assert(!JSON.stringify(unknownMaterial).includes('Synthetic private material description'));
 for(const serviceFabric of [{choice:'unknown',id:catalogue.fabrics[0].id},{choice:'known',id:'unapproved'},{choice:'unknown',description:'x'.repeat(501)},{choice:'unknown',price:0}])await reject(body([{...express,serviceFabric}]));
}
for(const item of [garment,alteration,care])await reject(body([{...clone(item),appointment:clone(appointment.appointment)}]));
await reject(body([{...clone(garment),serviceFabric:{choice:'unknown'}}]));await reject(body([{...clone(appointment),serviceFabric:{choice:'unknown'}}]));

// Every user price, benefit, final amount and unknown key is rejected, never trusted.
for(const patch of [{price:0},{unitPrice:1},{discount:100},{finalPrice:1},{freeEligibility:true},{paid:true},{files:[]},{attachments:[]},{staging:true},{serviceDetails:{}},{quotationDetails:{}},{fabricPreference:{}},{termsAccepted:false},{termsAccepted:'true'},{botcheck:'bot'},{botcheck:0},{requestId:''},{requestId:'00000000-0000-0000-0000-000000000000'}])await reject({...body(),...patch});
for(const patch of [{price:0},{discount:10},{eligible:true},{quantity:0},{quantity:1.2},{quantity:'1'},{quantity:10000},{designId:'constructor'},{designId:'REVIEW-PHASE-TWO-001'},{categoryId:'womens-shirts-blouses'},{requirements:'\u0000'},{options:{priority:'free'}},{options:{paid:true}},{fabric:{choice:'advice',id:'forged'}},{fabric:{choice:'select',id:'forged'}}]){const item={...clone(garment),...patch};await reject(body([item]));}
for(const patch of [{'Full Name':'Synthetic\nheader'},{'Phone Number':'123'},{'Email Address':'invalid'},{Country:''},{Location:'Synthetic\nheader'},{'Terms Version':'forged'},{Discount:'100%'},{'Calculated Price':'0'},{'Requested Completion Date':'2027-02-29','Requested Completion Time':'12:00'},{'Requested Completion Date':'2026-12-02','Requested Completion Time':'12:00'},{'Requested Completion Date':'2027-01-15'},{'Requested Completion Date':'2027-01-15','Requested Completion Time':'25:00'},{'Requested Completion Time Zone':'UTC'}])await reject({...body(),fields:{...fields,...patch}});
for(const patch of [{date:'2027-02-29'},{date:'2026-13-01'},{date:'not-a-date'},{startTime:'09:59'},{startTime:'16:00'},{startTime:'15:30',duration:1},{startTime:'11:00',duration:6},{address:''},{participants:0},{participants:1.5},{duration:7},{purpose:'free'},{region:'all'},{eligible:true},{paidPercent:70},{baseFee:0},{activities:['unsupported']},{activities:['measurements','measurements']}]){const item=clone(appointment);Object.assign(item.appointment,patch);await reject(body([item]));}
await reject(body([garment,{...garment}]));await reject(body([]));await reject(body(Array.from({length:51},(_,i)=>({...clone(garment),id:'g'+i}))));
const huge=body();huge.universalQuotation.items[0].requirements='x'.repeat(31000);await reject(huge,413);
const requested=body([garment]);Object.assign(requested.fields,{'Requested Completion Date':'2027-02-28','Requested Completion Time':'12:30','Requested Completion Time Zone':'Africa/Kigali (UTC+02:00)'});await pass(requested);assert(sent['Requested Completion Deadline'].includes('2027-02-28 12:30'));assert(sent['Deadline Status'].includes('Requested only'));
// Calendar validation and past checks use Kigali UTC+02, with current-minute
// appointment preference tolerance rather than an invented availability slot.
const pastAppointment=clone(appointment);pastAppointment.appointment.date='2026-12-03';await reject(body([pastAppointment]));
const sameMinute=body([appointment]);await pass(sameMinute,{now:Date.parse('2027-01-15T08:00:59Z')});
let pastResponse=await handleSelected(request(body([appointment])),'synthetic',provider,Date.parse('2027-01-15T08:01:00Z'));assert.equal(pastResponse.status,400);assert((await pastResponse.json()).error.includes('Kigali'));
await pass(body([appointment]),{now:Date.parse('2027-01-14T22:30:00Z')});
const previousKigaliDay=clone(appointment);previousKigaliDay.appointment.date='2027-01-14';previousKigaliDay.appointment.startTime='15:00';pastResponse=await handleSelected(request(body([previousKigaliDay])),'synthetic',provider,Date.parse('2027-01-14T22:30:00Z'));assert.equal(pastResponse.status,400);
const leapAppointment=clone(appointment);leapAppointment.appointment.date='2028-02-29';await pass(body([leapAppointment]));

// Group requests retain all garments and transient group information.
const grouped=body([{...clone(garment),quantity:6}]);await reject(grouped);
grouped.groupDetails={organisationName:'Synthetic personal group',organisationType:'individual-group',contactRole:'Synthetic organizer',measurementArrangements:'Discuss separate fittings',requestedCompletionDate:'2027-03-01',requirements:'Synthetic group requirements'};
const groupAck=await pass(grouped);assert.equal(groupAck.quotation.journey,'group');assert.equal(groupAck.quotation.garmentQuantity,6);assert.equal(sent.Quantity,'6');assert(sent['Group Requirements'].includes(grouped.groupDetails.organisationName));assert(!JSON.stringify(groupAck).includes(grouped.groupDetails.organisationName));
await reject({...grouped,requestId:crypto.randomUUID(),groupDetails:{...grouped.groupDetails,requestedCompletionDate:'2027-02-29'}});await reject({...grouped,requestId:crypto.randomUUID(),groupDetails:{...grouped.groupDetails,paid:true}});
await reject({...grouped,requestId:crypto.randomUUID(),groupDetails:{...grouped.groupDetails,requestedCompletionDate:'2026-12-02'}});
const smallGroup=body([{...clone(garment),options:{groupOrder:true}}]);smallGroup.groupDetails=grouped.groupDetails;assert.equal((await pass(smallGroup)).quotation.journey,'group');

// Test-only in-memory price fixture proves that suffixes and the production API
// never activate the staging experiment. No fixture amount is written to source.
// Current commercial approval holds automatic discounts; explicit synthetic
// bands retain the positive host-isolation checks without reviving that offer.
assert.deepEqual(catalogue.rules.quantityDiscounts, []);
const originalDiscountBands=catalogue.rules.quantityDiscounts;
const originalPrices=catalogue.rules.prices,fixtureFabric=catalogue.fabrics.find(row=>!row.suitableCategories.length||row.suitableCategories.includes(garment.categoryId)),originalEligibility=fixtureFabric.quantityDiscountEligible,originalMetadata=fixtureFabric.verifiedCommercialMetadata,originalDesignEligibility=design.quantityDiscountEligible;
try{
 catalogue.rules.quantityDiscounts=[{minimum:2,maximum:3,percent:5},{minimum:4,maximum:5,percent:10}];
 design.quantityDiscountEligible=true;fixtureFabric.quantityDiscountEligible=true;fixtureFabric.verifiedCommercialMetadata={approvalStatus:'approved',approvalReference:'synthetic-private-fixture-only',regularPlain:true,appearance:'plain-solid'};catalogue.rules.prices=[{kind:'garment',designId:design.id,fabricId:fixtureFabric.id,priority:'standard',patternId:'plain',unitPrice:100000,approvalStatus:'approved',approvalReference:'synthetic-private-fixture-only',quantityDiscountEligible:true}];
 const fixture=body([{...clone(garment),quantity:4,fabric:{choice:'select',id:fixtureFabric.id,patternId:'plain'}}]);
 assert.equal(prepareUniversalQuotation(fixture,{host:'127.0.0.1'}).quotation.discount,40000);
 assert.equal(prepareUniversalQuotation(fixture,{host:'some.mrsewing-staging.pages.dev'}).quotation.discount,0);
 assert.equal(prepareUniversalQuotation(fixture,{host:'review.mrsewing-staging.pages.dev',developmentContext:{stagingExperiment:true,protectedPreviewHostname:'review.mrsewing-staging.pages.dev'}}).quotation.discount,40000);
 for(const host of ['main.mrsewing-staging.pages.dev','mrsewing-staging.pages.dev','mrsewingfashion.com'])assert.equal(prepareUniversalQuotation(fixture,{host,developmentContext:{stagingExperiment:true,protectedPreviewHostname:host}}).quotation.discount,0);
}finally{catalogue.rules.quantityDiscounts=originalDiscountBands;catalogue.rules.prices=originalPrices;if(originalEligibility===undefined)delete fixtureFabric.quantityDiscountEligible;else fixtureFabric.quantityDiscountEligible=originalEligibility;if(originalMetadata===undefined)delete fixtureFabric.verifiedCommercialMetadata;else fixtureFabric.verifiedCommercialMetadata=originalMetadata;if(originalDesignEligibility===undefined)delete design.quantityDiscountEligible;else design.quantityDiscountEligible=originalDesignEligibility;}

// Reordered keys, trimming and defaults share a normalized request fingerprint.
const retry=body([garment]),beforeRetry=calls,first=await pass(retry);
const reordered={requestId:retry.requestId.toUpperCase(),botcheck:'',termsAccepted:acceptedTerms,fields:{...retry.fields,'Full Name':'  '+fields['Full Name']+'  '},universalQuotation:{items:retry.universalQuotation.items,version:1}};
assert.deepEqual(await pass(reordered),first);assert.equal(calls,beforeRetry+1);
const changed=clone(retry);changed.universalQuotation.items[0].requirements='Changed private requirements';await reject(changed,409);

// Parallel retries share exactly one notification and one reference.
let release,entered;const waiting=new Promise(resolve=>{entered=resolve;}),held=new Promise(resolve=>{release=resolve;});let concurrentCalls=0;
const slow=async()=>{concurrentCalls++;entered();await held;return new Response('{"success":true}');};
const concurrent=body([garment]),p1=pass(concurrent,{transport:slow}),p2=pass(clone(concurrent),{transport:slow});await waiting;
const concurrentChanged=clone(concurrent);concurrentChanged.universalQuotation.items[0].quantity=2;await reject(concurrentChanged,409);release();
const pair=await Promise.all([p1,p2]);assert.deepEqual(pair[0],pair[1]);assert.equal(concurrentCalls,1);

// Only a definite provider rejection permits an automatic retry. It retains the
// same token and business reference, including rejected concurrent submissions.
for(const providerStatus of [200,400,429]){
 let failureCalls=0,rejectedReference;
 const transport=async(_url,options)=>{failureCalls++;rejectedReference=JSON.parse(options.body)['Request Reference'];return new Response('{"success":false}',{status:providerStatus});};
 const failed=body([garment]),response=await handleSelected(request(failed),'synthetic-only-key',transport,NOW);assert.equal(response.status,502);const result=await response.json();assert.equal(result.success,false);assert.equal(result.code,'SUBMISSION_REJECTED');assert.equal(result.retryAllowed,true);assert.equal(result.operatorFollowUp,false);assert.equal(result.reference,rejectedReference);
 const changedFailed=clone(failed);changedFailed.fields.Country='Changed country';await reject(changedFailed,409);
 const retried=await pass(failed);assert.equal(retried.success,true);assert.equal(retried.reference,rejectedReference);assert.equal(sent['Request Reference'],rejectedReference);assert.equal(failureCalls,1);
}
// Lost acknowledgement, 5xx (even success:true), malformed/empty JSON, network
// interruption and timeout never masquerade as acceptance or trigger a resend.
for(const outcome of [()=>new Response('{"success":true}',{status:500}),()=>new Response('{"success":false}',{status:503}),()=>new Response('invalid JSON'),()=>new Response('{}'),()=>new Response('null'),()=>{throw Error('Synthetic failure');},()=>{throw new DOMException('Synthetic abort','AbortError');}]){
 let failureCalls=0,uncertainReference;
 const transport=async(_url,options)=>{failureCalls++;uncertainReference=JSON.parse(options.body)['Request Reference'];return outcome();};
 const failed=body([garment]),response=await handleSelected(request(failed),'synthetic-only-key',transport,NOW);assert.equal(response.status,502);const result=await response.json();assert.equal(result.success,false);assert.equal(result.code,'SUBMISSION_UNCERTAIN');assert.equal(result.retryAllowed,false);assert.equal(result.operatorFollowUp,true);assert.equal(result.reference,uncertainReference);assert(!('quotation' in result));
 const beforeUncertainRetry=calls;
 for(const now of [NOW,NOW+31*60*1000]){
  const retried=await handleSelected(request(failed),'synthetic-only-key',provider,now);assert.equal(retried.status,502);assert.deepEqual(await retried.json(),result);
 }
 assert.equal(calls,beforeUncertainRetry);assert.equal(failureCalls,1);
 for(const privateValue of Object.values(fields))assert(!JSON.stringify(result).includes(privateValue));
}
const expired=await pass(retry,{now:NOW+31*60*1000});assert.notEqual(expired.reference,first.reference);
let response=await handleSelected(request(body()),'',provider,NOW);assert.equal(response.status,503);
response=await handleSelected(request(body(),HOST,{Origin:'https://foreign.invalid'}),'synthetic',provider,NOW);assert.equal(response.status,403);
response=await handleSelected(request(body(),HOST,{'Content-Type':'text/plain'}),'synthetic',provider,NOW);assert.equal(response.status,415);
response=await handleSelected(new Request(HOST+'/api/selected-design-request'),'synthetic',provider,NOW);assert.equal(response.status,405);
response=await handleSelected(request(body(),'https://evil.invalid'),'synthetic',provider,NOW);assert.equal(response.status,403);

// Existing exact production CORS wrapper continues to apply to the extension.
const main='https://main.mrsewing-staging.pages.dev',origin='https://mrsewingfashion.com';
response=await publicIntake({request:request(body([appointment]),main,{Origin:origin})},req=>handleSelected(req,'synthetic',provider,NOW));assert.equal(response.status,200);assert.equal(response.headers.get('Access-Control-Allow-Origin'),origin);assert(sent['Quantity Estimate Context'].startsWith('Production'));

// Legacy service submissions preserve their exact response and provider subject.
const legacy={fields:{...fields,Service:'Clothing Alterations & Repairs'},serviceDetails:{version:1,service:'alterations',items:[{garment:'trousers',other:'',quantity:1,work:'Synthetic hem assessment',condition:'Synthetic condition',fitting:'assessment',care:[],repairs:''}],handover:{method:'discuss',address:''},priority:'standard',afterHours:false},termsAccepted:acceptedTerms,botcheck:''};
response=await handleSelected(request(legacy),'synthetic',provider,NOW);assert.equal(response.status,200);assert.deepEqual(await response.json(),{success:true});assert.equal(sent.subject,'Alterations & Repairs Quotation Request - Mr Sewing');
for(const service of['alterations','garment-care']){
 const legacyExpress=clone(legacy);legacyExpress.serviceDetails.priority='express';legacyExpress.serviceDetails.service=service;
 if(service==='garment-care'){
  legacyExpress.fields.Service='Garment Care & Cleaning';
  Object.assign(legacyExpress.serviceDetails.items[0],{work:'',fitting:'none',care:['assessment']});
 }
 response=await handleSelected(request(legacyExpress),'synthetic',provider,NOW);
 assert.equal(response.status,200);assert.deepEqual(await response.json(),{success:true},'Legacy compatibility retains the existing acknowledgement shape.');
 assert.equal(sent.subject,service==='alterations'?'Alterations & Repairs Quotation Request - Mr Sewing':'Garment Care Quotation Request - Mr Sewing');
 assert.equal(sent['Order Priority'],'Express Priority');assert.match(sent['Express Assessment Status'],/staff assessment only/);assert.match(sent['Express Assessment Status'],/before acceptance or payment/);assert.match(sent['Express Assessment Status'],/does not confirm a completion deadline/);
 for(const key of['Payable Amount','Payment Status','Confirmed Completion Date','Calculated Express Charge RWF'])assert(!Object.hasOwn(sent,key),'A legacy Express assessment cannot fabricate '+key);
}

// Pending work and accepted token memory both have hard limits. Admission failure
// never evicts an active or unexpired accepted token and sends no notification.
const inFlightAt=Date.parse('2028-05-01T12:00:00Z');let releaseBatch,allEntered,batchCalls=0;
const batchHeld=new Promise(resolve=>{releaseBatch=resolve;}),batchReady=new Promise(resolve=>{allEntered=resolve;});
const heldProvider=async()=>{if(++batchCalls===64)allEntered();await batchHeld;return new Response('{"success":true}');};
const pending=Array.from({length:64},()=>pass(body([garment]),{now:inFlightAt,transport:heldProvider}));await batchReady;
const beforeBusy=calls;response=await handleSelected(request(body([garment])),'synthetic',provider,inFlightAt);assert.equal(response.status,503);assert.equal(calls,beforeBusy);releaseBatch();const finished=await Promise.all(pending);assert.equal(new Set(finished.map(result=>result.reference)).size,64);assert.equal(batchCalls,64);
const cacheAt=Date.parse('2028-06-01T12:00:00Z'),cacheBodies=[];let cachedAck;
// Seven uncertain entries above remain protected for this isolate's lifetime.
for(let i=0;i<249;i++){const value=body([garment]);cacheBodies.push(value);const result=await pass(value,{now:cacheAt});if(i===0)cachedAck=result;}
const fullCalls=calls,overflow=body([garment]);response=await handleSelected(request(overflow),'synthetic',provider,cacheAt);assert.equal(response.status,503);assert.equal(calls,fullCalls);assert.deepEqual(await pass(cacheBodies[0],{now:cacheAt}),cachedAck);assert.equal(calls,fullCalls);
assert.equal((await pass(overflow,{now:cacheAt+31*60*1000})).success,true);

// An approved future service rate is independently reconstructed by intake;
// no client total, final price or payment eligibility is accepted.
const savedServiceRates=catalogue.rules.prices;
try {
  const item={...clone(alteration),categoryId:'shirt',quantity:2,serviceFabric:{choice:'known',id:catalogue.fabrics[0].id},options:{workCodes:['shortening','seams'],priority:'express'}};
  catalogue.rules.prices=[{kind:'alterations',categoryId:'shirt',fabricId:catalogue.fabrics[0].id,priority:'express',workCodes:['seams','shortening'],careCodes:[],calculation:'exact-work-set-per-garment',currency:'RWF',unitPrice:12000,approvalStatus:'approved',approvalReference:'synthetic-private-only'}];
  const rebuilt=prepareUniversalQuotation(body([item]),{host:'127.0.0.1'});
  assert.equal(rebuilt.quotation.knownSubtotal,24000);assert.equal(rebuilt.quotation.amount,null);assert.equal(rebuilt.quotation.discount,0);assert.equal(rebuilt.quotation.paymentEnabled,false);
} finally {catalogue.rules.prices=savedServiceRates;}

console.log('PASS universal existing-endpoint canonical mixed quotation, twelve On-site rates, separate appointments, manual linked eligibility/payment/tax, service fabric information, accepted Express Alterations/Care staff assessment with unknown pricing and no deadline guarantee, strict schema/price/contact/date/Terms/size/host/CORS checks, transient group details, exact staging gate, accepted-only acknowledgement, stable reference on definite retry, blocked ambiguous retry beyond TTL, private response, normalized concurrent/retry/TTL/bounded capacity idempotence and unchanged legacy compatibility; zero real submissions. Durable cross-isolate deduplication and provider inbox receipt are unverified.');
