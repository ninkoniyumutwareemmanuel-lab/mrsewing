/* The existing dialog is loaded once on intent; selections restore synchronously. */
(()=>{'use strict';
 if(window.parent!==window||!window.HTMLDialogElement)return;
 const browsing=p=>p==='/suits/'||p==='/services/custom-tailoring/'||p==='/collections/'||/^\/(men|women)suits\//.test(p)||/^\/collections\/designs\//.test(p);
 if(!browsing(location.pathname))return;
 const reviewPath='/services/custom-tailoring/selected-designs/',version='selection-loading-20261212';
 const permitted=p=>[reviewPath,'/services/custom-tailoring/fabric/','/request/'].includes(p)||p.startsWith('/guides/fabrics/');
 let pending=null,opening=0;
 const resources=new Map();
 function resource(kind){if(resources.has(kind))return resources.get(kind);const promise=new Promise((resolve,reject)=>{
  const node=document.createElement(kind==='style'?'link':'script');
  if(kind==='style'){node.rel='stylesheet';node.href='/assets/tailoring-request-dialog.css?v='+version;}
  else{node.src='/assets/tailoring-request-dialog.js?v='+version;node.async=true;}
  node.onload=()=>resolve(node);node.onerror=()=>{node.remove();resources.delete(kind);reject(Error('Request dialog unavailable'));};
  document.head.append(node);
 });resources.set(kind,promise);return promise;}
 function load(){
  // Loading the stylesheet first also protects the original controller's own
  // click/resume listeners during the interval before its load event fires.
  if(!pending)pending=resource('style').then(()=>resource('script')).then(()=>{
   if(window.MrTailoringRequest===lazy||typeof window.MrTailoringRequest?.open!=='function')throw Error('Request dialog unavailable');
   return window.MrTailoringRequest;
  }).catch(error=>{pending=null;throw error;});
  return pending;
 }
 function open(path,trigger,fresh=false){
  let target;try{target=new URL(path,location.origin);}catch{return false;}
  if(target.origin!==location.origin||!permitted(target.pathname))return false;
  const request=++opening;
  if(trigger)trigger.setAttribute('aria-busy','true');
  load().then(api=>{if(request===opening)api.open(target.href,trigger,fresh);}).catch(()=>{
   // The existing receiving route remains a usable fallback if either asset fails.
   if(request===opening)location.assign(target.href);
  }).finally(()=>trigger?.removeAttribute('aria-busy'));
  return true;
 }
 const lazy={open,close:()=>{opening++;},isOpen:()=>false};
 window.MrTailoringRequest=lazy;
 window.addEventListener('popstate',()=>{if(window.MrTailoringRequest===lazy)opening++;});
 document.addEventListener('click',event=>{
  if(window.MrTailoringRequest!==lazy||event.defaultPrevented||event.button>0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
  const link=event.target.closest('a.selected-design-bar');
  if(link&&open(link.href,link))event.preventDefault();
 });
 document.addEventListener('mrsewing:designselected',event=>{
  if(window.MrTailoringRequest!==lazy)return;
  const path=document.querySelector('.selected-design-bar')?.href||window.MrDesignSelections?.selectionURL(reviewPath)||reviewPath;
  open(path,event.detail?.trigger,true);
 });
 // A saved unfinished request is state intent. Let the original controller
 // restore its own Resume Request control, whose style is already in the shell.
 try{
  const saved=JSON.parse(sessionStorage.getItem('mrsewing-tailoring-dialog-v1')||'null');
  if(saved&&Number.isFinite(saved.updated)&&saved.updated<=Date.now()&&Date.now()-saved.updated<30*60*1000){
   const target=new URL(saved.url,location.origin),meta=JSON.parse(sessionStorage.getItem('mrsewing-design-session-v1')||'null');
   if(target.origin===location.origin&&permitted(target.pathname)&&(target.searchParams.has('selectionFlow')||meta?.status==='active'))load().catch(()=>{});
  }
 }catch{}
})();
