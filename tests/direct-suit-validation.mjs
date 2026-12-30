import {acceptedTerms} from './terms-fixture.mjs';
/* Direct suit enquiries reuse the existing email-only quotation endpoint. Synthetic provider only. */
import assert from 'node:assert/strict';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {commercial} from '../functions/_lib/quotation-commercial-data.js';
const HOST='https://phase2b.mrsewing-staging.pages.dev',NOW=Date.parse('2026-11-28T10:00:00Z'),DAY=86400000;
const body={fields:{Service:'Custom Tailoring & Suits','Design Order Type':'Direct Suit Enquiry','Full Name':'Fictional Phase2B QA','Phone Number':'+250780000000','Email Address':'',Country:'Rwanda',Quantity:'2','Suit Audience':'men','Suit Type':'ordinary','Suit Style':'single-breasted','Design Assistance':'advice','Design Description':'','Additional Information':'Synthetic quotation fixture','Fabric Choice':'Help Me Choose Fabric','Requested Completion Date':'2026-12-10','Requested Completion Time':'14:00','Requested Completion Time Zone':'Africa/Kigali (UTC+02:00)'},quotationDetails:{version:2,mode:'direct-suit',city:'Kigali',measurement:{method:'online'},delivery:{method:'delivery',address:''}},termsAccepted:acceptedTerms,botcheck:''};
const changed=patch=>({...body,fields:{...body.fields,...patch}}),arranged=patch=>({...body,quotationDetails:{...body.quotationDetails,...patch}});
const req=(data=body,headers={})=>new Request(HOST+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:HOST,...headers},body:JSON.stringify(data)});
let calls=0,sent;
const provider=async(url,options)=>{assert.equal(url,'https://api.web3forms.com/submit');calls++;sent=JSON.parse(options.body);return new Response('{"success":true}');};
const pass=async(data=body)=>{const r=await handleSelected(req(data),'synthetic-test-key',provider,NOW);assert.equal(r.status,200,await r.clone().text());return sent;};
const reject=async(data=body,status=400)=>{const before=calls,r=await handleSelected(req(data),'synthetic-test-key',provider,NOW);assert.equal(r.status,status,await r.clone().text());assert.equal(calls,before,'Invalid input must not reach the provider');};

await pass();assert.equal(sent.subject,'Direct Suit Quotation Request - Mr Sewing');assert.equal(sent['Design Order Type'],'Direct Suit Enquiry');assert.equal(sent['Suit Audience'],"Men's Suits");assert.equal(sent['Suit Type'],'Ordinary custom suit');assert.equal(sent['Suit Style'],'Single-breasted');assert.equal(sent['Design Description'],'');assert.equal(sent.Quantity,'2');assert.equal(sent['Total Garments'],'2');assert.equal(sent['Selected Design Count'],'0');assert.equal(sent['Provisional Service Assessment'],'Standard');assert.equal(sent['Calculated Delivery Charge RWF'],'0');assert(sent['Picture Sharing'].includes('no website photograph'));assert(!('Selected Photograph URL'in sent));assert(!('Order Priority'in sent));assert(!('Customer Message'in sent));assert(sent.Consent.includes('Privacy Policy'));

for(const audience of ['men','women','advice'])for(const type of ['ordinary','tuxedo','other','advice'])for(const style of ['single-breasted','double-breasted','three-piece','other','advice']){
 await pass(changed({'Suit Audience':audience,'Suit Type':type,'Suit Style':style}));
 const ordinary=['men','women'].includes(audience)&&type==='ordinary'&&!['other','advice'].includes(style);
 assert.equal(sent['Provisional Service Assessment'],ordinary?'Standard':'Human assessment required');
 assert.equal('Calculated Delivery Charge RWF'in sent,ordinary,'Unknown/tuxedo requests cannot inherit ordinary-suit included delivery');
}
for(const [field,invalid]of [['Suit Audience','other'],['Suit Type','business'],['Suit Style','invented'],['Design Assistance','photo-upload']])for(const value of ['',invalid,'<script>'])await reject(changed({[field]:value}));
for(const quantity of ['', '0','-1','1.5','1e2','10000',' 0 '])await reject(changed({Quantity:quantity}));
for(const quantity of ['1','3','9999']){await pass(changed({Quantity:quantity}));assert.equal(sent['Total Garments'],quantity);}
await pass(changed({'Design Assistance':'reference','Design Description':'Fictional own reference, to be shared separately'}));assert(sent['Picture Sharing'].includes('attach pictures manually'));assert(sent['Picture Sharing'].includes('No files accompany'));
for(const field of ['Design Reference','Selected Photograph URL','Selected Photograph URLs','Design Image','Design Link','Portfolio Reference','Selected Designs'])await reject(changed({[field]:'forged website selection'}));
for(const field of ['selections','files','attachments'])await reject({...body,[field]:[]});
await reject({...body,quotationDetails:undefined});await reject({...body,quotationDetails:{...body.quotationDetails,mode:'suit'}});await reject(changed({'Design Order Type':'Special Order'}));await reject(changed({'Design Order Type':'Standard Order'}));
for(const patch of [{termsAccepted:false},{botcheck:'bot'}])await reject({...body,...patch});
for(const field of ['Full Name','Phone Number','Country'])await reject(changed({[field]:''}));
await reject(changed({'Design Description':'x'.repeat(4001)}));await reject(changed({'Additional Information':'x'.repeat(4001)}));await reject(arranged({city:''}));
for(const [date,time]of [['2026-11-27','14:00'],['2027-02-29','14:00'],['2026-12-10','25:00']])await reject(changed({'Requested Completion Date':date,'Requested Completion Time':time}));

