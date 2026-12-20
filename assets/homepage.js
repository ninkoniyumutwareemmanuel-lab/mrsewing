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
/* Shared navigation: native links/disclosures plus a focus-safe mobile menu. */
(function setupHomepageMenu() {
  const button = document.querySelector('.home-menu-toggle');
  const menu = document.getElementById('home-navigation');
  if (!button || !menu) return;
  const mobile = matchMedia('(max-width: 1099px)');
  const disclosures = [...menu.querySelectorAll('details')];
  const background = new Map();
  const backdrop = document.createElement('div');
  backdrop.className = 'home-nav-backdrop';
  backdrop.hidden = true;
  backdrop.setAttribute('aria-hidden', 'true');
  document.body.append(backdrop);
  function open() { return mobile.matches && button.getAttribute('aria-expanded') === 'true'; }
  function setBackground(blocked) {
    if (blocked) {
      for (const node of document.querySelectorAll('main,body>footer,#site-footer,.selected-design-bar,.mr-service-tools[data-service-experience],.mr-service-contact-bar[data-service-contact-bar]')) {
        if (background.has(node)) continue;
        background.set(node, node.inert);
        node.inert = true;
      }
    } else {
      for (const [node, inert] of background) node.inert = inert;
      background.clear();
    }
  }
  function setOpen(value, restoreFocus = false) {
    const show = value && mobile.matches;
    button.setAttribute('aria-expanded', String(show));
    button.setAttribute('aria-label', show ? 'Close navigation' : 'Open navigation');
    menu.dataset.open = String(show);
    backdrop.hidden = !show;
    document.documentElement.classList.toggle('home-navigation-open', show);
    if (show) {
      const bottom = menu.closest('.homepage-header')?.getBoundingClientRect().bottom || 110;
      menu.style.setProperty('--home-nav-top', Math.max(0, bottom) + 'px');
    } else {
      for (const disclosure of disclosures) disclosure.open = false;
    }
    setBackground(show);
    if (restoreFocus) button.focus({ preventScroll: true });
  }
  for (const disclosure of disclosures) {
    const summary = disclosure.querySelector('summary');
    if (!summary) continue;
    summary.setAttribute('aria-expanded', String(disclosure.open));
    disclosure.addEventListener('toggle', () => {
      summary.setAttribute('aria-expanded', String(disclosure.open));
      if (disclosure.open) for (const other of disclosures) if (other !== disclosure) other.open = false;
    });
    disclosure.addEventListener('keydown', event => {
      if (event.key === 'Escape' && disclosure.open) {
        event.preventDefault(); event.stopPropagation();
        disclosure.open = false; summary.focus();
      } else if (event.target === summary && ['ArrowDown', 'ArrowUp'].includes(event.key)) {
        event.preventDefault(); disclosure.open = true;
        const links = [...disclosure.querySelectorAll('a[href]')];
        (event.key === 'ArrowDown' ? links[0] : links.at(-1))?.focus();
      }
    });
  }
  button.addEventListener('click', () => setOpen(!open()));
  backdrop.addEventListener('click', () => setOpen(false, true));
  menu.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link) return;
    setOpen(false);
    const url = new URL(link.href, location.href);
    if (url.pathname === location.pathname && url.hash) {
      const section = document.getElementById(decodeURIComponent(url.hash.slice(1)));
      const target = section && (section.querySelector('h1,h2') || section);
      if (target) {
        target.tabIndex = -1;
        requestAnimationFrame(() => target.focus({ preventScroll: true }));
      }
    }
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target) && !button.contains(event.target)) setOpen(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && open()) { event.preventDefault(); setOpen(false, true); return; }
    if (event.key !== 'Tab' || !open()) return;
    const targets = [button, ...menu.querySelectorAll('a[href],summary,button:not([disabled])')]
      .filter(node => node.getClientRects().length && !node.closest('[inert]'));
    const current = targets.indexOf(document.activeElement);
    // The toggle follows the nav in DOM order; explicitly keep a logical loop
    // rather than allowing Tab to leave the menu or skip its first link.
    event.preventDefault();
    const next = current < 0 ? (event.shiftKey ? targets.length - 1 : 0)
      : (current + (event.shiftKey ? -1 : 1) + targets.length) % targets.length;
    targets[next]?.focus();
  });
  mobile.addEventListener('change', () => setOpen(false));
  addEventListener('pageshow', () => setOpen(false));
})();
/* Homepage-only progressive enhancements; never change the standalone forms. */
(()=>{'use strict';
const dropdown=document.querySelector('.services-dropdown details');
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&dropdown?.open){e.preventDefault();e.stopImmediatePropagation();dropdown.open=false;dropdown.querySelector('summary').focus();}},true);
document.addEventListener('click',e=>{if(dropdown?.open&&!dropdown.contains(e.target))dropdown.open=false;});
dropdown?.addEventListener('click',e=>{if(e.target.closest('a'))dropdown.open=false;});
// Legacy homepage quotation anchors continue to the same booking journey.
document.querySelectorAll('a[href="#quotation"]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();location.assign('/booking/')}));
if(location.hash==='#quotation')location.replace('/booking/');
// Both enquiries reuse the existing approved provider, with independent pending and success state.
function setupEnquiry(prefix,formId){
 const form=document.getElementById(formId);if(!form)return;
 const button=form.querySelector('[type=submit]'),phone=document.getElementById(prefix+'Phone'),message=document.getElementById(prefix+'Message'),status=document.getElementById(prefix+'Status'),success=document.getElementById(prefix+'Success'),submission=window.MrEnquirySubmission('mrsewing:direct-enquiry-pending:'+location.pathname+':'+form.id);let pending=false,submitted=false;const label=button.innerHTML;
 if(submission.locked){button.disabled=true;status.textContent=submission.notice();}
 function validate(){const name=form.elements['Full Name'];name.setCustomValidity(name.value.trim()?'':'Please enter your name.');const value=phone.value.trim(),digits=value.replace(/\D/g,'').length;phone.setCustomValidity(/^[0-9+\-\s().]+$/.test(value)&&digits>=7&&digits<=15?'':'Enter a valid phone number including your country code.');message.setCustomValidity(message.value.trim()?'':'Please tell us how we can help.');}
 form.elements['Full Name'].addEventListener('input',validate);phone.addEventListener('input',validate);message.addEventListener('input',validate);
 form.addEventListener('submit',async e=>{e.preventDefault();if(pending||submitted)return;if(submission.locked){button.disabled=true;status.textContent=submission.notice();return;}validate();if(!form.reportValidity())return;if(form.elements.botcheck.value){status.textContent='We could not confirm your request. Please contact us directly.';return;}
 let data=Object.fromEntries(new FormData(form));delete data.botcheck;const email=data['Email Address'].trim();data['Email Address']=email||'Not provided';if(email)data.replyto=email;data['Terms Consent']='Agreed';data['Customer Message']=message.value.trim();data=submission.providerBody(data);submission.mark();pending=true;button.disabled=true;button.textContent='Sending…';form.setAttribute('aria-busy','true');status.textContent='Sending your request. Please wait.';const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),20000);
 try{const response=await fetch(form.action,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(data),signal:controller.signal});const result=await response.json(),outcome=submission.providerOutcome(response,result);if(outcome!=='accepted')throw Object.assign(new Error('Not confirmed'),{retryAllowed:outcome==='rejected'});submission.clear();submitted=true;status.textContent='';form.hidden=true;success.hidden=false;success.focus();}
 catch(error){if(error.retryAllowed===true)submission.clear();status.textContent=submission.locked?submission.notice():'The submission service rejected this request. Your entries are preserved; review them and try again.';}
 finally{clearTimeout(timer);pending=false;button.disabled=submitted||submission.locked;button.innerHTML=label;form.removeAttribute('aria-busy');}
 });
}
setupEnquiry('support','supportForm');
})();

