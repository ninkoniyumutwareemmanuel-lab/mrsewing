/* Real Chromium tabs on a synthetic official origin. Every request is fulfilled
 * locally or blocked; Google/Meta SDKs only record calls. No provider receipt. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
function lib(){for(const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']){try{return require(name);}catch(error){if(error.code!=='MODULE_NOT_FOUND')throw error;}}throw Error('Playwright is required');}
const {chromium}=lib();
const ROOT=path.resolve(__dirname,'..'),OUT=process.env.REVIEW_ARTIFACTS||'/tmp/mrsewing-consent-tabs';
const CONSENT='mrsewing:measurement-consent:v2',ATTR='mrsewing:measurement-attribution:v1',PENDING='mrsewing:measurement-pending:v1';
const config=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/advertising-measurement.json')));
const metaConfig=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/meta-pixel.json')));
const controller=fs.readFileSync(path.join(ROOT,'_templates/customer-tracking.js'),'utf8').replace('/*customer-tracking-config*/null',JSON.stringify(config));
const adapter=fs.readFileSync(path.join(ROOT,'_templates/meta-event-adapter.js'),'utf8').replace('/*meta-event-config*/null',JSON.stringify(metaConfig));
const sourceSHA256=Object.fromEntries(['_templates/customer-tracking.js','_templates/meta-event-adapter.js','_data/advertising-measurement.json','_data/meta-pixel.json','tests/tracking_consent_tabs.cjs'].map(file=>[file,require('node:crypto').createHash('sha256').update(fs.readFileSync(path.join(ROOT,file))).digest('hex')]));
const result={scope:'Actual Chromium same-origin tabs; current source templates and unchanged destination registry; every network request intercepted; inert SDK call recording only',sourceSHA256,checks:[],errors:[],sdkRequests:[],blockedRequests:[],realAdvertisingEvents:false,realSubmissions:false,actualBFCacheRestorationObserved:false};
const record=(name,detail={})=>{result.checks.push({name,status:'PASS',...detail});console.log('PASS '+name);};
const html='<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Synthetic consent regression</title><script src="/adapter.js" defer></script><script src="/controller.js" defer></script></head><body><main><h1>Synthetic consent fixture</h1><a id="essential-contact" href="tel:'+config.contact.telephone+'">Call the business</a><form id="essential-form"><label>Fixture required value<input name="synthetic" required value="Synthetic"></label><button type="submit">Submit fixture</button></form></main><footer id="site-footer"></footer><script>window.__essential={submits:0,contacts:0};document.getElementById("essential-form").addEventListener("submit",e=>{e.preventDefault();window.__essential.submits++;});document.getElementById("essential-contact").addEventListener("click",e=>{e.preventDefault();window.__essential.contacts++;});</script></body></html>';
async function context(browser,{delaySDKs=false}={}){
 const ctx=await browser.newContext({viewport:{width:800,height:700}});
 const heldSDKs=[],sdkWaiters=[];
 ctx.__waitForHeldSDKs=count=>new Promise((resolve,reject)=>{
  if(heldSDKs.length>=count)return resolve();
  const timer=setTimeout(()=>reject(Error('Timed out waiting for delayed fixture SDK routes')),5000);
  sdkWaiters.push({count,resolve:()=>{clearTimeout(timer);resolve();}});
 });
 ctx.__releaseSDKs=async()=>{for(const release of heldSDKs.splice(0))await release();};
 async function sdk(route,body){
  if(!delaySDKs)return route.fulfill({contentType:'application/javascript',body});
  return new Promise(resolve=>{
   heldSDKs.push(async()=>{await route.fulfill({contentType:'application/javascript',body});resolve();});
   for(const waiter of sdkWaiters)if(heldSDKs.length>=waiter.count)waiter.resolve();
  });
 }
 await ctx.addInitScript(()=>{
  window.__consentEvents=[];window.__storageEvents=[];window.__metaCalls=[];window.__pageShows=[];window.__generation=crypto.randomUUID?.()||String(Math.random());
  window.addEventListener('mrsewing:tracking-consent',event=>window.__consentEvents.push({...event.detail}));
  window.addEventListener('pageshow',event=>window.__pageShows.push({persisted:event.persisted}));
  // Deliberately hold the controller's storage listener to prove send-time and
  // lifecycle reconciliation without relying on the storage task's ordering.
  window.addEventListener('storage',event=>{window.__storageEvents.push({key:event.key,newValue:event.newValue});if(window.__holdStorageEvents)event.stopImmediatePropagation();});
  const get=Storage.prototype.getItem,set=Storage.prototype.setItem;
  Storage.prototype.getItem=function(key){if(this===window.localStorage&&window.__denyLocalReads)throw Error('Synthetic storage read failure');return get.call(this,key);};
  Storage.prototype.setItem=function(key,value){if(this===window.localStorage&&window.__denyLocalWrites)throw Error('Synthetic storage write failure');return set.call(this,key,value);};
 });
 await ctx.route('**/*',async route=>{
  const req=route.request(),url=new URL(req.url());
  if(req.method()!=='GET'){result.blockedRequests.push({method:req.method(),url:url.href});return route.abort();}
  if(url.hostname==='www.googletagmanager.com'&&url.pathname==='/gtm.js'){
   result.sdkRequests.push({kind:'google',url:url.href});
   return sdk(route,'window.__googleStubLoaded=true;');
  }
  if(url.hostname==='connect.facebook.net'&&url.pathname==='/en_US/fbevents.js'){
   result.sdkRequests.push({kind:'meta',url:url.href});
   return sdk(route,'window.__metaStubLoaded=true;for(const row of window.fbq.queue)window.__metaCalls.push(Array.from(row));window.fbq.queue=[];window.fbq.callMethod=function(){window.__metaCalls.push(Array.from(arguments));};');
  }
  if(url.origin==='https://mrsewingfashion.com'){
   if(url.pathname==='/controller.js')return route.fulfill({contentType:'application/javascript',body:controller});
   if(url.pathname==='/adapter.js')return route.fulfill({contentType:'application/javascript',body:adapter});
   return route.fulfill({contentType:'text/html',body:html,headers:{'Cache-Control':'public, max-age=600'}});
  }
  result.blockedRequests.push({method:req.method(),url:url.href});return route.abort();
 });
 ctx.on('page',page=>page.on('pageerror',error=>result.errors.push(error.message)));
 return ctx;
}
async function open(ctx,url='/?utm_source=synthetic'){
 const page=await ctx.newPage();await page.goto('https://mrsewingfashion.com'+url,{waitUntil:'load'});return page;
}
async function choose(page,label){
 if(!await page.getByRole('button',{name:label,exact:true}).isVisible())await page.getByRole('button',{name:'Cookie preferences',exact:true}).click();
 await page.getByRole('button',{name:label,exact:true}).click();
}
async function accept(page){await choose(page,'Accept');await page.waitForFunction(()=>window.__googleStubLoaded&&window.__metaStubLoaded);}
async function state(page){return page.evaluate(({ATTR,PENDING})=>({
 generation:window.__generation,granted:MrCustomerTracking.consentGranted(),expanded:MrCustomerTracking.expandedConsentGranted(),
 google:dataLayer.filter(row=>row?.event&&!['gtm.js','mr_measurement_ready'].includes(row.event)).map(row=>({event:row.event,id:row.event_id})),
 updates:dataLayer.filter(row=>row?.[0]==='consent'&&row[1]==='update').map(row=>({...row[2]})),
 meta:__metaCalls.filter(row=>row[0]==='track'||row[0]==='trackCustom'),
 metaConsents:__metaCalls.filter(row=>row[0]==='consent').map(row=>row[1]),
 consentEvents:__consentEvents,attribution:sessionStorage.getItem(ATTR),pending:sessionStorage.getItem(PENDING),essential:__essential,
 pageShows:__pageShows,visibility:document.visibilityState
 }),{ATTR,PENDING});}
