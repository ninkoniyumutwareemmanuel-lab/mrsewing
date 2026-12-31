import {acceptedTerms} from './terms-fixture.mjs';
/* Adaptive services share the existing provider. Every submission below uses a mock. */
import assert from 'node:assert/strict';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {serviceRequestFields} from '../functions/_lib/service-details.js';
import {commercial} from '../functions/_lib/quotation-commercial-data.js';

const HOST='https://forms.mrsewing-staging.pages.dev';
const item={garment:'trousers',other:'',quantity:2,work:'Assess the requested hem adjustment',condition:'Existing hem is loose',fitting:'assessment',care:[],repairs:''};
const details={version:1,service:'alterations',items:[item],handover:{method:'discuss',address:''},priority:'standard',afterHours:false};
const fields={'Full Name':'Fictional Service QA','Phone Number':'+250780000000','Email Address':'',Location:'Kigali, Rwanda','Customer Message':'Fictional review; never send to a real provider',Service:'Clothing Alterations & Repairs'};
const base={fields,serviceDetails:details,termsAccepted:acceptedTerms,botcheck:''};
const clone=value=>JSON.parse(JSON.stringify(value));
const changed=patch=>({...base,serviceDetails:{...details,...patch}});
const changedItem=patch=>changed({items:[{...item,...patch}]});
const request=(body=base,headers={})=>new Request(HOST+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:HOST,...headers},body:JSON.stringify(body)});
let calls=0,sent;
const provider=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');calls++;sent=JSON.parse(options.body);return new Response('{"success":true}');};
const pass=async(body=base)=>{const response=await handleSelected(request(body),'fictional-key',provider);assert.equal(response.status,200,await response.clone().text());assert.deepEqual(await response.json(),{success:true});return sent;};
const reject=async(body,status=400)=>{const before=calls,response=await handleSelected(request(body),'fictional-key',provider);assert.equal(response.status,status,JSON.stringify(body));assert.equal(calls,before,'invalid input must not contact the provider');assert.equal((await response.json()).success,false);};

await pass();assert.equal(sent.subject,'Alterations & Repairs Quotation Request - Mr Sewing');assert.equal(sent.Quantity,'2');assert.equal(sent['Total Garments'],'2');assert.equal(sent['Garment Entry Count'],'1');assert.equal(sent['Service Request Scope'],'Single service request');assert(sent['Garment Requirements'].includes('Trousers | Quantity: 2'));assert(sent['Garment Requirements'].includes(item.work));assert(sent['Garment Requirements'].includes(item.condition));assert(!sent['Garment Requirements'].includes('Cleaning'));assert(!('Calculated Delivery Charge RWF' in sent));assert(!('Requested Completion Deadline' in sent));assert(!('Express Assessment Status' in sent));assert(sent.Consent.includes('Privacy Policy'));
for(const garment of['suit','shirt','trousers','jacket','dress'])await pass(changedItem({garment}));
await pass(changedItem({garment:'other',other:'Fictional waistcoat'}));assert(sent['Garment Requirements'].includes('Fictional waistcoat'));
await reject(changedItem({garment:'other',other:''}));await reject(changedItem({garment:'trousers',other:'Stale custom garment'}));

