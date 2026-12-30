/* Isolated review only: no enquiry, advertising or external contact transport. */
(()=>{'use strict';
 const notice='Preview only — no enquiry was sent and no contact application was opened. Use dummy details only.';
 const info={sourceCommit:'75852f97c20a3d46435a119d5253bd9524b6ee2f',submissionsEnabled:false,advertisingEnabled:false,realSends:0,mockSubmissions:0,mockContacts:0};
 Object.defineProperty(window,'MrSanitizedPreview',{value:info,writable:false});
 function announce(message){let el=document.getElementById('msPreviewStatus');if(!el)return;const modal=[...document.querySelectorAll('dialog[open]')].at(-1);(modal||document.body).append(el);el.textContent=message;el.hidden=false;}
 let submissionIntentUntil=0;
 function contact(target,explicit=false){info.mockContacts++;let transport=false;try{const u=new URL(target||'',location.href);transport=!!target&&(u.origin!==location.origin||!['http:','https:'].includes(u.protocol)||/^\/(?:whatsapp\/|__preview_disabled__\/contact)/.test(u.pathname));}catch{}if(explicit&&transport)announce(notice);return null;}
 window.open=target=>contact(target,navigator.userActivation?.isActive===true);
 const nativeFetch=window.fetch.bind(window);
 window.fetch=(input,init={})=>{const u=new URL(typeof input==='string'||input instanceof URL?input:input.url,location.href);const method=String(init.method||(input instanceof Request?input.method:'GET')).toUpperCase();
  if(u.origin!==location.origin||!['GET','HEAD'].includes(method)||/^\/(?:api(?:\/|$)|__preview_disabled__)/.test(u.pathname)){
   if(!['GET','HEAD'].includes(method)){info.mockSubmissions++;if(Date.now()<submissionIntentUntil)announce(notice);}
   return Promise.resolve(new Response(JSON.stringify({success:false,preview:true,code:'SUBMISSION_NOT_SENT',error:notice,retryAllowed:false}),{status:503,headers:{'Content-Type':'application/json'}}));
  }return nativeFetch(input,init);};
 navigator.sendBeacon=()=>false;
 XMLHttpRequest.prototype.open=function(){throw new Error('Preview: network submission unavailable.');};
 window.WebSocket=class{constructor(){throw new Error('Preview: WebSocket unavailable.');}};
 window.EventSource=class{constructor(){throw new Error('Preview: event transport unavailable.');}};
 if(navigator.serviceWorker)navigator.serviceWorker.register=()=>Promise.reject(Error('Preview: service workers unavailable.'));
 document.addEventListener('submit',e=>{if(e.isTrusted&&e.target.querySelector('input[type=email],input[type=tel],input[autocomplete=name]'))submissionIntentUntil=Date.now()+10000;if(e.target.matches('form[data-preview-local-navigation], .mr-q-configuration-layout form.mr-q-form, .mr-q-service-configuration-layout form.mr-q-form, #curtainEnquiryForm, form[data-event-textile-enquiry], form[data-sanitized-preview-form], .mr-quotation-dialog form.mr-q-form'))return;e.preventDefault();e.stopImmediatePropagation();info.mockSubmissions++;if(e.isTrusted)announce(notice);},true);
 HTMLFormElement.prototype.submit=function(){info.mockSubmissions++;if(navigator.userActivation?.isActive&&this.querySelector('input[type=email],input[type=tel]'))announce(notice);};
 document.addEventListener('click',e=>{const a=e.target.closest?.('a[href],[data-preview-contact]');if(!a)return;
  if(a.hasAttribute('data-preview-contact')){e.preventDefault();e.stopImmediatePropagation();contact('/__preview_disabled__/contact',e.isTrusted);return;}
  const raw=a.getAttribute('href');if(!raw)return;let u;try{u=new URL(raw,location.href);}catch{return;}
  if(u.origin!==location.origin||!['http:','https:'].includes(u.protocol)||/^\/(?:whatsapp\/|__preview_disabled__\/contact)/.test(u.pathname)){e.preventDefault();e.stopImmediatePropagation();contact(a.getAttribute('href')||'/__preview_disabled__/contact',e.isTrusted);return;}
 },true);
 document.addEventListener('DOMContentLoaded',()=>{
  const banner=document.createElement('aside');banner.className='ms-preview-banner';banner.setAttribute('role','note');banner.textContent='Isolated design preview · Enquiries, advertising, calls and external links are mocked. Use dummy details only.';document.body.prepend(banner);
  const status=document.createElement('p');status.id='msPreviewStatus';status.className='ms-preview-status';status.setAttribute('role','status');status.setAttribute('aria-live','polite');status.hidden=true;document.body.append(status);
 });
})();
