import {resolveAcceptedTerms} from './terms-consent.js';
/* Existing email intake extension. No orders, payment verification, files or reservations.
 * Retry protection is bounded to this isolate; it is not durable cross-isolate deduplication.
 */
import {validateFields} from '../../scripts/edge/customer-requests.mjs';
import {validateConfiguration,summarizeQuotation,customizationFields} from '../../scripts/edge/universal-quotation-engine.mjs';
import {quotationCatalogue} from './universal-quotation-data.js';

const TIME_ZONE='Africa/Kigali (UTC+02:00)';
const MAX_TOKENS=256,MAX_IN_FLIGHT=64,TOKEN_TTL=30*60*1000;
const tokens=new Map(),inFlight=new Map();
const fail=message=>{throw Error(message);};
const record=(value,keys,label)=>{
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).some(key=>!keys.includes(key)))fail('Review '+label+'.');
 return value;
};
function text(value,max,label,{required=false,singleLine=false}={}){
 if(value===undefined){if(required)fail('Complete '+label+'.');return '';}
 if(typeof value!=='string'||value.length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value)||singleLine&&/[\r\n\t]/.test(value))fail('Review '+label+'.');
 const clean=value.trim();if(required&&!clean)fail('Complete '+label+'.');return clean;
}
function date(value,label){
 const clean=text(value,10,label,{singleLine:true});if(!clean)return '';
 if(!/^\d{4}-\d{2}-\d{2}$/.test(clean)||Number(clean.slice(0,4))<1)fail('Choose a valid '+label+'.');
 const stamp=Date.parse(clean+'T12:00:00Z');
 if(!Number.isFinite(stamp)||new Date(stamp).toISOString().slice(0,10)!==clean)fail('Choose a valid '+label+'.');
 return clean;
}
function contact(raw,now){
 record(raw,['Full Name','Phone Number','Email Address','Country','Location','Delivery Location / Address','Requested Completion Date','Requested Completion Time','Requested Completion Time Zone','Customer Message'],'your customer information');
 const name=text(raw['Full Name'],160,'your full name',{required:true,singleLine:true}),phone=text(raw['Phone Number'],40,'your phone number',{required:true,singleLine:true}),email=text(raw['Email Address'],254,'your email address',{singleLine:true}),country=text(raw.Country,160,'your country',{required:true,singleLine:true}),location=text(raw.Location,160,'your location',{singleLine:true}),address=text(raw['Delivery Location / Address'],500,'your delivery location or address'),message=text(raw['Customer Message'],4000,'additional information');
 // Reuse the existing approved contact validator with server-owned service context.
 const fields=validateFields({'Full Name':name,'Phone Number':phone,'Email Address':email,Location:location||country,Service:'Custom Tailoring & Suits','Order Priority':'Standard Priority',Quantity:'1','Customer Message':message||'Please review My Quotation requirements below.'});
 fields.Country=country;if(address)fields['Delivery Location / Address']=address;
 const preferred=date(raw['Requested Completion Date'],'requested completion date'),time=text(raw['Requested Completion Time'],5,'requested completion time',{singleLine:true});
 if(Boolean(preferred)!==Boolean(time)||time&&!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(time))fail('Choose a valid requested completion date and time.');
 if(raw['Requested Completion Time Zone']!==undefined&&raw['Requested Completion Time Zone']!==TIME_ZONE)fail('Use Kigali time for the requested completion date and time.');
 if(preferred&&Date.parse(preferred+'T'+time+':00+02:00')<=now)fail('Choose a requested completion date and time in the future, in Kigali time.');
 if(preferred){fields['Requested Completion Date']=preferred;fields['Requested Completion Time']=time;fields['Requested Completion Time Zone']=TIME_ZONE;fields['Requested Completion Deadline']=preferred+' '+time+' '+TIME_ZONE;fields['Deadline Status']='Requested only; feasibility and the confirmed date and time require human review.';}
 return fields;
}
function groupFields(raw,required,now){
 if(raw===undefined){if(required)fail('Complete the group name, group type, contact role and measurement arrangements.');return {};}
 record(raw,['organisationName','organisationType','contactRole','measurementArrangements','requestedCompletionDate','requirements','garmentSpecifications','sizeList','logoRequirements','fabricPreference','sampleReference','location'],'the group requirements');
 const value={};
 for(const [key,max,label]of [['organisationName',160,'the organisation or personal group name'],['organisationType',100,'the organisation or group type'],['contactRole',160,'your group contact role'],['measurementArrangements',1000,'the group measurement arrangements'],['requirements',2000,'the group requirements'],['garmentSpecifications',1000,'group garment quantities and specifications'],['sizeList',1000,'the group size list'],['logoRequirements',500,'group logo requirements'],['fabricPreference',500,'group fabric preferences'],['sampleReference',500,'the sample reference link'],['location',500,'the group location']])value[key]=text(raw[key],max,label,{required:required&&['organisationName','organisationType','contactRole','measurementArrangements'].includes(key),singleLine:['organisationName','organisationType','contactRole'].includes(key)});
 if(value.sampleReference){try{const u=new URL(value.sampleReference);if(!['http:','https:'].includes(u.protocol)||u.username||u.password)fail('Use a public HTTP or HTTPS sample reference link.');}catch{fail('Use a public HTTP or HTTPS sample reference link.');}}
 value.requestedCompletionDate=date(raw.requestedCompletionDate,'group requested completion date');
 if(value.requestedCompletionDate&&value.requestedCompletionDate<new Date(now+2*60*60*1000).toISOString().slice(0,10))fail('Choose a current or future group requested completion date, in Kigali time.');
 return value;
}
const lookup=(rows,id)=>Array.isArray(rows)?rows.find(row=>row.id===id):undefined;
const canonicalURL=value=>value?(value.startsWith('/')?'https://mrsewingfashion.com'+value:value):'';
const labels=(rows,ids)=>(ids||[]).map(id=>lookup(rows,id)?.name||id).join('; ');
const money=value=>Number(value).toLocaleString('en-US')+' RWF';
const customizationDescription=(categoryId,value,catalogue)=>customizationFields(categoryId,catalogue).filter(row=>value?.[row.id]).map(row=>row.name+': '+row.choices.find(choice=>choice.id===value[row.id])?.name).join('; ');
function itemLines(item,index,catalogue,quote){
 const category=lookup(catalogue.categories,item.categoryId),design=lookup(catalogue.designs,item.designId),service=lookup(catalogue.services,item.kind==='garment'?'custom-tailoring':item.kind),fabric=lookup(catalogue.fabrics,item.fabric?.id),colour=lookup(catalogue.colours,item.fabric?.colourId),pattern=lookup(catalogue.patterns,item.fabric?.patternId);
 const lines=[(index+1)+'. '+(item.kind==='garment'?category?.name||'Custom Tailoring':service?.name||item.kind)+' | Quantity: '+item.quantity,'Configuration reference: '+item.id];
 if(item.kind==='garment'){
  if(item.styleContext)lines.push('Style preference: '+lookup(catalogue.categories,item.categoryId).styles.find(s=>s.id===item.styleContext).name);
  lines.push('Design source: '+({catalogue:'Approved website design reference',customer:'Customer reference shared separately; no files attached',advice:'Professional design advice requested'}[item.designSource]));
  if(design){lines.push('Design: '+design.name+' ['+design.id+']','Design page: '+canonicalURL(design.route));for(const image of design.images||[])if(image.src)lines.push('Design photograph: '+canonicalURL(image.src));}
  if(design&&item.cataloguePhoto){const link=new URL(canonicalURL(design.route));link.searchParams.set('viewPhoto',design.images[item.cataloguePhoto.index].src);lines.push('Selected design photograph: '+link.href);}
  lines.push('Fabric: '+(item.fabric?.choice==='select'?fabric?.name+' ['+fabric?.id+']':item.fabric?.choice==='own'?'Customer-supplied fabric; suitability requires assessment':'Fabric advice requested'));
  if(colour)lines.push('Colour preference: '+colour.name+' ['+colour.id+']');if(pattern)lines.push('Pattern reference: '+pattern.name+' ['+pattern.id+']');
  if(Object.keys(item.customization||{}).length)lines.push('Customization preferences for staff assessment (not guaranteed): '+customizationDescription(item.categoryId,item.customization,catalogue));
  for(const [index,component]of (item.components||[]).entries()){
   const category=lookup(catalogue.categories,component.categoryId),fabric=lookup(catalogue.fabrics,component.fabric?.id),colour=lookup(catalogue.colours,component.fabric?.colourId),pattern=lookup(catalogue.patterns,component.fabric?.patternId);
   lines.push('Outfit component '+(index+1)+': '+category?.name+' ['+component.categoryId+']','Requested component units per outfit (assessment only): '+component.quantity,'Component fabric: '+(component.fabric?.choice==='select'?fabric?.name+' ['+fabric?.id+']':component.fabric?.choice==='own'?'Customer fabric; suitability assessment required':'Fabric advice requested'));
   if(colour)lines.push('Component colour preference: '+colour.name+' ['+colour.id+']');if(pattern)lines.push('Component pattern reference: '+pattern.name+' ['+pattern.id+']');
   if(Object.keys(component.customization||{}).length)lines.push('Component customization preferences for staff assessment: '+customizationDescription(component.categoryId,component.customization,catalogue));
   if(component.requirements)lines.push('Component requirements: '+component.requirements);
   lines.push('Component quotation and billable manufactured garment count require staff assessment. Requested component units and reference photographs do not establish billable pieces.');
  }
 }else if(item.kind!=='onsite'){
  lines.push('Garment type: '+(lookup(service?.garments,item.categoryId)?.name||item.categoryId));
  if(item.serviceFabric){
   const material=lookup(catalogue.fabrics,item.serviceFabric.id)||lookup(catalogue.educationalFabrics,item.serviceFabric.id);
   lines.push('Existing garment fabric: '+(item.serviceFabric.choice==='known'?material?.name+' ['+material?.id+'] — information reference only; composition and treatment suitability require assessment':'Not Sure; material assessment requested'));
   if(item.serviceFabric.description)lines.push('Customer fabric description (unverified): '+item.serviceFabric.description);
  }
 }
 const options=item.options||{};
 if(options.priority)lines.push('Priority: '+(options.priority==='express'?'Express requested for staff assessment; availability, final pricing and completion require team confirmation before acceptance or payment. No completion deadline or turnaround is guaranteed.':'Standard requested'));
 if(options.workCodes?.length)lines.push('Alterations / repair assessment: '+labels(service?.workOptions,options.workCodes));
 if(options.careCodes?.length)lines.push('Care assessment: '+labels(service?.careOptions,options.careCodes));
 if(options.checkFix)lines.push('Check & Fix: condition assessment requested only; no chargeable repairs authorized.');
 if(options.washing)lines.push('Washing: treatment suitability and capability assessment requested; no guaranteed service or charge.');
 if(options.delivery)lines.push('Delivery / collection: requested for assessment; coverage, inclusion and any charge require confirmation.');
 if(options.groupOrder)lines.push('Group / organisation assessment requested.');
 if(item.requirements)lines.push('Customer requirements: '+item.requirements);
 if(item.appointment){
  const a=item.appointment,independent=a.purpose==='independent'&&!a.orderReference;
  lines.push('On-site purpose: '+(independent?'Independent appointment':'Order-linked assistance; eligibility requires staff verification'),'Region: '+(a.region==='kigali'?'Within Kigali':'Outside Kigali'),'Reserved duration: '+a.duration+' hour(s); travel excluded','Preferred appointment: '+a.date+' '+a.startTime+' '+TIME_ZONE,'Appointment address: '+a.address,'Participants: '+a.participants);
  if(a.workload)lines.push('Workload: '+a.workload);if(a.orderReference)lines.push('Order reference supplied for staff verification: '+a.orderReference);
  lines.push('Included package: '+labels(catalogue.onsite?.activities,(catalogue.onsite?.activities||[]).map(activity=>activity.id)));
  if(a.activities?.length)lines.push('Activities of particular interest: '+labels(catalogue.onsite?.activities,a.activities));
  lines.push(independent?'Independent appointment: 100% of the agreed appointment fee must be verified paid before attendance / dispatch. No payment instructions or appointment confirmation are issued by this enquiry.':'No complimentary, paid-order or transport benefit is granted by a customer claim; staff must verify the order and applicable rules.');
 }
 lines.push('Known item subtotal: '+(quote.knownSubtotal===0&&quote.amount===null?'No priced components confirmed; individual quotation required':money(quote.knownSubtotal)),'Item price status: '+quote.status);
 if(quote.discount)lines.push('Protected staging quantity estimate reduction: '+money(quote.discount));
 if(quote.unknowns?.length)lines.push('Outstanding item assessment: '+quote.unknowns.join('; '));
 return lines.join('\n');
}
/* No .pages.dev suffix grants experimental pricing. Production API is explicitly excluded.
 * A preview experiment must be opted into by trusted server code for one exact hostname.
 */
