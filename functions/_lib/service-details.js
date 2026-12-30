import {resolveAcceptedTerms} from './terms-consent.js';
/* Service-aware email quotation reconstruction. No uploads, records or automatic charges. */
import {validateFields} from '../../scripts/edge/customer-requests.mjs';
import {commercial} from './quotation-commercial-data.js';

const serviceLabels={alterations:'Clothing Alterations & Repairs','garment-care':'Garment Care & Cleaning'};
const garmentLabels={suit:'Suit',shirt:'Shirt',trousers:'Trousers',jacket:'Jacket',dress:'Dress',other:'Other garment'};
const fittingLabels={assessment:'Please assess fitting requirements',workshop:'Request a fitting at Mr Sewing','on-site':'Request an On-Site fitting assessment',none:'No fitting requested'};
const careLabels={cleaning:'Cleaning assessment',pressing:'Pressing / finishing assessment',assessment:'Special care / suitability assessment'};
const handoverLabels={'drop-off':'I will bring and collect my garments','collection-return':'Request collection and return',discuss:'Discuss collection or delivery arrangements'};
const fail=message=>{throw Error(message);};
function object(value,keys,label){
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).some(key=>!keys.includes(key)))fail('Review '+label+'.');
 return value;
}
function text(value,max,label,required=false,singleLine=false){
 if(value===undefined||value===null){if(required)fail('Complete '+label+'.');return '';}
 if(typeof value!=='string'||value.length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value)||singleLine&&/[\r\n\t]/.test(value))fail('Review '+label+'.');
 const result=value.trim();if(required&&!result)fail('Complete '+label+'.');return result;
}
function preferredDate(value){
 const date=text(value,10,'preferred date',false,true);if(!date)return '';
 if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||Number(date.slice(0,4))<1)fail('Choose a valid preferred date.');
 const stamp=Date.parse(date+'T12:00:00Z');if(!Number.isFinite(stamp)||new Date(stamp).toISOString().slice(0,10)!==date)fail('Choose a valid preferred date.');
 return date;
}
export function serviceRequestFields(body){
 object(body,['fields','serviceDetails','termsAccepted','botcheck'],'the service request');
 resolveAcceptedTerms(body.termsAccepted,body.fields);if(body.botcheck)fail('Terms acceptance and valid request required.');
 const raw=body.fields;if(!raw||typeof raw!=='object'||Array.isArray(raw))fail('Review your customer information.');
 // A service request must never inherit suit selections, a portfolio reference or files.
 for(const key of Object.keys(raw))if(/^(?:Design |Selected |Portfolio |Suit |Fabric |Shared Fabric|Preferred Colour|Colour Description|Pattern |Project Page|Picture Sharing)/.test(key)&&raw[key])fail('Remove tailoring selections from this service request.');
 for(const key of ['files','attachments','upload','uploads'])if(Object.hasOwn(raw,key))fail('This service request does not accept photograph files.');
 const details=object(body.serviceDetails,['version','service','items','handover','priority','afterHours'],'the service requirements');
 if(details.version!==1||!Object.hasOwn(serviceLabels,details.service))fail('Choose an approved alteration or garment-care request.');
 if(raw.Service!==undefined&&raw.Service!==serviceLabels[details.service])fail('The service and its requirements must match.');
 if(!['standard','express'].includes(details.priority))fail('Choose a valid service priority.');
 if(typeof details.afterHours!=='boolean')fail('Review your after-hours preference.');
 if(!Array.isArray(details.items)||!details.items.length||details.items.length>20)fail('Add between one and twenty garment entries.');
 let quantity=0,combined=false;
 const items=details.items.map((rawItem,index)=>{
  const label='garment entry '+(index+1),item=object(rawItem,['garment','other','quantity','work','condition','fitting','care','repairs'],label);
  if(!Object.hasOwn(garmentLabels,item.garment)||!Number.isInteger(item.quantity)||item.quantity<1||item.quantity>9999)fail('Review the garment type and quantity in '+label+'.');
  quantity+=item.quantity;if(quantity>9999)fail('Contact Customer Support to discuss this garment quantity.');
  const other=text(item.other,160,'the garment description in '+label,item.garment==='other',true);if(item.garment!=='other'&&other)fail('Use Other garment for a custom garment description.');
  const work=text(item.work,1000,'the work required in '+label,details.service==='alterations'),condition=text(item.condition,1000,'the garment condition in '+label,true),repairs=text(item.repairs,1000,'the requested alterations or repairs in '+label);
  if(details.service==='garment-care'&&work||details.service==='alterations'&&repairs)fail('Keep alteration requirements in the applicable service field.');
  if(!Object.hasOwn(fittingLabels,item.fitting))fail('Choose the fitting requirements in '+label+'.');
  if(details.service==='garment-care'&&!repairs&&item.fitting!=='none')fail('Request alterations or repairs before choosing a garment-care fitting.');
  if(!Array.isArray(item.care)||item.care.length>3||new Set(item.care).size!==item.care.length||item.care.some(value=>!Object.hasOwn(careLabels,value)))fail('Choose the care services in '+label+'.');
  if(details.service==='garment-care'&&!item.care.length)fail('Choose at least one care assessment in '+label+'.');
  if(details.service==='alterations'&&item.care.length||details.service==='garment-care'&&repairs)combined=true;
  return {garment:item.garment,other,quantity:item.quantity,work,condition,repairs,fitting:item.fitting,care:item.care};
 });
 const handover=object(details.handover,['method','address'],'collection or delivery arrangements');
 if(!Object.hasOwn(handoverLabels,handover.method))fail('Choose collection or delivery arrangements.');
 const address=text(handover.address,500,'the collection-and-return address',handover.method==='collection-return');
 const message=text(raw['Customer Message'],4000,'additional information'),name=text(raw['Full Name'],160,'your full name',true,true),phone=text(raw['Phone Number'],40,'your phone number',true,true),email=text(raw['Email Address'],254,'your email address',false,true),location=text(raw.Location,160,'your location',true,true),date=preferredDate(raw['Preferred Date']);
 const fields=validateFields({'Full Name':name,'Phone Number':phone,'Email Address':email,Location:location,Service:serviceLabels[details.service],'Order Priority':details.priority==='express'?'Express Priority':'Standard Priority',Quantity:String(quantity),'Customer Message':message||'Please review the garment requirements below.'});
 fields['Request Type']='quotation';fields['Service Experience']='Standard Service';fields['Total Garments']=String(quantity);fields['Garment Entry Count']=String(items.length);
 fields['Service Request Scope']=combined?'Combined Repair & Care':'Single service request';
 fields['Garment Requirements']=items.map((item,index)=>[
  (index+1)+'. '+garmentLabels[item.garment]+(item.other?' — '+item.other:'')+' | Quantity: '+item.quantity,
  'Condition: '+item.condition,
  ...(item.work?['Alterations / repairs requested: '+item.work]:[]),
  ...(item.care.length?['Care requested: '+item.care.map(key=>careLabels[key]).join('; ')]:[]),
  ...(item.repairs?['Additional alterations / repairs requested: '+item.repairs]:[]),
  'Fitting: '+fittingLabels[item.fitting]
 ].join('\n')).join('\n\n');
 fields['Handover Preference']=handoverLabels[handover.method];
 if(handover.method==='collection-return'){
  fields['Collection and Return Address']=address;
  const amount=commercial.serviceTransport.kigaliCollectionReturnRwf;
  fields['Transport Guidance']=amount.toLocaleString('en-US')+' RWF total for eligible Kigali collection and return. The same combined alteration-and-care order is not charged twice. Location eligibility and any other transport arrangement require quotation confirmation; no charge is automatically added.';
 }else fields['Transport Guidance']='The team will confirm the requested handover arrangements. Collection-and-return charges are not automatically applied.';
 fields['After-hours Request']=details.afterHours?'Requested; subject to availability and quotation confirmation':'Not requested';
 if(details.afterHours)fields['After-hours Guidance']='Any applicable after-hours work and charge must be assessed and agreed in the quotation; no surcharge is automatically added.';
 if(date){fields['Preferred Date']=date;fields['Preferred Date Status']='Requested only; inspection, fitting requirements, operating hours and capacity determine the confirmed completion arrangements.';}
 if(details.priority==='express')fields['Express Assessment Status']='Express requested for staff assessment only. The team must confirm availability, final pricing, any applicable agreed Express charge and completion before acceptance or payment. This enquiry does not confirm a completion deadline.';
 fields['Quotation Status']='Garment suitability, work, optional services, itemized pricing and timing require assessment and customer agreement. No extra service or discount is applied automatically.';
 fields.Consent='Terms & Conditions and Privacy Policy accepted; request for human review only';
 return fields;
}
