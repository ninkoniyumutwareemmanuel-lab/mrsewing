/* One consented measurement controller. GTM is the only Google transport.
 * No contact/form text, measurements, photos, money or arbitrary URLs in events. */
(()=>{'use strict';
 if(window.MrCustomerTracking)return;
 const config=/*customer-tracking-config*/null;
 if(!config)return;
 const official=()=>['mrsewingfashion.com','www.mrsewingfashion.com'].includes(location.hostname.toLowerCase());
 const topLevel=window.top===window;
 const consentKey='mrsewing:measurement-consent:v2',attrKey='mrsewing:measurement-attribution:v1',pendingKey='mrsewing:measurement-pending:v1';
 const receiptKey='mrsewing:measurement-receipt:v1',deliveredKey='mrsewing:measurement-delivered:v1',receiptRoute='/enquiry-received/';
 const allowedServices=new Set(['custom-tailoring','alterations','garment-care','mobile-fitting','vip','shop','curtains']);
 const known=new Set(['page_view','service_view','design_view','photo_open','fabric_information_open','service_information_open','design_selection','fabric_selection','request_started','request_step_completed','request_submission_failed','email_contact_click',...config.conversions.filter(c=>c.enabled).map(c=>c.event)]);
 const metaOnlyEvents=new Set(['photo_open','fabric_information_open','service_information_open']);
 const publicActions={request_started:['configuration_open','appointment_configuration'],design_selection:['quotation_addition'],request_step_completed:['quotation_addition','quotation_review']};
 const publicAction=value=>Object.hasOwn(publicActions,value.eventName)&&publicActions[value.eventName].includes(value.publicAction)?value.publicAction:null;
 const ttl=config.attribution.ttlMs,pendingTtl=config.attribution.pendingEventTtlMs;
 let initialURL=location.href;try{initialURL=performance.getEntriesByType('navigation')[0]?.name||initialURL;}catch{}
 function initialContextSafe(vendor){try{const u=new URL(initialURL);for(const[k,v]of [...u.searchParams]){if(k.startsWith('utm_')){if(!config.attribution.keys.includes(k)||!campaignValue(k,v))return false;u.searchParams.delete(k);}}return safeURL(u.href,vendor);}catch{return false;}}
 const received=new Set(),sentGoogle=new Set(),sentMeta=new Set(),pageIds={};
 let localStore,sessionStore;try{localStore=window.localStorage;}catch{}try{sessionStore=window.sessionStorage;}catch{}
 let currentChoice=null,choiceSignature,consentEpoch=0,syncingConsent=false,localDenied=false,attributionRevoked=false,gtmStarted=false,googleLoaded=false,googleReady=false,banner=null,firstPageId=null,handoffScheduled=false;
 const uid=()=>{try{return crypto.randomUUID();}catch{return null;}};
 const store=(storage,key,value)=>{try{storage.setItem(key,JSON.stringify(value));return true;}catch{return false;}};
 const read=(storage,key)=>{try{return JSON.parse(storage.getItem(key)||'null');}catch{return null;}};
 const remove=(storage,key)=>{try{storage.removeItem(key);}catch{}};
 function validChoice(c){
  if(!c||c.version!==2||!['accepted','declined'].includes(c.choice)||(c.scope!==undefined&&typeof c.scope!=='string'))return null;
  if(c.revision!==undefined&&(typeof c.revision!=='string'||!/^[A-Za-z0-9-]{1,80}$/.test(c.revision)))return null;
  return c;
 }
 function sameConsent(value){return(value?.consentRevision??null)===(currentChoice?.revision??null);}
 function clearMeasurementStores(){remove(sessionStore,attrKey);remove(sessionStore,pendingKey);remove(sessionStore,receiptKey);remove(sessionStore,deliveredKey);handoffScheduled=false;}
 function notifyConsent(granted){
  if(!granted){
   // Before GTM consumes its queue, discard optional events accepted earlier.
   // Keep bootstrap/configuration and consent commands; keep sent IDs as well.
   if(!googleLoaded&&Array.isArray(window.dataLayer)){
    for(let n=window.dataLayer.length-1;n>=0;n--){
     const row=window.dataLayer[n];
     if(row?.event==='mr_measurement_ready'||(known.has(row?.event)&&row.mr_measurement_allowed===true&&row.mr_consent_google===true))window.dataLayer.splice(n,1);
    }
    googleReady=false;
   }
   window.dataLayer=window.dataLayer||[];window.dataLayer.push({mr_measurement_allowed:false,mr_consent_google:false});
  }
  consentCommand(granted);
  window.dispatchEvent(new CustomEvent('mrsewing:tracking-consent',{detail:{granted}}));
 }
 function syncConsent(){
  // Persistence is authoritative, including removal, malformed data and loss of
  // storage access. A cached acceptance must never outlive a shared withdrawal.
  const choice=localDenied?null:validChoice(read(localStore,consentKey));
  const signature=choice?JSON.stringify([choice.choice,choice.scope||null,choice.revision||null]):'none';
  if(syncingConsent||signature===choiceSignature)return choice;
  const previous=currentChoice,initialized=choiceSignature!==undefined;
  currentChoice=choice;choiceSignature=signature;consentEpoch++;syncingConsent=true;
  try{
   // A replaced acceptance may hide withdrawal/reacceptance while a page was
   // suspended. Keep sent IDs, but never recover that page's old pending data.
   if(initialized||choice?.choice!=='accepted'){
    if(previous?.choice==='accepted')attributionRevoked=true;
    clearMeasurementStores();if(initialized&&(previous?.choice==='accepted'||choice?.choice!=='accepted'))notifyConsent(false);
   }
   if(choice?.choice==='accepted'){
    notifyConsent(true);captureAttribution();startGoogle();pageEvents();flush();
   }
  }finally{syncingConsent=false;}
  return syncConsent(); // Reconcile a change made during a synchronous callback.
 }
 function consentGranted(){return syncConsent()?.choice==='accepted';}
 function expandedConsentGranted(){const c=syncConsent();return c?.choice==='accepted'&&c.scope==='public-activity-v2';}
 const metaPublicRoutes=new Set([...config.publicReferrerPaths,...Object.values(config.reporting?.designs||{}).map(row=>row.route),...["/faq/prices-packages-payments/","/faq/express-tailoring/","/faq/booking-visiting/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/"]]);
 function publicPageKey(){return metaPublicRoutes.has(location.pathname)&&!privateDocument()?location.pathname:null;}
 function campaignValue(key,value){
  if(typeof value!=='string'||!value)return false;
  if(/clid$|^gbraid$|^wbraid$/.test(key))return /^[A-Za-z0-9_-]{5,256}$/.test(value);
  return /^[A-Za-z0-9_. -]{1,80}$/.test(value)&&!/\d{7,}|@|https?:|[<>]/i.test(value);
 }
 function privateDocument(){
  const route=location.pathname.toLowerCase().replace(/\.html$/,'/');
  if(/^\/(?:request|booking(?:-[a-z-]+)?|privacy-policy|terms-and-conditions|refund-policy|customer-support|measurement-submission|referral-program|staff|whatsapp|shop)(?:\/|$)/.test(route)||
     /\/(?:selected-designs|fabric|measurements)(?:\/|$)/.test(route)||
     /^\/services\/(?:custom-tailoring\/(?:special-order|standard-order|design-choice)|vip\/subscription)(?:\/|$)/.test(route))return true;
  try{return !!document.querySelector('#customerRequestForm,#submissionForm,#bookingForm,form[data-commerce-form],form[data-shop-whatsapp-form],form[data-request-form],form[data-quotation-form],[data-quotation-private]');}catch{return true;}
 }
 // Only a bounded, non-personal Tag Assistant marker is eligible for Google debugging.
 function googleDebugMarker(k,v,vendor){return vendor==='google'&&k==='gtm_debug'&&(v==='x'||/^\d{13}$/.test(v));}
 function approvedPublicQuery(u,key,value,vendor){
  return vendor==='meta'&&expandedConsentGranted()&&u.origin===location.origin&&u.searchParams.getAll(key).length===1&&
   Array.isArray(config.reporting?.navigation?.queries?.[u.pathname]?.[key])&&config.reporting.navigation.queries[u.pathname][key].includes(value);
 }
 function approvedPublicAnchor(u,vendor){
  try{return vendor==='meta'&&expandedConsentGranted()&&u.origin===location.origin&&
   Array.isArray(config.reporting?.navigation?.anchors?.[u.pathname])&&config.reporting.navigation.anchors[u.pathname].includes(decodeURIComponent(u.hash.slice(1)));}catch{return false;}
 }
 function safeURL(raw,vendor){
  try{
   const u=new URL(raw,location.href);if(u.hash&&!approvedPublicAnchor(u,vendor))return false;
   const keys=vendor==='google'?new Set(['gclid','gbraid','wbraid']):new Set(['fbclid']);
   for(const[k,v]of u.searchParams){if(k==='gender'&&['men','women','all'].includes(v))continue;if(approvedPublicQuery(u,k,v,vendor))continue;if(googleDebugMarker(k,v,vendor)&&u.searchParams.getAll(k).length===1)continue;if(!keys.has(k)||!campaignValue(k,v))return false;}
   return true;
  }catch{return false;}
 }
 function canTrack(vendor){
  if(!topLevel||!official()||!consentGranted()||privateDocument()||!initialContextSafe(vendor)||!safeURL(location.href,vendor))return false;
  if(location.pathname===receiptRoute&&!receiptState())return false;
  // SDKs can read referrers independently; never rely only on custom URL fields.
  if(document.referrer){
   try{const r=new URL(document.referrer);if(r.hash&&!approvedPublicAnchor(r,vendor))return false;
    if(r.origin===location.origin){if(!(vendor==='meta'&&expandedConsentGranted()?metaPublicRoutes.has(r.pathname):config.publicReferrerPaths.includes(r.pathname)))return false;for(const[k,v]of r.searchParams)if((k!=='gender'||!['men','women','all'].includes(v))&&!approvedPublicQuery(r,k,v,vendor)&&!(googleDebugMarker(k,v,vendor)&&r.searchParams.getAll(k).length===1))return false;}
    else if(r.pathname!=='/'||r.search)return false;
   }catch{return false;}
  }
  return true;
 }
 function captureAttribution(){
  if(!topLevel||!official()||!consentGranted()||attributionRevoked)return;
  const previous=read(sessionStore,attrKey);
  if(previous&&!sameConsent(previous)){remove(sessionStore,attrKey);attributionRevoked=true;return;}
  const retained=previous&&sameConsent(previous)&&previous.time<=Date.now()&&Date.now()-previous.time<ttl;
  let values=retained?previous.values:{};
  if(!values||typeof values!=='object')values={};
  values=Object.fromEntries(Object.entries(values).filter(([k,v])=>config.attribution.keys.includes(k)&&campaignValue(k,v)));
  const url=new URL(location.href);let changed=false;
  for(const key of config.attribution.keys){
   const value=url.searchParams.get(key);if(value&&campaignValue(key,value))values[key]=value;
   // Campaign labels can contain customer-supplied words; keep them off SDK URLs.
   if(key.startsWith('utm_')&&url.searchParams.has(key)&&!privateDocument()){url.searchParams.delete(key);changed=true;}
  }
  if(Object.keys(values).length)store(sessionStore,attrKey,{time:retained?previous.time:Date.now(),values,consentRevision:currentChoice?.revision??null});
  else remove(sessionStore,attrKey);
  if(changed)try{history.replaceState(history.state,'',url.pathname+url.search+url.hash);}catch{}
 }
 function command(){window.dataLayer=window.dataLayer||[];window.dataLayer.push(arguments);}
 function consentCommand(granted){granted=granted&&official();command('consent','update',{ad_storage:granted?'granted':'denied',ad_user_data:granted?'granted':'denied',ad_personalization:'denied',analytics_storage:'denied'});}
 function startGoogle(){
  if(!canTrack('google')||!config.gtm.productionEnabled)return;
  window.dataLayer=window.dataLayer||[];
  if(!gtmStarted){
   gtmStarted=true;window.dataLayer.push({'gtm.start':Date.now(),event:'gtm.js'});
   const script=document.createElement('script');script.async=true;script.src='https://www.googletagmanager.com/gtm.js?id='+encodeURIComponent(config.gtm.containerId);
   script.onload=()=>{googleLoaded=true;};script.referrerPolicy='no-referrer';document.head.appendChild(script);
  }
  if(!googleReady&&canTrack('google')){googleReady=true;window.dataLayer.push({event:'mr_measurement_ready',mr_measurement_allowed:true,mr_consent_google:true});}
 }
 function minimal(raw){
  if(!raw||!known.has(raw.eventName)||typeof raw.eventId!=='string'||!/^[A-Za-z0-9-]{5,80}$/.test(raw.eventId))return null;
  const value={eventName:raw.eventName,eventId:raw.eventId};
  if(allowedServices.has(raw.service))value.service=raw.service;
  if(['quotation','consultation','product'].includes(raw.kind))value.kind=raw.kind;
  if(['choose','advice','own'].includes(raw.fabricPreference))value.fabricPreference=raw.fabricPreference;
  if(Number.isInteger(raw.step)&&raw.step>=1&&raw.step<=6)value.step=raw.step;
  if(publicAction(raw))value.publicAction=raw.publicAction;
  // Viewer hooks carry only a published ID and bounded photograph ordinal.
  // Customer configuration, labels and photo URLs never cross this boundary.
  if(['design_view','photo_open'].includes(raw.eventName)&&publicDesign(raw.publicDesignId)){
   value.publicDesignId=raw.publicDesignId;
   if(Number.isInteger(raw.publicPhotoIndex)&&raw.publicPhotoIndex>=0&&raw.publicPhotoIndex<publicDesign(raw.publicDesignId).photoCount)value.publicPhotoIndex=raw.publicPhotoIndex;
  }
  if(raw.eventName==='photo_open'&&(!value.publicDesignId||value.publicPhotoIndex===undefined))return null;
  return value;
 }
 function publicDesign(id){return typeof id==='string'&&Object.hasOwn(config.reporting?.designs||{},id)?config.reporting.designs[id]:null;}
 function publicDesignContext(id,index){
  if(!expandedConsentGranted()||!canTrack('meta'))return null;
  if(id===undefined)id=Object.keys(config.reporting?.designs||{}).find(key=>config.reporting.designs[key].route===location.pathname);
  const design=publicDesign(id);if(!design)return null;
  if(index!==undefined&&(!Number.isInteger(index)||index<0||index>=design.photoCount))return null;
  const canonical=design.canonicalId||id,photo=index===undefined?undefined:(design.photoIndexes?.[index]??index);
  return{content_ids:[canonical],garment_id:canonical,garment_name:design.name,...(photo!==undefined?{photo_index:photo+1}:{})};
 }
 const successEvents=new Set(['quote_request_success','lead_form_success']);
 function deliveryRows(){
  const rows=read(sessionStore,deliveredKey);
  return Array.isArray(rows)?rows.filter(row=>row&&sameConsent(row)&&row.time<=Date.now()&&Date.now()-row.time<pendingTtl&&successEvents.has(row.eventName)&&typeof row.eventId==='string').slice(-40):[];
 }
 function restoreDelivery(value){
  if(!successEvents.has(value.eventName))return;
  const row=deliveryRows().find(row=>row.eventName===value.eventName&&row.eventId===value.eventId),key=value.eventName+':'+value.eventId;
  if(row?.google)sentGoogle.add(key);if(row?.meta)sentMeta.add(key);
 }
 function rememberDelivery(value,vendor){
  if(!successEvents.has(value.eventName)||!consentGranted())return;
  const rows=deliveryRows(),old=rows.find(row=>row.eventName===value.eventName&&row.eventId===value.eventId);
  const row=old||{eventName:value.eventName,eventId:value.eventId,time:Date.now(),consentRevision:currentChoice?.revision??null};
  row[vendor]=true;if(!old)rows.push(row);store(sessionStore,deliveredKey,rows.slice(-40));
 }
 function reportingContext(value={}){
  if(!official()||!consentGranted()||(!canTrack('google')&&!canTrack('meta')))return{};
  const settings=config.reporting||{},page=settings.pages?.[location.pathname],params={};
  if(page){
   for(const[from,to]of[['id','public_page_id'],['label','public_page_name'],['section','page_section'],['garment_id','garment_id'],['garment_name','garment_name'],['faq_topic','faq_topic']]){
    if(typeof page[from]==='string'&&page[from].length<=180)params[to]=page[from];
   }
  }
  const design=publicDesign(value.publicDesignId);
  if(design&&['design_view','photo_open'].includes(value.eventName)){
   params.garment_id=design.canonicalId||value.publicDesignId;params.garment_name=design.name;
  }
  const service=allowedServices.has(value.service)?value.service:allowedServices.has(page?.service)?page.service:null;
  if(service){params.service=service;if(typeof settings.services?.[service]==='string')params.service_name=settings.services[service];}
  if(publicAction(value))params.public_action=value.publicAction;
  const channels={whatsapp_contact_click:'whatsapp',website_call_click:'telephone',email_contact_click:'email',directions_click:'directions'};
  if(channels[value.eventName])params.contact_channel=channels[value.eventName];
  const attr=read(sessionStore,attrKey);
  if(attr&&sameConsent(attr)&&attr.time<=Date.now()&&Date.now()-attr.time<ttl){
   const source={google:'google',facebook:'facebook',fb:'facebook',instagram:'instagram',ig:'instagram',youtube:'youtube'};
   const medium={cpc:'paid_search',ppc:'paid_search',paid_search:'paid_search',paid_social:'paid_social',social:'social',organic:'organic',referral:'referral'};
   const values=attr.values||{},src=String(values.utm_source||'').toLowerCase(),med=String(values.utm_medium||'').toLowerCase();
   if(source[src])params.traffic_source=source[src];if(medium[med])params.traffic_medium=medium[med];
   // Unknown campaign words can identify people. Report only identities that
   // already exist in the approved public page/service taxonomy, never raw text.
   if(values.utm_campaign){
    const ids=new Set([...Object.values(settings.pages||{}).map(row=>row.id),...Object.keys(settings.services||{})]);
    if(ids.has(values.utm_campaign))params.campaign_public_id=values.utm_campaign;
    else params.campaign_label_status='unmapped';
   }
  }
  return params;
 }
 function deliver(value,onGoogleComplete){
  restoreDelivery(value);
  const key=value.eventName+':'+value.eventId;let sent=sentGoogle.has(key)||sentMeta.has(key);
  if(!metaOnlyEvents.has(value.eventName)&&config.gtm.productionEnabled&&config.googleAds.enabled&&canTrack('google')&&!sentGoogle.has(key)){
   startGoogle();
   // The shared choice may have changed before its storage event reaches us.
   if(canTrack('google')){sentGoogle.add(key);
   window.dataLayer.push({event:value.eventName,event_id:value.eventId,mr_measurement_allowed:true,mr_consent_google:true,
    ...(value.eventName==='whatsapp_contact_click'&&typeof onGoogleComplete==='function'?{eventCallback:onGoogleComplete,eventTimeout:500}:{}),
    ...(value.service?{service:value.service}:{}),...(value.kind?{request_kind:value.kind}:{}),
    ...(value.fabricPreference?{fabric_preference:value.fabricPreference}:{}),...(value.step?{request_step:value.step}:{}),...reportingContext(value)});
   rememberDelivery(value,'google');sent=true;}
  }
  if(canTrack('meta')&&!sentMeta.has(key)){
   sentMeta.add(key);window.dispatchEvent(new CustomEvent('mrsewing:customer-event',{detail:Object.freeze(value)}));rememberDelivery(value,'meta');sent=true;
  }
  return sent;
 }
 function flush(){
  if(!consentGranted())return;
  renderReceipt();
  const epoch=consentEpoch;
  const queue=read(sessionStore,pendingKey);remove(sessionStore,pendingKey);
  if(!Array.isArray(queue))return;
  const remaining=[];
  for(const row of queue){
   if(!consentGranted()||epoch!==consentEpoch)return;
   if(!row||!sameConsent(row)||row.time>Date.now()||Date.now()-row.time>pendingTtl)continue;
   const value=minimal(row.value);if(value){
    if(deliver(value))received.add(value.eventName+':'+value.eventId);
    else remaining.push({time:row.time,value,consentRevision:currentChoice?.revision??null});
   }
  }
  if(remaining.length&&consentGranted()&&epoch===consentEpoch)store(sessionStore,pendingKey,remaining.slice(-30));
 }
 function signal(raw,onGoogleComplete){
  const value=minimal(raw);if(!value||!consentGranted()||!official()||!topLevel)return false;
  const epoch=consentEpoch;
  const key=value.eventName+':'+value.eventId;if(received.has(key))return false;received.add(key);
  if(!deliver(value,onGoogleComplete)&&consentGranted()&&epoch===consentEpoch&&['quote_request_success','lead_form_success','whatsapp_contact_click','website_call_click','directions_click'].includes(value.eventName)){
   const old=read(sessionStore,pendingKey),queue=Array.isArray(old)?old.filter(x=>x&&sameConsent(x)&&x.time<=Date.now()&&Date.now()-x.time<pendingTtl):[];
   queue.push({time:Date.now(),value,consentRevision:currentChoice?.revision??null});store(sessionStore,pendingKey,queue.slice(-30));
  }
  return true;
 }
 function relay(raw){
  try{const target=window.top.location.origin===location.origin?window.top:window;target.dispatchEvent(new target.CustomEvent('mrsewing:measurement-input',{detail:raw}));}catch{}
 }
 function interaction(eventName,event){
  if(event?.__mrContactMeasured)return;if(event)event.__mrContactMeasured=true;
  const eventId=uid();if(eventId)relay({eventName,eventId});
 }
 // One delegate for real calls, approved directions and email; WA uses its existing helper.
 document.addEventListener('click',event=>{
  const a=event.target.closest?.('a[href]');if(!a||a.getAttribute('aria-disabled')==='true')return;
  let u;try{u=new URL(a.href,location.href);}catch{return;}
  if(u.protocol==='tel:'&&u.pathname.replace(/\D/g,'')===config.contact.telephone.replace(/\D/g,''))interaction('website_call_click',event);
  else if(u.protocol==='mailto:'&&u.pathname.toLowerCase()===config.contact.email.toLowerCase())interaction('email_contact_click',event);
  else if(config.contact.directionsURLs.includes(u.href))interaction('directions_click',event);
 },true);
 window.MrCustomerTracking=Object.freeze({consentGranted,expandedConsentGranted,publicPageKey,publicDesignContext,canTrack,reportingContext,externalTracking:official(),signal});
 function localSignals(){
  document.addEventListener('mrsewing:designselected',()=>relay({eventName:'design_selection',eventId:uid()}));
  document.addEventListener('mrsewing:fabricpreference',e=>relay({eventName:'fabric_selection',eventId:uid(),fabricPreference:e.detail?.choice==='now'?'choose':e.detail?.choice}));
  if(document.getElementById('customerRequestForm'))relay({eventName:'request_started',eventId:uid()});
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',localSignals,{once:true});else localSignals();
 if(!topLevel)return; // Embedded enquiry documents never load vendor tags or their own banner.
 window.addEventListener('mrsewing:measurement-input',e=>signal(e.detail));
 window.addEventListener('mrsewing:whatsapp-click',e=>signal({eventName:'whatsapp_contact_click',eventId:e.detail?.eventId},e.detail?.onGoogleComplete));
 window.addEventListener('mrsewing:enquiry-accepted',e=>{
  const d=e.detail;if(d?.outcome!=='provider_accepted'||!['quotation','consultation','product'].includes(d.kind)||!allowedServices.has(d.service))return;
  const value={eventName:d.kind==='quotation'&&d.service==='custom-tailoring'?'quote_request_success':'lead_form_success',eventId:d.eventId,service:d.service,kind:d.kind};
  if(signal(value)&&!d.embedded&&!d.inline)handoffAccepted(value);
 });
 // In-page quotations retain the same consented queue and private-document
 // transport guard. Closing a sensitive panel can retry delivery, but never
 // bypass URL/referrer, consent, withdrawal, event-ID or duplicate checks.
 window.addEventListener('mrsewing:quotation-safe-view',()=>{if(!privateDocument())flush();});
 function receiptState(){
  const row=read(sessionStore,receiptKey),value=minimal(row?.value);
  return row?.accepted===true&&sameConsent(row)&&row.time<=Date.now()&&Date.now()-row.time<pendingTtl&&value&&successEvents.has(value.eventName)?{...row,value}:null;
 }
 function renderReceipt(){
  if(location.pathname!==receiptRoute||!official()||!consentGranted())return;
  const row=receiptState();if(!row)return;
  const heading=document.querySelector('[data-enquiry-receipt-heading]'),message=document.querySelector('[data-enquiry-receipt-message]'),note=document.querySelector('[data-enquiry-receipt-note]');
  if(!heading||!message)return;
  heading.textContent='Request Submitted for Review';
  if(row.value.kind==='quotation'&&row.value.service==='custom-tailoring'){
   message.textContent='Thank you. Mr Sewing Fashion will review your request and contact you through WhatsApp or by phone about your quotation.';
   if(note)note.textContent='Your order and requested completion date are not yet confirmed.';
  }else if(row.value.kind==='consultation'){
   message.textContent='The submission service accepted your consultation request for review. This does not confirm an appointment, service, order or quotation. Our team will review your preferences.';
   if(note)note.textContent='No appointment, service, order or quotation is confirmed by submitting.';
  }else{
   message.textContent='The submission service accepted your request. This is not confirmation of an order, appointment, production start, payment or refund approval. Our team will review the details.';
   if(note)note.textContent='No order, appointment, payment or refund is confirmed by submitting.';
  }
 }
 function handoffAccepted(value){
  if(handoffScheduled||!topLevel||!official()||!consentGranted()||!privateDocument()||value.service==='shop')return;
  if(!store(sessionStore,receiptKey,{accepted:true,time:Date.now(),value:minimal(value),consentRevision:currentChoice?.revision??null}))return;
  const schedule=window.setTimeout;if(typeof schedule!=='function')return;
  handoffScheduled=true;const epoch=consentEpoch;
  schedule(()=>{
   if(!consentGranted()||epoch!==consentEpoch||!receiptState())return;
   // This is an actual neutral top-level document, never a hidden vendor frame.
   // Referrer policy prevents SDKs learning the preceding private form URL.
   const link=document.createElement('a');link.href=receiptRoute;link.referrerPolicy='no-referrer';link.rel='noreferrer';link.hidden=true;
   document.body.appendChild(link);link.click();
  },0);
 }
 function pageEvents(){
  if(location.pathname===receiptRoute)return; // Status views are not new leads/page visits.
  if(!firstPageId)firstPageId=uid();if(firstPageId)signal({eventName:'page_view',eventId:firstPageId});
  const service=location.pathname.match(/^\/services\/(custom-tailoring|alterations|garment-care|mobile-fitting|vip)\/$/)?.[1];
  if(service)signal({eventName:'service_view',eventId:pageIds.service||(pageIds.service=uid()),service});
  if(/^\/collections\/designs\/[a-z0-9-]+\/$/.test(location.pathname)&&(document.querySelector('[data-select-design]')||document.querySelector('#open-photo.design-photo-link')))signal({eventName:'design_view',eventId:pageIds.design||(pageIds.design=uid())});
 }
 function close(){banner?.remove();banner=null;}
 function choose(choice){
  const persisted=store(localStore,consentKey,{version:2,choice,scope:'public-activity-v2',revision:uid()||String(Date.now())});
  // If a browser refuses persistence, optional transports fail closed while
  // essential forms, selections and contact links continue on the current page.
  localDenied=!persisted;if(choice==='declined'){clearMeasurementStores();if(!persisted)remove(localStore,consentKey);}close();syncConsent();
 }
 function openPreferences(){
  close();banner=document.createElement('section');banner.className='mr-tracking-consent';banner.setAttribute('role','region');banner.setAttribute('aria-label','Advertising cookie preferences');
  const title=document.createElement('h2');title.textContent='We use cookies';
  const p=document.createElement('p');p.textContent='Optional cookies let Google measure advertising and Meta measure public website visits, designs, photographs, FAQ interactions, scrolling, engagement and contact or enquiry actions, including visits not from ads. ';
  const link=document.createElement('a');link.href='/privacy-policy/';link.textContent='Privacy Policy';p.append(link);
  const controls=document.createElement('div');controls.className='mr-tracking-controls';
  for(const[label,value]of[['Reject','declined'],['Accept','accepted']]){
   const button=document.createElement('button');button.type='button';button.textContent=label;button.addEventListener('click',()=>choose(value));controls.append(button);
  }
  banner.append(title,p,controls);document.body.append(banner);
 }
 function ready(){
  const preview=location.hostname.endsWith('.pages.dev')&&new URLSearchParams(location.search).get('tracking_preview')==='1';
  const stage=location.hostname==='mrsewing-staging.pages.dev'||location.hostname.endsWith('.mrsewing-staging.pages.dev');
  if(official()||preview||stage){
   const manage=document.createElement('button');manage.type='button';manage.className='mr-cookie-manage';manage.textContent='Cookie preferences';manage.addEventListener('click',openPreferences);
   (document.querySelector('#site-footer,footer,.homepage-footer')||document.body).append(manage);
   if((!validChoice(read(localStore,consentKey))||(consentGranted()&&!expandedConsentGranted()))&&!privateDocument()&&(official()||preview))openPreferences();
  }
  syncConsent();
 }
 window.addEventListener('storage',event=>{
  if((event.storageArea&&event.storageArea!==localStore)||(event.key!==null&&event.key!==consentKey))return;
  localDenied=false;
  // Read the latest shared value, but do not miss an intervening withdrawal
  // when several storage notifications were queued while this page was frozen.
  let changed;try{changed=validChoice(JSON.parse(event.newValue||'null'));}catch{}
  if(changed?.choice!=='accepted'){
   if(currentChoice?.choice==='accepted')attributionRevoked=true;
   clearMeasurementStores();notifyConsent(false);choiceSignature=undefined;
  }
  syncConsent();
 });
 window.addEventListener('focus',syncConsent);
 window.addEventListener('pageshow',syncConsent);
 document.addEventListener('visibilitychange',syncConsent);
 command('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'denied'});
 command('set','allow_enhanced_conversions',false);command('set','allow_ad_personalization_signals',false);command('set','ads_data_redaction',true);
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready,{once:true});else ready();
})();
