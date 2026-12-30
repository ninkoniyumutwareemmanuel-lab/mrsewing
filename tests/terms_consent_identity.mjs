import {acceptedTerms} from './terms-fixture.mjs';
/* Isolated existing-handler checks: no real provider, records or ad events. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {effectiveTerms} from '../functions/_lib/terms-consent-data.js';
import {references} from '../scripts/edge/request-data.mjs';

globalThis.fetch=async()=>{throw Error('Unmocked external transport is forbidden');};
const host='https://forms.mrsewing-staging.pages.dev';
const hash=createHash('sha256').update(fs.readFileSync('terms-and-conditions/current/index.html')).digest('hex');
const registry=JSON.parse(fs.readFileSync('_data/policy-documents.json')).documents['terms-and-conditions'];
assert.equal(registry.currentVersion,null);
assert.equal(effectiveTerms.id,'general-2026-12-30-timing-quantity-r1');
assert.equal(effectiveTerms.kind,'owner-approved-revised-html');
assert.equal(effectiveTerms.route,'/terms-and-conditions/current/');
assert.equal(effectiveTerms.sha256,hash);
assert.notEqual(effectiveTerms.id,registry.receivedVersions.at(-1).version);

const contact={'Full Name':'Synthetic Terms QA','Phone Number':'+250780000000',
 'Email Address':'qa@example.invalid',Location:'Kigali, Rwanda','Customer Message':'Synthetic isolated test; do not send'};
const garment={garment:'trousers',other:'',quantity:1,work:'Assess the hem',condition:'Existing garment',fitting:'assessment',care:[],repairs:''};
const serviceDetails={version:1,service:'alterations',items:[garment],handover:{method:'discuss',address:''},priority:'standard',afterHours:false};
const bodies={
 alterations:{fields:{...contact,Service:'Clothing Alterations & Repairs'},serviceDetails,termsAccepted:acceptedTerms,botcheck:''},
 'garment-care':{fields:{...contact,Service:'Garment Care & Cleaning'},serviceDetails:{...serviceDetails,service:'garment-care',items:[{...garment,work:'',fitting:'none',care:['assessment']}]},termsAccepted:acceptedTerms,botcheck:''},
 selected:{fields:{...contact,Service:'Custom Tailoring & Suits',Quantity:'1','Country':'Rwanda',
  'Delivery Location / Address':'Synthetic delivery assessment','Requested Completion Date':'2027-01-15',
  'Requested Completion Time':'12:00','Design Order Type':'Standard Order','Design Reference':'MS-149',
  'Selected Photograph URL':references['MS-149'].images[0].url,'Fabric Choice':'Help Me Choose Fabric'},termsAccepted:acceptedTerms,botcheck:''},
};
const clone=value=>JSON.parse(JSON.stringify(value));
const results=[];
for(const[mode,base]of Object.entries(bodies)){
 for(const spoofed of [false,true]){
  const body=clone(base);
  if(spoofed)Object.assign(body.fields,{'Terms Version':'1.2','Terms Document Type':'effective-pdf','Terms Document Route':'/review-only.pdf','Terms Document SHA256':'forged'});
  let calls=0,payload;
  const provider=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');calls++;payload=JSON.parse(options.body);return new Response('{"success":true}');};
  const request=new Request(host+'/api/selected-design-request',{method:'POST',headers:{Origin:host,'Content-Type':'application/json'},body:JSON.stringify(body)});
  const response=await handleSelected(request,'synthetic-only',provider);
  if(spoofed){assert.equal(response.status,400);assert.equal(calls,0);results.push({mode,check:'Contradictory client identity rejected before transport',status:'PASS'});continue;}
  assert.equal(response.status,200,await response.clone().text());assert.equal(calls,1);
  assert.equal(payload['Terms Version'],effectiveTerms.id);
  assert.equal(payload['Terms Document Type'],effectiveTerms.kind);
  assert.equal(payload['Terms Document Route'],effectiveTerms.immutableRoute);
  assert.equal(payload['Terms Document SHA256'],hash);
  assert(!JSON.stringify(payload).includes('review-only.pdf'));
  results.push({mode,check:spoofed?'Client-supplied version discarded':'Server-owned current HTML identity',status:'PASS'});
 }
 for(const mutation of [{termsAccepted:false},{termsAccepted:'true'},{botcheck:'synthetic-bot'}]){
  let calls=0;
  const request=new Request(host+'/api/selected-design-request',{method:'POST',headers:{Origin:host,'Content-Type':'application/json'},body:JSON.stringify({...clone(base),...mutation})});
  const response=await handleSelected(request,'synthetic-only',async()=>{calls++;throw Error('Invalid request reached provider');});
  assert.equal(response.status,400);assert.equal(calls,0);
  results.push({mode,check:Object.keys(mutation)[0]+' rejection before provider',status:'PASS'});
 }
 let calls=0;
 const request=new Request(host+'/api/selected-design-request',{method:'POST',headers:{Origin:host,'Content-Type':'application/json'},body:JSON.stringify(base)});
 const response=await handleSelected(request,'synthetic-only',async()=>{calls++;return new Response('{"success":false}');});
 assert.equal(response.status,502);assert.equal(calls,1);assert.equal((await response.json()).success,false);
 results.push({mode,check:'Failed provider response remains failure',status:'PASS'});
}
const report={status:'PASS',layer:'Existing handlers with injected provider only',realEnquiries:false,realAdvertisingEvents:false,
 actualProviderReceipt:'NOT TESTED',effectiveDocument:effectiveTerms,reviewPdfEffective:false,checks:results.length,results};
if(process.env.TERMS_QA_EVIDENCE){const output=path.resolve(process.env.TERMS_QA_EVIDENCE);fs.mkdirSync(path.dirname(output),{recursive:true});fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n');}
console.log('PASS: '+results.length+' isolated Terms identity, explicit acceptance, forgery and provider-failure checks; no PDF activation or real enquiry.');
