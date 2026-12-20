/* R46: per-tab, non-personal browsing lifetime; quotation snapshots have independent identities. */
window.MrSelectionSession=function({clean,unpack,pack,getItems,setItems,browsing,cleanPreference,packPreference,unpackPreference}){
 const browseKey='mrsewing-design-selections-v1',metaKey='mrsewing-design-session-v1',quoteKey='mrsewing-quotation-selections-v1',limit=120000;
 const params=new URLSearchParams(location.search),review=location.pathname==='/services/custom-tailoring/selected-designs/';
 let storageOK=true,meta=null,flow=null,mode='browse',timer,departing=false,preference=null;
 const memory=new Map();
 function load(key,fallback){if(!storageOK&&memory.has(key))return memory.get(key)??fallback;try{const raw=sessionStorage.getItem(key);return raw===null?fallback:JSON.parse(raw);}catch{storageOK=false;return memory.get(key)??fallback;}}
 function put(key,value){memory.set(key,value);try{sessionStorage.setItem(key,JSON.stringify(value));}catch{storageOK=false;}}
 function remove(key){memory.set(key,undefined);try{sessionStorage.removeItem(key);}catch{storageOK=false;}}
 function identifier(){return globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);}
 function metadata(){const value=load(metaKey,null);return value&&typeof value.id==='string'&&['active','closed','expired'].includes(value.status)?value:null;}
 function quotes(){const value=load(quoteKey,{flows:{}});return value&&value.flows&&typeof value.flows==='object'&&!Array.isArray(value.flows)?value:{flows:{}};}
 function storedFlow(id){if(!id||!Object.hasOwn(quotes().flows,id))return null;return quotes().flows[id];}
 function setFlow(id,value){const all=quotes();all.flows[id]=value;put(quoteKey,all);}
 function fresh(rows=[],pref=null){preference=cleanPreference(pref);meta={id:identifier(),status:'active',leftAt:null,expiresAt:null,fabricPreference:preference};mode='browse';flow=null;setItems(clean(rows));put(metaKey,meta);put(browseKey,clean(rows));}
 function expire(){if(meta?.status==='active'&&Number.isFinite(meta.expiresAt)&&Date.now()>=meta.expiresAt){meta={...meta,status:'expired'};put(metaKey,meta);remove(browseKey);if(mode==='browse'){setItems([]);preference=null;}return true;}return false;}
 function schedule(){clearTimeout(timer);if(mode==='browse'&&!browsing()&&meta?.status==='active'&&Number.isFinite(meta.expiresAt))timer=setTimeout(()=>{sync();document.dispatchEvent(new Event('mrsewing:selectionlifetime'));},Math.max(1,meta.expiresAt-Date.now()));}
 function leave(){if(mode!=='browse')return;/* A closed same-origin dialog is background UI, not departure from its browsing parent. */if(window.parent!==window){try{if(window.parent.MrTailoringRequest&&!window.parent.MrTailoringRequest.isOpen())return;}catch{}}sync();if(meta?.status==='active'&&!Number.isFinite(meta.expiresAt)){const leftAt=Date.now();meta={...meta,leftAt,expiresAt:leftAt+limit};put(metaKey,meta);}schedule();}
 function sync(force=false){const latest=metadata();if(mode==='browse'){
  const changed=latest?.id!==meta?.id||latest?.status!==meta?.status;meta=latest;
  if(!meta||meta.status!=='active'){setItems([]);preference=null;return;}
  if(expire())return;
  if(force||changed){setItems(clean(load(browseKey,[])));preference=cleanPreference(meta.fabricPreference);}
  if(browsing()&&!departing&&Number.isFinite(meta.expiresAt)){meta={...meta,leftAt:null,expiresAt:null};put(metaKey,meta);}
 }else if(force&&flow){const saved=storedFlow(flow);setItems(saved&&!saved.completed?clean(saved.items):[]);preference=saved&&!saved.completed?cleanPreference(saved.fabricPreference):null;}schedule();}
 function read(){sync();return clean(getItems());}
 function persist(){sync();const rows=clean(getItems());setItems(rows);if(mode==='quote'&&flow){const old=storedFlow(flow);if(old?.completed){setItems([]);return;}setFlow(flow,{...old,sessionId:old?.sessionId||meta?.id||null,items:rows,fabricPreference:preference});}else if(meta?.status==='active'){meta={...meta,fabricPreference:preference};put(metaKey,meta);put(browseKey,rows);}}
 function startAdd(){sync();if(mode!=='browse'||meta?.status!=='active')fresh();}
 function close(rows=read()){
  if(mode==='quote'&&flow)return flow;
  rows=clean(rows);if(!rows.length)return null;
  flow=identifier();setFlow(flow,{sessionId:meta?.id||null,items:rows,fabricPreference:preference,draftFrom:meta?.draftFrom||null});
  if(meta?.status==='active'){meta={...meta,status:'closed',leftAt:null,expiresAt:null,quoteId:flow};put(metaKey,meta);remove(browseKey);}
  mode='quote';setItems(rows);clearTimeout(timer);if(review)history.replaceState(null,'',url(location.pathname+location.search+location.hash));return flow;
 }
 function url(path,rows=read(),edit=false){const u=new URL(path,location.origin);u.searchParams.set('selection',pack(rows));for(const key of ['selectionFlow','selectionEdit','selectionSession'])u.searchParams.delete(key);if(mode==='quote'&&flow)u.searchParams.set(edit?'selectionEdit':'selectionFlow',flow);else if(meta?.id)u.searchParams.set('selectionSession',meta.id);const pref=packPreference(preference);if(pref)u.searchParams.set('sharedFabric',pref);else u.searchParams.delete('sharedFabric');return u.pathname+u.search+u.hash;}
 function fabricPreference(value){if(arguments.length){preference=cleanPreference(value);persist();}else sync();return cleanPreference(preference);}
 function restoreSnapshot(snapshot){const rows=clean(snapshot?.items);if(!rows.length)return false;flow=identifier();mode='quote';preference=cleanPreference(snapshot.fabricPreference);setItems(rows);setFlow(flow,{sessionId:null,items:rows,fabricPreference:preference});clearTimeout(timer);return true;}
 function complete(){if(mode==='quote'&&flow){const old=storedFlow(flow);setFlow(flow,{sessionId:old?.sessionId||null,items:[],completed:true});setItems([]);preference=null;}}
 meta=metadata();expire();
 const incomingPreference=unpackPreference(params.get('sharedFabric'));
 const incoming=unpack(params.get('selection')),session=params.get('selectionSession'),edit=params.get('selectionEdit');
 const quotePage=location.pathname==='/services/custom-tailoring/fabric/'&&params.get('multiple')==='1'||location.pathname.startsWith('/guides/fabrics/')&&(params.has('fabricFor')||params.get('fabricSelect')==='1')||location.pathname==='/request/'&&params.get('multiple')==='1';
 if(params.has('expressRecovery')&&!browsing()){mode='quote';setItems([]);preference=null;}
 else if(browsing()&&edit){const saved=storedFlow(edit);fresh(saved?(saved.completed?[]:saved.items):incoming,saved?(saved.completed?null:saved.fabricPreference):incomingPreference);if(saved&&!saved.completed){meta.draftFrom=edit;put(metaKey,meta);}const u=new URL(location.href);u.searchParams.delete('selectionEdit');u.searchParams.delete('selectionFlow');u.searchParams.set('selectionSession',meta.id);history.replaceState(null,'',u.pathname+u.search+u.hash);}
 else{
  const requestedFlow=!browsing()&&(params.get('selectionFlow')||(review&&meta?.status==='closed'&&session===meta.id?meta.quoteId:null));
  if(requestedFlow){mode='quote';flow=requestedFlow;let saved=storedFlow(flow);if(!saved&&incoming.length){saved={sessionId:session||null,items:incoming,fabricPreference:incomingPreference};setFlow(flow,saved);}setItems(saved&&!saved.completed?clean(saved.items):[]);preference=saved&&!saved.completed?cleanPreference(saved.fabricPreference):null;}
  else{
   let rows=meta?.status==='active'?clean(load(browseKey,[])):[];
   // Old packed URLs may import only in a genuinely new tab, never over a tombstone/newer session.
   if(!meta){rows=incoming.length?incoming:clean(load(browseKey,[]));if(rows.length)fresh(rows,incomingPreference);else setItems([]);}
   else{setItems(rows);preference=cleanPreference(meta.fabricPreference);if(session===meta.id&&meta.status==='active'&&!rows.length&&incoming.length){setItems(incoming);put(browseKey,incoming);}}
   if(quotePage)close(read());
  }
 }
 if(mode==='browse'){if(browsing())sync();else leave();}
 window.addEventListener('pagehide',()=>{if(browsing()){departing=true;leave();}});
 document.addEventListener('click',e=>{const a=e.target.closest?.('a[href]');if(!a||e.defaultPrevented||a.target==='_blank'||a.hasAttribute('download')||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;const u=new URL(a.href,location.href);if(u.origin!==location.origin||!browsing(u.pathname)){departing=true;leave();}});
 window.addEventListener('pageshow',e=>{departing=false;sync(true);if(e.persisted&&mode==='quote'&&quotePage&&location.pathname!=='/request/'){location.reload();return;}document.dispatchEvent(new Event('mrsewing:selectionlifetime'));});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){sync();document.dispatchEvent(new Event('mrsewing:selectionlifetime'));}});
 return{read,persist,startAdd,close,url,complete,sync,fabricPreference,restoreSnapshot,isQuote:()=>mode==='quote',storageOK:()=>storageOK};
};

