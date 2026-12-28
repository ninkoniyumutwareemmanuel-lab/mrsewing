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
