/* Explicit boundary for real below-fold photos; their original no-JS pictures remain in HTML. */
(()=>{'use strict';
 if(window.MrImageScheduling)return;
 const selector='img[data-image-scheduled]',gallerySelector='[data-moving-gallery],[data-phase-gallery]',seen=new WeakSet(),active=new WeakSet(),galleries=new WeakSet(),readyGalleries=new WeakSet();
 let observer=null;
 function activate(img){
   if(!img?.matches?.(selector)||active.has(img))return;active.add(img);
   observer?.unobserve(img);
   const ready=()=>{
     // The transparent placeholder can itself dispatch load. It is never a photograph impression.
     if(!img.complete||!img.naturalWidth||!img.currentSrc||/^data:/i.test(img.currentSrc))return;
     img.removeAttribute('data-image-pending');img.removeAttribute('data-image-scheduled');
     img.removeEventListener('load',ready);
     img.dispatchEvent(new CustomEvent('mr:image-ready',{bubbles:true}));
   };
   img.addEventListener('load',ready);
   if(img.hasAttribute('data-image-src')||img.hasAttribute('data-image-srcset')){
     img.loading='eager';
     // Source selection is restored as one synchronous operation, before the fallback src.
     const picture=img.closest('picture');
     picture?.querySelectorAll('source[data-image-srcset]').forEach(source=>{
       source.setAttribute('srcset',source.getAttribute('data-image-srcset'));
       source.removeAttribute('data-image-srcset');
     });
     for(const name of ['srcset','src']){
       const key='data-image-'+name;
       if(img.hasAttribute(key)){img.setAttribute(name,img.getAttribute(key));img.removeAttribute(key);}
     }
   }
   ready();
 }
 function images(root){return [...(root?.matches?.(selector)?[root]:[]),...(root?.querySelectorAll?.(selector)||[])];}
 function reveal(root){images(root).forEach(activate);}
 function scan(root){
   images(root).forEach(img=>{
     // The finite Gallery/Our Work grid has its own two-request queue. Never
     // race it with the generic observer, including before its deferred script.
     if(img.closest('#design-grid')&&document.querySelector('script[src^="/assets/gallery-photo-grid.js"]'))return;
     if(seen.has(img))return;seen.add(img);
     const gallery=img.closest(gallerySelector);
     if(!observer||readyGalleries.has(gallery))activate(img);
     else if(gallery){if(!galleries.has(gallery)){galleries.add(gallery);observer.observe(gallery);}}
     else observer.observe(img);
   });
 }
 if('IntersectionObserver'in window){
   observer=new IntersectionObserver(entries=>entries.forEach(entry=>{
     if(!entry.isIntersecting)return;
     if(entry.target.matches(selector))activate(entry.target);
     else{
       // A clipped moving strip must discover its incoming frames before they cross its edge.
       observer.unobserve(entry.target);readyGalleries.add(entry.target);reveal(entry.target);
     }
   }),{rootMargin:'120px 120px',threshold:0});
 }
 window.MrImageScheduling=Object.freeze({reveal});
 scan(document);
 window.addEventListener('load',()=>{if(!window.MrPhotoGalleryBrowser)document.querySelectorAll('#design-grid img[data-image-scheduled]').forEach(activate);},{once:true});
 // Existing galleries retain their image nodes, and angle viewers can clone a pending picture.
 if('MutationObserver'in window)new MutationObserver(records=>records.forEach(record=>record.addedNodes.forEach(scan))).observe(document.documentElement,{childList:true,subtree:true});
 const intent=event=>{
   const target=event.target?.closest?.('[data-photo],[data-project-photo],[data-enlarge],[data-quotation-view],[data-quotation-design],.p2-design-card,.show-card,.product-card,.home-work-card');
   if(target)reveal(target);
 };
 for(const name of ['focusin','pointerdown','click'])document.addEventListener(name,intent,true);
})();