/* R64: silent automatic suit videos with clean visuals; tap video or use Enter/Space to pause. */
(()=>{'use strict';
 const videos=[...document.querySelectorAll('.tailoring-video-card video[data-tailoring-loop]')];
 if(!videos.length)return;
 const reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
 const connection=navigator.connection||navigator.mozConnection||navigator.webkitConnection;
 let automaticReady=false;
 const manualPause=new WeakSet(),visible=new WeakMap();
 function reflect(v){
   const playing=!v.paused;
   v.setAttribute('aria-pressed',String(playing));
   v.setAttribute('aria-label',(playing?'Pause ':'Play ')+(v.dataset.videoTitle||'suit reference')+' video; tap or press Enter');
 }
 function stop(v){v.pause();reflect(v);}
 function play(v,manual=false){
   if(document.hidden||!visible.get(v))return;
   if(!manual&&(!automaticReady||reduce.matches||connection?.saveData===true||manualPause.has(v)))return;
   v.muted=true;
   try{
     const task=v.play();
     if(task&&typeof task.catch==='function')task.catch(()=>reflect(v));
   }catch(_){/* Browser policy may block autoplay; the poster remains. */}
   reflect(v);
 }
 function toggle(v){
   if(v.paused){manualPause.delete(v);play(v,true);}
   else{manualPause.add(v);stop(v);}
 }
 videos.forEach(v=>{
   v.controls=false;v.muted=true;v.loop=true;v.playsInline=true;
   v.setAttribute('role','button');v.tabIndex=0;
   visible.set(v,false);
   v.addEventListener('play',()=>reflect(v));
   v.addEventListener('pause',()=>reflect(v));
   v.addEventListener('click',()=>toggle(v));
   v.addEventListener('keydown',e=>{
     if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle(v);}
   });
   reflect(v);
 });
 const observer=('IntersectionObserver' in window)?new IntersectionObserver(entries=>{
   entries.forEach(entry=>{
     const v=entry.target;
     const canPlay=entry.isIntersecting&&entry.intersectionRatio>=.35;
     visible.set(v,canPlay);
     if(canPlay)play(v);else stop(v);
   });
 },{threshold:[0,.35,.65]}):null;
 if(observer)videos.forEach(v=>observer.observe(v));
 else videos.forEach(v=>{visible.set(v,true);play(v);});
 function reconcile(){videos.forEach(v=>{
   if(document.hidden||reduce.matches||connection?.saveData===true)stop(v);else play(v);
 });}
 // Posters remain usable immediately. Start background playback only after
 // the critical portrait has decoded and had a paint opportunity, rather
 // than competing with its download/render. Explicit tap/key play never waits.
 function scheduleAutomatic(){
   const portrait=document.querySelector('.hero-lcp');
   const decoded=portrait?.decode?portrait.decode().catch(()=>{}):Promise.resolve();
   decoded.then(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
     const ready=()=>{automaticReady=true;reconcile();};
     if('requestIdleCallback' in window)window.requestIdleCallback(ready,{timeout:1800});
     else setTimeout(ready,0);
   })));
 }
 if(document.readyState==='complete')scheduleAutomatic();
 else window.addEventListener('load',scheduleAutomatic,{once:true});
 document.addEventListener('visibilitychange',reconcile);
 reduce.addEventListener('change',reconcile);
 connection?.addEventListener?.('change',reconcile);
 window.addEventListener('pagehide',()=>videos.forEach(stop));
})();
/* Three original text slides; four-second rotation with passive touch hold and transient focus/hover pause. */
(()=>{'use strict';
const root=document.querySelector('[data-order-carousel]');if(!root)return;
const track=root.querySelector('.order-slides'),slides=[...track.querySelectorAll('[data-order-slide]')],dots=[...root.querySelectorAll('[data-order-select]')],motion=matchMedia('(prefers-reduced-motion: reduce)');if(slides.length!==3)return;
const interval=4000,duration=550,held=new Set();let current=0,hovered=false,focused=false,inputMode='keyboard',timer=null,finishTimer=null,finishAnimation=null;
function stop(){if(timer!==null){clearTimeout(timer);timer=null;}}
function suspended(){return hovered||focused||held.size>0||document.hidden||motion.matches;}
function controls(){root.dataset.active=String(current);root.dataset.rotation=motion.matches?'reduced-motion':suspended()?'suspended':'playing';dots.forEach((d,i)=>d.setAttribute('aria-pressed',String(i===current)));slides.forEach((s,i)=>{s.setAttribute('aria-hidden',String(i!==current));s.inert=i!==current;});}
function schedule(){if(timer!==null||suspended())return;timer=setTimeout(()=>{timer=null;show((current+1)%slides.length);},interval);}
function reset(){stop();controls();schedule();}
function reorder(){track.style.transition='none';track.style.transform='translateX(0)';track.replaceChildren(...slides.slice(current),...slides.slice(0,current));}
function finish(){if(finishTimer!==null){clearTimeout(finishTimer);finishTimer=null;}if(finishAnimation){const f=finishAnimation;finishAnimation=null;f();}}
function show(index){stop();finish();if(index===current){reset();return;}const previous=current;track.style.transition='none';track.style.transform='translateX(0)';track.replaceChildren(slides[previous],slides[index],...slides.filter((_,i)=>i!==previous&&i!==index));void track.offsetWidth;current=index;controls();if(motion.matches)reorder();else{track.style.transition=`transform ${duration}ms cubic-bezier(.22,.61,.36,1)`;track.style.transform='translateX(-100%)';finishAnimation=reorder;finishTimer=setTimeout(finish,duration);}schedule();}
document.addEventListener('keydown',()=>{inputMode='keyboard';},true);
root.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'||e.pointerType==='pen'){hovered=true;reset();}},{passive:true});
root.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'||e.pointerType==='pen'){hovered=false;reset();}},{passive:true});
root.addEventListener('pointerdown',e=>{inputMode='pointer';focused=false;if(e.pointerType==='touch')held.add(e.pointerId);reset();},{passive:true});
function release(e){if(held.delete(e.pointerId)){focused=false;reset();}}
window.addEventListener('pointerup',release,{passive:true});window.addEventListener('pointercancel',release,{passive:true});
root.addEventListener('focusin',()=>{focused=inputMode==='keyboard';reset();});
root.addEventListener('focusout',()=>{queueMicrotask(()=>{focused=inputMode==='keyboard'&&root.contains(document.activeElement);reset();});});
dots.forEach((d,i)=>d.addEventListener('click',()=>show(i)));
root.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();focused=true;show(e.key==='Home'?0:e.key==='End'?slides.length-1:(current+(e.key==='ArrowRight'?1:-1)+slides.length)%slides.length);dots[current].focus();});
document.addEventListener('visibilitychange',reset);motion.addEventListener('change',()=>{stop();finish();reset();});
window.addEventListener('pagehide',stop);window.addEventListener('pageshow',reset);
reorder();root.dataset.enhanced='true';root.querySelector('.carousel-controls').hidden=false;reset();
})();
/* R64: whole-gallery tap/keyboard motion toggle; no visible pause button. */
(()=>{'use strict';
 const rows=[...document.querySelectorAll('[data-moving-gallery]')];
 if(!rows.length)return;
 document.documentElement.setAttribute('data-galleries-ready','');
 const state=(row,paused)=>{
   row.setAttribute('data-gallery-paused',String(paused));
   const control=row.querySelector('[data-gallery-motion-control]');if(control){control.setAttribute('aria-pressed',String(paused));control.textContent=(paused?'Resume':'Pause')+' moving photographs';}
   row.setAttribute('aria-description','Tap this gallery, or use its motion control, to pause or resume moving photographs. Escape pauses both galleries.');
 };
 rows.forEach(row=>{
   state(row,false);
   const toggle=()=>state(row,row.getAttribute('data-gallery-paused')!=='true');
   row.addEventListener('click',event=>{if(!event.target.closest('[data-gallery-motion-control]'))toggle();});row.querySelector('[data-gallery-motion-control]')?.addEventListener('click',toggle);
   row.addEventListener('keydown',e=>{
     if(e.target===row&&(e.key==='Enter'||e.key===' ')){e.preventDefault();toggle();}
   });
 });
 document.addEventListener('keydown',e=>{
   if(e.key==='Escape')rows.forEach(row=>state(row,true));
 });
})();
/* One native swipeable gallery: source order stays newest first, no clones or
   hydrated image replacement. Motion is optional and never blocks navigation. */