async function signal(page,id){return page.evaluate(id=>MrCustomerTracking.signal({eventName:'lead_form_success',eventId:id,service:'alterations',kind:'quotation'}),id);}
async function seedPending(page,id){
 await page.evaluate(({id,ATTR,CONSENT})=>{
  sessionStorage.setItem(ATTR,JSON.stringify({time:Date.now(),values:{utm_source:'synthetic'},consentRevision:JSON.parse(localStorage.getItem(CONSENT)||'null')?.revision??null}));
  history.replaceState(null,'','/request/');
  MrCustomerTracking.signal({eventName:'lead_form_success',eventId:id,service:'alterations',kind:'quotation'});
  history.replaceState(null,'','/');
 },{id,ATTR,CONSENT});
 assert((await state(page)).pending,'private-context synthetic success queued');
}
function assertDenied(before,after){
 assert.equal(after.granted,false);assert.equal(after.expanded,false);
 assert.deepEqual(after.google,before.google,'withdrawn tab adds no Google events');
 assert.deepEqual(after.meta,before.meta,'withdrawn tab adds no Meta events');
 assert.equal(after.updates.at(-1)?.ad_storage,'denied');assert.equal(after.updates.at(-1)?.ad_user_data,'denied');
 assert.equal(after.metaConsents.at(-1),'revoke');assert.equal(after.attribution,null);assert.equal(after.pending,null);
}
async function acceptedPair(browser){const ctx=await context(browser),a=await open(ctx),b=await open(ctx);await accept(a);await accept(b);return{ctx,a,b};}

