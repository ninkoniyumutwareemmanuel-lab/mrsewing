/* Agreement identity belongs to the displayed page, not a later API/catalogue.
 * Acceptance snapshots are memory-only and require an explicit checkbox change. */
(()=>{'use strict';
 if(window.MrTermsConsent)return;
 const snapshots=new WeakMap(),bound=new WeakSet();
 const agreements=[{"id":"general-2026-12-30-timing-quantity-r1","route":"/terms-and-conditions/current/","kind":"owner-approved-revised-html","sha256":"08ddd04c5f80ff54972874db336e73e49f31b5766162b3f75706546bcaaed7d4","pdfRoute":"/assets/policy-documents/terms-and-conditions/general-2026-12-30-timing-quantity-r1.pdf","pdfSHA256":"90583ef22a71c853d6a312dc6c4436f78e1a95aff384490d12fad026b4b25fd7","immutableRoute":"/assets/policy-documents/terms-and-conditions/general-2026-12-30-timing-quantity-r1.html"},{"id":"general-2026-11-05-r6","route":"/terms-and-conditions/current/","kind":"preserved-effective-html","sha256":"fe399bcc00e0bbec9409bb0228a6f50cc4f9c873d13be4fbeb05ba903b00165e","archiveRoute":"/assets/policy-documents/terms-and-conditions/history/general-2026-11-05-r6.html"}];
 const initialMetadata=document.getElementById('mrTermsAgreement')?.textContent;
 const message='Your agreement version could not be confirmed. Your entries are preserved. Reload this page, read its Terms and explicitly agree again.';
 function documentIdentity(){
  let doc;try{if(document.querySelectorAll('#mrTermsAgreement').length!==1||document.getElementById('mrTermsAgreement')?.textContent!==initialMetadata)throw Error(message);doc=JSON.parse(document.getElementById('mrTermsAgreement')?.textContent||'null');}catch{}
  if(!doc||typeof doc.id!=='string'||!/^[a-z0-9-]{1,100}$/.test(doc.id)||!/^general-/.test(doc.id)||typeof doc.sha256!=='string'||!/[a-f0-9]{64}/.test(doc.sha256)||doc.sha256.length!==64||!['owner-approved-revised-html','preserved-effective-html'].includes(doc.kind)||typeof doc.immutableRoute!=='string'||!/^\/assets\/policy-documents\/terms-and-conditions\/[a-z0-9-]+\.html$/.test(doc.immutableRoute))throw Error(message);
  const registered=agreements.find(x=>x.id===doc.id&&x.sha256===doc.sha256);
  if(!registered||doc.kind!==registered.kind||doc.immutableRoute!==(registered.immutableRoute||registered.archiveRoute))throw Error(message);
  return Object.freeze({id:doc.id,sha256:doc.sha256,route:doc.immutableRoute,kind:doc.kind});
 }
 function bind(input){if(!input||bound.has(input))return input;bound.add(input);input.addEventListener('change',()=>{snapshots.delete(input);input.setCustomValidity('');if(input.checked){try{snapshots.set(input,documentIdentity());}catch{input.checked=false;input.setCustomValidity(message);}}});return input;}
 document.addEventListener('change',event=>{
  const input=event.target;
  if(!input.matches?.('input[type="checkbox"]')||!input.matches('[data-terms-consent],#requestConsent,#curtainConsent,#supportConsent,#agreeTerms,#formTermsAgree,#specialConsent,#termsAgree'))return;
  if(!bound.has(input)){
   bind(input);
   if(input.checked){try{snapshots.set(input,documentIdentity());}catch{input.checked=false;input.setCustomValidity(message);}}
  }
 },true);

 function acceptance(input){bind(input);const saved=snapshots.get(input),doc=documentIdentity();if(!input?.checked||!saved||saved.id!==doc.id||saved.sha256!==doc.sha256||saved.route!==doc.route||saved.kind!==doc.kind)throw Error(message);return {accepted:true,id:saved.id,sha256:saved.sha256};}
 function checkbox(form){const choices=[...form.querySelectorAll('input[type="checkbox"]')].filter(input=>input.matches('[data-terms-consent],#requestConsent,#curtainConsent,#supportConsent,#agreeTerms,#formTermsAgree,#specialConsent,#termsAgree'));if(choices.length===1)return choices[0];const required=[...form.querySelectorAll('input[type="checkbox"][required]')];if(!choices.length&&required.length===1)return required[0];throw Error(message);}
 function providerFields(form,fields){const accepted=acceptance(checkbox(form)),doc=documentIdentity();const out={...fields,'Terms Version':accepted.id,'Terms Document SHA256':accepted.sha256,'Terms Document Type':doc.kind,'Terms Document Route':doc.route};if('Agreement Snapshot'in out)out['Agreement Snapshot']=accepted.sha256;if('Agreement Document'in out)out['Agreement Document']='https://mrsewingfashion.com'+doc.route;return out;}
 function reset(input){if(input){snapshots.delete(input);input.checked=false;input.setCustomValidity('');}}
 window.MrTermsConsent=Object.freeze({bind,acceptance,forForm:form=>acceptance(checkbox(form)),providerFields,documentIdentity,reset});
})();
/* One on-demand Terms overlay. No form serialization, customer storage or
 * acceptance side effects. Review-only PDFs never replace effective consent. */