/* Shared enquiry preferences; palette labels are requests, never inventory claims. */
window.MrFabricPreferences=function(source){
 const labels={now:'Choose a Fabric',advice:'Help Me Choose',own:'Use My Own Fabric'};
 function clean(value){
  if(!value||typeof value!=='object'||!Object.hasOwn(labels,value.choice))return null;
  const out={choice:value.choice,fabricRef:'',colour:'',colourDescription:'',pattern:''};
  if(out.choice==='now'){
   out.fabricRef=Object.hasOwn(source.fabrics,value.fabricRef||'')?value.fabricRef:'';
   out.colour=Object.hasOwn(source.colours||{},value.colour||'')?value.colour:'';
   out.pattern=Object.hasOwn(source.patterns||{},value.pattern||'')?value.pattern:'';
   if(out.colour==='other'&&typeof value.colourDescription==='string'&&value.colourDescription.length<=80&&/^[\p{L}\p{N} .,'’()/+#-]*$/u.test(value.colourDescription))out.colourDescription=value.colourDescription.trim();
  }
  return out;
 }
 function valid(value){const p=clean(value);return !!p&&(p.choice!=='now'||!!p.fabricRef&&!!p.colour);}
 function details(value){const p=clean(value);return p?{...p,label:labels[p.choice],fabricName:source.fabrics[p.fabricRef]?.name||'',collectionName:source.fabrics[p.fabricRef]?.collection||'',patternName:source.patterns?.[p.pattern]?.name||'',colourName:source.colours?.[p.colour]?.name||''}:null;}
 function pack(value){const p=clean(value);return p?JSON.stringify([p.choice,p.fabricRef,p.colour,p.colourDescription,p.pattern]):'';}
 function unpack(value){try{if(typeof value!=='string'||value.length>600)return null;const a=JSON.parse(value);return Array.isArray(a)&&[4,5].includes(a.length)?clean({choice:a[0],fabricRef:a[1],colour:a[2],colourDescription:a[3],pattern:a[4]||''}):null;}catch{return null;}}
 return{clean,valid,details,pack,unpack};
};

/* Non-personal quotation selections only. Exact photos/fabrics are validated again on the server. */
(()=>{'use strict';const source=JSON.parse(document.getElementById('designSelectionData')?.textContent||'null');if(!source)return;const params=new URLSearchParams(location.search);let items=[],storageOK=true,bar,announcement,redrawSelectionList;
function resolve(x){const d=source.designs[x?.design];if(!d)return null;const project=x.project?source.projects[x.project]:null;if(x.project&&(!project||project.designRef!==x.design))return null;const photos=project?.images||d.images;const image=photos.find(i=>i.url===x.photo);if(!image)return null;return {...x,name:project?.name||d.name,route:project?.route||d.route,category:project?.category||d.audience,src:image.src,alt:image.alt,width:image.width,height:image.height};}
function clean(rows){if(!Array.isArray(rows))return[];const seen=new Set();return rows.map(x=>{const d=resolve(x);if(!d||seen.has(d.photo))return null;seen.add(d.photo);return{design:d.design,photo:d.photo,project:d.project||null,quantity:/^[1-9]\d{0,3}$/.test(String(d.quantity))?Number(d.quantity):1,fabricChoice:['now','advice','own'].includes(d.fabricChoice)?d.fabricChoice:'advice',fabricRef:typeof d.fabricRef==='string'?d.fabricRef:''};}).filter(Boolean);}
function unpack(value){try{return clean(JSON.parse(value).map(a=>{const d=source.designs[a[0]],p=a[2]?source.projects[a[2]]:null,image=(p?.images||d?.images||[])[a[1]];return{design:a[0],photo:image?.url,project:a[2],quantity:a[3],fabricChoice:a[4],fabricRef:a[5]};}));}catch{return[];}}
function browsing(path=location.pathname){return path==='/suits/'||path==='/services/custom-tailoring/'||path==='/collections/'||path==='/showroom/'||path.startsWith('/mensuits/')||path.startsWith('/womensuits/')||path.startsWith('/collections/designs/')&&Object.values(source.designs).some(d=>d.route===path);}
function pack(rows){return JSON.stringify(clean(rows).map(x=>{const d=source.designs[x.design],p=x.project?source.projects[x.project]:null;return[x.design,(p?.images||d.images).findIndex(i=>i.url===x.photo),x.project,x.quantity,x.fabricChoice,x.fabricRef];}));}
const preferences=window.MrFabricPreferences(source);
const lifetime=window.MrSelectionSession({clean,unpack,pack,getItems:()=>items,setItems:rows=>{items=rows;},browsing,cleanPreference:preferences.clean,packPreference:preferences.pack,unpackPreference:preferences.unpack});
function read(){return lifetime.read();}
function packed(){return pack(read());}
function url(path){return lifetime.url(path);}
function save(){lifetime.persist();storageOK=lifetime.storageOK();if(document.querySelector('[data-selection-list]')||params.get('multiple')==='1'&&document.getElementById('fabricChoiceForm'))history.replaceState(null,'',url(location.pathname+location.search+location.hash));refresh();document.dispatchEvent(new Event('mrsewing:selectionchange'));}
function add(x){const d=resolve(x);if(!d)return false;lifetime.startAdd();if(!items.some(y=>y.photo===d.photo))items.push({design:x.design,photo:x.photo,project:x.project,quantity:1,fabricChoice:'advice',fabricRef:''});save();return true;}
function batch(){return params.get('multiple')==='1'&&!!document.getElementById('customerRequestForm')&&document.getElementById('customerRequestForm').dataset.special!=='true';}
function isSelectedQuote(){const f=document.getElementById('customerRequestForm');return !!f&&f.dataset.kind==='quotation'&&f.dataset.special!=='true'&&params.get('general')!=='1'&&document.getElementById('requestService')?.value==='custom-tailoring'&&document.getElementById('requestOrder')?.value==='standard'&&(batch()||!!window.MrSelectedDesign?.resolve(window.mrRequestContext?.read()||{}));}
function quoteRows(){if(lifetime.isQuote()||batch())return read();const state=window.mrRequestContext?.read()||{},r=window.MrSelectedDesign?.resolve(state);return r?clean([{design:state.design,photo:r.photoURL,project:state.project,quantity:Number(document.getElementById('requestQuantity')?.value)||1,fabricChoice:state.fabricChoice,fabricRef:state.fabricRef||''}]):[];}
function quoteSnapshot(){return quoteRows().map(x=>{const r=resolve(x);return{...r,name:friendly(r.name),fabricName:x.fabricChoice==='own'?'I Have My Own Fabric':x.fabricChoice==='advice'?'Help Me Choose Fabric':source.fabrics[x.fabricRef]?.name||'Choose Fabric'};});}
function quoteURL(path){const rows=quoteRows();lifetime.close(rows);return lifetime.url(path,rows,browsing(new URL(path,location.origin).pathname));}
function fabricPreference(){return lifetime.fabricPreference();}
function fabricPreferenceDetails(){return preferences.details(fabricPreference());}
function setFabricPreference(value){const p=preferences.clean(value);if(!p)return false;items=read();for(const row of items){row.fabricChoice=p.choice;row.fabricRef=p.fabricRef;}lifetime.fabricPreference(p);save();document.dispatchEvent(new CustomEvent('mrsewing:fabricpreference',{detail:{choice:p.choice}}));return true;}
function ensureQuote(){
 // A fresh portfolio link carries the selection explicitly. Hydrate it from
 // the same published catalogue as the basket, without waiting for request
 // scripts or closing a separate browsing session.
 if(location.pathname==='/services/custom-tailoring/fabric/'&&params.has('project')&&
    !['selection','selectionFlow','selectionSession','selectionEdit','expressRecovery','multiple'].some(key=>params.has(key))){
  const project=params.get('project'),design=params.get('design'),photo=params.get('photo');
  if(params.get('service')!=='custom-tailoring'||params.get('order')!=='standard'||
     !Object.hasOwn(source.projects,project)||!Object.hasOwn(source.designs,design)||
     source.projects[project].designRef!==design)return [];
  const rows=clean([{project,design,photo,quantity:1,fabricChoice:'advice'}]);
  if(!lifetime.restoreSnapshot({items:rows}))return [];
  const target=lifetime.url(location.pathname+location.search+location.hash);
  params.set('selectionFlow',new URL(target,location.origin).searchParams.get('selectionFlow'));
  history.replaceState(null,'',target);
  return read();
 }
 if(!read().length&&!lifetime.isQuote()&&!params.has('selection')&&!params.has('selectionFlow')&&params.get('multiple')!=='1'&&params.has('design')){const c=window.mrRequestContext?.read()||{},r=window.MrSelectedDesign?.resolve(c);if(r)items=clean([{design:c.design,photo:r.photoURL,project:c.project,quantity:1,fabricChoice:c.fabricChoice,fabricRef:c.fabricRef}]);}lifetime.close(read());return read();}
function quotationURL(){const rows=ensureQuote(),first=rows[0];if(!first)return url('/request/?multiple=1');const c={service:'custom-tailoring',order:'standard',design:first.design,photo:first.photo,project:first.project||undefined,fabricChoice:first.fabricChoice,fabricRef:first.fabricRef||undefined};window.mrRequestContext?.update(c);const u=new URL(url('/request/?multiple=1'),location.origin);for(const [k,v]of Object.entries(c))if(v)u.searchParams.set(k,v);return u.pathname+u.search;}
function decorate(d){if(!isSelectedQuote()||d.Service!=='Custom Tailoring & Suits')return d;const rows=quoteRows(),first=rows[0];d['Selected Design Count']=String(rows.length);d.Quantity=String(rows.reduce((n,x)=>n+x.quantity,0));d['Total Garments']=d.Quantity;d['Selected Designs']=rows.map((x,i)=>{const r=resolve(x);return(i+1)+'. '+friendly(r.name)+' | Quantity: '+x.quantity+' | '+x.photo+' | Fabric: '+(x.fabricChoice==='own'?'I have my own fabric':x.fabricChoice==='advice'?'Help me choose fabric':(source.fabrics[x.fabricRef]?.name||'Choose fabric'));}).join('\n');for(const k of ['Order Priority','After-hours Request','Garment Type','Other Garment','Fabric Preferences','Preferred Date','Preferred Time','Fabric Reference','Selected Fabric','Fabric Category','Fabric Tier','Fabric Preference','Fabric Assistance'])delete d[k];if(first){const r=resolve(first);d['Design Reference']=first.design;d['Selected Photograph URL']=first.photo;d['Design Image']=first.photo;d['Design Name']=friendly(r.name);d['Design Link']=new URL(r.route,'https://mrsewingfashion.com').href;d['Fabric Choice']=first.fabricChoice==='now'?'Customer fabric choice':first.fabricChoice==='own'?'Customer-Supplied Fabric':'Help Me Choose Fabric';if(first.fabricChoice==='now')d['Fabric Reference']=first.fabricRef;if(first.project)d['Portfolio Reference']=first.project;}const pref=fabricPreferenceDetails();if(pref){d['Shared Fabric Preference']=pref.label;d['Fabric Preference Scope']='Whole selected-design enquiry; suitability assessed for each garment';d['Fabric Choice']=pref.choice==='now'?'Customer fabric choice':pref.choice==='own'?'Customer-Supplied Fabric':'Help Me Choose Fabric';for(const key of ['Selected Fabric','Fabric Reference','Fabric Preference','Fabric Assistance','Fabric Category','Fabric Tier'])delete d[key];if(pref.choice==='now'){d['Selected Fabric']=pref.fabricName;d['Fabric Reference']=pref.fabricRef;if(pref.collectionName)d['Fabric Collection']=pref.collectionName;if(pref.patternName)d['Pattern & Texture']=pref.patternName;d['Preferred Colour']=pref.colourName+(pref.colourDescription?' — '+pref.colourDescription:'');d['Preferred Colour Reference']=pref.colour;if(pref.colourDescription)d['Colour Description']=pref.colourDescription;}else if(pref.choice==='own')d['Fabric Preference']='Customer-Supplied Fabric';else d['Fabric Assistance']='Requested';d['Selected Designs']=rows.map((x,i)=>(i+1)+'. '+friendly(resolve(x).name)+' | Quantity: '+x.quantity+' | '+x.photo).join('\n');}d['Requested Completion Time Zone']='Africa/Kigali (UTC+02:00)';return d;}
function submission(){return isSelectedQuote()?quoteRows():undefined;}
function review(dl){if(isSelectedQuote())window.MrSelectedSuitQuote?.review(dl);}
function friendly(name){return String(name).replace(/\s*[—·-]\s*MS-\d+\b/g,'').trim();}
function sharingSnapshot(){return read().map(x=>{const r=resolve(x);return{...r,name:friendly(r.name)};});}
window.MrDesignSelections={recoverySnapshot:()=>({items:read(),fabricPreference:fabricPreference()}),restoreQuotationSnapshot:s=>lifetime.restoreSnapshot(s),read,add,fabricPreference,fabricPreferenceDetails,setFabricPreference,fabricPreferenceValid:()=>!fabricPreference()||preferences.valid(fabricPreference()),quotationURL,editSelectionsURL:()=>quoteURL('/suits/'),decorate,submission,review,sharingSnapshot,quoteRows,quoteSnapshot,isSelectedQuote,selectionURL:path=>isSelectedQuote()?quoteURL(path):url(path),isBatch:batch,fabricMode:!!document.getElementById('fabricChoiceForm')};
function refresh(){const allowed=browsing();const count=read().length;document.documentElement.classList.toggle('has-selected-designs',!!count&&allowed);if(bar){bar.hidden=!count||!allowed;bar.href=url('/services/custom-tailoring/selected-designs/');bar.querySelector('[data-selected-count]').textContent=count+' '+(count===1?'Design':'Designs')+' Selected';}for(const b of document.querySelectorAll('[data-select-design]:not([data-quotation-design])')){const d=source.designs[b.dataset.selectDesign],u=new URL(b.href||location.href,location.origin);const photo=u.searchParams.get('photo')||d?.images[0]?.url;const selected=items.some(x=>x.design===b.dataset.selectDesign&&x.photo===photo);b.setAttribute('aria-pressed',String(selected));b.textContent=selected?'Design Selected ✓':'Select This Design';}}
document.addEventListener('mrsewing:selectionlifetime',()=>{refresh();redrawSelectionList?.();if(isSelectedQuote())window.MrSelectedSuitQuote?.refresh();});
document.addEventListener('DOMContentLoaded',()=>{if(isSelectedQuote())lifetime.close(quoteRows());const current=document.getElementById('design-data');if(current){const d=JSON.parse(current.textContent).design;const button=document.querySelector('.design-enquiry');if(button&&!button.hasAttribute('data-quotation-design')){button.dataset.selectDesign=d.id;button.setAttribute('role','button');button.addEventListener('keydown',e=>{if(e.key===' '){e.preventDefault();button.click();}});}}
bar=document.createElement('a');bar.className='selected-design-bar';bar.hidden=true;bar.href='/services/custom-tailoring/selected-designs/';bar.innerHTML='<span data-selected-count></span><span>Review Your Designs <span aria-hidden="true">→</span></span>';announcement=document.createElement('p');announcement.className='visually-hidden';announcement.dataset.selectionAnnouncement='';announcement.setAttribute('role','status');announcement.setAttribute('aria-live','polite');announcement.setAttribute('aria-atomic','true');document.body.append(bar,announcement);refresh();
for(const b of document.querySelectorAll('[data-select-design]:not([data-quotation-design])'))b.addEventListener('click',e=>{e.preventDefault();const d=source.designs[b.dataset.selectDesign],u=new URL(b.href||location.href,location.origin),ctx=window.mrRequestContext?.read()||{};const project=u.searchParams.get('project')||(ctx.design===d.id?ctx.project:null);const photo=u.searchParams.get('photo')||(ctx.design===d.id?ctx.photo:null)||d.images[0].url;if(add({design:d.id,photo,project})){announcement.textContent='Added. Keep browsing or review your selections.';document.dispatchEvent(new CustomEvent('mrsewing:designselected',{detail:{trigger:b}}));if(!storageOK)announcement.textContent='Use Selected Designs to continue with these selections; browser storage is unavailable.';}});
const list=document.querySelector('[data-selection-list]');if(list){function draw(){list.replaceChildren();let total=document.querySelector('[data-selection-total]');if(!total){total=document.createElement('p');total.dataset.selectionTotal='';total.setAttribute('role','status');list.before(total);}const updateTotal=()=>{const rows=read();total.textContent=rows.length+' '+(rows.length===1?'design':'designs')+' · '+rows.reduce((n,x)=>n+x.quantity,0)+' '+(rows.reduce((n,x)=>n+x.quantity,0)===1?'garment':'garments');};updateTotal();if(!read().length){list.textContent='No designs selected yet. Return to the suit galleries to select your designs.';}for(const x of read()){const r=resolve(x),article=document.createElement('article'),h=document.createElement('h2'),a=document.createElement('a'),image=document.createElement('img'),label=document.createElement('label'),q=document.createElement('input'),remove=document.createElement('button');h.textContent=friendly(r.name);a.href=new URL(r.src,location.origin).href;a.target='_blank';a.rel='noopener';a.className='selection-photo';a.setAttribute('aria-label','View selected photograph of '+friendly(r.name));image.src=r.src;image.alt=r.alt;image.width=r.width;image.height=r.height;image.loading='lazy';image.decoding='async';a.append(image);label.textContent='Garment quantity';q.type='number';q.min='1';q.max='9999';q.value=x.quantity;q.required=true;label.append(q);q.addEventListener('change',()=>{if(q.reportValidity()){items.find(y=>y.photo===x.photo).quantity=Number(q.value);save();announcement.textContent='Quantity updated for '+friendly(r.name)+'.';updateTotal();}});remove.type='button';remove.className='home-button';remove.textContent='Remove Design';remove.addEventListener('click',()=>{const index=read().findIndex(y=>y.photo===x.photo);items=items.filter(y=>y.photo!==x.photo);save();draw();announcement.textContent=friendly(r.name)+' removed. '+read().length+' designs selected.';const controls=list.querySelectorAll('button');if(controls.length)controls[Math.min(index,controls.length-1)].focus();else{list.tabIndex=-1;list.focus();}});const details=document.createElement('div');details.className='selection-design-details';const controls=document.createElement('div');controls.className='selection-quantity';const minus=document.createElement('button'),plus=document.createElement('button');minus.type=plus.type='button';minus.textContent='−';plus.textContent='+';minus.setAttribute('aria-label','Decrease quantity for '+friendly(r.name));plus.setAttribute('aria-label','Increase quantity for '+friendly(r.name));for(const [button,change] of [[minus,-1],[plus,1]])button.addEventListener('click',()=>{q.value=Math.min(9999,Math.max(1,(Number(q.value)||1)+change));q.dispatchEvent(new Event('change'));});q.setAttribute('aria-label','Quantity for '+friendly(r.name));controls.append(minus,label,plus);details.append(h,controls,remove);article.append(a,details);list.append(article);}const next=document.querySelector('[data-selected-continue]');next.hidden=!items.length;next.href=url('/services/custom-tailoring/fabric/?multiple=1');const actions=document.querySelector('[data-selection-actions]');if(actions)actions.hidden=!items.length;const browse=document.querySelector('[data-selection-list] + p a');if(browse&&lifetime.isQuote())browse.href=lifetime.url('/suits/',read(),true);}redrawSelectionList=draw;draw();const next=document.querySelector('[data-selected-continue]');next.addEventListener('click',e=>{const rows=read();if(!rows.length){e.preventDefault();draw();announcement.textContent='Your unfinished selections have expired. Please select your designs again.';return;}lifetime.close(rows);next.href=url('/services/custom-tailoring/fabric/?multiple=1');refresh();});}
if(document.getElementById('fabricChoiceForm')||location.pathname==='/guides/fabrics/'&&(params.has('fabricFor')||params.get('fabricSelect')==='1'))ensureQuote();
window.MrFabricJourney?.({api:window.MrDesignSelections,source,resolve,friendly,url,ensureQuote,preferences});
for(const a of document.querySelectorAll('[data-edit-designs]')){a.href=isSelectedQuote()?quoteURL('/suits/'):storageOK?'/suits/':url('/suits/');a.addEventListener('click',()=>{if(isSelectedQuote()){a.href=quoteURL('/suits/');return;}if(!batch()&&!items.length){const s=window.mrRequestContext?.read()||{},d=window.MrSelectedDesign?.resolve(s);if(d)add({design:s.design,photo:d.photoURL,project:s.project});}a.href=storageOK?'/suits/':url('/suits/');});}
if(isSelectedQuote()){const success=document.getElementById('requestSuccess');if(success)new MutationObserver(()=>{if(!success.hidden){lifetime.complete();refresh();const u=new URL(location.href);u.searchParams.delete('selection');u.searchParams.delete('multiple');history.replaceState(null,'',u.pathname+u.search+u.hash);}}).observe(success,{attributes:true,attributeFilter:['hidden']});}
});
})();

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