(async()=>{
 fs.mkdirSync(OUT,{recursive:true});
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),ignoreDefaultArgs:['--disable-back-forward-cache'],args:['--no-sandbox']});
 try{
  // Both tabs choose during their own page lifetimes, reproducing the audit's
  // cached-acceptance trigger. Freeze B to exercise an actual background pause.
  {
   const {ctx,a,b}=await acceptedPair(browser);
   await signal(a,'lead-before-a');await signal(b,'lead-before-b');
   await seedPending(a,'pending-withdrawn-a');await seedPending(b,'pending-withdrawn-b');
   const beforeA=await state(a),beforeB=await state(b),cdp=await ctx.newCDPSession(b);
   await cdp.send('Page.setWebLifecycleState',{state:'frozen'});
   await choose(a,'Reject');await cdp.send('Page.setWebLifecycleState',{state:'active'});
   await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===false);
   assert.equal(await signal(a,'lead-after-reject-a'),false);assert.equal(await signal(b,'lead-after-reject-b'),false);
   const deniedA=await state(a),deniedB=await state(b);assertDenied(beforeA,deniedA);assertDenied(beforeB,deniedB);
   assert.equal(deniedA.generation,beforeA.generation,'same-tab withdrawal preserves page and form lifetime');
   await a.getByRole('button',{name:'Submit fixture',exact:true}).click();await a.locator('#essential-contact').click();
   const essential=await state(a);assert.deepEqual(essential.essential,{submits:1,contacts:1});assert.deepEqual(essential.google,deniedA.google);assert.deepEqual(essential.meta,deniedA.meta);
   await a.screenshot({path:path.join(OUT,'withdrawn-essential-controls.png')});
   await accept(a);await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===true);
   await signal(a,'lead-before-a');await signal(b,'lead-before-b');
   const regrantA=await state(a),regrantB=await state(b);
   assert.deepEqual(regrantA.google,beforeA.google,'reacceptance does not replay PageView, Lead or pending successes');
   assert.deepEqual(regrantB.google,beforeB.google);assert.deepEqual(regrantA.meta,beforeA.meta);assert.deepEqual(regrantB.meta,beforeB.meta);
   assert.equal(regrantA.pending,null);assert.equal(regrantB.pending,null);
   assert.equal(await signal(b,'lead-new-after-reaccept'),true);const after=await state(b);
   assert.equal(after.google.filter(row=>row.id==='lead-new-after-reaccept').length,1);
   assert.equal(after.meta.filter(row=>row[1]==='Lead'&&row[3]?.eventID==='lead-new-after-reaccept').length,1);
   record('Two real tabs: rejection revokes both transports, clears each tab queue/campaign, resumes a frozen background tab and preserves essential controls; reacceptance neither replays nor duplicates',{
    backgroundMechanism:'CDP Page.setWebLifecycleState frozen/active',beforeA,deniedA,beforeB,deniedB,regrantA,regrantB});
   await ctx.close();
  }
  {
   const {ctx,a,b}=await acceptedPair(browser);await seedPending(b,'pending-storage-race');const before=await state(b);
   await b.evaluate(()=>window.__holdStorageEvents=true);await choose(a,'Reject');
   await b.waitForFunction(()=>__storageEvents.some(row=>row.key==='mrsewing:measurement-consent:v2'&&JSON.parse(row.newValue||'null')?.choice==='declined'));
   assert.equal(await signal(b,'lead-before-storage-listener'),false);assertDenied(before,await state(b));
   record('Send-time gate observes persisted withdrawal while the real storage event is deliberately prevented from reaching the controller');await ctx.close();
  }
  {
   const {ctx,a,b}=await acceptedPair(browser);await signal(b,'lead-before-missed-cycle');await seedPending(b,'pending-missed-cycle');const before=await state(b);
   await b.evaluate(()=>window.__holdStorageEvents=true);await choose(a,'Reject');await accept(a);
   await b.waitForFunction(()=>__storageEvents.filter(row=>row.key==='mrsewing:measurement-consent:v2').length>=3);
   assert.equal(await signal(b,'lead-after-missed-cycle'),true);const after=await state(b);
   assert.equal(after.pending,null);assert.equal(after.attribution,null);
   assert.equal(after.google.some(row=>row.id==='pending-missed-cycle'),false);assert.equal(after.meta.some(row=>row[3]?.eventID==='pending-missed-cycle'),false);
   assert.equal(after.google.filter(row=>row.event==='page_view').length,1);assert.equal(after.meta.filter(row=>row[1]==='PageView').length,1);
   assert.equal(after.google.filter(row=>row.id==='lead-before-missed-cycle').length,1);assert.equal(after.meta.filter(row=>row[3]?.eventID==='lead-before-missed-cycle').length,1);
   assert.equal(after.google.length,before.google.length+1);assert.equal(after.meta.length,before.meta.length+1);
   record('A tab missing both withdrawal and reacceptance notices the replacement choice before sending, drops old pending/campaign data and keeps PageView/Lead dedupe');await ctx.close();
  }
  {
   const {ctx,a,b}=await acceptedPair(browser);await seedPending(b,'pending-from-old-document');
   const old=await b.evaluate(({ATTR,PENDING})=>({attr:sessionStorage.getItem(ATTR),pending:sessionStorage.getItem(PENDING)}),{ATTR,PENDING});await b.close();
   await choose(a,'Reject');await accept(a);
   const restored=await ctx.newPage();await restored.addInitScript(({ATTR,PENDING,old})=>{sessionStorage.setItem(ATTR,old.attr);sessionStorage.setItem(PENDING,old.pending);},{ATTR,PENDING,old});
   await restored.goto('https://mrsewingfashion.com/',{waitUntil:'load'});await restored.waitForFunction(()=>window.__googleStubLoaded&&window.__metaStubLoaded);
   const after=await state(restored);assert.equal(after.granted,true);assert.equal(after.pending,null);assert.equal(after.attribution,null);
   assert.equal(after.google.some(row=>row.id==='pending-from-old-document'),false);assert.equal(after.meta.some(row=>row[3]?.eventID==='pending-from-old-document'),false);
   assert.equal(after.google.filter(row=>row.event==='page_view').length,1);assert.equal(after.meta.filter(row=>row[1]==='PageView').length,1);
   record('Fresh restored JavaScript rejects old-document campaign/pending storage after a withdrawal/reacceptance revision, while the new page measures once');await ctx.close();
  }
  for(const mutation of ['remove','clear','malformed','declined']){
   const {ctx,a,b}=await acceptedPair(browser);await seedPending(b,'pending-'+mutation);const before=await state(b);
   await a.evaluate(({CONSENT,mutation})=>{
    if(mutation==='remove')localStorage.removeItem(CONSENT);
    else if(mutation==='clear')localStorage.clear();
    else localStorage.setItem(CONSENT,mutation==='malformed'?'{bad json':JSON.stringify({version:2,choice:'declined',scope:'public-activity-v2'}));
   },{CONSENT,mutation});
   await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===false);
   assert.equal(await signal(b,'lead-after-'+mutation),false);assertDenied(before,await state(b));
   record('Native storage event '+mutation+' denies cached acceptance and clears per-tab stores');await ctx.close();
  }
  {
   const ctx=await context(browser),a=await open(ctx);
   await a.evaluate(CONSENT=>localStorage.setItem(CONSENT,JSON.stringify({version:2,choice:'accepted'})),CONSENT);
   const b=await open(ctx,'/');await b.waitForFunction(()=>window.__googleStubLoaded&&window.__metaStubLoaded);
   const legacy=await state(b);assert.equal(legacy.granted,true);assert.equal(legacy.expanded,false);
   assert.equal(legacy.meta.filter(row=>row[0]==='trackCustom').length,0);await b.getByRole('button',{name:'Accept',exact:true}).waitFor();
   await accept(a);await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===true&&MrCustomerTracking.expandedConsentGranted());
   const fresh=await state(b);assert.equal(fresh.expanded,true);
   assert.equal(fresh.google.filter(row=>row.event==='page_view').length,1);assert.equal(fresh.meta.filter(row=>row[1]==='PageView').length,1);
   assert.equal(fresh.meta.filter(row=>row[1]==='PublicPageView').length,1);
   record('Legacy accepted scope remains bounded until another tab makes a fresh expanded choice; scope synchronization does not duplicate PageView');await ctx.close();
  }
  for(const lifecycle of ['focus','visibilitychange','pageshow']){
   const {ctx,a,b}=await acceptedPair(browser);await seedPending(b,'pending-'+lifecycle);const before=await state(b);
   await b.evaluate(()=>window.__holdStorageEvents=true);await choose(a,'Reject');
   await b.waitForFunction(()=>__storageEvents.some(row=>row.key==='mrsewing:measurement-consent:v2'&&JSON.parse(row.newValue||'null')?.choice==='declined'));
   await b.evaluate(lifecycle=>{
    if(lifecycle==='pageshow')window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));
    else if(lifecycle==='visibilitychange')document.dispatchEvent(new Event('visibilitychange'));
    else window.dispatchEvent(new Event('focus'));
   },lifecycle);
   // Inspect callback state before asking the controller to read consent.
   const notified=await b.evaluate(()=>__consentEvents.at(-1)?.granted);assert.equal(notified,false,lifecycle+' reconciles persisted choice');
   assertDenied(before,await state(b));record(lifecycle+' reconciles a held withdrawal, including persisted pageshow restoration');await ctx.close();
  }
  {
   const {ctx,a,b}=await acceptedPair(browser),generation=await b.evaluate(()=>window.__generation);
   await b.goto('https://mrsewingfashion.com/about/',{waitUntil:'load'});await choose(a,'Reject');await b.goBack({waitUntil:'commit'});
   const restored=await state(b);result.actualBFCacheRestorationObserved=restored.generation===generation&&restored.pageShows.some(row=>row.persisted);
   assert.equal(restored.granted,false);assert.equal(restored.pending,null);assert.equal(restored.attribution,null);
   assert.equal(await signal(b,'lead-after-history-restore'),false);
   record('Actual Back navigation after another tab withdraws remains denied',{actualBFCacheRestorationObserved:result.actualBFCacheRestorationObserved,note:result.actualBFCacheRestorationObserved?'The original document was restored from BFCache.':'Chromium reloaded the document; persisted pageshow is independently exercised above.'});await ctx.close();
  }
  {
   const ctx=await context(browser),a=await open(ctx),b=await open(ctx);
   await b.evaluate(()=>window.__denyLocalWrites=true);await choose(b,'Accept');
   assert.equal((await state(b)).granted,false,'acceptance without writable storage fails closed');
   assert.equal((await state(a)).granted,false);assert.equal(await b.evaluate(()=>!!window.__googleStubLoaded||!!window.__metaStubLoaded),false);
   assert.equal(await signal(b,'lead-after-storage-write-failure'),false);
   await b.getByRole('button',{name:'Submit fixture',exact:true}).click();await b.locator('#essential-contact').click();
   assert.deepEqual((await state(b)).essential,{submits:1,contacts:1});
   record('Storage write failure fails closed without loading optional transports; essential form/contact interactions remain available');await ctx.close();
  }
  {
   const {ctx,a,b}=await acceptedPair(browser),before=await state(b);await b.evaluate(()=>window.__denyLocalReads=true);
   assert.equal(await signal(b,'lead-after-storage-read-failure'),false);assertDenied(before,await state(b));
   record('A persisted grant becoming unreadable fails closed and revokes already loaded transports');await ctx.close();
  }
  {
   const ctx=await context(browser,{delaySDKs:true}),a=await open(ctx),b=await open(ctx);
   await choose(a,'Accept');await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===true);await ctx.__waitForHeldSDKs(4);
   for(const [page,suffix]of [[a,'a'],[b,'b']]){
    await signal(page,'delayed-lead-'+suffix);
    await page.evaluate(id=>MrCustomerTracking.signal({eventName:'website_call_click',eventId:id}),'delayed-contact-'+suffix);
    const queued=await page.evaluate(()=>({google:dataLayer.filter(row=>['page_view','lead_form_success','website_call_click'].includes(row?.event)),meta:fbq.queue.filter(row=>row[0]==='track'||row[0]==='trackCustom')}));
    assert.equal(queued.google.length,3);assert(queued.meta.some(row=>row[1]==='PageView'));assert(queued.meta.some(row=>row[1]==='Lead'));assert(queued.meta.some(row=>row[1]==='Contact'));
   }
   await choose(a,'Reject');await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===false);
   for(const page of [a,b]){
    const queued=await page.evaluate(()=>({google:dataLayer.filter(row=>['page_view','lead_form_success','website_call_click'].includes(row?.event)),meta:fbq.queue.filter(row=>row[0]==='track'||row[0]==='trackCustom'),calls:__metaCalls}));
    assert.deepEqual(queued.google,[],'withdrawal prunes unsent Google SDK event queue');assert.deepEqual(queued.meta,[],'withdrawal prunes unsent Meta SDK event queue');assert.deepEqual(queued.calls,[]);
   }
   await ctx.__releaseSDKs();await a.waitForFunction(()=>window.__googleStubLoaded&&window.__metaStubLoaded);await b.waitForFunction(()=>window.__googleStubLoaded&&window.__metaStubLoaded);
   assert.deepEqual((await state(a)).meta,[]);assert.deepEqual((await state(b)).meta,[]);
   await accept(a);await b.waitForFunction(()=>__consentEvents.at(-1)?.granted===true);
   for(const [page,suffix]of [[a,'a'],[b,'b']]){
    await signal(page,'delayed-lead-'+suffix);
    assert.deepEqual((await state(page)).google,[]);assert.deepEqual((await state(page)).meta,[]);
    assert.equal(await signal(page,'fresh-after-delayed-'+suffix),true);
    const fresh=await state(page);assert.equal(fresh.google.length,1);assert.equal(fresh.meta.length,1);assert.equal(fresh.meta[0][1],'Lead');
   }
   record('Delayed inert SDKs: withdrawal prunes unsent PageView/Lead/Contact calls in both tabs before SDK completion; release/reacceptance never replays them and fresh events work once');await ctx.close();
  }
  assert.deepEqual(result.errors,[]);assert.deepEqual(result.blockedRequests,[],'the fixture never attempts unmocked transports');
  result.status='PASS';
 }catch(error){result.status='FAIL';result.failure={message:error.message,stack:error.stack};process.exitCode=1;}
 finally{await browser.close();fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({status:result.status,checks:result.checks.map(({name,status})=>({name,status})),failure:result.failure,errors:result.errors,actualBFCacheRestorationObserved:result.actualBFCacheRestorationObserved,realAdvertisingEvents:false,realSubmissions:false,artifacts:OUT},null,2));}
})();
