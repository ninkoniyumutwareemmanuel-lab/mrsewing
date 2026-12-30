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
  window.MrInitNavigation = setupHomepageMenu;
  const button = document.querySelector('.home-menu-toggle');
  const menu = document.getElementById('home-navigation');
  if (!button || !menu || button.dataset.mrNavigationBound === "true") return;
  button.dataset.mrNavigationBound = "true";
  const mobile = matchMedia('(max-width: 1099px)');
  const disclosures = [...menu.querySelectorAll('details')];
  const background = new Map();
  const backdrop = document.createElement('div');
  backdrop.className = 'home-nav-backdrop';
  backdrop.hidden = true;
  backdrop.setAttribute('aria-hidden', 'true');
  document.body.append(backdrop);
  function open() { return mobile.matches && button.getAttribute('aria-expanded') === 'true'; }
  function visibleTargets(disclosure) {
    return [...disclosure.querySelectorAll('a[href],summary,button:not([disabled])')]
      .filter(node => node !== disclosure.querySelector(':scope>summary') && node.getClientRects().length && !node.closest('[inert]'));
  }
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
    const summary = disclosure.querySelector(':scope>summary');
    if (!summary) continue;
    summary.setAttribute('aria-expanded', String(disclosure.open));
    disclosure.addEventListener('toggle', () => {
      summary.setAttribute('aria-expanded', String(disclosure.open));
      // A nested garment group closes its siblings, never its open ancestor.
      // Native details[name] supplies the same grouping without JavaScript.
      if (disclosure.open) for (const other of disclosures) {
        if (other !== disclosure && other.parentElement?.parentElement === disclosure.parentElement?.parentElement) other.open = false;
      }
    });
    disclosure.addEventListener('keydown', event => {
      if (event.key === 'Escape' && disclosure.open) {
        event.preventDefault(); event.stopPropagation();
        disclosure.open = false; summary.focus();
      } else if (event.target === summary && ['ArrowDown', 'ArrowUp'].includes(event.key)) {
        event.preventDefault(); disclosure.open = true;
        const links = visibleTargets(disclosure);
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
    const trigger = !event.defaultPrevented && event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey
      ? event.target.closest?.('[data-nav-open="what-we-make"]') : null;
    if (trigger) {
      event.preventDefault();
      const choices = document.getElementById('what-we-make');
      if (!choices) return;
      if (mobile.matches) setOpen(true);
      choices.open = true;
      requestAnimationFrame(() => {
        const target = visibleTargets(choices)[0] || choices.querySelector(':scope>summary');
        target?.focus({preventScroll:true});
        target?.scrollIntoView({block:'nearest',inline:'nearest'});
      });
      return;
    }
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
 let data=Object.fromEntries(new FormData(form));delete data.botcheck;const email=data['Email Address'].trim();data['Email Address']=email||'Not provided';if(email)data.replyto=email;data['Terms Consent']='Agreed';data['Customer Message']=message.value.trim();try{data=window.MrTermsConsent.providerFields(form,data);}catch(error){status.textContent=error.message;return;}data=submission.providerBody(data);submission.mark();pending=true;button.disabled=true;button.textContent='Sending…';form.setAttribute('aria-busy','true');status.textContent='Sending your request. Please wait.';const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),20000);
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
/* V18: first photo tap pauses three seconds; second same-photo tap opens the shared viewer. */
(()=>{'use strict';const rows=[...document.querySelectorAll('[data-moving-gallery]')];if(!rows.length)return;const reduced=matchMedia('(prefers-reduced-motion:reduce)'),states=new Map();document.documentElement.setAttribute('data-galleries-ready','');
function pause(row,value){const state=states.get(row);if(!value&&state?.manual){const m=state.manual;m.track.style.removeProperty('animation');m.track.style.removeProperty('transform');for(const el of m.clones)el.style.removeProperty('display');row.classList.remove('mr-rail-manual');row.scrollLeft=0;state.manual=null;}row.dataset.galleryPaused=String(reduced.matches||value);const button=row.querySelector('[data-gallery-motion-control]');if(button){button.setAttribute('aria-pressed',String(reduced.matches||value));button.textContent=value?'Resume moving photographs':'Pause moving photographs';}}
function release(row){const s=states.get(row);clearTimeout(s.timer);if(s.hold||window.MrPhotoBrowser?.isOpen())return;if(performance.now()<s.until){s.timer=setTimeout(()=>release(row),Math.max(0,s.until-performance.now()));return;}s.last='';pause(row,false);}
function wait(row){const s=states.get(row);s.until=performance.now()+3000;clearTimeout(s.timer);pause(row,true);s.timer=setTimeout(()=>release(row),3000);}
for(const row of rows){states.set(row,{last:'',until:0,hold:false,timer:null});pause(row,false);row.setAttribute('aria-description','Swipe to browse. First tap pauses for three seconds; tap the same photograph again to open it. Arrow keys browse, Space pauses, Escape pauses motion.');row.addEventListener('pointerdown',()=>wait(row),{passive:true});row.addEventListener('pointerup',()=>wait(row),{passive:true});row.querySelector('[data-gallery-motion-control]')?.addEventListener('click',()=>{const s=states.get(row);s.hold=!s.hold;pause(row,s.hold);if(!s.hold)release(row);});row.addEventListener('keydown',e=>{if(e.target!==row)return;if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();wait(row);const tile=row.querySelector('.moving-gallery-card');row.scrollBy({left:(e.key==='ArrowLeft'?-1:1)*((tile?.getBoundingClientRect().width||180)+12),behavior:'auto'});}else if(e.key===' '||e.key==='Enter'){e.preventDefault();const s=states.get(row);s.hold=!s.hold;pause(row,s.hold);}});}
window.MrHomeRailBrowse=row=>{const state=states.get(row);if(!state)return;state.hold=true;state.until=0;clearTimeout(state.timer);pause(row,true);if(state.manual)return;const track=row.querySelector('.moving-gallery-track'),group=track?.querySelector('.moving-gallery-group:not([aria-hidden="true"])');if(!track||!group)return;const width=group.scrollWidth,offset=row.scrollLeft+row.getBoundingClientRect().left-track.getBoundingClientRect().left;const clones=[...track.querySelectorAll('.moving-gallery-group[aria-hidden="true"]')];track.style.setProperty('animation','none','important');track.style.setProperty('transform','none','important');clones.forEach(el=>el.style.setProperty('display','none','important'));row.classList.add('mr-rail-manual');row.scrollLeft=Math.min(Math.max(0,offset%Math.max(1,width)),Math.max(0,width-row.clientWidth));state.manual={track,clones};};
window.MrHomeRailPhotoIntent=img=>{const row=img.closest('[data-moving-gallery]');if(!row||reduced.matches)return true;const s=states.get(row),src=img.closest('[data-photo-source]')?.dataset.photoSource||img.currentSrc||img.src;if(s.last===src&&performance.now()<=s.until){clearTimeout(s.timer);pause(row,true);return true;}s.last=src;wait(row);return false;};
addEventListener('mrsewing:photo-close',()=>{for(const row of rows){wait(row);}});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!window.MrPhotoBrowser?.isOpen())for(const row of rows){states.get(row).hold=true;pause(row,true);}});reduced.addEventListener('change',()=>rows.forEach(row=>pause(row,states.get(row).hold)));
})();
/* Shared native service rails: tap once pauses3s, second same photo opens; no clones. */
(()=>{'use strict';const reduced=matchMedia('(prefers-reduced-motion:reduce)'),states=new Map();
for(const gallery of document.querySelectorAll('[data-phase-gallery]')){if(gallery.dataset.phaseGalleryReady)continue;gallery.dataset.phaseGalleryReady='true';const track=gallery.querySelector('[data-phase-gallery-track]'),pause=gallery.querySelector('[data-phase-gallery-pause]');if(!track||!pause)continue;const s={hold:false,until:0,last:'',visible:false,direction:1};states.set(track,s);function state(){pause.setAttribute('aria-pressed',String(s.hold||performance.now()<s.until||reduced.matches));pause.textContent=s.hold?'Resume moving photographs':'Pause moving photographs';}const wait=()=>{s.until=performance.now()+3000;state();setTimeout(state,3050);};pause.onclick=()=>{s.hold=!s.hold;state();};addEventListener('mrsewing:photo-close',()=>{s.last='';wait();});track.addEventListener('pointerdown',wait,{passive:true});track.addEventListener('pointerup',wait,{passive:true});track.addEventListener('wheel',wait,{passive:true});track.addEventListener('keydown',e=>{if([' ','Escape'].includes(e.key)){e.preventDefault();s.hold=e.key==='Escape'||!s.hold;state();}});if('IntersectionObserver'in window)new IntersectionObserver(es=>s.visible=es.some(e=>e.isIntersecting)).observe(track);else s.visible=true;let timer;const start=()=>{if(timer)return;timer=setInterval(()=>{if(s.hold||performance.now()<s.until||!s.visible||document.hidden||reduced.matches||window.MrPhotoBrowser?.isOpen()||track.querySelector(':focus-visible'))return;const end=track.scrollWidth-track.clientWidth;if(end<=2)return;if(track.scrollLeft>=end-1)s.direction=-1;else if(track.scrollLeft<=0)s.direction=1;track.scrollLeft+=s.direction;},80);};addEventListener('pagehide',()=>{clearInterval(timer);timer=null;});addEventListener('pageshow',start);start();state();}
window.MrPhaseRailPhotoIntent=img=>{const track=img.closest('[data-phase-gallery-track]'),s=states.get(track);if(!s||reduced.matches)return true;const src=img.dataset.imageSrc||img.currentSrc||img.src;if(s.last===src&&performance.now()<=s.until)return true;s.last=src;s.until=performance.now()+3000;return false;};})();
/* Native swipe/scroll remains usable without this Home-only enhancement. */
(()=>{'use strict';
 const rail=document.getElementById('home-work-photos');
 if(!rail)return;
 const controls=document.querySelector('[data-home-work-controls]');
 if(!controls)return;
 const previous=controls.querySelector('[data-work-direction="-1"]');
 const next=controls.querySelector('[data-work-direction="1"]');
 const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
 const update=()=>{
   const end=Math.max(0,rail.scrollWidth-rail.clientWidth);
   previous.disabled=rail.scrollLeft<=1;
   next.disabled=rail.scrollLeft>=end-1;
   controls.hidden=end<=1;
 };
 function move(direction){
   const first=rail.querySelector('.home-work-tile');
   const distance=first?first.getBoundingClientRect().width+12:rail.clientWidth;
   rail.scrollBy({left:direction*distance,behavior:reduced.matches?'auto':'smooth'});
 }
 controls.addEventListener('click',event=>{
   const button=event.target.closest('[data-work-direction]');
   if(button)move(Number(button.dataset.workDirection));
 });
 rail.addEventListener('keydown',event=>{
   if(event.target!==rail)return;
   if(event.key==='ArrowLeft'||event.key==='ArrowRight'){
     event.preventDefault();move(event.key==='ArrowLeft'?-1:1);
   }else if(event.key==='Home'||event.key==='End'){
     event.preventDefault();rail.scrollTo({left:event.key==='Home'?0:rail.scrollWidth,behavior:'auto'});
   }
 });
 rail.addEventListener('scroll',update,{passive:true});
 if('ResizeObserver' in window)new ResizeObserver(update).observe(rail);
 else window.addEventListener('resize',update,{passive:true});
 update();
})();
