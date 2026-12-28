/* Floating UI preferences only. Information, form state, history and consent
 * remain owned by the existing service-experience controller. No transport. */
(()=>{'use strict';
 const root=document.body;if(root.dataset.informationTab!=='edge')return;
 const tools=document.querySelector('.mr-service-tools'),trigger=tools?.querySelector('[data-service-information-open]'),panel=document.getElementById('mrServiceInformation');
 if(!tools||!trigger||!panel)return;
 const key='mrsewing.service-information.ui.v1',defaults={version:1,x:1,y:.42,hidden:false};
 let prefs={...defaults},customPosition=false;
 try{const saved=JSON.parse(sessionStorage.getItem(key)||'null');if(saved?.version===1&&typeof saved.hidden==='boolean'&&Number.isFinite(saved.x)&&saved.x>=0&&saved.x<=1&&Number.isFinite(saved.y)&&saved.y>=0&&saved.y<=1){prefs=saved;customPosition=true;}}catch{}
 const probe=document.createElement('div');probe.className='mr-service-safe-insets';probe.setAttribute('aria-hidden','true');document.body.append(probe);
 const header=document.getElementById('site-header'),bar=document.querySelector('.mr-service-contact-bar:not([data-service-panel-contact])');
 let pending=false,placed,gesture,suppressClickUntil=0,settings,settingsOpener;
 const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
 function save(){customPosition=true;try{sessionStorage.setItem(key,JSON.stringify(prefs));}catch{}}
 function limits(){
  const v=visualViewport,css=getComputedStyle(probe),number=x=>parseFloat(x)||0,w=52,h=56;
  const vx=v?.offsetLeft||0,vy=v?.offsetTop||0,vw=v?.width||innerWidth,vh=v?.height||innerHeight;
  const left=vx+12+number(css.paddingLeft),right=vx+vw-12-number(css.paddingRight)-w;
  let top=Math.max(vy+12+number(css.paddingTop),(header?.getBoundingClientRect().bottom||0)+10);
  const contact=bar?.getBoundingClientRect();let bottom=vy+vh-12-number(css.paddingBottom)-h;
  if(contact?.height)bottom=Math.min(bottom,contact.top-12-h);
  return{left,right,top,bottom,w,h,space:right>=left&&bottom>=top};
 }
 function measure(){
  pending=false;const b=limits();tools.hidden=prefs.hidden||!b.space;tools.dataset.customerHidden=String(prefs.hidden);
  if(!b.space)return;
  const x=b.left+prefs.x*(b.right-b.left);let y=b.top+prefs.y*(b.bottom-b.top);
  const anchor=!customPosition&&root.dataset.serviceLauncherAnchor&&document.getElementById(root.dataset.serviceLauncherAnchor)?.getBoundingClientRect();
  if(anchor&&anchor.top>=b.top&&anchor.bottom<=b.bottom+b.h){y=clamp(anchor.top+(anchor.height-b.h)/2-8,b.top,b.bottom);prefs.y=(y-b.top)/Math.max(1,b.bottom-b.top);}
  tools.style.setProperty('--service-float-x',Math.round(x)+'px');tools.style.setProperty('--service-float-y',Math.round(y)+'px');placed={x,y,b};
 }
 function schedule(){if(!pending){pending=true;requestAnimationFrame(measure);}}
 function position(x,y){const b=limits();prefs.x=b.right>b.left?(clamp(x,b.left,b.right)-b.left)/(b.right-b.left):0;prefs.y=b.bottom>b.top?(clamp(y,b.top,b.bottom)-b.top)/(b.bottom-b.top):0;measure();}
 trigger.setAttribute('title','Service Information & Options — drag to move; settings inside');
 trigger.setAttribute('aria-keyshortcuts','Alt+ArrowUp Alt+ArrowDown Alt+ArrowLeft Alt+ArrowRight Shift+F10');
 trigger.addEventListener('pointerdown',event=>{
  if(event.button!==0||!event.isPrimary||panel.open)return;
  measure();if(!placed)return;
  gesture={id:event.pointerId,x:event.clientX,y:event.clientY,start:{...prefs},origin:{x:placed.x,y:placed.y},moved:false};
 });
 window.addEventListener('pointermove',event=>{
  if(!gesture||event.pointerId!==gesture.id)return;
  const dx=event.clientX-gesture.x,dy=event.clientY-gesture.y;
  if(!gesture.moved&&Math.hypot(dx,dy)<8)return;
  if(!gesture.moved){gesture.moved=true;tools.classList.add('is-dragging');try{trigger.setPointerCapture(event.pointerId);}catch{}}
  event.preventDefault();position(gesture.origin.x+dx,gesture.origin.y+dy);
 },{passive:false});
 function end(event){if(!gesture||event.pointerId!==gesture.id)return;const moved=gesture.moved;gesture=null;tools.classList.remove('is-dragging');if(moved){suppressClickUntil=performance.now()+500;save();}try{trigger.releasePointerCapture(event.pointerId);}catch{}}
 window.addEventListener('pointerup',end);window.addEventListener('pointercancel',end);
 // Capture before the existing document open handler and native details action.
 window.addEventListener('click',event=>{if(event.detail>0&&performance.now()<suppressClickUntil&&tools.contains(event.target)){event.preventDefault();event.stopImmediatePropagation();}},true);
 trigger.addEventListener('keydown',event=>{
  if(event.altKey&&['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(event.key)){
   event.preventDefault();measure();const b=placed?.b;if(!b)return;
   if(event.key==='ArrowLeft')prefs.x=0;if(event.key==='ArrowRight')prefs.x=1;
   if(event.key==='ArrowUp')prefs.y=clamp(prefs.y-40/Math.max(1,b.bottom-b.top),0,1);
   if(event.key==='ArrowDown')prefs.y=clamp(prefs.y+40/Math.max(1,b.bottom-b.top),0,1);measure();save();
  }else if(event.key==='ContextMenu'||event.shiftKey&&event.key==='F10'){event.preventDefault();openSettings(trigger);}
 });
 function makeSettings(){
  if(settings)return;
  settings=document.createElement('dialog');settings.className='mr-service-position-dialog';settings.id='mrServiceLauncherSettings';settings.setAttribute('aria-labelledby','mrServicePositionTitle');
  settings.innerHTML='<h2 id="mrServicePositionTitle">Information button settings</h2><p>Drag the Info button to move it, or use these controls. Restore a hidden button through Service Information &amp; Options in Custom Guides or the footer.</p><div class="position-buttons"><button type="button" data-position="left">Left edge</button><button type="button" data-position="right">Right edge</button><button type="button" data-position="up">Move up</button><button type="button" data-position="down">Move down</button><button type="button" data-position="reset">Reset position</button><button type="button" data-position="hide">Hide button</button></div><p data-position-status role="status" aria-live="polite"></p><button type="button" data-position-close>Done</button>';
  document.body.append(settings);
  settings.addEventListener('click',event=>{
   if(event.target===settings){const r=settings.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)settings.close();return;}
   const button=event.target.closest('[data-position]');if(!button){if(event.target.closest('[data-position-close]'))settings.close();return;}
   const action=button.dataset.position,b=limits();
   if(action==='left')prefs.x=0;if(action==='right')prefs.x=1;
   if(action==='up')prefs.y=clamp(prefs.y-40/Math.max(1,b.bottom-b.top),0,1);
   if(action==='down')prefs.y=clamp(prefs.y+40/Math.max(1,b.bottom-b.top),0,1);
   if(action==='reset'){prefs={...defaults};customPosition=false;}
   if(action==='hide'){
    prefs.hidden=true;save();measure();settingsOpener=null;settings.close();window.MrServiceInformation?.close();
    requestAnimationFrame(()=>requestAnimationFrame(()=>document.querySelector('footer [data-service-launcher-restore]')?.focus({preventScroll:true})));return;
   }
   prefs.hidden=false;measure();save();settings.querySelector('[data-position-status]').textContent='Position updated.';
  });
  settings.addEventListener('close',()=>{const target=settingsOpener;settingsOpener=null;if(target?.isConnected&&target.getClientRects().length)target.focus({preventScroll:true});});
  settings.addEventListener('keydown',event=>trap(event,settings));
 }
 function openSettings(opener){makeSettings();if(settings.open)return;settingsOpener=opener;settings.showModal();settings.querySelector('[data-position="left"]').focus({preventScroll:true});}
 function trap(event,dialog){
  if(event.key!=='Tab'||!dialog.open)return;
  const targets=[...dialog.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]')].filter(e=>!e.disabled&&e.tabIndex>=0&&!e.closest('[hidden],[inert]')&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden');
  if(!targets.length){event.preventDefault();return;}
  const first=targets[0],last=targets.at(-1),active=document.activeElement;
  if(event.shiftKey&&(active===first||!targets.includes(active))){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&(active===last||!targets.includes(active))){event.preventDefault();first.focus();}
 }
 panel.addEventListener('keydown',event=>trap(event,panel));
 panel.addEventListener('close',()=>{if(settings?.open){settingsOpener=null;settings.close();}});
 document.addEventListener('click',event=>{
  const restore=event.target.closest?.('[data-service-launcher-restore]'),options=event.target.closest?.('[data-service-position-open]');
  if(options){event.preventDefault();openSettings(options);return;}
  if(!restore||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
  event.preventDefault();prefs.hidden=false;save();measure();
  requestAnimationFrame(()=>{
   if(document.documentElement.classList.contains('home-navigation-open'))document.querySelector('.home-menu-toggle')?.click();
   document.querySelectorAll('#home-navigation details[open]').forEach(e=>e.open=false);
   requestAnimationFrame(()=>{measure();trigger.focus({preventScroll:true});window.MrServiceInformation?.open();});
  });
 });
 window.addEventListener('keydown',event=>{if(event.key==='Escape'&&gesture){prefs=gesture.start;gesture=null;tools.classList.remove('is-dragging');suppressClickUntil=performance.now()+500;measure();}});
 if(window.ResizeObserver){const observer=new ResizeObserver(schedule);if(header)observer.observe(header);if(bar)observer.observe(bar);}
 addEventListener('resize',schedule,{passive:true});addEventListener('scroll',schedule,{passive:true});visualViewport?.addEventListener('resize',schedule,{passive:true});visualViewport?.addEventListener('scroll',schedule,{passive:true});measure();
})();
