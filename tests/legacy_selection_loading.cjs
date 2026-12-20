/* Initial legacy selection state remains usable while request presentation loads.
 * These VM tests make no browser, network, provider or advertising requests. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const ROOT=path.resolve(__dirname,'..'),ORIGIN='https://staging.example.invalid';
const copy=value=>JSON.parse(JSON.stringify(value));
const data={designs:{'MS-031':{name:'White Suit',route:'/collections/designs/white-suit/',audience:'men',images:[{url:'https://mrsewingfashion.com/white.jpg',src:'/white.jpg',alt:'White suit reference',width:600,height:900},{url:'https://mrsewingfashion.com/white-back.jpg',src:'/white-back.jpg',alt:'White suit back reference',width:600,height:900}]},'MS-143':{name:'Blue Suit',route:'/collections/designs/blue-suit/',audience:'women',images:[{url:'https://mrsewingfashion.com/blue.jpg',src:'/blue.jpg',alt:'Blue suit reference',width:600,height:900}]}},projects:{},fabrics:{'men-wool':{name:'Wool',collection:'Wool Collection'}},colours:{navy:{name:'Navy Blue'}},patterns:{plain:{name:'Plain'}}};
const rows=[{design:'MS-031',photo:data.designs['MS-031'].images[1].url,project:null,quantity:2,fabricChoice:'own',fabricRef:''},{design:'MS-143',photo:data.designs['MS-143'].images[0].url,project:null,quantity:1,fabricChoice:'advice',fabricRef:''}];
const packed=JSON.stringify([['MS-031',1,null,2,'own',''],['MS-143',0,null,1,'advice','']]);
class Signal{constructor(type,props={}){this.type=type;Object.assign(this,props);this.defaultPrevented=false;}preventDefault(){this.defaultPrevented=true;}stopPropagation(){}}
class Target{
 constructor(){this.listeners=new Map();}
 addEventListener(type,fn,options){const list=this.listeners.get(type)||[];list.push({fn,once:!!options?.once});this.listeners.set(type,list);}
 removeEventListener(type,fn){this.listeners.set(type,(this.listeners.get(type)||[]).filter(x=>x.fn!==fn));}
 dispatchEvent(event){if(!event.target)event.target=this;for(const entry of [...(this.listeners.get(event.type)||[])]){entry.fn.call(this,event);if(entry.once)this.removeEventListener(event.type,entry.fn);}return !event.defaultPrevented;}
}
class Node extends Target{
 constructor(tag){super();this.tagName=tag.toUpperCase();this.dataset={};this.children=[];this.attrs=new Map();this.hidden=false;this.className='';this.textContent='';this.classList={add(){},remove(){},toggle(){}};}
 setAttribute(key,value){this.attrs.set(key,String(value));if(key==='src'||key==='href')this[key]=String(value);}
 getAttribute(key){return this.attrs.get(key)??null;}
 hasAttribute(key){return this.attrs.has(key);}
 removeAttribute(key){this.attrs.delete(key);}
 append(...children){for(const child of children){child.parentNode=this;this.children.push(child);this.onappend?.(child);}}
 appendChild(child){this.append(child);return child;}
 remove(){if(this.parentNode)this.parentNode.children=this.parentNode.children.filter(n=>n!==this);this.removed=true;}
 closest(selector){if(selector.includes('selected-design-bar')&&this.className==='selected-design-bar')return this;if(selector.includes('tailoring-resume-request')&&this.className.includes('tailoring-resume-request'))return this;return null;}
 querySelector(selector){if(selector==='[data-selected-count]'&&this.className==='selected-design-bar')return this.selectionCountNode??=new Node('span');return null;}
 querySelectorAll(){return [];}
 focus(){this.focused=true;}
}
function fixture(route,{store=new Map(),denied=false,now=Date.parse('2026-12-12T12:00:00Z'),loadCore=true,selectionData=data}={}){
 const window=new Target(),document=new Target(),resources=[],assigned=[],timers=new Map();let serial=0,url=new URL(route,ORIGIN),time=now;
 const location={get href(){return url.href;},set href(value){url=new URL(value,url);},get pathname(){return url.pathname;},get search(){return url.search;},get hash(){return url.hash;},get origin(){return url.origin;},assign(value){assigned.push(new URL(value,url).href);},reload(){}};
 const elements=new Map([['designSelectionData',{textContent:JSON.stringify(selectionData)}]]);
 if(location.pathname==='/services/custom-tailoring/fabric/')elements.set('fabricChoiceForm',{});
 const form=location.pathname==='/request/'?{dataset:{kind:'quotation'}}:null;
 if(form){elements.set('customerRequestForm',form);elements.set('requestService',{value:'custom-tailoring'});elements.set('requestOrder',{value:'standard'});}
 document.getElementById=id=>elements.get(id)||null;document.querySelector=selector=>selector==='a.selected-design-bar'||selector==='.selected-design-bar'?document.bar||null:null;document.querySelectorAll=()=>[];
 document.readyState='complete';document.hidden=false;document.createElement=tag=>new Node(tag);document.documentElement=new Node('html');document.head=new Node('head');document.body=new Node('body');document.currentScript={src:ORIGIN+'/assets/design-selections.js?v=selection-test'};
 const collect=node=>{if(['SCRIPT','LINK'].includes(node.tagName))resources.push(node);};document.head.onappend=collect;document.body.onappend=collect;
 const storage={getItem(key){if(denied)throw Error('Storage denied');return store.has(key)?store.get(key):null;},setItem(key,value){if(denied)throw Error('Storage denied');store.set(key,String(value));},removeItem(key){if(denied)throw Error('Storage denied');store.delete(key);}};
 const history={state:null,replaceState(state,_title,value){this.state=state;if(value)url=new URL(value,url);},pushState(state,_title,value){this.state=state;if(value)url=new URL(value,url);}};
 const RealDate=Date;class TestDate extends RealDate{constructor(...args){super(...(args.length?args:[time]));}static now(){return time;}}
 Object.assign(window,{document,location,history,sessionStorage:storage,parent:window,HTMLDialogElement:function(){},crypto:{randomUUID:()=>`flow-${++serial}-${Math.random()}`}});
 const context=vm.createContext({window,document,location,history,sessionStorage:storage,URL,URLSearchParams,Event:Signal,CustomEvent:Signal,Date:TestDate,Map,Set,console,crypto:window.crypto,setTimeout:(fn,delay)=>{const id=++serial;timers.set(id,{fn,delay});return id;},clearTimeout:id=>timers.delete(id),MutationObserver:class{observe(){}}});
 const run=name=>vm.runInContext(fs.readFileSync(name==='design-selections.js'&&process.env.MR_SELECTION_BASELINE||path.join(ROOT,'_templates',name),'utf8'),context,{filename:name});
 if(loadCore)for(const name of ['selection-session.js','shared-fabric.js','design-selections.js'])run(name);
 return{window,document,location,store,resources,assigned,context,run,api:window.MrDesignSelections,advance:ms=>time+=ms,fire:(type,props={})=>document.dispatchEvent(new Signal(type,props)),complete(node,type='load'){node.dispatchEvent(new Signal(type));node['on'+type]?.();},bar(path='/services/custom-tailoring/selected-designs/'){const bar=new Node('a');bar.className='selected-design-bar';bar.href=new URL(path,ORIGIN).href;document.bar=bar;return bar;}};
}
function coreScenarios(){
 const first=fixture('/mensuits/?selection='+encodeURIComponent(packed));
 assert.deepEqual(copy(first.api.read()),rows,'Initial core restores exact photos, garments and legacy fabric choices without presentation modules.');
 assert.equal(first.resources.length,0,'Core restoration requests no lazy presentation resources.');
 const pref={choice:'now',fabricRef:'men-wool',colour:'navy',colourDescription:'',pattern:'plain'};
 assert.equal(first.api.setFabricPreference(pref),true);assert.deepEqual(copy(first.api.fabricPreference()),pref);
 const quoteA=first.api.quotationURL(),flowA=new URL(quoteA,ORIGIN).searchParams.get('selectionFlow');assert(flowA);
 const expected=rows.map(row=>({...row,fabricChoice:'now',fabricRef:'men-wool'}));
 const receiver=fixture(quoteA,{store:first.store});assert.deepEqual(copy(receiver.api.quoteRows()),expected);assert.deepEqual(copy(receiver.api.fabricPreference()),pref);
 const edit=receiver.api.editSelectionsURL(),editing=fixture(edit,{store:first.store});
 assert(!new URL(editing.location.href).searchParams.has('selectionEdit'),'Editing normalizes the inherited URL before later request modules run.');
 assert(new URL(editing.location.href).searchParams.has('selectionSession'));assert.deepEqual(copy(editing.api.read()),expected);
 assert.equal(JSON.parse(first.store.get('mrsewing-design-session-v1')).draftFrom,flowA,'Explicit design edit retains its original draft inheritance.');
 editing.api.add({design:'MS-031',photo:data.designs['MS-031'].images[0].url});const quoteB=editing.api.quotationURL(),flowB=new URL(quoteB,ORIGIN).searchParams.get('selectionFlow');assert.notEqual(flowA,flowB);
 assert.equal(fixture(quoteB,{store:first.store}).api.read().length,3);assert.deepEqual(copy(fixture(quoteA,{store:first.store}).api.read()),expected,'A second quotation flow does not overwrite the first.');
 const flows=JSON.parse(first.store.get('mrsewing-quotation-selections-v1'));flows.flows[flowA]={...flows.flows[flowA],items:[],completed:true};first.store.set('mrsewing-quotation-selections-v1',JSON.stringify(flows));
 assert.deepEqual(copy(fixture(quoteA,{store:first.store}).api.read()),[],'Packed stale links cannot revive a completed quotation.');assert.equal(fixture(quoteB,{store:first.store}).api.read().length,3);
 const denied=fixture('/mensuits/?selection='+encodeURIComponent(packed),{denied:true});assert.deepEqual(copy(denied.api.read()),rows);assert(denied.api.quotationURL().includes('selection='),'Unavailable browser storage retains an explicit URL handoff.');
 const malformed=fixture('/mensuits/',{store:new Map([['mrsewing-design-session-v1','{broken'],['mrsewing-design-selections-v1','{broken']])});assert.deepEqual(copy(malformed.api.read()),[]);assert(malformed.api.add({design:'MS-143',photo:data.designs['MS-143'].images[0].url}));assert.equal(malformed.api.read().length,1);
 const expiryStore=new Map(),active=fixture('/mensuits/?selection='+encodeURIComponent(packed),{store:expiryStore});active.window.dispatchEvent(new Signal('pagehide'));const away=fixture('/',{store:expiryStore});away.advance(120001);assert.deepEqual(copy(away.api.read()),[],'Initial state still checks the persisted two-minute browsing expiry.');assert.deepEqual(copy(fixture('/mensuits/?selection='+encodeURIComponent(packed),{store:expiryStore,now:Date.parse('2026-12-12T12:03:00Z')}).api.read()),[],'A packed stale browsing link cannot revive an expired session.');
 return 12;
}
function directProjectScenarios(){
 const html=fs.readFileSync(path.join(ROOT,'services/custom-tailoring/fabric/index.html'),'utf8');
 const selectionData=JSON.parse(html.match(/<script id="designSelectionData" type="application\/json">([\s\S]*?)<\/script>/)[1]);
 const pathFor=(slug,extras={})=>{
  const project=selectionData.projects[slug];
  return '/services/custom-tailoring/fabric/?'+new URLSearchParams({
   service:'custom-tailoring',order:'standard',project:slug,design:project.designRef,photo:project.images[0].url,...extras
  });
 };
 const navy='legacy-navy-graduation-suit',off='off-white-graduation-suit';
 const first=fixture(pathFor(navy),{selectionData});first.fire('DOMContentLoaded');
 const original=copy(first.api.read());assert.equal(original.length,1);
 assert.equal(original[0].design,'MS-177');assert.equal(original[0].project,navy);
 assert.equal(original[0].photo,selectionData.projects[navy].images[0].url);
 assert.equal(original[0].quantity,1);assert.equal(original[0].fabricChoice,'advice');
 const flowA=new URL(first.location.href).searchParams.get('selectionFlow');
 assert.ok(flowA);
 assert(first.api.setFabricPreference({choice:'own'}));
 const reopened=fixture(new URL(first.location.href).pathname+new URL(first.location.href).search,{selectionData,store:first.store});
 reopened.fire('DOMContentLoaded');assert.equal(reopened.api.fabricPreference().choice,'own');
 const next=fixture(pathFor(off),{selectionData,store:first.store});next.fire('DOMContentLoaded');
 const newRows=copy(next.api.read());assert.equal(newRows.length,1);assert.equal(newRows[0].design,'MS-005');
 assert.equal(newRows[0].photo,selectionData.projects[off].images[0].url);
 const flowB=new URL(next.location.href).searchParams.get('selectionFlow');assert.notEqual(flowA,flowB);
 assert.equal(next.api.fabricPreference(),null,'An independent project must not inherit another project’s fabric preference.');
 const q=next.api.quotationURL();const quote=fixture(q,{selectionData,store:first.store});
 quote.fire('DOMContentLoaded');assert.deepEqual(copy(quote.api.quoteRows()),newRows);
 assert.equal(new URL(quote.location.href).searchParams.get('project'),off);
 assert.equal(fixture(first.location.href,{selectionData,store:first.store}).api.fabricPreference().choice,'own');
 for(const overrides of [{design:'MS-005'},{project:'invalid'},{photo:'https://example.invalid/fake'},{order:'express'},{service:'cleaning'}]){
  const invalid=fixture(pathFor(navy,overrides),{selectionData});invalid.fire('DOMContentLoaded');assert.deepEqual(copy(invalid.api.read()),[]);
 }
 const browse=fixture('/mensuits/',{selectionData});
 assert(browse.api.add({design:'MS-177',project:navy,photo:selectionData.projects[navy].images[0].url}));
 const untouched=copy(browse.api.read());
 const link=fixture(pathFor(off),{selectionData,store:browse.store});link.fire('DOMContentLoaded');
 assert.equal(link.api.read()[0].project,off);
 assert.deepEqual(copy(fixture('/mensuits/',{selectionData,store:browse.store}).api.read()),untouched,'Direct project links must leave the existing browse basket intact.');
 const denied=fixture(pathFor(off),{selectionData,denied:true});denied.fire('DOMContentLoaded');
 assert.equal(denied.api.read()[0].project,off);
 assert.equal(fixture(denied.api.quotationURL(),{selectionData,denied:true}).api.read()[0].project,off,'The explicit URL keeps the design if browser storage is unavailable.');
 return 10;
}
async function loaderScenarios(){
 const tick=async()=>{for(let i=0;i<12;i++)await Promise.resolve();};
 const loader=f=>{f.run('design-selection-loader.js');return f.window.MrTailoringRequest;};
 const click=(f,node,props={})=>{const event=new Signal('click',{target:node,button:0,...props});f.document.dispatchEvent(event);return event;};
 const loaded=async(f,api)=>{assert.equal(f.resources[0].tagName,'LINK');assert.equal(f.resources.length,1,'Dialog script waits for its stylesheet.');f.complete(f.resources[0]);await tick();assert.equal(f.resources[1].tagName,'SCRIPT');f.window.MrTailoringRequest=api;f.complete(f.resources[1]);await tick();};
 let checks=0;
 for(const route of ['/suits/','/services/custom-tailoring/','/collections/','/mensuits/','/womensuits/modern/','/collections/designs/white-suit/']){const f=fixture(route);assert.equal(typeof loader(f)?.open,'function');assert.equal(f.resources.length,0,'Browsing without request intent requests no dialog resource.');checks++;}
 for(const route of ['/','/request/','/services/custom-tailoring/fabric/','/guides/fabrics/','/our-work/','/services/alterations/']){const f=fixture(route);assert.equal(loader(f),undefined);assert.equal(f.resources.length,0);checks++;}
 for(const guard of ['embedded','unsupported']){const f=fixture('/mensuits/');if(guard==='embedded')f.window.parent={};else delete f.window.HTMLDialogElement;assert.equal(loader(f),undefined);assert.equal(f.resources.length,0);checks++;}

 const f=fixture('/mensuits/'),lazy=loader(f),first=f.bar('/services/custom-tailoring/selected-designs/?selectionSession=first');
 for(const target of ['https://example.invalid/request/','/contact/','javascript:alert(1)'])assert.equal(lazy.open(target,first),false);
 for(const props of [{ctrlKey:true},{metaKey:true},{shiftKey:true},{altKey:true},{button:1}])assert.equal(click(f,first,props).defaultPrevented,false);
 const ignored=new Signal('click',{target:first,button:0});ignored.preventDefault();f.document.dispatchEvent(ignored);assert.equal(f.resources.length,0);
 assert.equal(lazy.isOpen(),false);assert.equal(click(f,first).defaultPrevented,true);assert.equal(first.getAttribute('aria-busy'),'true');
 const second=f.bar('/services/custom-tailoring/selected-designs/?selectionSession=latest');f.fire('mrsewing:designselected',{detail:{trigger:second}});
 const calls=[],api={open:(...args)=>calls.push(args),close(){},isOpen:()=>true};await loaded(f,api);
 assert.equal(calls.length,1,'Rapid request intent shares one load and opens only the newest request.');assert.equal(calls[0][0],second.href);assert.equal(calls[0][1],second);assert.equal(calls[0][2],true,'A new design retains the original fresh-frame contract.');
 assert.equal(first.getAttribute('aria-busy'),null);assert.equal(second.getAttribute('aria-busy'),null);assert.equal(f.resources.length,2);
 click(f,second);f.fire('mrsewing:designselected',{detail:{trigger:second}});assert.equal(calls.length,1,'Once replaced, the bootstrap leaves all interactions to the retained controller.');checks+=5;

 const noBar=fixture('/mensuits/'),fallbackURL='/services/custom-tailoring/selected-designs/?selectionSession=handoff';noBar.api.selectionURL=()=>fallbackURL;loader(noBar);noBar.fire('mrsewing:designselected',{detail:{}});const noBarCalls=[];await loaded(noBar,{open:(...args)=>noBarCalls.push(args)});assert.equal(noBarCalls[0][0],ORIGIN+fallbackURL);checks++;
 for(const cancel of ['close','back']){const cancelled=fixture('/mensuits/'),controller=loader(cancelled),bar=cancelled.bar();controller.open(bar.href,bar);if(cancel==='close')controller.close();else cancelled.window.dispatchEvent(new Signal('popstate'));const opens=[];await loaded(cancelled,{open:(...args)=>opens.push(args)});assert.equal(opens.length,0);assert.equal(cancelled.assigned.length,0);assert.equal(bar.getAttribute('aria-busy'),null);checks++;}

 const styleFailure=fixture('/mensuits/'),styleLazy=loader(styleFailure),styleBar=styleFailure.bar();styleLazy.open(styleBar.href,styleBar);styleFailure.complete(styleFailure.resources[0],'error');await tick();assert.deepEqual(styleFailure.assigned,[styleBar.href]);assert.equal(styleFailure.resources[0].removed,true);assert.equal(styleBar.getAttribute('aria-busy'),null);styleLazy.open(styleBar.href,styleBar);assert.equal(styleFailure.resources.length,2,'A failed stylesheet may be retried.');checks++;
 const scriptFailure=fixture('/mensuits/'),scriptLazy=loader(scriptFailure),scriptBar=scriptFailure.bar();scriptLazy.open(scriptBar.href,scriptBar);scriptFailure.complete(scriptFailure.resources[0]);await tick();scriptFailure.complete(scriptFailure.resources[1],'error');await tick();assert.deepEqual(scriptFailure.assigned,[scriptBar.href]);assert.equal(scriptBar.getAttribute('aria-busy'),null);scriptLazy.open(scriptBar.href,scriptBar);await tick();assert.equal(scriptFailure.resources.length,3);assert.equal(scriptFailure.resources[2].tagName,'SCRIPT','Retry retains the already loaded stylesheet.');checks++;
 const missing=fixture('/mensuits/'),missingLazy=loader(missing),missingBar=missing.bar();missingLazy.open(missingBar.href,missingBar);await loaded(missing,undefined);assert.deepEqual(missing.assigned,[missingBar.href],'A loaded asset missing its expected controller retains route navigation.');checks++;

 const now=Date.parse('2026-12-12T12:00:00Z');
 for(const [name,saved,meta,expected]of [
  ['quoted request',{url:'/request/?selectionFlow=flow-one',updated:now-1},null,true],
  ['active browsing request',{url:'/services/custom-tailoring/fabric/',updated:now-1},{status:'active'},true],
  ['unexpired boundary',{url:'/request/?selectionFlow=flow-one',updated:now-30*60*1000+1},null,true],
  ['expired request',{url:'/request/?selectionFlow=flow-one',updated:now-30*60*1000},null,false],
  ['future request',{url:'/request/?selectionFlow=flow-one',updated:now+1},null,false],
  ['inactive browsing request',{url:'/services/custom-tailoring/fabric/',updated:now-1},{status:'expired'},false],
  ['external request',{url:'https://example.invalid/request/?selectionFlow=x',updated:now-1},null,false],
  ['unrelated route',{url:'/contact/?selectionFlow=x',updated:now-1},null,false],
  ['malformed record',{url:'/request/?selectionFlow=x'},null,false]
 ]){const store=new Map([['mrsewing-tailoring-dialog-v1',JSON.stringify(saved)],...(meta?[['mrsewing-design-session-v1',JSON.stringify(meta)]]:[])]),resume=fixture('/mensuits/',{store,loadCore:false,now});loader(resume);assert.equal(resume.resources.length,expected?1:0,name);checks++;}
 const malformed=fixture('/mensuits/',{store:new Map([['mrsewing-tailoring-dialog-v1','{broken']]),loadCore:false});loader(malformed);assert.equal(malformed.resources.length,0);checks++;
 const denied=fixture('/mensuits/',{denied:true});assert.equal(typeof loader(denied).open,'function');assert.equal(denied.resources.length,0);checks++;
 return checks;
}
(async()=>{const states=coreScenarios(),projects=directProjectScenarios(),loading=await loaderScenarios();console.log('PASS legacy selection loading: '+states+' state/draft checks, '+projects+' direct-project cases and '+loading+' loading contracts; no browser or external transport.');})().catch(error=>{console.error(error);process.exitCode=1;});