(()=>{'use strict';
 if(window.MrTermsReader||!window.HTMLDialogElement)return;
 const current=(()=>{try{return window.MrTermsConsent.documentIdentity().route;}catch{return null;}})(),review='/terms-and-conditions/review/';
 const cssPath='/assets/contextual-terms.css',boundDocuments=new WeakSet();
 let dialog,frame,heading,loading,closeButton,opener,position,token=null;
 let pendingClose=false,documentKind=null;
 const embedded=()=>{try{return !!window.frameElement?.hasAttribute('data-mr-terms-frame');}catch{return false;}};
 function topReader(){try{return window.top!==window&&window.top.location.origin===location.origin?window.top.MrTermsReader:null;}catch{return null;}}
 function destination(path){
  if(path===current)return current;
  if(/^\/terms-and-conditions(?:\/index\.html|\.html|\/)?$/.test(path)||/^\/terms-and-conditions\/current(?:\/index\.html|\/)?$/.test(path))return current;
  if(/^\/terms-and-conditions\/review(?:\/index\.html|\/)?$/.test(path))return review;
  return null;
 }
 function make(){
  if(dialog)return;
  if(!document.querySelector('link[data-contextual-terms-style]')){
   const style=document.createElement('link');style.rel='stylesheet';style.href=cssPath;style.dataset.contextualTermsStyle='true';document.head.append(style);
  }
  dialog=document.createElement('dialog');dialog.id='mrTermsReader';dialog.className='mr-terms-context';dialog.setAttribute('aria-labelledby','mrTermsReaderTitle');
  // Essential geometry remains usable if the optional stylesheet is delayed.
  Object.assign(dialog.style,{position:'fixed',inset:'0',margin:'0',padding:'0',width:'100vw',maxWidth:'none',height:'100dvh',maxHeight:'none',border:'0',background:'#171819',color:'#f6f3ee'});
  const header=document.createElement('div');header.className='mr-terms-context-header';
  heading=document.createElement('h2');heading.id='mrTermsReaderTitle';heading.className='mr-terms-context-title';
  closeButton=document.createElement('button');closeButton.type='button';closeButton.className='mr-terms-context-close';closeButton.textContent='×';closeButton.setAttribute('aria-label','Close Terms & Conditions');
  closeButton.addEventListener('click',()=>close());header.append(heading,closeButton);
  const body=document.createElement('div');body.className='mr-terms-context-body';
  loading=document.createElement('p');loading.className='mr-terms-context-loading';loading.setAttribute('role','status');
  frame=document.createElement('iframe');frame.id='mrTermsReaderFrame';frame.className='mr-terms-context-frame';frame.title='Current Terms & Conditions';frame.setAttribute('data-mr-terms-frame','');frame.setAttribute('referrerpolicy','no-referrer');
  body.append(frame,loading);dialog.append(header,body);document.body.append(dialog);
  frame.addEventListener('load',showLoadedDocument);
  dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
 }
 function showLoadedDocument(){
  if(!dialog?.open)return false;
  try{
   const doc=frame.contentDocument,win=frame.contentWindow;
   if(!doc||win.location.origin!==location.origin||win.location.pathname!==(documentKind==='review'?review:current))throw Error('Unexpected document');
   if(documentKind==='current'&&(!doc.querySelector('main')||!doc.getElementById('1')||doc.getElementById('termsPdfDialog')))throw Error('Current Terms could not be verified');
   if(documentKind==='review'&&!doc.getElementById('termsPdfDialog'))throw Error('Review PDF reader unavailable');
   if(!boundDocuments.has(doc)){
    if(documentKind==='current'){
     const style=doc.createElement('style');style.textContent='body>#site-header,body>.homepage-header,body>footer,body>#site-footer,body>.skip-link{display:none!important}html{scroll-padding-top:16px!important}body{padding-top:0!important}';doc.head.append(style);
    }
    doc.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();event.stopImmediatePropagation();close();}},true);
    boundDocuments.add(doc);
   }
   dialog.dataset.documentKind=documentKind;
   frame.removeAttribute('aria-busy');loading.hidden=true;frame.style.visibility='visible';
   if(documentKind==='current')closeButton.focus({preventScroll:true});
   return true;
  }catch{
   dialog.dataset.documentKind='error';frame.removeAttribute('aria-busy');
   loading.textContent='The Terms could not be displayed here. ';const link=document.createElement('a');link.href=documentKind==='review'?review:current;link.target='_blank';link.rel='noopener';link.textContent='Open Terms in a new tab';link.dataset.termsDirectFallback='true';loading.append(link);loading.hidden=false;frame.style.visibility='hidden';closeButton.focus({preventScroll:true});
   return false;
  }
 }
 function finish(){
  if(!dialog?.open)return;
  dialog.close();document.body.classList.remove('mr-terms-context-open');
  const target=opener,restore=position;opener=null;position=null;documentKind=null;
  requestAnimationFrame(()=>{if(restore)window.scrollTo(restore.x,restore.y);if(target?.isConnected){try{target.ownerDocument.defaultView.focus();target.focus({preventScroll:true});}catch{}}});
 }
 function close(fromHistory=false){
  if(!dialog?.open)return;
  const ownEntry=token&&history.state?.mrTermsReader===token;
  finish();
  if(!fromHistory&&ownEntry){pendingClose=true;history.back();}
  else token=null;
 }
 function open(options={}){
  const parent=topReader();if(parent)return parent.open(options);
  if(embedded())return false;
  if(!current&&options.kind!=='review')return false;
  make();
  const kind=options.kind==='review'?'review':'current';
  const anchor=typeof options.anchor==='string'&&/^#[A-Za-z0-9_-]{1,100}$/.test(options.anchor)?options.anchor:'';
  if(!dialog.open){
   opener=options.trigger||document.activeElement;position={x:window.scrollX,y:window.scrollY};
   token=window.crypto?.randomUUID?.()||'terms-'+Date.now();
   try{history.pushState({...history.state,mrTermsReader:token},'',location.href);}catch{token=null;}
   document.body.classList.add('mr-terms-context-open');dialog.showModal();
  }
  documentKind=kind;dialog.dataset.documentKind=kind;heading.textContent=kind==='review'?'Terms PDF — Staging Review':'Current Terms & Conditions';frame.title=heading.textContent;
  loading.textContent='Opening Terms & Conditions…';loading.hidden=false;frame.style.visibility='hidden';frame.setAttribute('aria-busy','true');
  const destination=kind==='review'?review:current;
  let reusable=false;
  try{reusable=frame.contentDocument?.readyState==='complete'&&frame.contentWindow.location.origin===location.origin&&frame.contentWindow.location.pathname===destination;}catch{}
  // Reopening or changing a clause fragment may not produce an iframe load
  // event. Revalidate the same immutable document and scroll without adding
  // joint browser-history entries or resetting the parent request.
  if(reusable){
   if(showLoadedDocument()&&kind==='current'&&anchor)frame.contentDocument.getElementById(anchor.slice(1))?.scrollIntoView({block:'start'});
  }else{
   const target=destination+(kind==='current'?anchor:'');
   // Switching an already loaded iframe with src= adds joint history entries.
   // Replace its document instead so browser Back closes the parent reader,
   // rather than navigating the hidden Terms frame behind an unchanged token.
   let replace=false;
   try{replace=!!frame.getAttribute('src')&&frame.contentWindow.location.origin===location.origin;}catch{}
   if(replace)frame.contentWindow.location.replace(target);else frame.src=target;
  }
  closeButton.focus({preventScroll:true});return true;
 }
 document.addEventListener('click',event=>{
  if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey||embedded())return;
  const link=event.target.closest?.('a[href]');if(!link||link.hasAttribute('download')||link.hasAttribute('data-terms-direct-fallback'))return;
  let url;try{url=new URL(link.href,location.href);}catch{return;}
  const target=destination(url.pathname);
  if(url.origin!==location.origin||!target)return;
  // Existing form popups may set target=_blank. This same-document overlay
  // intentionally takes priority while modified clicks retain native behavior.
  if(open({kind:target===review?'review':'current',anchor:url.hash,trigger:link})){event.preventDefault();event.stopImmediatePropagation();}
 },true);
 window.addEventListener('popstate',()=>{
  if(pendingClose){pendingClose=false;token=null;return;}
  if(dialog?.open&&history.state?.mrTermsReader!==token)close(true);
 });
 window.addEventListener('message',event=>{
  if(dialog?.open&&event.origin===location.origin&&event.source===frame.contentWindow&&event.data?.type==='mrsewing:terms-reader-close')close();
 });
 window.MrTermsReader=Object.freeze({open,close:()=>close(),isOpen:()=>!!dialog?.open});
})();