// One coordinated request keeps line identity, quantities and only explicit additions.
const combined=changed({items:[{...item,care:['cleaning','pressing']},{...item,garment:'jacket',quantity:3,work:'Assess seam repair',care:[]}]});
await pass(combined);assert.equal(sent.Quantity,'5');assert.equal(sent['Garment Entry Count'],'2');assert.equal(sent['Service Request Scope'],'Combined Repair & Care');assert(sent['Garment Requirements'].includes('1. Trousers'));assert(sent['Garment Requirements'].includes('2. Jacket'));assert.equal((sent['Garment Requirements'].match(/Cleaning assessment/g)||[]).length,1);assert(!('Discount' in sent));assert(sent['Quotation Status'].includes('No extra service or discount'));
const care={...base,fields:{...fields,Service:'Garment Care & Cleaning'},serviceDetails:{...details,service:'garment-care',items:[{...item,work:'',fitting:'none',care:['assessment']} ]}};
await pass(care);assert.equal(sent.subject,'Garment Care Quotation Request - Mr Sewing');assert.equal(sent['Service Request Scope'],'Single service request');assert(sent['Garment Requirements'].includes('Special care / suitability assessment'));assert(!sent['Garment Requirements'].includes('Cleaning assessment'));assert(!sent['Garment Requirements'].includes('Alterations / repairs requested'));
const careRepair=clone(care);careRepair.serviceDetails.items[0].repairs='Please assess a button repair';careRepair.serviceDetails.items[0].fitting='workshop';await pass(careRepair);assert.equal(sent['Service Request Scope'],'Combined Repair & Care');assert(sent['Garment Requirements'].includes('button repair'));assert(sent['Garment Requirements'].includes('fitting at Mr Sewing'));
for(const selections of[['cleaning'],['pressing'],['cleaning','pressing','assessment']]){const body=clone(care);body.serviceDetails.items[0].care=selections;await pass(body);}
for(const fitting of['assessment','workshop','on-site','none'])await pass(changedItem({fitting}));
for(const fitting of['assessment','workshop','on-site']){const body=clone(care);body.serviceDetails.items[0].fitting=fitting;await reject(body);}
const noCare=clone(care);noCare.serviceDetails.items[0].care=[];await reject(noCare);
const careWork=clone(care);careWork.serviceDetails.items[0].work='Wrong scope field';await reject(careWork);
await reject(changedItem({repairs:'Use the alterations work field'}));

// Transport remains one conditional quotation rule, including when quantity changes.
const transport={...combined,serviceDetails:{...combined.serviceDetails,handover:{method:'collection-return',address:'Fictional address for assessment'}}};
await pass(transport);assert.equal(sent['Collection and Return Address'],'Fictional address for assessment');assert(sent['Transport Guidance'].includes('not charged twice'));assert(sent['Transport Guidance'].includes('eligibility'));assert(sent['Transport Guidance'].includes('no charge is automatically added'));if(commercial.serviceTransport)assert(sent['Transport Guidance'].includes(commercial.serviceTransport.kigaliCollectionReturnRwf.toLocaleString('en-US')+' RWF'));assert(!('Calculated Delivery Charge RWF' in sent));
await reject(changed({handover:{method:'collection-return',address:''}}));
for(const method of['drop-off','discuss']){await pass(changed({handover:{method,address:'Stale full address must not be forwarded'}}));assert(!('Collection and Return Address' in sent));assert(!JSON.stringify(sent).includes('Stale full address'));}
await pass(changed({afterHours:true}));assert(sent['After-hours Request'].includes('Requested'));assert(sent['After-hours Guidance'].includes('no surcharge is automatically added'));
// Latest owner decision allows website Express enquiries for both services.
// Priority is a staff-assessment preference, never a confirmed charge or date.
for(const body of[base,care,combined,careRepair]){
 const express=clone(body);express.serviceDetails.priority='express';
 for(const afterHours of[false,true]){
  express.serviceDetails.afterHours=afterHours;
  await pass(express);
  assert.equal(sent['Order Priority'],'Express Priority');
  assert.match(sent['Express Assessment Status'],/staff assessment only/);
  assert.match(sent['Express Assessment Status'],/confirm availability, final pricing/);
  assert.match(sent['Express Assessment Status'],/before acceptance or payment/);
  assert.match(sent['Express Assessment Status'],/does not confirm a completion deadline/);
  assert.equal(sent['After-hours Request'],afterHours?'Requested; subject to availability and quotation confirmation':'Not requested');
  if(afterHours)assert.match(sent['After-hours Guidance'],/no surcharge is automatically added/);
  for(const key of['Calculated Express Charge RWF','Calculated Delivery Charge RWF','Discount','Payable Amount','Payment Status','Confirmed Completion Date'])assert(!Object.hasOwn(sent,key),key+' must not be invented for an assessment enquiry');
 }
 const forged=clone(express);forged.fields={...forged.fields,'Order Priority':'Standard Priority','Express Assessment Status':'Guaranteed completion and final price already accepted','Calculated Express Charge RWF':'0','Discount':'100%','Payable Amount':'0','Payment Status':'Paid','Confirmed Completion Date':'2027-02-28'};
 await pass(forged);assert.equal(sent['Order Priority'],'Express Priority');assert.match(sent['Express Assessment Status'],/staff assessment only/);assert(!JSON.stringify(sent).includes('Guaranteed completion'));assert(!JSON.stringify(sent).includes('already accepted'));
 for(const key of['Calculated Express Charge RWF','Discount','Payable Amount','Payment Status','Confirmed Completion Date'])assert(!Object.hasOwn(sent,key),'client claim must not be trusted: '+key);
}
for(const priority of['EXPRESS','urgent','',null])await reject(changed({priority}));

