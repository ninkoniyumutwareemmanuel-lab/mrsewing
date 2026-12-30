/* Email-only selected-design validation. No files, private records, payments or reservations. */
import {validateFields} from '../../scripts/edge/customer-requests.mjs';
import {applyEffectiveTerms,resolveAcceptedTerms} from './terms-consent.js';
import {fabrics} from '../../scripts/edge/request-data.mjs';
import {colours,patterns} from './fabric-preferences.js';
import {validateQuotationDetails,applyQuotationDetails,specialOrderFields,directSuitOrderFields} from './quotation-details.js';
import {serviceRequestFields} from './service-details.js';
import {prepareUniversalQuotation,submitUniversalQuotation,submitCanonicalEnquiry} from './universal-quotation.js';
const TIME_ZONE='Africa/Kigali (UTC+02:00)';
const friendly=name=>String(name).replace(/\s*[—·-]\s*MS-\d+\b/g,'').trim();
const reply=(status,body)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow','X-Content-Type-Options':'nosniff'}});
const notSent=(status,error)=>reply(status,{success:false,code:'SUBMISSION_NOT_SENT',retryAllowed:true,operatorFollowUp:false,error});
function checkFabric(fields){
 if(fields['Fabric Choice']==='Customer fabric choice'){const f=Object.hasOwn(fabrics,fields['Fabric Reference']||'')?fabrics[fields['Fabric Reference']]:null;if(!f||fields['Suit Audience']&&f.category!==fields['Suit Audience'])throw Error('Choose an approved fabric for this suit category or request advice.');fields['Selected Fabric']=f.name;fields['Fabric Category']=f.category==='women'?'Women’s Suits':'Men’s Suits';fields['Fabric Tier']='Tier '+f.tier;fields['Fabric Availability']='Availability and final quotation require confirmation';}
 else if(fields['Fabric Choice']==='Help Me Choose Fabric'){for(const k of ['Fabric Reference','Selected Fabric','Fabric Category','Fabric Tier'])delete fields[k];fields['Fabric Assistance']='Requested';}else if(fields['Fabric Choice']==='Customer-Supplied Fabric'){for(const k of ['Fabric Reference','Selected Fabric','Fabric Category','Fabric Tier','Fabric Assistance'])delete fields[k];fields['Fabric Preference']='Customer-Supplied Fabric';fields['Fabric Availability']='Customer-supplied fabric suitability requires assessment';}else throw Error('Complete fabric selection or request fabric advice.');
 return fields;
}
function sharedPreference(raw,{special=false}={}){
 if(!raw||typeof raw!=='object'||Array.isArray(raw)||Object.keys(raw).some(k=>!['choice','fabricRef','colour','colourDescription','pattern'].includes(k)))throw Error('Review your shared fabric and colour preference.');
 const value={};for(const key of ['choice','fabricRef','colour','colourDescription','pattern']){if(raw[key]!==undefined&&(typeof raw[key]!=='string'||raw[key].length>({choice:8,fabricRef:64,colour:40,colourDescription:80,pattern:64})[key]||/[\u0000-\u001f\u007f]/.test(raw[key])))throw Error('Review your shared fabric and colour preference.');value[key]=(raw[key]||'').trim();}
 if(!['now','advice','own'].includes(value.choice))throw Error('Choose one fabric preference for your enquiry.');
 if(value.choice!=='now'){if(value.fabricRef||value.colour||value.colourDescription||value.pattern)throw Error('Clear the selected fabric and colour when requesting advice or supplying your own fabric.');return value;}
 if(value.fabricRef&&!Object.hasOwn(fabrics,value.fabricRef)||!special&&!value.fabricRef)throw Error('Choose an approved fabric reference.');
 if(value.colour&&!Object.hasOwn(colours,value.colour)||!special&&!value.colour)throw Error('Choose a preferred colour.');
 if(value.pattern&&!Object.hasOwn(patterns,value.pattern))throw Error('Choose an approved pattern reference.');
 if(value.colour==='other'){
  if(value.colourDescription&&!/^[\p{L}\p{N} .,'’()/+#-]{1,80}$/u.test(value.colourDescription))throw Error('Describe your preferred colour using up to 80 letters, numbers and basic colour punctuation.');
 }else if(value.colourDescription)throw Error('Use Other Colour for a custom colour description.');
 return value;
}
function applySharedPreference(fields,value){
 // Server-owned labels replace every untrusted/redundant legacy fabric field.
 for(const key of ['Fabric Reference','Selected Fabric','Fabric Category','Fabric Tier','Fabric Availability','Fabric Assistance','Fabric Preference','Preferred Colour','Preferred Colour Reference','Colour Description','Fabric Collection','Pattern & Texture','Pattern Reference'])delete fields[key];
 fields['Fabric Preference Scope']='Whole selected-design enquiry; suitability assessed for each garment';
 fields['Shared Fabric Preference']=value.choice==='now'?'I Want to Choose a Fabric':value.choice==='own'?'I Have My Own Fabric':'Help Me Choose a Fabric';
 fields['Fabric Choice']=value.choice==='now'?'Customer fabric choice':value.choice==='own'?'Customer-Supplied Fabric':'Help Me Choose Fabric';
 if(value.choice==='now'){
  const fabric=fabrics[value.fabricRef],colour=colours[value.colour];if(fabric){fields['Fabric Reference']=value.fabricRef;fields['Selected Fabric']=fabric.name;if(fabric.collection){fields['Fabric Collection']=fabric.collection;fields['Fabric Category']='All customers; textile reference collection';}else{fields['Fabric Category']=fabric.category==='women'?'Women’s collection reference':'Men’s collection reference';fields['Fabric Tier']='Tier '+fabric.tier+' / Quality '+fabric.tier;}}
  if(value.pattern){fields['Pattern Reference']=value.pattern;fields['Pattern & Texture']=patterns[value.pattern].name;}
  if(colour){fields['Preferred Colour Reference']=value.colour;fields['Preferred Colour']=colour.name+(value.colour==='other'&&value.colourDescription?' — '+value.colourDescription:'');}if(value.colour==='other'&&value.colourDescription)fields['Colour Description']=value.colourDescription;
  fields['Fabric Availability']='Exact material, suitability, colour and availability require confirmation. Swatches are illustrative and may differ from actual fabric shades.';
 }else if(value.choice==='own'){fields['Fabric Preference']='Customer-Supplied Fabric';fields['Fabric Availability']='Customer-supplied fabric suitability requires assessment';}
 else fields['Fabric Assistance']='Requested';
 return fields;
}
function customerRequirements(raw,{city}={}){
 if(!raw||Array.isArray(raw)||typeof raw!=='object')throw Error('Invalid request fields.');
 const required=(key,max)=>{const value=raw[key];if(typeof value!=='string'||!value.trim()||value.length>max||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value))throw Error('Complete '+key.toLowerCase()+'.');return value.trim();};
 for(const [key,max]of [['Full Name',160],['Phone Number',40],['Email Address',254]]){const value=raw[key];if(value!==undefined&&(typeof value!=='string'||value.length>max||/[\u0000-\u001f\u007f]/.test(value)))throw Error('Review '+key.toLowerCase()+'.');}
 const country=required('Country',160),delivery=city===undefined?required('Delivery Location / Address',500):'',date=required('Requested Completion Date',10),time=required('Requested Completion Time',5);
 const match=/^(\d{4})-(\d{2})-(\d{2})$/.exec(date);
 if(!match)throw Error('Enter a valid requested completion date.');
 const year=Number(match[1]),month=Number(match[2]),day=Number(match[3]),leap=year%4===0&&(year%100!==0||year%400===0),days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];
 if(year<1||month<1||month>12||day<1||day>days[month-1])throw Error('Enter a valid requested completion date.');
 if(!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(time))throw Error('Enter a valid requested completion time in Kigali time.');
 if(raw['Requested Completion Time Zone']!==undefined&&raw['Requested Completion Time Zone']!==TIME_ZONE)throw Error('Use Kigali time (Africa/Kigali, UTC+02:00) for the requested deadline.');
 // The legacy Location key remains for existing provider/contact handling; no delivery promise is made.
 return {...raw,Country:country,'Delivery Location / Address':delivery,Location:city===undefined?delivery:city+', '+country,'Requested Completion Date':date,'Requested Completion Time':time,'Requested Completion Time Zone':TIME_ZONE};
}
function selectedFields(raw){
 const fields=validateFields(raw,{selectedSuit:true});
 for(const key of ['Order Priority','After-hours Request','Garment Type','Other Garment','Fabric Preferences','Preferred Date','Preferred Time'])delete fields[key];
 return checkFabric(fields);
}
export async function handleSelected(request,key,fetcher=fetch,now=Date.now(),developmentContext){
 const url=new URL(request.url),host=url.hostname;if(!['mrsewingfashion.com','mrsewing-staging.pages.dev','localhost','127.0.0.1'].includes(host)&&!host.endsWith('.mrsewing-staging.pages.dev'))return notSent(403,'Unrecognised website.');
 if(request.method!=='POST')return notSent(405,'POST required.');if(request.headers.get('Origin')&&request.headers.get('Origin')!==url.origin)return notSent(403,'Submit from this website.');
 if(request.headers.get('Content-Type')?.split(';')[0]!=='application/json')return notSent(415,'Only a text-based JSON request is supported. No photograph files are accepted.');
 let fields,universal,legacyRequestId;try{const reader=request.body?.getReader();if(!reader)throw Error('Request required.');let total=0;const parts=[];while(true){const chunk=await reader.read();if(chunk.done)break;total+=chunk.value.length;if(total>30000){await reader.cancel();return notSent(413,'Request too large.');}parts.push(chunk.value);}const bytes=new Uint8Array(total);let offset=0;for(const part of parts){bytes.set(part,offset);offset+=part.length;}const body=JSON.parse(new TextDecoder().decode(bytes));if(!body||typeof body!=='object'||Array.isArray(body))throw Error('Invalid request.');resolveAcceptedTerms(body.termsAccepted,body.fields);if(body.botcheck)throw Error('Terms acceptance and valid request required.');
 if(body.universalQuotation===undefined&&body.requestId!==undefined){if(typeof body.requestId!=='string'||!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(body.requestId))throw Error('Use a valid enquiry request reference.');legacyRequestId=body.requestId.toLowerCase();delete body.requestId;}
 if(body.universalQuotation!==undefined){
  universal=prepareUniversalQuotation(body,{host,developmentContext,now});fields=universal.fields;
 }else if(body.serviceDetails!==undefined){
  fields=serviceRequestFields(body);
 }else{
 const v2=body.quotationDetails===undefined?null:validateQuotationDetails(body.quotationDetails,body.fields||{},now),special=v2?.mode==='special',direct=v2?.mode==='direct-suit';
 if(body.fields?.Service!=='Custom Tailoring & Suits'||body.fields?.['Design Order Type']!==(direct?'Direct Suit Enquiry':special?'Special Order':'Standard Order')||!special&&!direct&&(!body.fields?.['Design Reference']||!body.fields?.['Selected Photograph URL']))throw Error('Choose the tailoring order and complete its requirements.');
 // Location components are validated separately; applyQuotationDetails rebuilds their full combined label.
 if(direct){
  if(body.selections!==undefined||body.files!==undefined||body.attachments!==undefined||['Design Reference','Selected Photograph URL','Selected Photograph URLs','Design Image','Design Link','Portfolio Reference','Selected Designs'].some(name=>body.fields[name]))throw Error('Direct suit enquiries use your requirements or design advice, not website selections or file attachments.');
  const order=directSuitOrderFields(body.fields),raw=customerRequirements(body.fields,{city:v2.city});
  fields=validateFields({...raw,Location:v2.city,Quantity:order.quantity,'Customer Message':order.description||'Direct suit enquiry','Order Priority':'Standard Priority'});
  for(const name of ['Order Priority','After-hours Request','Fabric Preferences','Preferred Date','Preferred Time','Design Reference','Design Name','Design Link','Design Image','Selected Photograph URL','Portfolio Reference','Garment Type','Other Garment','Suit Category','Suit Category Reference'])delete fields[name];
  fields.Country=raw.Country;fields['Requested Completion Date']=raw['Requested Completion Date'];fields['Requested Completion Time']=raw['Requested Completion Time'];fields['Requested Completion Time Zone']=TIME_ZONE;
  fields['Suit Audience']=order.audienceLabel;fields['Suit Type']=order.typeLabel;fields['Suit Style']=order.styleLabel;fields['Design Assistance']=order.referenceLabel;fields['Design Description']=order.description;fields['Additional Information']=order.additional;fields['Total Garments']=order.quantity;fields['Selected Design Count']='0';
  const choices={'Customer fabric choice':'now','Help Me Choose Fabric':'advice','Customer-Supplied Fabric':'own'},choice=choices[body.fields['Fabric Choice']];
  const pref=body.fabricPreference===undefined?sharedPreference({choice,fabricRef:choice==='now'?body.fields['Fabric Reference']||'':'',colour:'',colourDescription:''},{special:true}):sharedPreference(body.fabricPreference,{special:true});
  if(pref.choice==='now'&&!pref.fabricRef)throw Error('Choose an approved fabric or request fabric advice.');
  if(pref.choice==='now'&&['men','women'].includes(order.audience)&&fabrics[pref.fabricRef]?.category!==order.audience&&!fabrics[pref.fabricRef]?.collection)throw Error('Choose a fabric for the selected suit audience or request fabric advice.');
  applySharedPreference(fields,pref);fields['Fabric Preference Scope']='Direct suit enquiry; material suitability assessed for the requested suit';fields['Picture Sharing']=order.reference==='reference'?'Share your reference pictures separately through WhatsApp; attach pictures manually and press Send. No files accompany this request.':'Design advice requested; no website photograph or picture upload is required.';
 }else if(special){
  if(body.selections!==undefined||body.fields?.['Design Reference']||body.fields?.['Selected Photograph URL']||body.fields?.['Portfolio Reference'])throw Error('Special Tailoring uses your garment description, not selected website photographs.');
  const order=specialOrderFields(body.fields),raw=customerRequirements(body.fields,{city:v2.city});
  fields=validateFields({...raw,Location:v2.city,Quantity:order.quantity,'Customer Message':order.description,'Order Priority':'Standard Priority'});
  for(const name of ['Order Priority','After-hours Request','Fabric Preferences','Preferred Date','Preferred Time','Design Reference','Design Name','Design Link','Design Image','Selected Photograph URL','Portfolio Reference','Garment Type','Other Garment'])delete fields[name];
  fields.Country=raw.Country;fields['Requested Completion Date']=raw['Requested Completion Date'];fields['Requested Completion Time']=raw['Requested Completion Time'];fields['Requested Completion Time Zone']=TIME_ZONE;
  fields['Garment Type']=order.label;if(order.other)fields['Other Garment']=order.other;fields['Design Description']=order.description;fields['Additional Information']=order.additional;fields['Total Garments']=order.quantity;fields['Selected Design Count']='0';
  const choices={'Customer fabric choice':'now','Help Me Choose Fabric':'advice','Customer-Supplied Fabric':'own'},choice=choices[body.fields['Fabric Choice']];
  const pref=body.fabricPreference===undefined?sharedPreference({choice,fabricRef:choice==='now'?body.fields['Fabric Reference']||'':'',colour:'',colourDescription:''},{special:true}):sharedPreference(body.fabricPreference,{special:true});
  applySharedPreference(fields,pref);fields['Fabric Preference Scope']='Special Tailoring enquiry; material suitability assessed for the requested garment';fields['Picture Sharing']='Reference photographs may be shared separately through the approved Terms-gated WhatsApp process; no file upload.';
 }else{
 const raw=customerRequirements(body.fields,v2?{city:v2.city}:{}),shared=body.fabricPreference===undefined?null:sharedPreference(body.fabricPreference);
 // Shared choices are validated once, independently of a reference photograph's audience.
 const validateSelected=data=>selectedFields(shared?{...data,'Fabric Choice':'Help Me Choose Fabric','Fabric Reference':''}:data);
 fields=validateSelected(raw);
 if(body.selections!==undefined){
  if(!Array.isArray(body.selections)||!body.selections.length||body.selections.length>50)throw Error('Select between one and fifty approved design references.');
  const seen=new Set(),rows=[];let quantity=0;
  for(const item of body.selections){
   if(!item||typeof item!=='object'||Array.isArray(item)||!Number.isInteger(item.quantity)||item.quantity<1||item.quantity>9999||!shared&&!['now','advice','own'].includes(item.fabricChoice))throw Error('Review the design quantities and fabric preferences.');
   const choice=item.fabricChoice==='now'?'Customer fabric choice':item.fabricChoice==='own'?'Customer-Supplied Fabric':'Help Me Choose Fabric';
   const row=validateSelected({...raw,'Design Reference':item.design,'Selected Photograph URL':item.photo,'Design Image':item.photo,'Portfolio Reference':item.project||'',Quantity:String(item.quantity),'Fabric Choice':choice,'Fabric Reference':item.fabricRef||''});
   if(seen.has(row['Selected Photograph URL']))throw Error('Remove duplicate photographs and adjust the garment quantity instead.');seen.add(row['Selected Photograph URL']);quantity+=item.quantity;rows.push(row);
  }
  if(quantity>9999)throw Error('Contact Customer Support to discuss this garment quantity.');
  if(shared)fields={...rows[0]};
  fields.Quantity=String(quantity);fields['Total Garments']=String(quantity);fields['Selected Design Count']=String(rows.length);
  fields['Selected Design IDs']=rows.map((r,i)=>(i+1)+'. '+r['Design Reference']).join('\n');
  fields['Selected Photograph URLs']=rows.map(r=>r['Selected Photograph URL']).join('\n');
  fields['Selected Designs']=rows.map((r,i)=>(i+1)+'. '+friendly(r['Design Name'])+' | Quantity: '+r.Quantity+' | Photograph: '+r['Selected Photograph URL']+' | Page: '+r['Design Link']+(shared?'':' | Fabric: '+(r['Selected Fabric']||r['Fabric Preference']||r['Fabric Choice']))).join('\n');
 }else{
  fields['Total Garments']=fields.Quantity;fields['Selected Design Count']='1';fields['Selected Design IDs']='1. '+fields['Design Reference'];fields['Selected Photograph URLs']=fields['Selected Photograph URL'];fields['Selected Designs']='1. '+friendly(fields['Design Name'])+' | Quantity: '+fields.Quantity+' | Photograph: '+fields['Selected Photograph URL']+' | Page: '+fields['Design Link']+(shared?'':' | Fabric: '+(fields['Selected Fabric']||fields['Fabric Preference']||fields['Fabric Choice']));
 }
 if(shared)applySharedPreference(fields,shared);
 if(v2)fields['Additional Information']=body.fields['Additional Information']??body.fields['Customer Message']??'';
 fields['Design Name']=friendly(fields['Design Name']);
 }
 if(v2){applyQuotationDetails(fields,v2,Number(fields.Quantity));delete fields['Customer Message'];}
 fields['Requested Completion Deadline']=fields['Requested Completion Date']+' '+fields['Requested Completion Time']+' '+TIME_ZONE;fields['Deadline Status']='Requested only; feasibility and completion date/time require business confirmation.';
 fields.Consent=v2?'Terms & Conditions and Privacy Policy accepted; request for human review only':'Terms accepted; request for human review only';
 }
 applyEffectiveTerms(fields,body.termsAccepted);
 }catch(error){if(error.code==='TERMS_REVIEW_REQUIRED')return reply(400,{success:false,code:'SUBMISSION_NOT_SENT',termsReviewRequired:true,retryAllowed:true,operatorFollowUp:false,error:error.message});return notSent(400,error instanceof SyntaxError?'Invalid request.':error.message);}
 if(!key)return notSent(503,'Submission is not configured. No request was confirmed.');
 const send=async(providerFields,acknowledgement)=>{
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),15000);try{const r=await fetcher('https://api.web3forms.com/submit',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify({access_key:key,subject:universal?'My Quotation Request - Mr Sewing':providerFields['Service Request Scope']?(providerFields.Service==='Clothing Alterations & Repairs'?'Alterations & Repairs':'Garment Care')+' Quotation Request - Mr Sewing':providerFields['Design Order Type']==='Direct Suit Enquiry'?'Direct Suit Quotation Request - Mr Sewing':providerFields['Design Order Type']==='Special Order'?'Special Tailoring Quotation Request - Mr Sewing':'Selected Design Quotation Request - Mr Sewing',from_name:'Mr Sewing Website',...providerFields,...(providerFields['Email Address']?{replyto:providerFields['Email Address']}:{}),botcheck:''}),signal:controller.signal});const result=await r.json();
 // A 5xx, missing/invalid acknowledgement or transport interruption can follow
 // acceptance. Only an explicit non-5xx rejection is safe to retry automatically.
 if(r.ok&&result?.success===true)return {status:200,deliveryState:'accepted',body:acknowledgement||{success:true}};
 if(r.status<500&&result?.success===false)return {status:502,deliveryState:'rejected',body:{success:false,error:'The submission service did not confirm acceptance.'}};
 return {status:502,deliveryState:'uncertain',body:{success:false,error:'We could not confirm submission. It may have arrived; contact Customer Support before retrying.'}};
 }catch{return {status:502,deliveryState:'uncertain',body:{success:false,error:'We could not confirm submission. It may have arrived; contact Customer Support before retrying.'}};}finally{clearTimeout(timer);}
 };
 const result=universal?await submitUniversalQuotation(universal,send,now):legacyRequestId?await submitCanonicalEnquiry({requestId:legacyRequestId,fields,normalized:{fields}},send,now):await send(fields);return reply(result.status,result.body);
}