function stagingContext(host,context){
 if(['mrsewingfashion.com','www.mrsewingfashion.com','main.mrsewing-staging.pages.dev','mrsewing-staging.pages.dev'].includes(host))return false;
 if(['localhost','127.0.0.1'].includes(host))return true;
 return context?.stagingExperiment===true&&context.protectedPreviewHostname===host&&host.endsWith('.mrsewing-staging.pages.dev');
}
function publicSummary(summary){
 const amount=value=>Number.isFinite(value)&&value>=0?value:null;
 return {currency:'RWF',knownSubtotal:amount(summary.knownSubtotal),discount:amount(summary.discount),amount:amount(summary.amount),status:summary.status==='estimated'?'estimated':'quotation-required',unknowns:[...new Set(summary.unknowns)].slice(0,30).map(value=>String(value).slice(0,200)),garmentQuantity:summary.garmentQuantity,knownGarmentQuantity:summary.knownGarmentQuantity,manufacturedCountRequiresAssessment:summary.manufacturedCountRequiresAssessment,journey:summary.journey,paymentEnabled:false,appointmentConfirmed:false};
}
export function prepareUniversalQuotation(body,{host,developmentContext,now=Date.now()}={}){
 record(body,['universalQuotation','fields','groupDetails','termsAccepted','botcheck','requestId'],'My Quotation');
 resolveAcceptedTerms(body.termsAccepted,body.fields);if(body.botcheck!==''&&body.botcheck!==undefined)fail('Terms acceptance and a valid request are required.');
 if(typeof body.requestId!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(body.requestId))fail('Use a valid quotation request reference.');
 const raw=record(body.universalQuotation,['version','items'],'My Quotation');
 if(raw.version!==1||!Array.isArray(raw.items)||!raw.items.length||raw.items.length>50)fail('Add between one and fifty quotation entries.');
 const items=[],ids=new Set();
 for(const item of raw.items){const result=validateConfiguration(item,quotationCatalogue,{submission:true});if(!result.valid)fail(result.errors[0]||'Review your quotation configuration.');if(ids.has(result.value.id))fail('Use a separate reference for each quotation configuration.');ids.add(result.value.id);items.push(result.value);}
 for(const item of items)if(item.appointment&&Date.parse(item.appointment.date+'T'+item.appointment.startTime+':00+02:00')<Math.floor(now/60000)*60000)fail('Choose a current or future On-site appointment preference, in Kigali time. Availability still requires confirmation.');
 const staging=stagingContext(host,developmentContext),summary=summarizeQuotation(items,quotationCatalogue,{staging});
 if(!summary.valid)fail(summary.errors[0]||'Review your quotation entries.');
 const fields=contact(body.fields,now),group=groupFields(body.groupDetails,summary.journey==='group',now);
 fields.Service='Universal Service Quotation';delete fields['Order Priority'];
 const total=items.reduce((sum,item)=>sum+(item.kind==='onsite'||item.kind==='garment'&&lookup(quotationCatalogue.categories,item.categoryId)?.garment==='outfit'?0:item.quantity),0);
 fields.Quantity=summary.manufacturedCountRequiresAssessment?'Staff assessment required; known non-outfit garment units: '+total:String(total);
 fields['Total Garments']=fields.Quantity;fields['Newly Manufactured Garments']=summary.manufacturedCountRequiresAssessment?'Manufactured count requires staff assessment':String(summary.garmentQuantity);fields['Quotation Entry Count']=String(items.length);
 if(summary.manufacturedCountRequiresAssessment){fields['Known Newly Manufactured Garments']=String(summary.knownGarmentQuantity);fields['Outfit Count and Pricing Status']='Manufactured count requires staff assessment. Requested outfit/component quantities and photographs are not billable garment counts; component quotations and automatic manufacturing discounts await confirmation.';}
 fields['Quotation Journey']=summary.journey==='group'?'Special group assessment; every selection retained':summary.journey==='assessment'?'Manufactured count requires staff assessment; individual outfit enquiry':'Ordinary quotation assessment';
 fields['Quotation Selection Matrix']=items.map((item,index)=>itemLines(item,index,quotationCatalogue,summary.itemQuotes[index])).join('\n\n');
 fields['Known Subtotal RWF']=String(summary.knownSubtotal);fields['Staging Quantity Estimate Reduction RWF']=String(summary.discount);
 fields['Estimated Payable Amount']=summary.amount===null?'Individual quotation required; an unknown charge is not a zero charge.':money(summary.amount)+' estimate only; final pricing and acceptance require staff confirmation.';
 if(items.some(item=>['alterations','garment-care'].includes(item.kind)&&item.options.priority==='express'))fields['Express Assessment Status']='Express requested for staff assessment only. The team must confirm availability, final pricing and completion before acceptance or payment. No completion deadline or turnaround is guaranteed by this enquiry.';
 fields['Quantity Estimate Context']=staging?'Protected staging experiment only; not a binding production offer':'Production quantity-discount activation is disabled; any unresolved discount requires manual quotation';
 fields['Quotation Status']='Individual quotation required for outstanding work, fabric, tax, scope and applicable charges. This enquiry is not an agreed final price, order, paid order or appointment.';
 fields['Outstanding Quotation Items']=summary.unknowns.join('\n')||'Final scope, tax treatment, feasibility and customer agreement require confirmation.';
 fields['Payment Status']='Payment disabled. No verified final payable amount or approved recipient instructions are issued by this enquiry.';
 fields['Appointment Status']='Requested preferences only; availability, scope, eligibility and payment require human confirmation.';
 fields['Request Type']='quotation';fields.Consent='Terms & Conditions and Privacy Policy accepted; enquiry for human review only';
 if(Object.values(group).some(Boolean))fields['Group Requirements']=[['Group / organisation',group.organisationName],['Group type',group.organisationType],['Contact role',group.contactRole],['Measurement arrangements',group.measurementArrangements],['Requested completion date (unconfirmed)',group.requestedCompletionDate],['Garment quantities/specifications',group.garmentSpecifications],['Individual sizes',group.sizeList],['Logo requirements',group.logoRequirements],['Fabric/colours',group.fabricPreference],['Sample reference',group.sampleReference],['Group location',group.location],['Group requirements',group.requirements]].filter(([,value])=>value).map(([name,value])=>name+': '+value).join('\n');
 return {requestId:body.requestId.toLowerCase(),fields,quotation:publicSummary(summary),normalized:{items,fields,group,staging}};
}
function stable(value){if(Array.isArray(value))return '['+value.map(stable).join(',')+']';if(value&&typeof value==='object')return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stable(value[key])).join(',')+'}';return JSON.stringify(value);}
async function hash(value){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(stable(value))))].map(byte=>byte.toString(16).padStart(2,'0')).join('');}
export async function submitUniversalQuotation(prepared,send,now=Date.now()){
 const digest=await hash(prepared.normalized),id=prepared.requestId;
 // An uncertain delivery stays blocked for this isolate's lifetime. Expiring it
 // would silently permit a resend after the provider may have accepted mail.
 // The bounded cache fails closed at capacity; this is not durable deduplication.
 for(const [key,value]of tokens)if(value.expires<=now&&!value.uncertain&&!inFlight.has(key))tokens.delete(key);
 const existing=tokens.get(id);
 if(existing&&existing.hash!==digest)return {status:409,body:{success:false,code:'REQUEST_REFERENCE_CONFLICT',retryAllowed:false,operatorFollowUp:true,reference:existing.reference,error:'This request reference was already used for different requirements. Contact Customer Support with this reference before another submission.'}};
 if(existing?.acknowledgement)return {status:200,body:existing.acknowledgement};
 if(existing?.uncertain)return existing.uncertain;
 if(inFlight.has(id))return inFlight.get(id);
 if(inFlight.size>=MAX_IN_FLIGHT||!existing&&tokens.size>=MAX_TOKENS)return {status:503,body:{success:false,code:'SUBMISSION_NOT_SENT',retryAllowed:true,operatorFollowUp:false,error:'The enquiry service is busy. Keep your requirements and try again later.'}};
 const entry=existing||{hash:digest,expires:now+TOKEN_TTL,reference:'MSQ-'+new Date(now).toISOString().slice(0,10).replaceAll('-','')+'-'+crypto.randomUUID().toUpperCase()};tokens.set(id,entry);
 const reference=entry.reference,acknowledgement={success:true,reference,...(prepared.quotation===undefined?{}:{quotation:prepared.quotation})};
 const uncertain=()=>({status:502,body:{success:false,code:'SUBMISSION_UNCERTAIN',retryAllowed:false,operatorFollowUp:true,reference,error:'We could not confirm submission. It may have arrived. Contact Customer Support with this reference before any further submission.'}});
 const task=Promise.resolve().then(()=>send({...prepared.fields,'Request Reference':reference,'Request Token':id},acknowledgement)).then(result=>{
  // Keep only the digest and bounded customer-safe acknowledgement after acceptance.
  if(result?.status===200&&result.body?.success===true){entry.acknowledgement=acknowledgement;return {status:200,body:acknowledgement};}
  if(result?.deliveryState==='rejected')return {status:502,body:{success:false,code:'SUBMISSION_REJECTED',retryAllowed:true,operatorFollowUp:false,reference,error:'The submission service rejected this request. Review your details and retry with the same request reference.'}};
  entry.uncertain=uncertain();return entry.uncertain;
 }).catch(()=>{
  entry.uncertain=uncertain();return entry.uncertain;
 }).finally(()=>{inFlight.delete(id);});
 inFlight.set(id,task);return task;
}
// Tokenized legacy enquiries share the same bounded canonical-field guard.
// Their success response has a reference but no universal quotation summary.
export const submitCanonicalEnquiry=submitUniversalQuotation;
