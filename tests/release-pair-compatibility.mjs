/* Same existing API, staged frontend modes and recorded Main control. No network. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {publicIntake} from '../functions/_lib/public-api-cors.js';
import {references} from '../scripts/edge/request-data.mjs';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const MAIN='d69023f5d6b1aa240696dbf98cb82517b0bc3964';
const HOST='https://main.mrsewing-staging.pages.dev',NOW=Date.parse('2026-11-30T10:00:00Z');
globalThis.fetch=async()=>{throw Error('Unmocked network forbidden in release compatibility test');};
const [design,reference]=Object.entries(references).find(([,r])=>r.audience==='men');
const fields={Service:'Custom Tailoring & Suits','Design Order Type':'Standard Order','Design Reference':design,'Selected Photograph URL':reference.images[0].url,Quantity:'1','Fabric Choice':'Help Me Choose Fabric','Full Name':'Synthetic release compatibility','Phone Number':'+250780000000','Email Address':'qa@example.invalid',Country:'Rwanda','Requested Completion Date':'2026-12-15','Requested Completion Time':'14:00','Additional Information':'Synthetic fixture only'};
const details={version:2,mode:'suit',city:'Kigali',measurement:{method:'online'},delivery:{method:'collection',location:'workshop'}};
const selected={fields,selections:[{design,photo:reference.images[0].url,quantity:1}],fabricPreference:{choice:'advice'},quotationDetails:details,termsAccepted:true,botcheck:''};
const bodies={
 'selected-suit':selected,
 special:{fields:{...fields,'Design Order Type':'Special Order','Design Reference':'','Selected Photograph URL':'','Garment Type':'shirt','Design Description':'A plain shirt for synthetic compatibility review'},fabricPreference:{choice:'advice'},quotationDetails:{...details,mode:'special'},termsAccepted:true,botcheck:''},
 'direct-suit':{fields:{...fields,'Design Order Type':'Direct Suit Enquiry','Design Reference':'','Selected Photograph URL':'','Suit Audience':'men','Suit Type':'ordinary','Suit Style':'single-breasted','Design Assistance':'advice'},quotationDetails:{...details,mode:'direct-suit'},termsAccepted:true,botcheck:''},
};
for(const service of ['alterations','garment-care'])bodies[service]={fields:{'Full Name':fields['Full Name'],'Phone Number':fields['Phone Number'],'Email Address':fields['Email Address'],Location:'Kigali, Rwanda',Service:service==='alterations'?'Clothing Alterations & Repairs':'Garment Care & Cleaning','Customer Message':''},serviceDetails:{version:1,service,priority:'standard',afterHours:false,handover:{method:'discuss',address:''},items:[{garment:'shirt',other:'',quantity:1,work:service==='alterations'?'Synthetic adjustment':'',condition:'Synthetic inspection',fitting:'none',care:service==='garment-care'?['pressing']:[],repairs:''}]},termsAccepted:true,botcheck:''};

async function exercise(handler,body,providerResponse={success:true},origin='https://mrsewingfashion.com',key='synthetic-only'){
 let calls=0,payload;
 const provider=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');calls++;payload=JSON.parse(options.body);return new Response(JSON.stringify(providerResponse));};
 const request=new Request(HOST+'/api/selected-design-request',{method:'POST',headers:{Origin:origin,'Content-Type':'application/json'},body:JSON.stringify(body)});
 const response=await publicIntake({request},r=>handler(r,key,provider,NOW));
 return{http:response.status,body:await response.json(),providerCalls:calls,payload};
}

const archive=fs.mkdtempSync(path.join(os.tmpdir(),'mrsewing-main-contract-'));
try{
 const bytes=execFileSync('git',['archive',MAIN,'functions','scripts/edge'],{cwd:ROOT,maxBuffer:20*1024*1024});
 execFileSync('tar',['-xf','-','-C',archive],{input:bytes});
 const old=await import(pathToFileURL(path.join(archive,'functions/_lib/selected-design-handler.js')));
 const results=[];
 for(const[mode,body]of Object.entries(bodies)){
  const staging=await exercise(handleSelected,body),main=await exercise(old.handleSelected,body);
  assert.equal(staging.http,200,mode+': '+JSON.stringify(staging.body));assert.equal(staging.providerCalls,1);
  assert.equal(staging.payload.Consent.includes('Privacy Policy'),true);
  assert.equal(staging.payload['Email Address'],'qa@example.invalid');
  const supported=mode==='selected-suit'||mode==='special';assert.equal(main.http,supported?200:400,mode+' Main control');assert.equal(main.providerCalls,supported?1:0);
  results.push({mode,staging:{http:staging.http,providerCalls:staging.providerCalls},mainSnapshot:{http:main.http,providerCalls:main.providerCalls}});
 }
 // Both old and modern selected formats remain accepted by the same staged API.
 const legacy={...selected,quotationDetails:undefined,fields:{...fields,'Delivery Location / Address':'Synthetic legacy location','Customer Message':'Synthetic legacy enquiry'}};
 assert.equal((await exercise(handleSelected,legacy)).http,200);
 for(const patch of [{termsAccepted:false},{botcheck:'synthetic bot'},{fields:{...fields,'Phone Number':'invalid'}}]){
  const failed=await exercise(handleSelected,{...selected,...patch});assert.equal(failed.http,400);assert.equal(failed.providerCalls,0);
 }
 const rejected=await exercise(handleSelected,selected,{success:false});assert.equal(rejected.http,502);assert.equal(rejected.body.success,false);
 const origin=await exercise(handleSelected,selected,{success:true},'https://foreign.invalid');assert.equal(origin.http,403);assert.equal(origin.providerCalls,0);
 const missing=await exercise(handleSelected,selected,{success:true},'https://mrsewingfashion.com','');assert.equal(missing.http,503);assert.equal(missing.providerCalls,0);
 const runtimeHashes={};
 function scan(dir){for(const item of fs.readdirSync(dir,{withFileTypes:true})){const full=path.join(dir,item.name);if(item.isDirectory())scan(full);else if(/\.(?:js|mjs|json)$/.test(item.name))runtimeHashes[path.relative(ROOT,full).split(path.sep).join('/')]=crypto.createHash('sha256').update(fs.readFileSync(full)).digest('hex');}}
 for(const dir of ['functions','scripts/edge'])scan(path.join(ROOT,dir));
 const report={status:'PASS',scope:'Injected existing handlers only; no HTTP/provider/inbox/deployment evidence',contract:'mrsewing-public-enquiry-v2-service1',mainSourceCommit:MAIN,results,legacySelected:'PASS',failureChecks:'PASS',runtimeHashes:Object.fromEntries(Object.entries(runtimeHashes).sort(([a],[b])=>a.localeCompare(b))),networkRequests:0,realSubmissions:false,realAdvertisingEvents:false};
 if(process.env.PAIR_EVIDENCE_PATH){const target=path.resolve(process.env.PAIR_EVIDENCE_PATH);assert(!target.startsWith(ROOT+path.sep),'Evidence must remain outside deployed checkout');fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,JSON.stringify(report,null,2)+'\n');}
 console.log('PASS release pair: staged selected/Special/direct-suit/Alterations/Care; exact Main controls; legacy selection and failure gates; zero external requests.');
}finally{fs.rmSync(archive,{recursive:true,force:true});}
