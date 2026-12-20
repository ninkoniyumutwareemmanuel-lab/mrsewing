/* Real Chromium, current templates, generated taxonomy, inert SDK serializer.
 * Every request is intercepted; this proves the local eid contract only.
 * It does not run fbevents.js or establish production/Meta/CAPI receipt. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
function dependency(names){
 for(const name of names.filter(Boolean)){try{return require(name);}catch(error){if(error.code!=='MODULE_NOT_FOUND')throw error;}}
 throw Error('An established Chromium QA dependency is unavailable.');
}
const {chromium}=dependency([process.env.PLAYWRIGHT_MODULE,'playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']);
const ROOT=path.resolve(__dirname,'..'),ORIGIN='https://mrsewingfashion.com';
const OUT=process.env.REVIEW_ARTIFACTS||'/tmp/mrsewing-meta-transport';
const generated=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',"import json,sys;sys.path.insert(0,'scripts');from tracking_reporting import reporting_config,public_referrer_paths; c=json.load(open('_data/advertising-measurement.json'));c['reporting']=reporting_config();c['publicReferrerPaths']=public_referrer_paths(c['publicReferrerPaths']);print(json.dumps(c))"],{cwd:ROOT,encoding:'utf8',env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}}));
const meta=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/meta-pixel.json')));
const scripts={
 '/__fixture/tracking.js':fs.readFileSync(path.join(ROOT,'_templates/customer-tracking.js'),'utf8').replace('/*customer-tracking-config*/null',JSON.stringify(generated)),
 '/__fixture/meta.js':fs.readFileSync(path.join(ROOT,'_templates/meta-event-adapter.js'),'utf8').replace('/*meta-event-config*/null',JSON.stringify(meta))
};
const fakeSDK=`(()=>{let pixel;const consume=(...row)=>{window.__fixtureSDK(row);if(row[0]==='init')pixel=row[1];if(!['track','trackCustom'].includes(row[0]))return;const query=new URLSearchParams({id:pixel,ev:row[1],eid:row[3]?.eventID||'',cd:JSON.stringify(row[2]||{})});fetch('https://meta-fixture.invalid/tr/?'+query,{mode:'no-cors',credentials:'omit',keepalive:true});};const queue=fbq.queue||[];fbq.callMethod=consume;for(const row of queue)consume(...row);window.__fixtureMetaReady=true;})();`;
const tags='<script defer src="/__fixture/meta.js"></script><script defer src="/__fixture/tracking.js"></script>';
const picture='<img width="220" height="280" src="/__fixture/photo.svg" alt="Published design fixture">';
const html=`<!doctype html><html lang="en"><head><title>Isolated public tracking fixture</title>${tags}</head><body><main><h1>Public tracking fixture</h1><div class="p2-design-grid"><article class="p2-design-card" data-design-id="MS-174">${picture}</article><article class="p2-design-card" data-design-id="MS-175">${picture}</article><article class="p2-design-card" data-design-id="MS-176">${picture}</article></div><button id="open-photo">Open photo fixture</button><div style="height:6000px"></div></main></body></html>`;
const report={scope:'LOCAL intercepted Chromium using current templates and a deliberately inert fake SDK serializer. eid/ev requests below are synthetic, not actual fbevents.js or production requests.',realAdvertisingEvents:false,realCustomerSubmissions:false,actualSDKReceipt:'NOT TESTED',productionReceipt:'NOT TESTED',serverOrigin:'NOT IDENTIFIED',checks:[],requests:[],errors:[],unexpectedNetwork:[]};
let browser;
(async()=>{
 fs.mkdirSync(OUT,{recursive:true});
 const executablePath=process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined);
 browser=await chromium.launch({...(executablePath?{executablePath}:{}),args:['--no-sandbox','--disable-background-networking']});
 async function setup({path:routePath='/clothing/womens-trousers/',choice='accepted',host='mrsewingfashion.com',referrer='',privateDOM=false}={}){
  const context=await browser.newContext({viewport:{width:900,height:900}}),rows=[],requests=[],vendorLoads=[];
  await context.exposeBinding('__fixtureSDK',(_source,row)=>rows.push(row));
  await context.addInitScript(({choice})=>{if(choice)localStorage.setItem('mrsewing:measurement-consent:v2',JSON.stringify({version:2,choice,scope:'public-activity-v2',revision:'synthetic-consent'}));},{choice});
  await context.route('**/*',async route=>{
   const request=route.request(),u=new URL(request.url());
   if(u.hostname==='meta-fixture.invalid'){
    assert.equal(u.pathname,'/tr/');assert.equal(request.method(),'GET');
    requests.push({event_name:u.searchParams.get('ev'),eid:u.searchParams.get('eid'),pixel:u.searchParams.get('id'),parameters:JSON.parse(u.searchParams.get('cd'))});
    return route.fulfill({status:204,body:''});
   }
   if(u.hostname==='connect.facebook.net'){vendorLoads.push('meta');assert.equal(u.pathname,'/en_US/fbevents.js');return route.fulfill({contentType:'application/javascript',body:fakeSDK});}
   if(u.hostname==='www.googletagmanager.com'){vendorLoads.push('google');return route.fulfill({contentType:'application/javascript',body:''});}
   if(u.hostname!==host){report.unexpectedNetwork.push({host:u.hostname,path:u.pathname});return route.abort();}
   if(scripts[u.pathname])return route.fulfill({contentType:'application/javascript',body:scripts[u.pathname]});
   if(u.pathname==='/__fixture/photo.svg')return route.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="220" height="280"><rect width="220" height="280" fill="#d2bc95"/></svg>'});
   const body=privateDOM?html.replace('<main>','<main data-quotation-private><input value="NEVER_FORWARD_PRIVATE_CONFIGURATION">'):html;
   return route.fulfill({contentType:'text/html',body,headers:{'Referrer-Policy':'strict-origin-when-cross-origin'}});
  });
  const page=await context.newPage();page.on('pageerror',e=>report.errors.push(e.message));
  await page.clock.install();
  await page.goto('https://'+host+routePath,{waitUntil:'load',...(referrer?{referer:referrer}:{})});
  async function settle(){await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));await page.waitForTimeout(80);}
  async function signal(eventName,eventId,extra={}){await page.evaluate(({eventName,eventId,extra})=>window.dispatchEvent(new CustomEvent('mrsewing:measurement-input',{detail:{eventName,eventId,...extra}})),{eventName,eventId,extra});await settle();}
  await settle();
  return{context,page,rows,requests,vendorLoads,settle,signal};
 }
 function record(s){
  for(const request of s.requests){
   const row=s.rows.find(row=>['track','trackCustom'].includes(row[0])&&row[1]===request.event_name&&row[3]?.eventID===request.eid);
   assert(row,'captured fixture request has the original adapter ID');
   report.requests.push({...request,adapterEventID:row[3].eventID});
  }
 }
 try{
  for(const id of ['MS-174','MS-175','MS-176'])assert(generated.reporting.designs[id],id+' is source-published');
  const active=await setup();
  await active.page.waitForFunction(()=>window.__fixtureMetaReady===true);
  await active.page.clock.runFor(31000);await active.settle();
  await active.page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight));await active.settle();
  await active.signal('design_view','viewer-view-one',{service:'custom-tailoring',publicDesignId:'MS-174',name:'NEVER_FORWARD_CUSTOMER_NAME',options:'NEVER_FORWARD_PRIVATE_OPTIONS'});
  await active.signal('photo_open','viewer-open-one',{service:'custom-tailoring',publicDesignId:'MS-174',publicPhotoIndex:0});
  await active.signal('photo_open','viewer-open-one',{service:'custom-tailoring',publicDesignId:'MS-174',publicPhotoIndex:0});
  await active.signal('photo_open','viewer-open-two',{service:'custom-tailoring',publicDesignId:'MS-174',publicPhotoIndex:0});
  assert.equal(active.requests.filter(r=>r.event_name==='PhotoOpen').length,2,'each real opening ID counts once, reopening counts again');
  assert.equal(active.requests.find(r=>r.event_name==='ViewContent'&&r.eid==='viewer-view-one').parameters.garment_id,'MS-174');
  for(const id of ['MS-174','MS-175','MS-176'])assert(active.requests.some(r=>r.event_name==='PhotoView'&&r.parameters.content_ids?.[0]===id),id+' card exposure');
  assert(active.requests.some(r=>r.event_name==='CollectionView'),'clothing route collection coverage');
  await active.signal('request_started','configuration-open-support',{service:'custom-tailoring',publicAction:'configuration_open'});
  await active.signal('request_started','appointment-open-support',{service:'mobile-fitting',publicAction:'appointment_configuration'});
  await active.signal('design_selection','garment-add-support',{service:'custom-tailoring',publicAction:'quotation_addition'});
  await active.signal('request_step_completed','service-add-support',{service:'alterations',step:1,publicAction:'quotation_addition'});
  await active.signal('request_step_completed','review-support',{service:'custom-tailoring',step:1,publicAction:'quotation_review'});
  await active.signal('fabric_information_open','fabric-info-support',{service:'custom-tailoring',name:'NEVER_FORWARD_FABRIC_LABEL'});
  await active.signal('service_information_open','service-info-support',{service:'mobile-fitting',topic:'NEVER_FORWARD_PRIVATE_TOPIC'});
  for(const [id,action] of [['configuration-open-support','configuration_open'],['appointment-open-support','appointment_configuration'],['garment-add-support','quotation_addition'],['service-add-support','quotation_addition'],['review-support','quotation_review']])assert.equal(active.requests.find(r=>r.eid===id).parameters.public_action,action);
  assert.equal(active.requests.filter(r=>r.event_name==='FabricInformationOpen').length,1);
  assert.equal(active.requests.filter(r=>r.event_name==='FabricSelection').length,0,'opening information is not a fabric selection');
  assert.equal(await active.page.evaluate(()=>dataLayer.some(r=>['photo_open','fabric_information_open','service_information_open'].includes(r.event))),false,'new Meta-only support actions do not add Google events');
  for(const name of ['PageView','PublicPageView','PhotoView','PhotoOpen','PageEngagement','ScrollDepth','ViewContent'])assert(active.requests.some(r=>r.event_name===name),name);
  const sdkRows=active.rows.filter(r=>['track','trackCustom'].includes(r[0]));
  for(const request of active.requests){assert(request.eid);assert.equal(request.pixel,'29683883327873735');assert(sdkRows.some(row=>row[1]===request.event_name&&row[3]?.eventID===request.eid),'SDK eventID equals serialized eid for '+request.event_name);}
  assert.equal(new Set(active.requests.map(row=>row.eid)).size,active.requests.length,'independent actions retain distinct IDs');
  const before=active.requests.length;
  await active.signal('photo_open','unpublished-ignored',{publicDesignId:'MS-999999',publicPhotoIndex:0});
  await active.signal('photo_open','bad-index-ignored',{publicDesignId:'MS-174',publicPhotoIndex:99});
  assert.equal(active.requests.length,before,'unknown IDs and invalid photo indices fail closed');
  await active.page.evaluate(()=>{const panel=document.createElement('div');panel.dataset.quotationPrivate='';panel.innerHTML='<input value="NEVER_FORWARD_PRIVATE_CONFIGURATION">';document.body.append(panel);});
  await active.signal('photo_open','private-open-ignored',{publicDesignId:'MS-174',publicPhotoIndex:0});
  await active.signal('design_view','private-view-ignored',{publicDesignId:'MS-174'});
  assert.equal(active.requests.length,before,'private configuration blocks the browser transport');
  await active.page.evaluate(()=>document.querySelector('[data-quotation-private]').remove());
  await active.signal('photo_open','safe-open-after-private',{publicDesignId:'MS-174',publicPhotoIndex:0});
  assert(active.requests.some(r=>r.eid==='safe-open-after-private'));
  await active.page.evaluate(()=>window.dispatchEvent(new CustomEvent('mrsewing:enquiry-accepted',{detail:{outcome:'provider_accepted',eventId:'accepted-lead-once',service:'custom-tailoring',kind:'quotation',inline:true}})));
  await active.page.evaluate(()=>window.dispatchEvent(new CustomEvent('mrsewing:enquiry-accepted',{detail:{outcome:'provider_accepted',eventId:'accepted-lead-once',service:'custom-tailoring',kind:'consultation',inline:true}})));
  await active.settle();assert.equal(active.requests.filter(r=>r.event_name==='Lead'&&r.eid==='accepted-lead-once').length,1,'same accepted event cannot count twice');
  assert(!active.requests.some(r=>['Purchase','Schedule'].includes(r.event_name)));
  assert(!/NEVER_FORWARD|user_data|external_id|payment|address|measurement|photo\.svg/.test(JSON.stringify(active.requests)));
  record(active);report.checks.push({name:'generated design taxonomy, P2 clothing exposures, repeated viewer openings, seven-event eid contract, bounded support actions, private DOM suppression and accepted-only Lead dedupe',status:'PASS'});
  const count=active.requests.length;
  await active.page.evaluate(()=>{localStorage.setItem('mrsewing:measurement-consent:v2',JSON.stringify({version:2,choice:'declined',scope:'public-activity-v2',revision:'withdrawn-other-tab'}));window.dispatchEvent(new StorageEvent('storage',{key:'mrsewing:measurement-consent:v2',newValue:localStorage.getItem('mrsewing:measurement-consent:v2'),storageArea:localStorage}));});
  await active.signal('photo_open','withdrawn-open-ignored',{publicDesignId:'MS-174',publicPhotoIndex:0});
  await active.page.clock.runFor(31000);assert.equal(active.requests.length,count,'cross-tab withdrawal prevents later requests');await active.context.close();
  const showroom=await setup({path:'/collections/'});assert(showroom.requests.some(r=>r.event_name==='ShowroomView'));record(showroom);await showroom.context.close();
  const legacy=await setup({path:generated.reporting.designs['MS-174'].route});
  await legacy.page.locator('#open-photo').click();await legacy.settle();await legacy.page.locator('#open-photo').click();await legacy.settle();
  const legacyOpens=legacy.requests.filter(r=>r.event_name==='PhotoOpen');assert.equal(legacyOpens.length,2,'two trusted legacy openings count twice');assert.notEqual(legacyOpens[0].eid,legacyOpens[1].eid);assert(legacyOpens.every(r=>r.parameters.garment_id==='MS-174'&&r.parameters.photo_index===1));record(legacy);await legacy.context.close();
  const publicStyle=generated.reporting.navigation.queries['/collections/'].style.find(Boolean);
  const filtered=await setup({path:'/collections/?style='+encodeURIComponent(publicStyle)});
  assert(filtered.requests.some(r=>r.event_name==='ShowroomView'),'approved public filter URL retains expanded Meta coverage');
  assert.equal(filtered.vendorLoads.includes('google'),false,'approved Meta filter allowance does not widen Google');
  await filtered.page.evaluate(()=>{const select=document.createElement('select');select.id='style-filter';select.innerHTML='<option value="all">All</option><option value="next">Next public fixture</option>';document.body.prepend(select);});
  await filtered.page.locator('#style-filter').focus();await filtered.page.keyboard.press('ArrowDown');await filtered.page.keyboard.press('Enter');await filtered.settle();
  await filtered.page.keyboard.press('ArrowUp');await filtered.page.keyboard.press('Enter');await filtered.settle();
  assert.equal(filtered.requests.filter(r=>r.event_name==='FilterUse').length,2,'trusted repeat filter actions have separate event IDs');record(filtered);await filtered.context.close();
  const [faqPath,questions]=Object.entries(generated.reporting.navigation.anchors).find(([,ids])=>ids.length);
  const faq=await setup({path:faqPath+'#'+questions[0]});assert(faq.requests.some(r=>r.event_name==='FAQView'),'published FAQ anchors retain expanded Meta coverage');
  await faq.page.evaluate(()=>{const details=document.createElement('details');details.className='faq-question';details.innerHTML='<summary>Fixed public fixture question</summary><p>Fixed public fixture answer</p>';document.body.prepend(details);});
  for(let n=0;n<3;n++){await faq.page.locator('details.faq-question > summary').click();await faq.settle();}
  assert.equal(faq.requests.filter(r=>r.event_name==='FAQInteraction').length,2,'open/close/reopen counts two trusted answer opens');record(faq);await faq.context.close();
  const canonical=await setup({path:generated.reporting.designs['MS-005'].route});
  await canonical.page.evaluate(()=>document.getElementById('open-photo').dataset.publicPhotoIndex='2');
  await canonical.page.locator('#open-photo').click();await canonical.settle();
  const thirdAngle=canonical.requests.find(r=>r.event_name==='PhotoOpen');assert(thirdAngle);assert.equal(thirdAngle.parameters.garment_id,'MS-005');assert.equal(thirdAngle.parameters.photo_index,3);
  await canonical.signal('photo_open','historical-third-angle',{publicDesignId:'MS-007',publicPhotoIndex:0});
  assert.equal(canonical.requests.find(r=>r.eid==='historical-third-angle').parameters.photo_index,3);record(canonical);await canonical.context.close();
  const suitSubroute=generated.publicReferrerPaths.find(route=>/^\/(?:mensuits|womensuits)\/[^/]+\/$/.test(route));assert(suitSubroute);
  const suit=await setup({path:suitSubroute});assert(suit.requests.some(r=>r.event_name==='CollectionView'));record(suit);await suit.context.close();
  report.checks.push({name:'approved filter/FAQ-anchor navigation, unchanged Google URL exclusion, repeated trusted filters/FAQ opens, canonical third angle/legacy mapping and restored suit subroute CollectionView',status:'PASS'});
  for(const [routePath,name] of [['/services/alterations/','ServiceView'],['/our-work/','PortfolioView']]){const s=await setup({path:routePath});assert(s.requests.some(r=>r.event_name===name),name);await s.signal('website_call_click','contact-id');assert(s.requests.some(r=>r.event_name==='Contact'&&r.eid==='contact-id'));record(s);await s.context.close();}
  report.checks.push({name:'ShowroomView, ServiceView, PortfolioView and Contact remain distinct supporting/intent events',status:'PASS'});
  for(const options of [{choice:null},{choice:'declined'},{host:'mrsewing-staging.pages.dev'},{path:'/clothing/womens-trousers/?customer=NEVER_FORWARD'},{path:'/clothing/womens-trousers/#NEVER_FORWARD'},{path:'/request/'},{privateDOM:true},{referrer:ORIGIN+'/request/?name=NEVER_FORWARD'}]){
   const s=await setup(options);await s.signal('photo_open','blocked-open',{publicDesignId:'MS-174',publicPhotoIndex:0});await s.page.clock.runFor(31000);assert.equal(s.requests.length,0,JSON.stringify(options));assert.equal(s.vendorLoads.length,0,JSON.stringify(options));await s.context.close();
  }
  report.checks.push({name:'before/rejected/withdrawn consent, staging, unsafe query/hash/referrer, private routes/DOM prevent SDK load and requests',status:'PASS'});
  assert.deepEqual(report.errors,[]);assert.deepEqual(report.unexpectedNetwork,[]);report.status='PASS';
 }catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;}
 finally{fs.writeFileSync(path.join(OUT,'mock-transport-browser-results.json'),JSON.stringify(report,null,2)+'\n');await browser.close();console.log(JSON.stringify({...report,requests:report.requests.map(r=>({event_name:r.event_name,eid:r.eid}))},null,2));}
})().catch(error=>{console.error(error);process.exit(1);});