// All client-built output claims are discarded in favor of canonical service reconstruction.
await pass({...base,fields:{...fields,Quantity:'9999','Total Garments':'9999','Service Request Scope':'Free VIP bundle','Transport Guidance':'All transport is free','Calculated Delivery Charge RWF':'0','Discount':'100%','Order Priority':'Express Priority','After-hours Request':'Already accepted','Consent':'Already agreed','Customer Message':''}});assert.equal(sent.Quantity,'2');assert.equal(sent['Service Request Scope'],'Single service request');assert.equal(sent['Order Priority'],'Standard Priority');assert.equal(sent['After-hours Request'],'Not requested');assert(!JSON.stringify(sent).includes('Free VIP bundle'));assert(!('Discount' in sent));assert(!('Calculated Delivery Charge RWF' in sent));
await pass({...base,fields:{...fields,'Email Address':'fictional@example.invalid','Preferred Date':'2027-02-28'}});assert.equal(sent.replyto,'fictional@example.invalid');assert.equal(sent['Preferred Date'],'2027-02-28');assert(sent['Preferred Date Status'].includes('Requested only'));
for(const date of['2027-02-29','2026-13-01','not-a-date'])await reject({...base,fields:{...fields,'Preferred Date':date}});

for(const patch of[{quantity:0},{quantity:1.5},{quantity:'2'},{quantity:10000},{garment:'unapproved'},{condition:''},{work:''},{fitting:'automatically booked'},{care:['dry-cleaning']},{care:['cleaning','cleaning']},{care:'cleaning'},{price:10},{condition:'\u0000'}])await reject(changedItem(patch));
for(const items of[[],Array.from({length:21},()=>({...item})),[{...item,quantity:9999},{...item,quantity:1}]])await reject(changed({items}));
await pass(changed({items:Array.from({length:20},()=>({...item,quantity:1}))}));assert.equal(sent['Total Garments'],'20');
for(const patch of[{version:2},{service:'vip'},{afterHours:'yes'},{handover:{method:'free-delivery',address:''}},{handover:{method:'discuss',address:'',fee:0}},{discount:20},{combined:true}])await reject(changed(patch));
for(const name of['Full Name','Phone Number','Location'])await reject({...base,fields:{...fields,[name]:''}});
for(const patch of[{'Phone Number':'123'},{'Email Address':'invalid'},{Location:'Kigali\nforged field'},{Service:'Custom Tailoring & Suits'},{'Full Name':'Fictional\nheader'}])await reject({...base,fields:{...fields,...patch}});
for(const patch of[{selections:[]},{quotationDetails:{}},{fabricPreference:{}},{files:[]},{attachments:[]},{termsAccepted:false},{botcheck:'spam'}])await reject({...base,...patch});
for(const patch of[{'Design Reference':'MS-000'},{'Selected Photograph URL':'https://mrsewingfashion.com/photo.webp'},{'Fabric Choice':'Help Me Choose Fabric'},{files:[]}])await reject({...base,fields:{...fields,...patch}});
await reject(changedItem({condition:'x'.repeat(31000)}),413);

// No provider response, inbox or private-record state is fabricated.
for(const failure of[async()=>new Response('{"success":false}'),async()=>new Response('{"success":true}',{status:500}),async()=>new Response('invalid JSON'),async()=>{throw Error('Synthetic provider failure');}]){const response=await handleSelected(request(),'fictional-key',failure);assert.equal(response.status,502);assert.equal((await response.json()).success,false);}
const before=calls;assert.equal((await handleSelected(request(),'',provider)).status,503);assert.equal(calls,before);
assert.equal((await handleSelected(request(base,{Origin:'https://foreign.invalid'}),'fictional-key',provider)).status,403);
assert.throws(()=>serviceRequestFields({...base,serviceDetails:null}));
console.log('PASS adaptive Alterations/Care/combined reconstruction; multi-garment quantity; explicit extras; scoped nonduplicated transport; Standard/Express website staff assessment including combined work, after-hours and forged price/deadline/payment rejection; conditional fitting; strict schema/contact/security; positive-provider-only acknowledgement; no real submissions');
