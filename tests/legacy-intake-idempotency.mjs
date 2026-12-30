import {acceptedTerms} from './terms-fixture.mjs';
/* Existing intake guard extension: injected providers only; no real messages. */
import assert from 'node:assert/strict';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {references} from '../scripts/edge/request-data.mjs';

globalThis.fetch=async()=>{throw Error('Unmocked external transport is forbidden.');};
const HOST='https://legacy-test.mrsewing-staging.pages.dev';
const NOW=Date.parse('2026-12-12T12:00:00Z');
const clone=value=>JSON.parse(JSON.stringify(value));
const fields={'Full Name':'Synthetic Legacy Guard QA','Phone Number':'+250780000000','Email Address':'synthetic-guard@example.invalid',Location:'Synthetic Kigali','Customer Message':'Synthetic private requirements; do not send.'};
const service=(kind='alterations')=>({fields:{...fields,Service:kind==='alterations'?'Clothing Alterations & Repairs':'Garment Care & Cleaning'},serviceDetails:{version:1,service:kind,priority:'standard',afterHours:false,handover:{method:'discuss',address:''},items:[{garment:'shirt',other:'',quantity:1,work:kind==='alterations'?'Synthetic seam assessment':'',condition:'Synthetic private garment condition',fitting:kind==='alterations'?'assessment':'none',care:kind==='alterations'?[]:['pressing'],repairs:''}]},termsAccepted:acceptedTerms,botcheck:''});
const [design,reference]=Object.entries(references).find(([,row])=>row.audience==='men');
const tailoringFields={...fields,Country:'Rwanda',Service:'Custom Tailoring & Suits',Quantity:'1','Fabric Choice':'Help Me Choose Fabric','Requested Completion Date':'2027-02-15','Requested Completion Time':'14:00','Requested Completion Time Zone':'Africa/Kigali (UTC+02:00)'};
const selected=()=>({fields:{...tailoringFields,'Design Order Type':'Standard Order','Design Reference':design,'Selected Photograph URL':reference.images[0].url,'Delivery Location / Address':'Synthetic private delivery address'},termsAccepted:acceptedTerms,botcheck:''});
const arrangements={version:2,city:'Kigali',measurement:{method:'online'},delivery:{method:'collection',location:'workshop'}};
const special=()=>({fields:{...tailoringFields,'Design Order Type':'Special Order','Garment Type':'shirt','Design Description':'Synthetic plain shirt requirements','Additional Information':'Synthetic private design note'},quotationDetails:{...clone(arrangements),mode:'special'},termsAccepted:acceptedTerms,botcheck:''});
const direct=()=>({fields:{...tailoringFields,'Design Order Type':'Direct Suit Enquiry','Suit Audience':'men','Suit Type':'ordinary','Suit Style':'single-breasted','Design Assistance':'advice','Design Description':'','Additional Information':'Synthetic private suit note'},quotationDetails:{...clone(arrangements),mode:'direct-suit'},termsAccepted:acceptedTerms,botcheck:''});
const modes={alterations:()=>service(),care:()=>service('garment-care'),selected,special,direct};
const request=value=>new Request(HOST+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:HOST},body:JSON.stringify(value)});
const tokenized=make=>({...make(),requestId:crypto.randomUUID()});
let calls=0,sent;
const accepted=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');assert.equal(options.method,'POST');calls++;sent=JSON.parse(options.body);return new Response('{"success":true}');};
async function submit(body,{transport=accepted,now=NOW,key='synthetic-only'}={}){const r=await handleSelected(request(body),key,transport,now);return {status:r.status,body:await r.json()};}
function privateSafe(result){
 const encoded=JSON.stringify(result);
 for(const value of [...Object.values(fields),'Synthetic private garment condition','Synthetic private delivery address','Synthetic private design note','Synthetic private suit note'])if(value)assert(!encoded.includes(value),'Public acknowledgement must not echo private field values.');
 assert(!encoded.includes('synthetic-only'));assert(!('quotation' in result),'Legacy acknowledgements do not invent a quotation summary.');
}
const checks=[];
for(const [mode,make]of Object.entries(modes)){
 const body=tokenized(make),before=calls,first=await submit(body);
 assert.equal(first.status,200,JSON.stringify(first.body));assert.equal(first.body.success,true);assert.match(first.body.reference,/^MSQ-20261212-[0-9A-F-]{36}$/);assert.equal(sent['Request Reference'],first.body.reference);assert.equal(sent['Request Token'],body.requestId);assert.equal(calls,before+1);privateSafe(first.body);
 const retry={botcheck:'',termsAccepted:acceptedTerms,requestId:body.requestId.toUpperCase(),...clone(body),fields:{...body.fields,'Full Name':'  '+body.fields['Full Name']+'  '}};retry.requestId=body.requestId.toUpperCase();
 assert.deepEqual(await submit(retry),first);assert.equal(calls,before+1,'Equivalent retry must reuse its accepted acknowledgement.');
 const changed=clone(body);changed.fields['Full Name']='Synthetic changed private contact';const conflict=await submit(changed);assert.equal(conflict.status,409);assert.equal(conflict.body.code,'REQUEST_REFERENCE_CONFLICT');assert.equal(conflict.body.retryAllowed,false);assert.equal(conflict.body.operatorFollowUp,true);assert.equal(conflict.body.reference,first.body.reference);assert.equal(calls,before+1);privateSafe(conflict.body);
 checks.push(mode+': accepted/token normalization/private acknowledgement/body conflict');

 // Old clients may omit the token and keep the exact established success body.
 const compatibility=await submit(make());assert.equal(compatibility.status,200);assert.deepEqual(compatibility.body,{success:true});
 checks.push(mode+': optional-token success compatibility');

 const concurrent=tokenized(make);let entered,release,concurrentCalls=0;
 const started=new Promise(resolve=>{entered=resolve;}),held=new Promise(resolve=>{release=resolve;});
 const slow=async()=>{concurrentCalls++;entered();await held;return new Response('{"success":true}');};
 const p1=submit(concurrent,{transport:slow}),p2=submit(clone(concurrent),{transport:slow});await started;
 const modified=clone(concurrent);modified.fields['Full Name']='Synthetic concurrent conflict';assert.equal((await submit(modified)).status,409);
 release();const pair=await Promise.all([p1,p2]);assert.deepEqual(pair[0],pair[1]);assert.equal(pair[0].status,200);assert.equal(concurrentCalls,1);
 checks.push(mode+': concurrent duplicate shares one provider call');

 for(const providerStatus of [200,400,429]){
  const rejectedBody=tokenized(make);let rejectedReference,rejectionCalls=0;
  const reject=async(_url,options)=>{rejectionCalls++;rejectedReference=JSON.parse(options.body)['Request Reference'];return new Response('{"success":false}',{status:providerStatus});};
  const rejection=await submit(rejectedBody,{transport:reject});assert.equal(rejection.status,502);assert.equal(rejection.body.code,'SUBMISSION_REJECTED');assert.equal(rejection.body.retryAllowed,true);assert.equal(rejection.body.operatorFollowUp,false);assert.equal(rejection.body.reference,rejectedReference);privateSafe(rejection.body);
  const different=clone(rejectedBody);different.fields['Full Name']='Synthetic reject conflict';assert.equal((await submit(different)).status,409);
  const retryResult=await submit(rejectedBody);assert.equal(retryResult.status,200);assert.equal(retryResult.body.reference,rejectedReference);assert.equal(sent['Request Reference'],rejectedReference);assert.equal(rejectionCalls,1);
 }
 checks.push(mode+': definite rejection retry preserves token/reference');

 const outcomes=[
  ['5xx-success',()=>new Response('{"success":true}',{status:500})],
  ['5xx-reject',()=>new Response('{"success":false}',{status:503})],
  ['invalid-json',()=>new Response('invalid JSON')],
  ['missing-ack',()=>new Response('{}')],
  ['null-ack',()=>new Response('null')],
  ['string-ack',()=>new Response('{"success":"true"}')],
  ['4xx-success',()=>new Response('{"success":true}',{status:400})],
  ['network',()=>{throw Error('Synthetic lost acknowledgement');}],
  ['abort',()=>{throw new DOMException('Synthetic abort','AbortError');}]
 ];
 for(const [label,outcome]of outcomes){
  const uncertainBody=tokenized(make);let uncertainCalls=0,uncertainReference;
  const transport=async(_url,options)=>{uncertainCalls++;uncertainReference=JSON.parse(options.body)['Request Reference'];return outcome();};
  const failure=await submit(uncertainBody,{transport});assert.equal(failure.status,502,label);assert.equal(failure.body.code,'SUBMISSION_UNCERTAIN');assert.equal(failure.body.retryAllowed,false);assert.equal(failure.body.operatorFollowUp,true);assert.equal(failure.body.reference,uncertainReference);privateSafe(failure.body);
  const beforeRetry=calls;
  for(const now of [NOW,NOW+31*60*1000])assert.deepEqual(await submit(uncertainBody,{now}),failure,label+' must not resend after ordinary TTL.');
  assert.equal(calls,beforeRetry);assert.equal(uncertainCalls,1);
 }
 checks.push(mode+': network/abort/5xx/bad acknowledgement never resend, including beyond TTL');

 for(const requestId of ['',null,1,'00000000-0000-0000-0000-000000000000','123e4567-e89b-12d3-a456-426614174000',' '+crypto.randomUUID()]){
  const beforeInvalid=calls,result=await submit({...make(),requestId});assert.equal(result.status,400);assert.equal(result.body.code,'SUBMISSION_NOT_SENT');assert.equal(result.body.retryAllowed,true);assert.equal(result.body.operatorFollowUp,false);assert.equal(calls,beforeInvalid);
 }
 const invalidBody=tokenized(make);invalidBody.termsAccepted=false;const beforeInvalid=calls,invalid=await submit(invalidBody);assert.equal(invalid.status,400);assert.equal(invalid.body.code,'SUBMISSION_NOT_SENT');assert.equal(calls,beforeInvalid);
 const missingConfig=await submit(tokenized(make),{key:''});assert.equal(missingConfig.status,503);assert.equal(missingConfig.body.code,'SUBMISSION_NOT_SENT');assert.equal(missingConfig.body.retryAllowed,true);assert.equal(calls,beforeInvalid);
 checks.push(mode+': invalid token, Terms and missing configuration never send');
}
console.log(JSON.stringify({status:'PASS',checks,realProviderCalls:0,realEmails:0,limitation:'Retry maps remain bounded to one live isolate; optional untokenized clients retain their legacy contract.'},null,2));
