import {acceptedTerms} from './terms-fixture.mjs';
/* Actual controller branches and API with inert controls and injected transport only. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {serviceRequestFields} from '../functions/_lib/service-details.js';

globalThis.fetch=async()=>{throw Error('Unmocked external transport is forbidden.');};
const HOST='http://localhost',NOW=Date.parse('2026-12-12T12:00:00Z');
const source=readFileSync(new URL('../_templates/customer-site.js',import.meta.url),'utf8');
const guardSource=readFileSync(new URL('../_templates/enquiry-submission-guard.js',import.meta.url),'utf8');
const clone=value=>JSON.parse(JSON.stringify(value));
const size=value=>new TextEncoder().encode(JSON.stringify(value)).length;
function section(start,end){
 const from=source.indexOf(start),to=source.indexOf(end,from+start.length);
 assert(from>=0&&to>from,'The maintained controller section must be available: '+start);
 return source.slice(from,to);
}
const validationSource=section('window.MrRequestValidation=','/* One adaptive garment');
const validSource=section('function valid(){if(!directSuit',"for(const e of form.querySelectorAll('input,textarea'))");
const bodySource=section('function usesEmailIntake(){','function startReview(){');
const submitSource=section("form.addEventListener('submit',async e=>",'\n});\n});')+'\n});';
const checks=[];

function fixture(service,bytes){
 const care=service==='garment-care';
 const body={fields:{'Full Name':'Synthetic boundary customer','Phone Number':'+250780000000','Email Address':'',Location:'Kigali, Rwanda',Service:care?'Garment Care & Cleaning':'Clothing Alterations & Repairs','Customer Message':''},serviceDetails:{version:1,service,priority:'standard',afterHours:false,handover:{method:'discuss',address:''},items:Array.from({length:20},()=>({garment:'shirt',other:'',quantity:1,work:care?'':'Assess seam',condition:'é'.repeat(600),fitting:care?'none':'assessment',care:care?['pressing']:[],repairs:''}))},termsAccepted:acceptedTerms,botcheck:''};
 // Reach the exact wire boundary without exceeding any existing field limit.
 let remaining=bytes-size({...body,requestId:'123e4567-e89b-42d3-a456-426614174000'});
 assert(remaining>=0);
 for(const item of body.serviceDetails.items){const count=Math.min(remaining,1000-item.condition.length);item.condition+='a'.repeat(count);remaining-=count;}
 assert.equal(remaining,0);
 assert.equal(body.serviceDetails.items.length,20);
 assert(body.serviceDetails.items.every(item=>item.condition.length<=1000&&item.work.length<=1000));
 assert.doesNotThrow(()=>serviceRequestFields(body),'The boundary must be reachable by an otherwise valid legacy service request.');
 return body;
}

function controller(body){
 let apiCalls=0,providerCalls=0,acceptedEvents=0,accept=false,submit,lastWire,lastProvider;
 const writes=[],records=new Map(),controls={};
 const control=(value='')=>({value,disabled:false,validationMessage:'',setCustomValidity(message){this.validationMessage=message;}});
 for(const [id,key]of Object.entries({requestName:'Full Name',requestPhone:'Phone Number',requestEmail:'Email Address',requestLocation:'Location',requestMessage:'Customer Message'}))controls[id]=control(body.fields[key]);
 controls.requestConsent={checked:true};
 const form={hidden:true,elements:{botcheck:{value:''}},querySelector:selector=>controls[selector.slice(1)],reportValidity:()=>controls.requestConsent.checked&&Object.values(controls).every(input=>!input.validationMessage),addEventListener(type,callback){assert.equal(type,'submit');submit=callback;}};
 const status={textContent:'',scrollIntoView(){}},success={hidden:true,append(){},focus(){}};
 const context={window:{},crypto:webcrypto,Uint8Array,TextEncoder,AbortController,setTimeout,clearTimeout,
  sessionStorage:{getItem:key=>records.get(key)||null,setItem(key,value){writes.push([key,value]);records.set(key,value);},removeItem(key){writes.push([key,null]);records.delete(key);}},
  document:{createElement:()=>({textContent:''})},location:{origin:HOST,pathname:'/request/'+body.serviceDetails.service+'/'},
  $:id=>controls[id],directSuit:false,selectedSuit:()=>false,customQuotation:()=>false,kind:'quotation',general:false,choices:{},
  service:{value:body.serviceDetails.service},order:{value:'standard'},fabricSelection:null,status,form,success,review:{hidden:false},
  send:{disabled:false},edit:{disabled:false},serviceWhatsAppButton:null,pending:false,submitted:false,fingerprint:JSON.stringify(body.fields),
  payload:()=>clone(body.fields),startReview(){throw Error('A reviewed unchanged fixture must not restart review.');},
  serviceQuotation:{valid:()=>true,fields:fields=>fields,details:()=>clone(body.serviceDetails)},
  fetch:async(url,options)=>{
   assert.equal(url,'/api/selected-design-request');apiCalls++;lastWire=JSON.parse(options.body);
   return handleSelected(new Request(HOST+url,{method:options.method,headers:{...options.headers,Origin:HOST},body:options.body}),'synthetic-only',async(providerURL,providerOptions)=>{
    assert.equal(providerURL,'https://api.web3forms.com/submit');providerCalls++;lastProvider=JSON.parse(providerOptions.body);
    return new Response(JSON.stringify({success:accept}));
   },NOW);
  }
 };
 vm.createContext(context);
 vm.runInContext(validationSource+'\n'+guardSource,context);
 context.enquirySubmission=context.window.MrEnquirySubmission('synthetic-boundary-pending');
 context.window.MrEnquiryMeasurement={providerAccepted(){acceptedEvents++;},support(){}};
 vm.runInContext(validSource+'\n'+bodySource+'\n'+submitSource,context,{filename:'maintained-customer-site-branches.js'});
 return{context,controls,records,writes,status,success,guard:context.enquirySubmission,
  valid:()=>context.valid(),wire:()=>context.enquirySubmission.body(context.submissionBody()),
  submit:()=>submit({preventDefault(){}}),accept(){accept=true;},
  get counts(){return{apiCalls,providerCalls,acceptedEvents};},get lastWire(){return lastWire;},get lastProvider(){return lastProvider;}};
}

for(const service of ['alterations','garment-care']){
 for(const bytes of [30000,30001]){
  const body=fixture(service,bytes),before=clone(body),client=controller(body),wire=client.wire();
  assert.equal(size(wire),bytes);assert.equal(size(wire)-size(body),51,'The actual UUID envelope adds 51 bytes.');
  assert(JSON.stringify(wire).length<bytes,'UTF-8 bytes must account for multibyte conditions.');
  assert.equal(client.valid(),bytes===30000,service+' client validation at '+bytes+' actual UTF-8 bytes');
  assert.equal(client.writes.length,0,'Validation may prepare a UUID in memory but must not mark or store an attempt.');
  assert.equal(client.guard.locked,false);assert.deepEqual(body,before);
  if(bytes===30001){
   assert.match(client.status.textContent,/too long/);
   await client.submit();assert.deepEqual(client.counts,{apiCalls:0,providerCalls:0,acceptedEvents:0});assert.equal(client.writes.length,0);assert.equal(client.guard.locked,false);
   let calls=0;const response=await handleSelected(new Request(HOST+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:HOST},body:JSON.stringify(wire)}),'synthetic-only',async()=>{calls++;throw Error('An oversized request must never reach the provider.');},NOW);
   assert.equal(response.status,413);assert.equal((await response.json()).code,'SUBMISSION_NOT_SENT');assert.equal(calls,0);
   checks.push({service,bytes,untokenizedBytes:size(body),client:'blocked before transport or storage',server:413});
  }else{
   await client.submit();assert.deepEqual(client.counts,{apiCalls:1,providerCalls:1,acceptedEvents:0});assert.equal(size(client.lastWire),30000);assert.equal(client.lastWire.requestId,wire.requestId);assert.equal(client.guard.locked,false,'A definite rejection permits a retry.');assert.equal(client.records.size,0);assert.equal(client.success.hidden,true);
   const reference=client.lastProvider['Request Reference'];client.accept();await client.submit();
   assert.deepEqual(client.counts,{apiCalls:2,providerCalls:2,acceptedEvents:1});assert.equal(client.lastWire.requestId,wire.requestId,'An unchanged 30000-byte retry keeps the validation UUID.');assert.equal(client.lastProvider['Request Reference'],reference);assert.equal(client.success.hidden,false);assert.equal(client.records.size,0);
   assert(client.writes.every(([,value])=>value===null||Object.keys(JSON.parse(value)).join(',')==='requestId'),'Pending storage remains token-only.');
   checks.push({service,bytes,untokenizedBytes:size(body),client:'review and same-token retry',server:200});
  }
 }
 const terms=controller(fixture(service,30000));terms.controls.requestConsent.checked=false;
 assert.equal(terms.valid(),false);assert.equal(terms.writes.length,0);await terms.submit();assert.deepEqual(terms.counts,{apiCalls:0,providerCalls:0,acceptedEvents:0});assert.equal(terms.writes.length,0);
 checks.push({service,terms:'unaccepted Terms block transport and pending storage'});
}
console.log(JSON.stringify({status:'PASS',checks,scope:'Maintained valid()/submissionBody()/submit callback and guard in Node VM with inert controls; actual API handler with injected provider',realProviderCalls:0,realEmails:0,limitation:'No browser rendering, hosted endpoint or real provider receipt is claimed.'},null,2));
