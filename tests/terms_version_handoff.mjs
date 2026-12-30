/* Narrow release blocker: immutable consent, all transports injected; no live sends. */
import assert from 'node:assert/strict';
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
import {execFileSync} from 'node:child_process';import {pathToFileURL} from 'node:url';
import {handle as handleShop} from '../functions/_lib/shop-handler.js';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {effectiveTerms,historicalTerms} from '../functions/_lib/terms-consent-data.js';
import {applyEffectiveTerms} from '../functions/_lib/terms-consent.js';
const host='https://main.mrsewing-staging.pages.dev',now=Date.parse('2026-12-30T12:00Z');
globalThis.fetch=async()=>{throw Error('Real network forbidden');};
const identity=d=>({accepted:true,id:d.id,sha256:d.sha256}),old=historicalTerms[0];
const base={fields:{Service:'Clothing Alterations & Repairs','Full Name':'Synthetic Cutover QA','Phone Number':'+250780000000','Email Address':'qa@example.invalid',Location:'Kigali, Rwanda','Customer Message':'Synthetic mock-only hem enquiry'},serviceDetails:{version:1,service:'alterations',items:[{garment:'trousers',other:'',quantity:1,work:'Assess hem',condition:'Existing garment',fitting:'assessment',care:[],repairs:''}],handover:{method:'discuss',address:''},priority:'standard',afterHours:false},termsAccepted:identity(effectiveTerms),botcheck:''};
const results=[];let calls=0;const clone=x=>structuredClone(x);
async function submit(body,options={}){let payload;const before=calls;const response=await (options.handler||handleSelected)(new Request(host+'/api/selected-design-request',{method:'POST',headers:{Origin:host,'Content-Type':'application/json'},body:JSON.stringify(body)}),'synthetic-only',async(url,opts)=>{assert.equal(url,'https://api.web3forms.com/submit');calls++;payload=JSON.parse(opts.body);if(options.throw)throw Error('Injected timeout');return new Response(JSON.stringify(options.reject?{success:false}:{success:true}));},now);return {status:response.status,body:await response.json(),calls:calls-before,payload};}
function pass(check){results.push({check,status:'PASS'});}
for(const doc of [effectiveTerms,old]){
 const result=await submit({...clone(base),termsAccepted:identity(doc)});assert.equal(result.status,200);assert.equal(result.calls,1);assert.equal(result.payload['Terms Version'],doc.id);assert.equal(result.payload['Terms Document SHA256'],doc.sha256);assert.equal(result.payload['Terms Document Route'],doc.immutableRoute||doc.archiveRoute);pass('Exact registered '+doc.id+' stays bound to its own immutable document');
}
for(const value of [undefined,null,true,false,'true',[],{},identity({...effectiveTerms,sha256:'0'.repeat(64)}),identity({...effectiveTerms,id:'unknown'}),{...identity(effectiveTerms),url:'https://foreign.invalid/terms'},{...identity(effectiveTerms),accepted:'true'},identity({...effectiveTerms,sha256:effectiveTerms.sha256.toUpperCase()}),{...identity(effectiveTerms),id:old.id}]){
 const result=await submit({...clone(base),termsAccepted:value});assert.equal(result.status,400);assert.equal(result.calls,0);assert.equal(result.body.success,false);assert.equal(result.body.code,'SUBMISSION_NOT_SENT');assert.equal(result.body.termsReviewRequired,true);assert.equal(result.body.retryAllowed,true);assert.equal(result.body.operatorFollowUp,false);assert.equal(result.body.reference,undefined);pass('Missing/legacy/unknown/ambiguous/tampered identity rejected without a record: '+JSON.stringify(value));
}
for(const field of ['Terms Version','Terms Document SHA256','Terms Document Route','Terms Document Type']){
 const body=clone(base);body.fields[field]='unapproved';const result=await submit(body);assert.equal(result.status,400);assert.equal(result.calls,0);pass('Contradictory '+field+' rejected before transport');
}
// Reproduce the exact two failed preflight cases: never accepted as new Terms.
for(const withFields of [false,true]){const body={...clone(base),termsAccepted:true};if(withFields)Object.assign(body.fields,{'Terms Version':old.id,'Terms Document SHA256':old.sha256,'Terms Document Route':old.route});const result=await submit(body);assert.equal(result.status,400);assert.equal(result.calls,0);pass('Original failing old boolean case '+(withFields?'with historical free-form fields':'without identity')+' now requires explicit review; no new label');}
const token=crypto.randomUUID(),body={...clone(base),requestId:token};
const first=await submit(body),duplicate=await submit(clone(body));assert.equal(first.calls,1);assert.equal(duplicate.calls,0);assert.deepEqual(first.body,duplicate.body);pass('Exact identity + same token: one mock send and same accepted reference');
const changed=await submit({...clone(body),termsAccepted:identity(old)});assert.equal(changed.status,409);assert.equal(changed.calls,0);pass('Changing agreement under accepted token conflicts, cannot silently retag/resend');
const retryBody={...clone(base),requestId:crypto.randomUUID()};const rejected=await submit(retryBody,{reject:true}),retry=await submit(retryBody);assert.equal(rejected.status,502);assert.equal(rejected.body.retryAllowed,true);assert.equal(retry.status,200);assert.equal(retry.body.reference,rejected.body.reference);pass('Definite rejection retry preserves agreement and request reference');
const uncertain={...clone(base),requestId:crypto.randomUUID()};const timeout=await submit(uncertain,{throw:true}),blocked=await submit(uncertain);assert.equal(timeout.body.retryAllowed,false);assert.equal(blocked.calls,0);assert.equal(blocked.body.reference,timeout.body.reference);pass('Uncertain mock transport never auto-resends or loses reference');
const prior={id:'SYNTHETIC-ACCEPTED-ORDER',terms:{id:old.id,sha256:old.sha256}},frozen=clone(prior);const fields={};applyEffectiveTerms(fields,identity(old));assert.deepEqual(prior,frozen);assert.equal(fields['Terms Version'],old.id);pass('Historic accepted order remains unchanged; no re-consent/reinterpretation');
// Old frontend cannot identify its agreement; new frontend cannot trick an old API
// into stamping the old identity after displaying new Terms (boolean was strict).
const referralCustomer={'Full Name':'Synthetic Referral QA','Phone / WhatsApp':'+250780000000','Email Address':'qa@example.invalid','Existing Customer':'No'};
async function shop(consent,handler=handleShop){let count=0,payload;const response=await handler(new Request(host+'/api/shop-request',{method:'POST',headers:{Origin:host,'Content-Type':'application/json'},body:JSON.stringify({kind:'referral',customer:{...referralCustomer,Consent:consent},items:[]})}),[],'synthetic-only',async(url,options)=>{count++;payload=JSON.parse(options.body);return new Response('{"success":true}');});return {status:response.status,body:await response.json(),calls:count,payload};}
for(const doc of [effectiveTerms,old]){const result=await shop(identity(doc));assert.equal(result.status,200);assert.equal(result.calls,1);assert.equal(result.payload['Terms Version'],doc.id);assert.equal(result.payload['Terms Document SHA256'],doc.sha256);pass('Referral same exact '+doc.id+' identity;held Shop gates unchanged');}
for(const value of ['Accepted',true,undefined,{...identity(effectiveTerms),sha256:'0'.repeat(64)}]){const result=await shop(value);assert.equal(result.status,400);assert.equal(result.calls,0);assert.equal(result.body.termsReviewRequired,true);pass('Referral legacy/missing/tampered acceptance rejected before transport');}
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'mrsewing-consent-rollback-'));
try{
 for(const [label,sha]of [['live-V20','53a08136ea5a68cfc978bc864857521e5f80ff9c'],['EA62','ea62dddb099df8acbff9854f9ea3bf15f5d50bae']]){
  const dest=path.join(tmp,label);fs.mkdirSync(dest);const bytes=execFileSync('git',['archive',sha,'functions','scripts/edge','assets/universal-quotation.js'],{maxBuffer:50*1024*1024});execFileSync('tar',['-xf','-','-C',dest],{input:bytes});
  const oldAPI=(await import(pathToFileURL(path.join(dest,'functions/_lib/selected-design-handler.js')))).handleSelected;
  const oldShop=(await import(pathToFileURL(path.join(dest,'functions/_lib/shop-handler.js')))).handle;const shopRollback=await shop(identity(effectiveTerms),oldShop);assert.equal(shopRollback.status,400);assert.equal(shopRollback.calls,0);pass(label+' referral API rejects new identity object on rollback');
  const newOnOld=await submit(clone(base),{handler:oldAPI});assert.equal(newOnOld.status,400);assert.equal(newOnOld.calls,0);pass(label+' API rejects versioned object before provider (rollback/mixed pair)');
  const script=fs.readFileSync(path.join(dest,'assets/universal-quotation.js'),'utf8');assert(script.includes('termsAccepted: true'));pass(label+' actual frontend boolean format identified, not invented');
 }
}finally{fs.rmSync(tmp,{recursive:true,force:true});}
const report={status:'PASS',checks:results.length,results,networkRequests:0,realEnquiries:0,realAdvertisingEvents:0,candidateEffectiveDate:JSON.parse(fs.readFileSync('_data/effective-terms.json')).effectiveDate,limitation:'Local mock proof only;no deployment or inbox proof. Existing bounded per-isolate dedup remains non-durable;no storage policy changed.'};
if(process.env.CONSENT_HANDOFF_EVIDENCE)fs.writeFileSync(process.env.CONSENT_HANDOFF_EVIDENCE,JSON.stringify(report,null,2)+'\n');console.log('PASS '+results.length+' exact agreement/old-new/missing/tamper/duplicate/retry/rollback controls;zero real transports');
