/* Only a random token/reference is retained while acceptance is uncertain.
 * Contact fields and private body fingerprints stay in memory, never storage.
 */
window.MrEnquirySubmission||=function(storageKey){
 const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,reference=/^MSQ-\d{8}-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
 let pending=null,requestId='',requestKey='';
 try{const value=JSON.parse(sessionStorage.getItem(storageKey)||'null');if(value&&typeof value.requestId==='string'&&uuid.test(value.requestId)&&(value.reference===undefined||typeof value.reference==='string'&&reference.test(value.reference)))pending={requestId:value.requestId,...(value.reference?{reference:value.reference}:{})};}catch{}
 function write(){try{if(pending)sessionStorage.setItem(storageKey,JSON.stringify(pending));else sessionStorage.removeItem(storageKey);}catch{}}
 function tokenized(value){const key=JSON.stringify(value);if(requestKey!==key){requestKey=key;requestId=id();}return{...value,requestId};}
 function id(){if(crypto.randomUUID)return crypto.randomUUID();const bytes=crypto.getRandomValues(new Uint8Array(16));bytes[6]=(bytes[6]&15)|64;bytes[8]=(bytes[8]&63)|128;const hex=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');return hex.slice(0,8)+'-'+hex.slice(8,12)+'-'+hex.slice(12,16)+'-'+hex.slice(16,20)+'-'+hex.slice(20);}
 return{get locked(){return !!pending;},body:tokenized,providerBody(value){const {requestId,...fields}=tokenized(value);return{...fields,'Request Token':requestId};},providerOutcome(response,value){if(response?.ok===true&&value?.success===true)return 'accepted';if(Number.isInteger(response?.status)&&response.status>=200&&response.status<500&&value?.success===false)return 'rejected';return 'uncertain';},mark(value){pending={requestId:requestId||pending?.requestId||id(),...(typeof value==='string'&&reference.test(value)?{reference:value}:{})};write();},clear(){pending=null;write();},accepted(value){return value?.success===true&&typeof value.reference==='string'&&reference.test(value.reference);},retryable(value){return value?.success===false&&value.retryAllowed===true&&value.operatorFollowUp===false&&['SUBMISSION_REJECTED','SUBMISSION_NOT_SENT'].includes(value.code);},notice(){return 'Acceptance could not be confirmed. Your request may have arrived. Contact Customer Support before another submission to avoid a duplicate enquiry.'+(pending?.reference?' Support reference: '+pending.reference:pending?.requestId?' Request token: '+pending.requestId:'');}};
};

/* Curtain fields are independent of every garment/catalogue basket. No selection,
 * private address or contact value is read from or written to browser storage. */
(()=>{'use strict';
 const form=document.getElementById('curtainEnquiryForm');if(!form)return;
 const review=document.getElementById('curtainReview'),status=document.getElementById('curtainStatus'),success=document.getElementById('curtainSuccess'),send=review.querySelector('[data-curtain-send]'),edit=review.querySelector('[data-curtain-edit]');
 const submission=window.MrEnquirySubmission('mrsewing:curtain-enquiry-pending:v1');let pending=false,submitted=false,reviewed='';
 const names=['Neighborhood','Property','Project','Rooms','Windows','Existing Rod / Track','Preferred Date','Window Details','Full Name','Phone Number','Email Address'];
 const get=name=>form.elements.namedItem(name),value=name=>String(get(name)?.value||'').trim();
 function fields(){const out={Service:'Custom Curtains & Installation (Amarido)','Request Type':'Curtain quotation enquiry'};for(const key of names)if(value(key))out[key]=value(key);return out;}
 function valid(){
  for(const key of ['Neighborhood','Window Details','Full Name']){const input=get(key);input.setCustomValidity(value(key)&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value(key))?'':'Please complete this curtain enquiry detail.');}
  const phone=get('Phone Number'),digits=value('Phone Number').replace(/\D/g,'');phone.setCustomValidity(/^[+\d\s().-]{7,40}$/.test(value('Phone Number'))&&digits.length>=7&&digits.length<=15?'':'Enter a valid phone number including country code.');
  for(const key of ['Rooms','Windows']){const field=get(key),n=Number(field.value);field.setCustomValidity(Number.isInteger(n)&&n>=1&&n<=9999?'':'Enter a positive whole number.');}
  const date=get('Preferred Date'),v=date.value,stamp=Date.parse(v+'T12:00:00Z');date.setCustomValidity(!v||/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(stamp)&&new Date(stamp).toISOString().slice(0,10)===v?'':'Choose a valid preferred date.');
  return !value('botcheck')&&form.reportValidity();
 }
 function chat(){const out=fields();const text=['Hello Mr Sewing Fashion. I would like a quotation for custom curtains (Amarido).',...names.filter(k=>!['Full Name','Phone Number','Email Address'].includes(k)&&out[k]).map(k=>k+': '+out[k]),'Please confirm the measurement, fabric/style, sewing and hanging/installation arrangements.'].join('\n');
  const url='/whatsapp/?'+new URLSearchParams({text});for(const a of document.querySelectorAll('[data-curtain-chat],[data-service-contact="whatsapp"]'))a.href=url;
 }
 document.addEventListener('click',event=>{
  const anchor=event.target.closest?.('a');if(!anchor)return;const target=new URL(anchor.href,location.href),page=p=>p.replace(/index\.html$/,'');if(target.origin!==location.origin||target.hash!=='#curtain-enquiry'||page(target.pathname)!==page(location.pathname))return;
  event.preventDefault();event.stopImmediatePropagation();
  if(window.MrServiceInformation?.isOpen())window.MrServiceInformation.close();
  requestAnimationFrame(()=>requestAnimationFrame(()=>{if(location.hash!==target.hash)history.pushState({...history.state},'',location.pathname+location.search+target.hash);document.getElementById('curtain-enquiry').scrollIntoView({block:'start'});(submitted?success:!review.hidden?review:get('Neighborhood')).focus({preventScroll:true});}));
 },true);
 form.addEventListener('input',event=>{event.target.setCustomValidity?.('');chat();});form.addEventListener('change',chat);chat();
 const trigger=form.querySelector('button[type="submit"]');trigger.disabled=false;
 form.addEventListener('submit',event=>{event.preventDefault();if(pending||submitted)return;if(!valid())return;reviewed=JSON.stringify(fields());const dl=review.querySelector('dl');dl.replaceChildren();for(const [key,val]of Object.entries(fields())){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=key;dd.textContent=val;dl.append(dt,dd);}form.hidden=true;review.hidden=false;review.style.scrollMarginTop=((document.getElementById('site-header')?.getBoundingClientRect().height||100)+16)+'px';review.scrollIntoView({block:'start',behavior:'instant'});review.focus({preventScroll:true});});
 edit.addEventListener('click',()=>{if(pending)return;review.hidden=true;form.hidden=false;get('Neighborhood').focus();});
 if(submission.locked){status.textContent=submission.notice();send.disabled=true;}
 send.addEventListener('click',async()=>{
  if(pending||submitted||submission.locked)return;
  if(JSON.stringify(fields())!==reviewed||!document.getElementById('curtainConsent').checked){review.hidden=true;form.hidden=false;status.textContent='Review your current details and explicit agreement before submitting.';return;}
  let payload={...fields(),access_key:get('access_key').value,subject:'Curtain Quotation Enquiry — Mr Sewing Fashion',from_name:'Mr Sewing Website',botcheck:value('botcheck'),Consent:'Current Terms and Privacy read; curtain enquiry submitted for human review','Agreement Snapshot':get('Agreement Snapshot').value,'Agreement Document':'https://mrsewingfashion.com/terms-and-conditions/current/','Entry Page':location.origin+location.pathname};if(value('Email Address'))payload.replyto=value('Email Address');
  try{payload=window.MrTermsConsent.providerFields(form,payload);}catch(error){status.textContent=error.message;return;}
  pending=true;send.disabled=edit.disabled=true;status.textContent='Sending your curtain enquiry for review.';
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),20000);
  try{const body=submission.providerBody(payload);submission.mark();const response=await fetch(form.action,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(body),signal:controller.signal});const result=await response.json();const outcome=submission.providerOutcome(response,result);
   if(outcome!=='accepted'){if(outcome==='rejected'){submission.clear();throw Error('The submission service did not accept this enquiry. Your details are preserved; review them and retry.');}throw Error(submission.notice());}
   submission.clear();submitted=true;window.MrEnquiryMeasurement?.providerAccepted(form,'quotation','curtains',{inline:true});review.hidden=true;success.hidden=false;status.textContent='';success.focus();
  }catch(error){status.textContent=submission.locked?submission.notice():error.message||'The enquiry could not be confirmed. Your details are preserved.';
  }finally{clearTimeout(timer);pending=false;send.disabled=submitted||submission.locked;edit.disabled=submitted;}
 });
})();