// Authoritative reconstruction defeats submitted labels/fees and keeps conditional fields out.
await pass(changed({'Calculated Delivery Charge RWF':'999999','Delivery Charge Status':'Already paid','Provisional Service Assessment':'Express','Selected Design Count':'9','Total Garments':'100','Suit Category':'Tuxedo','Garment Type':'dress','Measurement Visit Fee RWF':'0'}));assert.equal(sent['Calculated Delivery Charge RWF'],'0');assert.equal(sent['Provisional Service Assessment'],'Standard');assert.equal(sent['Total Garments'],'2');assert(!('Suit Category'in sent));assert(!('Garment Type'in sent));assert(!('Measurement Visit Fee RWF'in sent));
await pass(arranged({city:'Huye',delivery:{method:'delivery',address:'Fictional Huye address'}}));assert.equal(sent['Calculated Delivery Charge RWF'],String(2*commercial.delivery.outsideKigaliRwandaPerGarmentRwf));
await pass({...arranged({city:'Huye',delivery:{method:'delivery',address:'Fictional Huye address'}}),fields:{...body.fields,'Suit Type':'tuxedo'}});assert(!('Calculated Delivery Charge RWF'in sent));assert(sent['Delivery Charge Status'].includes('require quotation confirmation'));
await pass(arranged({delivery:{method:'collection',location:'downtown',address:'Stale address'}}));assert(sent['Preferred Collection Location'].includes('by appointment'));assert(!('Calculated Delivery Charge RWF'in sent));assert(!('Delivery Location / Address'in sent));
await reject(arranged({delivery:{method:'collection',location:'invented'}}));await reject(arranged({city:'Huye',delivery:{method:'delivery',address:''}}));
await pass(arranged({measurement:{method:'visit',purpose:'independent',date:'2026-12-01',time:'10:00',address:'Fictional visit address'}}));assert(sent['Measurement Visit Fee Guidance'].includes(commercial.mobile.consultationAndFittingRwf.toLocaleString('en-US')+' RWF'));assert(sent['Measurement Arrangement Status'].includes('does not require payment'));
await reject(arranged({measurement:{method:'visit',purpose:'independent',date:'2026-12-01',time:'10:00',address:''}}));
await pass(changed({'Fabric Choice':'Customer-Supplied Fabric'}));assert(sent['Fabric Availability'].includes('requires assessment'));
await pass(changed({'Fabric Choice':'Customer fabric choice','Fabric Reference':'men-wool'}));assert.equal(sent['Selected Fabric'],'Wool');
await reject(changed({'Fabric Choice':'Customer fabric choice','Fabric Reference':''}));await reject(changed({'Fabric Choice':'Customer fabric choice','Fabric Reference':'unapproved'}));await reject(changed({'Suit Audience':'women','Fabric Choice':'Customer fabric choice','Fabric Reference':'men-wool'}));
await reject({...body,fabricPreference:{choice:'advice',fabricRef:'men-wool'}});
const boundary=new Date(NOW+(commercial.deadline.standardMinimumPlanningDays*24+commercial.deadline.planningAllowanceHours)*3600000+7200000).toISOString();await pass(changed({'Requested Completion Date':boundary.slice(0,10),'Requested Completion Time':boundary.slice(11,16)}));assert.equal(sent['Provisional Service Assessment'],'Standard');
await pass(changed({'Requested Completion Date':'2026-11-29','Requested Completion Time':'14:00'}));assert.equal(sent['Provisional Service Assessment'],'Express');
for(const failure of [async()=>new Response('{"success":false}'),async()=>new Response('{"success":true}',{status:500}),async()=>{throw Error('Synthetic failure');}]){const r=await handleSelected(req(),'synthetic',failure,NOW);assert.equal(r.status,502);assert.equal((await r.json()).success,false);}
assert.equal((await handleSelected(req(),'',provider,NOW)).status,503);
const before=calls;assert.equal((await handleSelected(req(body,{Origin:'https://foreign.invalid'}),'synthetic',provider,NOW)).status,403);assert.equal(calls,before);
await reject(changed({'Design Description':'x'.repeat(31000)}),413);
console.log('PASS direct suit: strict choices/quantity, reference advice, no compulsory gallery, individual tuxedo/unknown assessment, authoritative fabric/fees, conditional arrangements, review guards and provider failures (synthetic only)');