(()=>{'use strict';
 const reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)');
 for(const gallery of document.querySelectorAll('[data-phase-gallery]')){
  if(gallery.dataset.phaseGalleryReady)continue;gallery.dataset.phaseGalleryReady='true';
  const track=gallery.querySelector('[data-phase-gallery-track]'),pause=gallery.querySelector('[data-phase-gallery-pause]');if(!track||!pause)continue;
  let paused=!!reduced?.matches,visible=false,direction=1,timer;
  const state=()=>{pause.setAttribute('aria-pressed',String(paused));pause.textContent=paused?'Resume movement':'Pause movement';};
  const stop=()=>{paused=true;state();};
  const step=sign=>{stop();track.scrollBy({left:sign*Math.max(180,track.clientWidth*.7),behavior:reduced?.matches?'auto':'smooth'});};
  pause.addEventListener('click',()=>{paused=!paused;state();});
  gallery.querySelector('[data-phase-gallery-prev]')?.addEventListener('click',()=>step(-1));
  gallery.querySelector('[data-phase-gallery-next]')?.addEventListener('click',()=>step(1));
  track.addEventListener('pointerdown',stop,{passive:true});track.addEventListener('touchstart',stop,{passive:true});track.addEventListener('wheel',stop,{passive:true});track.addEventListener('focusin',stop);
  track.addEventListener('keydown',event=>{if(event.key==='ArrowLeft'||event.key==='ArrowRight'){event.preventDefault();step(event.key==='ArrowLeft'?-1:1);}else if(event.key==='Home'||event.key==='End'){event.preventDefault();stop();track.scrollLeft=event.key==='Home'?0:track.scrollWidth;}else if(event.key==='Escape')stop();});
  reduced?.addEventListener?.('change',()=>{if(reduced.matches)stop();});
  if('IntersectionObserver'in window){const observer=new IntersectionObserver(entries=>{visible=entries.some(entry=>entry.isIntersecting);},{rootMargin:'50px'});observer.observe(gallery);}else visible=true;
  const start=()=>{if(timer)return;timer=setInterval(()=>{if(paused||!visible||document.hidden||reduced?.matches||track.contains(document.activeElement))return;const end=track.scrollWidth-track.clientWidth;if(end<=2)return;if(track.scrollLeft>=end-1)direction=-1;else if(track.scrollLeft<=0)direction=1;track.scrollLeft+=direction;},80);};
  window.addEventListener('pagehide',()=>{clearInterval(timer);timer=null;});
  window.addEventListener('pageshow',start);start();state();
 }
})();
