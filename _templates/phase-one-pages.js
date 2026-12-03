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
