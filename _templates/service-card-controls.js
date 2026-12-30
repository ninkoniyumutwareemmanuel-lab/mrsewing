/* Keep the existing floating controls clear of service-card actions.
 * No pricing,selection,contact or transport logic. Scoped to the photo cards.
 */
(()=>{'use strict';const cards=document.querySelector('.mr-service-choice[data-photo-card]');if(!cards)return;
const info=document.querySelector('[data-before-ordering-launch]'),contact=document.querySelector('[data-shared-contact]'),toggle=contact?.querySelector('[data-contact-toggle]');let lift=0,frame;
function update(){frame=0;const floats=[info,toggle].filter(Boolean),actions=[...document.querySelectorAll('.mr-service-choice[data-photo-card] button')];let next=0;
for(const floating of floats){const rect=floating.getBoundingClientRect();if(!rect.width||!rect.height)continue;const base={left:rect.left,right:rect.right,top:rect.top+lift,bottom:rect.bottom+lift};
for(const action of actions){const a=action.getBoundingClientRect();if(a.width&&a.bottom>0&&a.top<innerHeight&&a.left<base.right&&a.right>base.left&&a.top<base.bottom+10&&a.bottom>base.top-10)next=Math.max(next,base.bottom-a.top+12);}}
lift=Math.max(0,Math.min(180,next));for(const node of[info,contact].filter(Boolean))node.style.translate='0 '+(-lift)+'px';}
function schedule(){if(!frame)frame=requestAnimationFrame(update);}
window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule);window.addEventListener('load',schedule);document.addEventListener('focusin',schedule);new ResizeObserver(schedule).observe(cards.closest('.mr-service-catalogue'));schedule();
})();
