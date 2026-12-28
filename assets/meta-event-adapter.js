/* Existing Meta dataset adapter. Unified consent and safe-context decisions
 * belong to customer-tracking.js. No advanced matching, CAPI, value or Purchase.
 * Queuing an SDK call does not establish platform receipt. */
(()=>{'use strict';
 const config={"productionEnabled":true,"pixelId":"29683883327873735"};
 if(!config||config.productionEnabled!==true||!/^\d{5,30}$/.test(String(config.pixelId||'')))return;
 if(window.__mrMetaEventAdapter)return;
 const state={initialized:false,granted:false,blockedExistingPixel:false,scriptFailed:false};
 window.__mrMetaEventAdapter=state;
 const seen=new Set(),pixelId=String(config.pixelId);
 const services=new Set(['custom-tailoring','alterations','garment-care','mobile-fitting','vip']);
 const contactChannels={whatsapp_contact_click:'whatsapp',website_call_click:'telephone',email_contact_click:'email'};
 const extendedMap={service_view:'ServiceView',photo_open:'PhotoOpen',fabric_information_open:'FabricInformationOpen',service_information_open:'ServiceInformationOpen',design_selection:'DesignSelection',fabric_selection:'FabricSelection',request_started:'RequestStart',request_step_completed:'RequestProgress',email_contact_click:'Contact',directions_click:'DirectionsClick'};
 const expanded=()=>window.MrCustomerTracking?.expandedConsentGranted?.()===true;
 const publicPage=()=>window.MrCustomerTracking?.publicPageKey?.()||null;
 const extendedSeen=new Set(),photoLoads=new WeakSet();let engagementTimer=null,engagementMs=0,lastTick=0,photoObserver=null,photoMutationObserver=null,photoScan=null,activityCount=0;
 const map={page_view:'PageView',design_view:'ViewContent',whatsapp_contact_click:'Contact',website_call_click:'Contact',quote_request_success:'Lead',lead_form_success:'Lead'};
 function eligible(){
  try{
   return window.top===window&&['mrsewingfashion.com','www.mrsewingfashion.com'].includes(location.hostname.toLowerCase())&&
    window.MrCustomerTracking?.consentGranted()===true&&window.MrCustomerTracking?.canTrack('meta')===true;
  }catch{return false;}
 }
 function initialize(){
  if(!eligible())return false;
  if(state.initialized){
   if(!state.granted){window.fbq('consent','grant');state.granted=true;}
   return true;
  }
  // An unknown account/container Pixel must be audited instead of initialized
  // again. The site retires its legacy loader when this adapter is installed.
  if(window.fbq||window._fbq){state.blockedExistingPixel=true;return false;}
  const fbq=function(){if(fbq.callMethod)fbq.callMethod.apply(fbq,arguments);else fbq.queue.push(arguments);};
  fbq.push=fbq;fbq.loaded=true;fbq.version='2.0';fbq.queue=[];
  window.fbq=fbq;if(!window._fbq)window._fbq=fbq;
  const script=document.createElement('script');script.async=true;script.src='https://connect.facebook.net/en_US/fbevents.js';
  script.onerror=()=>{state.scriptFailed=true;};
  // Disable Meta automatic event configuration before initialization. No
  // customer matching object or enhanced matching data is supplied to init.
  fbq('set','autoConfig',false,pixelId);
  fbq('consent','grant');
  fbq('init',pixelId);
  state.initialized=true;state.granted=true;
  try{document.head.appendChild(script);}catch{state.scriptFailed=true;return false;}
  return true;
 }
 // New activity events are Meta-only, limited to approved public routes and
 // a fresh consent choice. Never read user text, raw hrefs, photo URLs or forms.
 function publicParams(){
  const path=publicPage();if(!path)return null;
  const parts=path.split('/').filter(Boolean);
  const group=parts[0]||'home';
  const p={page_path:path,page_section:group};
  if(group==='collections'&&parts[1]==='designs'&&parts[2])p.content_ids=[parts[2]];
  if(group==='services'&&services.has(parts[1]))p.content_category=parts[1];
  if(group==='mensuits'||group==='womensuits')p.collection=group;
  if(group==='collections'&&parts.length===1){
   const gender=new URLSearchParams(location.search).get('gender');
   if(['men','women','all'].includes(gender))p.collection=gender;
  }
  return p;
 }
 function readableParams(value={}){
  if(!expanded())return{};
  const source=window.MrCustomerTracking?.reportingContext?.(value)||{},params={};
  // This projection comes only from the shared controller's generated public
  // taxonomy. Never copy fields supplied by a form or arbitrary event detail.
  for(const key of ['public_page_id','public_page_name','page_section','service_name','garment_id','garment_name','faq_topic','contact_channel','traffic_source','traffic_medium','campaign_public_id','campaign_label_status','public_action']){
   if(typeof source[key]==='string'&&source[key].length<=180)params[key]=source[key];
  }
  return params;
 }
 function custom(name,identity,extra={},repeat=false){
  try{
   if(!expanded()||!eligible()||!publicPage()||activityCount>=200)return;
   const key=name+'|'+identity;if((!repeat&&extendedSeen.has(key))||!initialize())return;
   const params=publicParams(),id=crypto.randomUUID();if(!params||!id)return;
   if(!repeat)extendedSeen.add(key);activityCount++;
   window.fbq('trackCustom',name,{...params,...readableParams(),...extra},{eventID:id});
  }catch{}
 }
 function designContext(id,index){return window.MrCustomerTracking?.publicDesignContext?.(id,index)||null;}
 function observePublicPhotos(){
  if(photoObserver){photoScan?.();return;}
  if(typeof IntersectionObserver!=='function')return;
  const path=publicPage(),selector=path?'.moving-gallery-card img,.show-card .design-preview img,.p2-design-card img,#open-photo img,#photo-viewer img,#mrUniversalQuotation .mr-q-photo-frame img,.mr-photo-stage img':'';
  if(!selector)return;
  photoObserver=new IntersectionObserver(entries=>{
   for(const e of entries){
    if(!expanded()||!eligible()||publicPage()!==path||document.visibilityState!=='visible'||!e.isIntersecting||e.intersectionRatio<0.5)continue;
    const img=e.target;if(!img.complete||!img.naturalWidth||img.hasAttribute?.('data-image-pending'))continue;
    const card=img.closest('.moving-gallery-card,.show-card,.p2-design-card');
    const id=img.dataset?.publicDesignId||card?.dataset.reference||card?.dataset.id||card?.dataset.designId;
    const ordinal=img.dataset?.publicPhotoIndex??card?.dataset.publicPhotoIndex;
    const index=ordinal===undefined?0:Number(ordinal);
    const context=designContext(id,index)||(!card&&path.startsWith('/collections/designs/')?designContext(undefined,index):null);
    if(context){
     const group=card?.closest('.collection-preview')?.getAttribute('aria-labelledby');
     const section=['men-gallery-heading','women-gallery-heading'].includes(group)?group:'showroom';
     custom('PhotoView',section+'|'+context.content_ids[0]+'|'+context.photo_index,{...context,gallery_section:section});
    }
    photoObserver?.unobserve(img);
   }
  },{threshold:0.5});
  function observe(img){
   photoObserver?.observe(img);
   if(!photoLoads.has(img)){
    photoLoads.add(img);
    img.addEventListener?.('load',()=>{if(photoObserver&&expanded()&&eligible()&&publicPage()===path){photoObserver.unobserve(img);photoObserver.observe(img);}});
   }
  }
  photoScan=()=>{if(expanded()&&eligible()&&publicPage()===path)document.querySelectorAll(selector).forEach(observe);};
  photoScan();
  // Showroom filtering/load-more replace cards after initial observation.
  // Watch only that public grid; never inspect image URLs or user text.
  const grids=[...document.querySelectorAll('#design-grid,.p2-design-grid,.suit-design-grid')];
  if(grids.length&&typeof MutationObserver==='function'){
   photoMutationObserver=new MutationObserver(records=>{
    for(const record of records){
     for(const node of record.removedNodes){
      if(node.matches?.(selector))photoObserver?.unobserve(node);
      node.querySelectorAll?.(selector).forEach(img=>photoObserver?.unobserve(img));
     }
     if(!expanded()||!eligible()||publicPage()!==path)continue;
     for(const node of record.addedNodes){
      if(node.matches?.(selector))observe(node);
      node.querySelectorAll?.(selector).forEach(observe);
     }
    }
   });
   for(const grid of grids)photoMutationObserver.observe(grid,{childList:true,subtree:true});
  }
 }
 function publicActivity(){
  if(!expanded()||!eligible()||!publicPage())return;
  const path=publicPage();
  custom('PublicPageView',path);
  if(path==='/collections/')custom('ShowroomView',path);
  else if(/^\/(?:mensuits|womensuits)(?:\/[^/]+)*\/$/.test(path)||/^\/(?:clothing\/[^/]+|uniforms-group-orders)\/$/.test(path))custom('CollectionView',path);
  else if(/^\/our-work\//.test(path))custom('PortfolioView',path);
  else if(path.startsWith('/faq/'))custom('FAQView',path);
  else if(path==='/guides/fabrics/')custom('FabricGuideView',path);
  observePublicPhotos();
  if(!engagementTimer&&engagementMs<30000){
   lastTick=Date.now();
   engagementTimer=setInterval(()=>{
    const now=Date.now(),delta=Math.min(1000,Math.max(0,now-lastTick));lastTick=now;
    if(!expanded()||!eligible()||!publicPage()||document.visibilityState!=='visible')return;
    engagementMs+=delta;
    if(engagementMs>=30000){custom('PageEngagement','30s',{visible_seconds:30});clearInterval(engagementTimer);engagementTimer=null;}
   },1000);
  }
 }
 document.addEventListener('scroll',()=>{
  if(!expanded()||!eligible()||!publicPage())return;
  const total=document.documentElement.scrollHeight-window.innerHeight;
  if(total<100)return;
  const percent=100*window.scrollY/total;
  for(const n of [25,50,75,90])if(percent>=n)custom('ScrollDepth',String(n),{scroll_percent:n});
 },{passive:true});
 document.addEventListener('click',e=>{
  if(!e.isTrusted||!expanded()||!eligible()||!publicPage())return;
  const path=publicPage(),target=e.target.closest?.('button,a,summary');if(!target)return;
  if(path==='/faq/'&&target.matches('#faq-common a,#faq-topics a')){
   const candidates=[...document.querySelectorAll('#faq-common a,#faq-topics a')];
   const n=candidates.indexOf(target);if(n>=0&&n<200)custom('FAQInteraction','topic-'+n,{item_index:n+1,faq_action:'topic_click'},true);
  }else if(path.startsWith('/faq/')&&target.matches('details.faq-question > summary')&&!target.parentElement.open){
   // Use the ordinal of a fixed public question, never question/search text.
   const candidates=[...document.querySelectorAll('details.faq-question > summary')];
   const n=candidates.indexOf(target);if(n>=0&&n<200)custom('FAQInteraction','answer-'+n,{item_index:n+1,faq_action:'answer_open'},true);
  }
  if(/^\/collections\/designs\//.test(path)&&target.matches('#open-photo,[data-photo]')){
   const n=Number(target.hasAttribute('data-photo')?target.dataset.photo:target.dataset.publicPhotoIndex||0);
   const context=designContext(undefined,n);
   if(context)custom('PhotoOpen',String(n),context,true);
  }
  if(/^\/collections\/designs\//.test(path)&&target.matches('#photo-previous,#photo-next'))
   custom('GalleryInteraction',target.id,{gallery_action:target.id==='photo-next'?'next':'previous'},true);
  if(path==='/'&&target.matches('[data-gallery-motion-control]')){
   const group=target.closest('.collection-preview')?.getAttribute('aria-labelledby');
   if(['men-gallery-heading','women-gallery-heading'].includes(group))custom('GalleryInteraction',group,{gallery_section:group},true);
  }
 },true);
 document.addEventListener('change',e=>{
  if(publicPage()!=='/collections/'||!e.isTrusted)return;
  const id=e.target?.id;
  if(['style-filter','occasion-filter','color-filter','gender-filter'].includes(id))custom('FilterUse',id,{filter_type:id},true);
 });
 window.addEventListener('mrsewing:quotation-safe-view',()=>{if(expanded()&&eligible()&&publicPage())observePublicPhotos();});
 window.addEventListener('mrsewing:tracking-consent',event=>{
  try{
   if(event.detail?.granted===false){
    // A delayed SDK must never replay events queued before withdrawal. Keep
    // configuration/consent calls and the seen IDs, so regrant cannot resend.
    if(state.initialized&&typeof window.fbq?.callMethod!=='function'&&Array.isArray(window.fbq?.queue)){
     for(let n=window.fbq.queue.length-1;n>=0;n--)if(['track','trackCustom'].includes(window.fbq.queue[n]?.[0]))window.fbq.queue.splice(n,1);
    }
    if(state.initialized&&state.granted){window.fbq('consent','revoke');state.granted=false;}
    if(engagementTimer){clearInterval(engagementTimer);engagementTimer=null;}engagementMs=0;
    if(photoObserver){photoObserver.disconnect();photoObserver=null;}photoScan=null;
    if(photoMutationObserver){photoMutationObserver.disconnect();photoMutationObserver=null;}
    return;
   }
   if(event.detail?.granted===true){initialize();publicActivity();}
  }catch{} // Advertising must never break a form or contact action.
 });
 window.addEventListener('mrsewing:customer-event',event=>{
  try{
   const value=event.detail;
   if(!value||typeof value!=='object'||(!Object.hasOwn(map,value.eventName)&&!(expanded()&&Object.hasOwn(extendedMap,value.eventName)))||
      typeof value.eventId!=='string'||!/^[A-Za-z0-9._:-]{1,128}$/.test(value.eventId)||!eligible())return;
   const name=map[value.eventName]||extendedMap[value.eventName],key=name+'|'+value.eventId;
   const isExtended=!Object.hasOwn(map,value.eventName);
   if(isExtended&&!publicPage())return;
   if(seen.has(key)||!initialize())return;
   const parameters=expanded()?{...(publicParams()||{}),...readableParams(value)}:{};
   if(name==='Contact')parameters.intent_channel=contactChannels[value.eventName];
   if(name==='ViewContent')parameters.content_category='garment_design';
   if(name==='ViewContent'&&!value.publicDesignId){const context=designContext();if(context)Object.assign(parameters,context);}
   if(['ViewContent','PhotoOpen'].includes(name)&&value.publicDesignId){
    const context=designContext(value.publicDesignId,value.publicPhotoIndex);
    if(!context)return;Object.assign(parameters,context);
   }
   if(name==='PhotoOpen'&&(!value.publicDesignId||value.publicPhotoIndex===undefined))return;
   if(['Lead','ServiceView','ServiceInformationOpen'].includes(name)&&services.has(value.service))parameters.content_category=value.service;
   if(name==='FabricSelection'&&['choose','advice','own'].includes(value.fabricPreference))parameters.fabric_preference=value.fabricPreference;
   if(name==='RequestProgress'&&Number.isInteger(value.step)&&value.step>=1&&value.step<=6)parameters.request_step=value.step;
   // Both quotation/general-lead inputs map to Lead and share this dedupe key;
   // root also chooses exactly one primary submission event.
   seen.add(key);
   window.fbq(['PageView','ViewContent','Contact','Lead'].includes(name)?'track':'trackCustom',name,parameters,{eventID:value.eventId});
   if(name==='PageView')publicActivity();
  }catch{}
 });
})();
