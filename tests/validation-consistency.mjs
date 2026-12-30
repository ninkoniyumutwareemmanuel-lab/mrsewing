import {acceptedTerms} from './terms-fixture.mjs';
/* TECH005: active owned intake limits and bypass-client rejection; injected provider only. */
import assert from 'node:assert/strict';
import {handleSelected} from '../functions/_lib/selected-design-handler.js';
import {references} from '../scripts/edge/request-data.mjs';
const HOST='http://localhost',NOW=Date.parse('2026-11-30T10:00:00Z');
const [design,reference]=Object.entries(references).find(([,r])=>r.audience==='men');
const contact={'Full Name':'Synthetic validation customer','Phone Number':'+250780000000','Email Address':'',Country:'Rwanda','Requested Completion Date':'2026-12-15','Requested Completion Time':'14:00',Quantity:'1',Service:'Custom Tailoring & Suits','Fabric Choice':'Help Me Choose Fabric','Additional Information':''};
const arrangements={version:2,city:'Kigali',measurement:{method:'online'},delivery:{method:'collection',location:'workshop'}};
const modes={
 suit:{fields:{...contact,'Design Order Type':'Standard Order','Design Reference':design,'Selected Photograph URL':reference.images[0].url},quotationDetails:{...arrangements,mode:'suit'},fabricPreference:{choice:'advice'},selections:[{design,photo:reference.images[0].url,quantity:1}]},
 special:{fields:{...contact,'Design Order Type':'Special Order','Garment Type':'shirt','Design Description':'Synthetic shirt design'},quotationDetails:{...arrangements,mode:'special'}},
 'direct-suit':{fields:{...contact,'Design Order Type':'Direct Suit Enquiry','Suit Audience':'men','Suit Type':'ordinary','Suit Style':'single-breasted','Design Assistance':'advice'},quotationDetails:{...arrangements,mode:'direct-suit'}}
};
let calls=0,sent;
const provider=async(_url,options)=>{calls++;sent=JSON.parse(options.body);return new Response('{"success":true}');};
async function submit(body,status=200){const before=calls,response=await handleSelected(new Request(HOST+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:HOST},body:JSON.stringify({...body,termsAccepted:acceptedTerms,botcheck:''})}),'synthetic-only',provider,NOW);assert.equal(response.status,status,await response.clone().text());assert.equal(calls-before,status===200?1:0,'Rejected input cannot reach the provider');}
for(const [mode,body]of Object.entries(modes)){
 await submit(body);assert.equal(sent['Phone Number'],contact['Phone Number']);assert(!sent.replyto);
 for(const patch of[{'Phone Number':'123'},{'Phone Number':'+250780000000\t'},{'Email Address':'person@domain'},{'Email Address':'bad value@example.invalid'},{'Full Name':'Synthetic\nInjected'},{'Full Name':'x'.repeat(161)}])await submit({...body,fields:{...body.fields,...patch}},400);
 await submit({...body,fields:{...body.fields,'Email Address':'synthetic@example.invalid'}});assert.equal(sent.replyto,'synthetic@example.invalid');
 const longLocation={...body,fields:{...body.fields,Country:'R'.repeat(160)},quotationDetails:{...body.quotationDetails,city:'C'.repeat(160)}};
 await submit(longLocation);assert.equal(sent.Location,'C'.repeat(160)+', '+'R'.repeat(160),mode+' preserves independently valid city and country');
 for(const patch of[{Country:'R'.repeat(161)},{Country:'Rwanda\tforged'}])await submit({...body,fields:{...body.fields,...patch}},400);
 await submit({...body,quotationDetails:{...body.quotationDetails,city:'C'.repeat(161)}},400);
 const visit={method:'visit',purpose:'independent',date:'2026-12-01',time:'10:00',address:'Synthetic appointment address',details:'D'.repeat(1000)};
 await submit({...body,quotationDetails:{...body.quotationDetails,measurement:visit}});assert.equal(sent['Measurement Location Details'].length,1000);
 await submit({...body,quotationDetails:{...body.quotationDetails,measurement:{...visit,details:'D'.repeat(1001)}}},400);
 for(const method of['workshop','visit'])await submit({...body,quotationDetails:{...body.quotationDetails,measurement:{method}}},400);
 await submit({...body,quotationDetails:{...body.quotationDetails,measurement:{method:'online',date:'stale',address:'Stale private address'}}});assert(!sent['Preferred Measurement Date']);assert(!sent['Measurement Visit Address']);
}
const serviceBodies=Object.fromEntries(['alterations','garment-care'].map(service=>[service,{fields:{'Full Name':contact['Full Name'],'Phone Number':contact['Phone Number'],'Email Address':'',Location:'Kigali, Rwanda',Service:service==='alterations'?'Clothing Alterations & Repairs':'Garment Care & Cleaning','Customer Message':''},serviceDetails:{version:1,service,priority:'standard',afterHours:false,handover:{method:'discuss',address:''},items:[{garment:'shirt',other:'',quantity:1,work:service==='alterations'?'Synthetic alteration':'',condition:'Synthetic condition',fitting:'none',care:service==='garment-care'?['pressing']:[],repairs:''}]}}]));
const validEmails=['','normal@example.invalid','jean+visit@example.invalid',"o'connor@example.invalid",'a.b+tag@xn--bcher-kva.example','info@atelier.rw','a@b.c','a@'+'b'.repeat(63)+'.invalid','a'.repeat(254-'@example.invalid'.length)+'@example.invalid','  normal@example.invalid  '];
const invalidEmails=['person@domain','a<bad>@example.invalid','a@example..invalid','a@_example.invalid','a@-example.invalid','a@example-.invalid','a@'+'b'.repeat(64)+'.invalid','a@example.invalid\n','a@example.invalid\r\nInjected: value','a @example.invalid','a@@example.invalid','a@[127.0.0.1]','a'.repeat(255-'@example.invalid'.length)+'@example.invalid'];
for(const [mode,body]of Object.entries({...modes,...serviceBodies})){
 for(const email of validEmails){await submit({...body,fields:{...body.fields,'Email Address':email}});assert.equal(sent['Email Address'],email.trim(),mode+' preserves the supplied address');if(email.trim())assert.equal(sent.replyto,email.trim());}
 for(const email of invalidEmails)await submit({...body,fields:{...body.fields,'Email Address':email}},400);
}
console.log('PASS TECH005 all owned tailoring modes: contact/email rejection, complete160+160 location,1000-character location details, conditional requirements, bypass-client rejections, five-mode HTML email syntax/optional/plus/apostrophe/punycode/domain/max254 matrix and provider isolation; synthetic only');
