import {acceptedTerms} from './terms-fixture.mjs';
/* Same existing API, staged frontend modes and recorded Main control. No network. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {handle as handleShop} from '../functions/_lib/shop-handler.js';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {publicIntake} from '../functions/_lib/public-api-cors.js';
import {references} from '../scripts/edge/request-data.mjs';
import {quotationCatalogue} from '../functions/_lib/universal-quotation-data.js';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const MAIN='d69023f5d6b1aa240696dbf98cb82517b0bc3964';
const HOST='https://main.mrsewing-staging.pages.dev',NOW=Date.parse('2026-12-03T12:00:00Z');
globalThis.fetch=async()=>{throw Error('Unmocked network forbidden in release compatibility test');};
// The Main compatibility control needs a shared, established publication. A
// newest-first display change must not turn it into a new-catalogue test.
const design='MS-117',reference=references[design];
assert.equal(reference?.audience,'men','Established common Main/staging reference required');
assert.equal(reference.images[0].url,'https://mrsewingfashion.com/r7.jpeg');
const fields={Service:'Custom Tailoring & Suits','Design Order Type':'Standard Order','Design Reference':design,'Selected Photograph URL':reference.images[0].url,Quantity:'1','Fabric Choice':'Help Me Choose Fabric','Full Name':'Synthetic release compatibility','Phone Number':'+250780000000','Email Address':'qa@example.invalid',Country:'Rwanda','Requested Completion Date':'2027-01-15','Requested Completion Time':'14:00','Additional Information':'Synthetic fixture only'};
const details={version:2,mode:'suit',city:'Kigali',measurement:{method:'online'},delivery:{method:'collection',location:'workshop'}};
const selected={fields,selections:[{design,photo:reference.images[0].url,quantity:1}],fabricPreference:{choice:'advice'},quotationDetails:details,termsAccepted:acceptedTerms,botcheck:''};
const bodies={
 'selected-suit':selected,
 special:{fields:{...fields,'Design Order Type':'Special Order','Design Reference':'','Selected Photograph URL':'','Garment Type':'shirt','Design Description':'A plain shirt for synthetic compatibility review'},fabricPreference:{choice:'advice'},quotationDetails:{...details,mode:'special'},termsAccepted:acceptedTerms,botcheck:''},
 'direct-suit':{fields:{...fields,'Design Order Type':'Direct Suit Enquiry','Design Reference':'','Selected Photograph URL':'','Suit Audience':'men','Suit Type':'ordinary','Suit Style':'single-breasted','Design Assistance':'advice'},quotationDetails:{...details,mode:'direct-suit'},termsAccepted:acceptedTerms,botcheck:''},
};
for(const service of ['alterations','garment-care'])bodies[service]={fields:{'Full Name':fields['Full Name'],'Phone Number':fields['Phone Number'],'Email Address':fields['Email Address'],Location:'Kigali, Rwanda',Service:service==='alterations'?'Clothing Alterations & Repairs':'Garment Care & Cleaning','Customer Message':''},serviceDetails:{version:1,service,priority:'standard',afterHours:false,handover:{method:'discuss',address:''},items:[{garment:'shirt',other:'',quantity:1,work:service==='alterations'?'Synthetic adjustment':'',condition:'Synthetic inspection',fitting:'none',care:service==='garment-care'?['pressing']:[],repairs:''}]},termsAccepted:acceptedTerms,botcheck:''};

// Real universal schema, authoritative IDs and unknown commercial amounts.
// These are text-only injected-provider fixtures, never customer submissions.
const universalDesign=quotationCatalogue.designs.find(row=>row.categoryIds.includes('mens-suits'));
const universalFabric=quotationCatalogue.fabrics.find(row=>row.selectable===true&&(!row.suitableCategories.length||row.suitableCategories.includes('mens-suits')));
const garment={id:'universal-garment',kind:'garment',designSource:'catalogue',designId:universalDesign.id,categoryId:'mens-suits',quantity:2,fabric:{choice:'select',id:universalFabric.id,colourId:'black',patternId:'plain'},options:{priority:'standard',delivery:true},requirements:'Synthetic garment requirements; never send.'};
const alteration={id:'universal-alteration',kind:'alterations',categoryId:'trousers',quantity:2,options:{priority:'express',workCodes:['shortening','seams'],careCodes:['pressing'],checkFix:true},requirements:'Synthetic hem and seam assessment.'};
const care={id:'universal-care',kind:'garment-care',categoryId:'jacket',quantity:1,options:{priority:'express',careCodes:['assessment'],delivery:true},requirements:'Synthetic garment suitability assessment.'};
const appointment={id:'universal-onsite',kind:'onsite',quantity:1,appointment:{purpose:'independent',region:'outside',duration:3,date:'2027-01-15',startTime:'13:00',address:'Synthetic appointment address',participants:4,workload:'Synthetic appointment workload',activities:['measurements','design-consultation']}};
const universalBody=items=>({universalQuotation:{version:1,items:structuredClone(items)},fields:{'Full Name':fields['Full Name'],'Phone Number':fields['Phone Number'],'Email Address':fields['Email Address'],Country:'Rwanda',Location:'Synthetic Kigali','Requested Completion Date':'2027-01-15','Requested Completion Time':'14:00','Requested Completion Time Zone':'Africa/Kigali (UTC+02:00)','Customer Message':'Synthetic universal compatibility message; never send.'},termsAccepted:acceptedTerms,botcheck:'',requestId:crypto.randomUUID()});
for(const[mode,items]of Object.entries({'universal-garment':[garment],'universal-alterations':[alteration],'universal-garment-care':[care],'universal-onsite':[appointment],'universal-mixed':[garment,alteration,care,appointment]}))bodies[mode]=universalBody(items);

function checkUniversal(mode,result,body){
 const items=body.universalQuotation.items,hasAppointment=items.some(item=>item.appointment),quote=result.body.quotation;
 assert.equal(result.body.success,true);assert.match(result.body.reference,/^MSQ-20261203-[0-9A-F-]{36}$/);
 assert.equal(result.payload['Request Reference'],result.body.reference);assert.equal(result.payload.subject,'My Quotation Request - Mr Sewing');
 assert.equal(result.payload.Service,'Universal Service Quotation');assert.equal(result.payload['Quotation Entry Count'],String(items.length));
 assert.equal(result.payload.Quantity,String(items.reduce((n,item)=>n+(item.kind==='onsite'?0:item.quantity),0)));
 assert.equal(quote.knownSubtotal,hasAppointment?quotationCatalogue.onsite.rates.outside[2]:0);assert.equal(quote.discount,0);
 assert.equal(quote.amount,null);assert.equal(quote.status,'quotation-required');assert.equal(quote.paymentEnabled,false);assert.equal(quote.appointmentConfirmed,false);
 assert.equal(quote.garmentQuantity,items.filter(item=>item.kind==='garment').reduce((n,item)=>n+item.quantity,0));assert.equal(quote.journey,'ordinary');
 assert(result.payload['Estimated Payable Amount'].includes('unknown charge is not a zero charge'));assert(result.payload['Quantity Estimate Context'].startsWith('Production'));
 for(const item of items)assert(result.payload['Quotation Selection Matrix'].includes(item.id));
 if(items.some(item=>item.kind==='garment'))assert(result.payload['Quotation Selection Matrix'].includes('https://mrsewingfashion.com'+universalDesign.route));
 if(items.some(item=>item.kind==='alterations'))assert(result.payload['Quotation Selection Matrix'].includes('Shortening; Seam & Stitch Repairs'));
 if(items.some(item=>item.kind==='garment-care'))assert(result.payload['Quotation Selection Matrix'].includes('Special fabric and garment suitability assessment'));
 if(items.some(item=>['alterations','garment-care'].includes(item.kind)))assert(result.payload['Express Assessment Status'].includes('before acceptance or payment'));
 if(hasAppointment){for(const activity of quotationCatalogue.onsite.activities)assert(result.payload['Quotation Selection Matrix'].includes(activity.name));assert(result.payload['Quotation Selection Matrix'].includes('13:00 Africa/Kigali'));}
 for(const value of [fields['Full Name'],fields['Phone Number'],fields['Email Address'],'Synthetic appointment address','Synthetic universal compatibility message'])assert(!JSON.stringify(result.body).includes(value),mode+' acknowledgement contains private data');
}

async function exercise(handler,body,providerResponse={success:true},origin='https://mrsewingfashion.com',key='synthetic-only',endpoint='/api/selected-design-request'){
 let calls=0,payload;
 const provider=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');calls++;payload=JSON.parse(options.body);return new Response(JSON.stringify(providerResponse));};
 const request=new Request(HOST+endpoint,{method:'POST',headers:{Origin:origin,'Content-Type':'application/json'},body:JSON.stringify(body)});
 const response=await publicIntake({request},r=>handler(r,key,provider,NOW));
 return{http:response.status,body:await response.json(),providerCalls:calls,payload};
}

const archive=fs.mkdtempSync(path.join(os.tmpdir(),'mrsewing-main-contract-'));
try{
 const bytes=execFileSync('git',['archive',MAIN,'functions','scripts/edge'],{cwd:ROOT,maxBuffer:20*1024*1024});
 execFileSync('tar',['-xf','-','-C',archive],{input:bytes});
 const old=await import(pathToFileURL(path.join(archive,'functions/_lib/selected-design-handler.js')));
 const oldData=await import(pathToFileURL(path.join(archive,'scripts/edge/request-data.mjs')));
 assert.equal(oldData.references[design]?.images[0].url,reference.images[0].url,'Main/staging control must use the same approved original');
 const results=[];
 for(const[mode,body]of Object.entries(bodies)){
  const staging=await exercise(handleSelected,body),main=await exercise(old.handleSelected,{...body,termsAccepted:true});
  assert.equal(staging.http,200,mode+': '+JSON.stringify(staging.body));assert.equal(staging.providerCalls,1);
  assert.equal(staging.payload.Consent.includes('Privacy Policy'),true);
  assert.equal(staging.payload['Email Address'],'qa@example.invalid');
  if(mode.startsWith('universal-'))checkUniversal(mode,staging,body);
  const oldPayload=await exercise(handleSelected,{...body,termsAccepted:true});assert.equal(oldPayload.http,400);assert.equal(oldPayload.providerCalls,0);assert.equal(oldPayload.body.termsReviewRequired,true);
  const newOnOld=await exercise(old.handleSelected,body);assert.equal(newOnOld.http,400);assert.equal(newOnOld.providerCalls,0);
  const supported=mode==='selected-suit'||mode==='special';assert.equal(main.http,supported?200:400,mode+' Main control');assert.equal(main.providerCalls,supported?1:0);
  results.push({mode,staging:{http:staging.http,providerCalls:staging.providerCalls},mainSnapshot:{http:main.http,providerCalls:main.providerCalls}});
 }
 // New photographs belong to the matching updated runtime. Their acceptance
 // must remain covered separately from the ten backwards-compatibility modes.
 const publicationReference=references['MS-177'];
 const newPublicationReference={status:'NOT PRESENT',photos:[]};
 if(publicationReference){
  assert.equal(publicationReference.images.length,8,'One canonical eight-photo graduation reference');
  assert.equal(publicationReference.images[0].src,'/assets/images/legacy-graduation-03-full-suit.webp');
  for(const image of publicationReference.images){
   const body={...selected,fields:{...fields,'Design Reference':'MS-177','Selected Photograph URL':image.url},selections:[{design:'MS-177',photo:image.url,quantity:1}]};
   const staging=await exercise(handleSelected,body),main=await exercise(old.handleSelected,{...body,termsAccepted:true});
   assert.equal(staging.http,200,'New approved photograph must reach the updated runtime');assert.equal(staging.providerCalls,1);
   assert.equal(main.http,400,'Recorded Main does not contain the newly published reference');assert.equal(main.providerCalls,0);
   newPublicationReference.photos.push({src:image.src,stagingHTTP:staging.http,mainSnapshotHTTP:main.http});
  }
  newPublicationReference.status='PASS';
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
 // Universal failures must reach the same guarded endpoint without false
 // acceptance, new monetary fields or a notification on invalid configuration.
 for(const[mode,body]of Object.entries(bodies).filter(([mode])=>mode.startsWith('universal-'))){
  for(const patch of [{termsAccepted:false},{botcheck:'synthetic bot'},{fields:{...body.fields,'Phone Number':'invalid'}},{discount:100}]){
   const failed=await exercise(handleSelected,{...structuredClone(body),...patch,requestId:crypto.randomUUID()});assert.equal(failed.http,400,mode+' validation failure');assert.equal(failed.providerCalls,0);
  }
  const rejected=await exercise(handleSelected,{...structuredClone(body),requestId:crypto.randomUUID()},{success:false});assert.equal(rejected.http,502,mode+' provider rejection');assert.equal(rejected.providerCalls,1);assert.equal(rejected.body.success,false);
  // A failure reference is Support correlation, never an accepted-enquiry
  // acknowledgement. A definite rejection can retry with this same reference.
  assert.equal(rejected.body.code,'SUBMISSION_REJECTED');assert.equal(rejected.body.retryAllowed,true);assert.equal(rejected.body.operatorFollowUp,false);
  assert.match(rejected.body.reference,/^MSQ-20261203-[0-9A-F-]{36}$/);assert.equal(rejected.payload['Request Reference'],rejected.body.reference);assert.equal(rejected.body.quotation,undefined);
 }
 const referral={kind:'referral',customer:{'Full Name':fields['Full Name'],'Phone / WhatsApp':fields['Phone Number'],'Email Address':fields['Email Address'],'Existing Customer':'No',Consent:acceptedTerms},items:[]};
 const shopWrapper=(r,key,provider)=>handleShop(r,[],key,provider);
 const shopCurrent=await exercise(shopWrapper,referral,{success:true},'https://mrsewingfashion.com','synthetic-only','/api/shop-request');
 assert.equal(shopCurrent.http,200);assert.equal(shopCurrent.providerCalls,1);assert.equal(shopCurrent.payload['Terms Version'],acceptedTerms.id);assert.equal(shopCurrent.payload['Terms Document SHA256'],acceptedTerms.sha256);
 const shopLegacy=await exercise(shopWrapper,{...referral,customer:{...referral.customer,Consent:'Accepted'}},{success:true},'https://mrsewingfashion.com','synthetic-only','/api/shop-request');assert.equal(shopLegacy.http,400);assert.equal(shopLegacy.providerCalls,0);assert.equal(shopLegacy.body.termsReviewRequired,true);
 const referralConsent={status:'PASS',newHTTP:shopCurrent.http,newProviderCalls:shopCurrent.providerCalls,legacyHTTP:shopLegacy.http,legacyProviderCalls:shopLegacy.providerCalls};
 const runtimeHashes={};
 function scan(dir){for(const item of fs.readdirSync(dir,{withFileTypes:true})){const full=path.join(dir,item.name);if(item.isDirectory())scan(full);else if(/\.(?:js|mjs|json)$/.test(item.name))runtimeHashes[path.relative(ROOT,full).split(path.sep).join('/')]=crypto.createHash('sha256').update(fs.readFileSync(full)).digest('hex');}}
 for(const dir of ['functions','scripts/edge'])scan(path.join(ROOT,dir));
 const report={status:'PASS',scope:'Injected existing handlers only; no HTTP/provider/inbox/deployment evidence',contract:'mrsewing-public-enquiry-v4-terms1',mainSourceCommit:MAIN,commonReference:design,mixedVersionConsent:'PASS: old boolean on new API and versioned acceptance on old API rejected before provider',results,newPublicationReference,legacySelected:'PASS',failureChecks:'PASS',referralConsent,runtimeHashes:Object.fromEntries(Object.entries(runtimeHashes).sort(([a],[b])=>a.localeCompare(b))),networkRequests:0,realSubmissions:false,realAdvertisingEvents:false};
 if(process.env.PAIR_EVIDENCE_PATH){const target=path.resolve(process.env.PAIR_EVIDENCE_PATH);assert(!target.startsWith(ROOT+path.sep),'Evidence must remain outside deployed checkout');fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,JSON.stringify(report,null,2)+'\n');}
 console.log('PASS release pair v4-terms1: five existing and five universal modes; exact Main controls reject new universal payloads; canonical mixed selections, unknown amounts, disabled payment, legacy selection and failure gates; zero external requests.');
}finally{fs.rmSync(archive,{recursive:true,force:true});}
