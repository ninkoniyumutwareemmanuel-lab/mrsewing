/* Home-only daily presentation;no network,storage,publication or quote writes. */
import {kigaliDay,homePhotoOrder,homePhotoChoice,nextKigaliMidnight} from '/assets/daily-photo-order.mjs';
const node=document.getElementById('home-daily-photo-data');
if(node){
 const data=JSON.parse(node.textContent),cards=[...document.querySelectorAll('[data-home-service-choice],.tailoring-feature-photo,.home-work-card,.home-shop-category')];
 const normalized=value=>{try{return decodeURIComponent(new URL(value,location.href).pathname);}catch{return'';}},templates=new Map();
 for(const im of document.querySelectorAll('img')){const src=im.closest('[data-photo-source]')?.dataset.photoSource||im.dataset.imageSrc||im.getAttribute('src');if(src)templates.set(normalized(src),{display:im.dataset.imageSrc||im.getAttribute('src'),srcset:im.dataset.imageSrcset||im.getAttribute('srcset')||'',alt:im.alt,width:Number(im.getAttribute('width')),height:Number(im.getAttribute('height'))});}
 let day='',timer,pending=false,scrolling=false,scrollTimer;const original=document.querySelector('.hero-backdrop')?.innerHTML;
 function busy(){return !!document.querySelector('dialog[open]')||document.documentElement.classList.contains('home-navigation-open')||scrolling||document.activeElement?.matches('input,textarea,select')||!!document.activeElement?.closest('[data-moving-gallery],#home-work-photos');}
 function order(container,key,now){if(!container)return;const focus=document.activeElement,x=container.scrollLeft;const children=[...container.children],sets=new Map();for(const el of children){const id=el.dataset[key];if(!id)continue;if(!sets.has(id))sets.set(id,[]);sets.get(id).push(el);}const rows=[...sets.keys()].map(id=>data.groups[id]||{id,priorityAt:null,rank:children.findIndex(e=>e.dataset[key]===id)});for(const r of homePhotoOrder(rows,{now}))for(const el of sets.get(r.id))container.append(el);container.scrollLeft=x;if(focus?.isConnected&&container.contains(focus))focus.focus({preventScroll:true});container.dataset.homePhotoDay=kigaliDay(now);}
 function image(card,p,choice){if(p.fromDOM){const source=templates.get(normalized(p.src));if(!source)return;p={...p,...source};}const im=card.querySelector('img');if(!im)return;im.dataset.homePhotoSource=p.src;im.dataset.homePhotoGroup=choice.groupId;im.dataset.homePhotoIndex=String(p.index);im.alt=choice.scope+': '+p.alt;im.width=p.width;im.height=p.height;
  const deferred=im.hasAttribute('data-image-scheduled')||im.hasAttribute('data-image-pending');
  if(deferred){im.dataset.imageSrc=p.display;if(p.srcset)im.dataset.imageSrcset=p.srcset;else delete im.dataset.imageSrcset;}
  else{im.removeAttribute('data-image-srcset');im.dataset.imageSrc=p.display;if(p.srcset)im.srcset=p.srcset;else im.removeAttribute('srcset');im.src=p.display;}
  if(card.matches('.home-work-card')){card.dataset.photoSource=p.src;card.dataset.publicPhotoIndex=String(p.index);}const badge=card.querySelector('.home-highlight-kind');if(badge)badge.textContent=choice.scope;
 }
 function apply(now=new Date()){
  const next=kigaliDay(now);if(next===day)return true;if(day&&busy()){pending=true;return false;}
  const y=scrollY,used=new Set();order(document.getElementById('home-work-photos'),'project',now);document.querySelectorAll('[data-moving-gallery] .moving-gallery-group').forEach(g=>order(g,'reference',now));
  for(const c of data.cards){const card=cards[c.slot];if(!card||new URL(card.href,location.href).pathname!==c.route)continue;const choice=homePhotoChoice(c.pools,data.groups,{now,context:c.route,used});if(choice&&data.photos[choice.key])image(card,data.photos[choice.key],choice);}
  day=next;pending=false;document.documentElement.dataset.homePhotoDay=day;if(Math.abs(scrollY-y)>1)scrollTo({top:y,behavior:'instant'});document.dispatchEvent(new CustomEvent('mrsewing:home-photos-refreshed',{detail:{day}}));return true;
 }
 function schedule(){clearTimeout(timer);const now=new Date();timer=setTimeout(()=>{apply();schedule();},Math.max(50,nextKigaliMidnight(now)-+now+30));}
 function retry(){if(pending&&!busy())apply();}
 addEventListener('scroll',()=>{scrolling=true;clearTimeout(scrollTimer);scrollTimer=setTimeout(()=>{scrolling=false;retry();},180);},{passive:true});
 addEventListener('pageshow',()=>{apply();schedule();});document.addEventListener('visibilitychange',()=>{if(!document.hidden){apply();schedule();}});addEventListener('mrsewing:photo-close',retry);document.addEventListener('focusout',()=>setTimeout(retry,0));
 new MutationObserver(retry).observe(document.body,{subtree:true,attributes:true,attributeFilter:['open','class']});
 apply();schedule();window.MrHomeDailyPhotos=Object.freeze({day:()=>day,refresh:()=>apply(),pending:()=>pending,heroUnchanged:()=>document.querySelector('.hero-backdrop')?.innerHTML===original});
}
