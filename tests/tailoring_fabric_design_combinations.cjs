/* Four fabric/design combinations through existing UI and API validation.
 * Provider transport is injected locally; no real enquiry, upload or ad event.
 */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const ROOT=path.resolve(__dirname,'..');
const BASE=new URL(process.env.REVIEW_BASE_URL||process.env.BASE_URL||'http://127.0.0.1:8020').origin;
const OUT=process.env.REVIEW_ARTIFACTS||'/tmp/mrsewing-fabric-design-combinations';
const NOW=Date.parse('2026-12-01T10:00:00Z');
function library(){for(const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core'])try{return require(name);}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;}throw Error('Existing Playwright dependency unavailable.');}
const {chromium}=library();
const references=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/request-reference-allowlist.json'),'utf8'));
const [designId,design]=Object.entries(references).find(([,r])=>r.route?.startsWith('/collections/designs/')&&r.images?.length)||[];
assert(designId,'An existing approved selection reference is required; no fixture design is published.');
const report={layer:'Local Chromium through existing guided/Special forms; actual handleSelected validator with injected provider responses',baseline:'732907ff5bd15429855ec7a55bc1922012928efa',selectedReference:{id:designId,route:design.route},combinations:[],negativeValidation:[],errors:[],missing:[],externalAttempts:[],realSubmissions:false,actualProviderReceipt:'NOT TESTED',advertisingConversionsSent:false};
let browser,page,current,handleSelected;
(async()=>{
 fs.mkdirSync(OUT,{recursive:true});
 try{
  ({handleSelected}=await import(path.join(ROOT,'functions/_lib/selected-design-handler.js')));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox']});
  const acceptedIds=[];
  const cases=[
   {id:'website-design-company-fabric',design:'website',fabric:'now',retry:true},
   {id:'website-design-customer-fabric',design:'website',fabric:'own'},
   {id:'customer-design-company-fabric',design:'customer',fabric:'now'},
   {id:'customer-design-customer-fabric',design:'customer',fabric:'own'},
  ];
  for(const scenario of cases){
   current={scenario,providerAccept:!scenario.retry,apiPayloads:[],providerPayloads:[],statuses:[]};
   const context=await browser.newContext({viewport:{width:390,height:900},hasTouch:true,reducedMotion:'reduce',timezoneId:'Africa/Kigali'});
   await context.addInitScript(now=>{const Original=Date;window.Date=class extends Original{constructor(...args){super(...(args.length?args:[now]));}static now(){return now;}};window.__enquirySignals=[];window.addEventListener('mrsewing:enquiry-accepted',event=>window.__enquirySignals.push(event.detail));window.open=()=>({closed:false});},NOW);
   await context.route('**/*',async route=>{
    const request=route.request(),url=new URL(request.url());
    if(url.origin!==BASE){report.externalAttempts.push({origin:url.origin,path:url.pathname});return route.abort();}
    if(url.pathname==='/api/selected-design-request'){
     assert.equal(request.method(),'POST');current.apiPayloads.push(JSON.parse(request.postData()));
     const response=await handleSelected(new Request(request.url(),{method:'POST',headers:{'Content-Type':'application/json',Origin:BASE},body:request.postData()}),'synthetic-injected-provider-key',async(_url,options)=>{current.providerPayloads.push(JSON.parse(options.body));return new Response(JSON.stringify({success:current.providerAccept}),{status:200});},NOW);
     current.statuses.push(response.status);
     return route.fulfill({status:response.status,headers:Object.fromEntries(response.headers),body:await response.text()});
    }
    assert.equal(request.method(),'GET','No unmocked writes may leave the browser.');return route.continue();
   });
   page=await context.newPage();
   page.on('pageerror',e=>report.errors.push({case:scenario.id,message:e.message}));
   page.on('response',r=>{if(r.url().startsWith(BASE)&&r.status()>=400&&!r.url().includes('/api/'))report.missing.push({case:scenario.id,url:r.url(),status:r.status()});});
   let frame;
   if(scenario.design==='website'){
    // Enter the retained original receiver through its supported validated URL;
    // Phase Two buttons now configure in-page without automatically selecting.
    const selection=encodeURIComponent(JSON.stringify([[designId,0,null,1,'advice','']]));
    await page.goto(BASE+design.route+'?selection='+selection,{waitUntil:'load'});
    await page.locator('.selected-design-bar').click();
    await page.locator('.tailoring-request-dialog').waitFor({state:'visible'});
    const stage=async pathname=>page.waitForFunction(pathname=>{const f=document.querySelector('.tailoring-dialog-frame');try{return f?.contentWindow.location.pathname===pathname&&f.contentDocument.readyState==='complete';}catch{return false;}},pathname);
    frame=page.frameLocator('.tailoring-dialog-frame');
    await stage('/services/custom-tailoring/selected-designs/');
    assert.equal(await frame.locator('[data-selection-list] article').count(),1);
    await frame.locator('[data-selected-continue]').click();await stage('/services/custom-tailoring/fabric/');
    assert.equal(await frame.locator('[name=sharedFabricChoice]:checked').count(),0);
    await frame.locator('[name=sharedFabricChoice][value="'+scenario.fabric+'"]').check();
    await frame.locator('#fabricChoiceForm button').click();
    if(scenario.fabric==='now'){
     await stage('/guides/fabrics/');
     const collection=await frame.locator('main a').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')).find(h=>/^\/guides\/fabrics\/[a-z0-9-]+\/$/.test((h||'').split('?')[0])));
     assert(collection,'Current Fabric Guide must offer an approved collection.');
     await frame.locator('a[href="'+collection+'"]').first().click();await stage(new URL(collection,BASE).pathname);
     await frame.locator('[name=fg-type]').first().check();
     await frame.locator('[name=fg-pattern][value=plain]').check();
     await frame.locator('[name=fg-colour][value=navy-blue]').check();
     await frame.locator('#fg-request').click();
    }
    await stage('/request/');await frame.locator('[data-dialog-continue]').waitFor();
    await frame.locator('#requestMessage').fill('Synthetic combination verification only; not a real order.');
    await frame.locator('[data-dialog-continue]').click();
    await fillContact(frame);
    await frame.locator('[data-dialog-continue]').click();
    await fillDeadline(frame);
    await frame.locator('[data-dialog-continue]').click();
    await frame.locator('#requestMeasurementMethod').selectOption('online');
    await frame.locator('[data-dialog-continue]').click();
    await fillHandover(frame);
    await frame.locator('[data-dialog-continue]').click();
   }else{
    await page.goto(BASE+'/services/custom-tailoring/',{waitUntil:'load'});
    const compatibilityHref=await page.locator('.service-hero-actions a').first().getAttribute('href');
    await page.goto(new URL(compatibilityHref,BASE).href,{waitUntil:'load'});
    frame=page;await frame.locator('#customerRequestForm').waitFor();
    assert.equal(await frame.locator('#customerRequestForm').getAttribute('data-special'),'true');
    await frame.locator('#requestGarment').selectOption('shirt');
    await frame.locator('#requestQuantity').fill('1');
    await frame.locator('#requestDesignDescription').fill('Synthetic customer-provided shirt design description for isolated verification.');
    await frame.locator('#requestFabricChoice').selectOption(scenario.fabric);
    if(scenario.fabric==='now'){
     const fabric=await frame.locator('#requestFabricSelection option').evaluateAll(nodes=>nodes.find(n=>n.value&&!n.disabled)?.value);
     assert(fabric,'Special form must offer an existing approved fabric reference.');
     await frame.locator('#requestFabricSelection').selectOption(fabric);
    }else assert(await frame.locator('#requestFabricSelection').isHidden());
    await fillContact(frame);await fillDeadline(frame);
    await frame.locator('#requestMeasurementMethod').selectOption('online');await fillHandover(frame);
   }
   assert.equal(await frame.locator('input[type=file]').count(),0,'Native uploads stay inactive.');
   assert.equal(await frame.locator('#requestConsent').isChecked(),false,'Consent may not be inferred.');
   await frame.locator('#reviewRequest').click();
   assert(await frame.locator('#requestReview').isHidden(),'Terms acceptance remains necessary before review.');
   assert.equal(current.providerPayloads.length,0);
   await frame.locator('#requestConsent').check();await frame.locator('#reviewRequest').click();
   await frame.locator('#requestReview').waitFor({state:'visible'});
   await page.screenshot({path:path.join(OUT,scenario.id+'-review-390.png')});
   if(scenario.retry){
    await frame.locator('#sendRequest').click();
    await frame.locator('#requestStatus').filter({hasText:/could not confirm|did not confirm|rejected this request/i}).waitFor();
    assert(await frame.locator('#requestSuccess').isHidden());
    assert.equal((await page.evaluate(()=>__enquirySignals)).length,0,'Provider failure cannot become an accepted enquiry.');
    assert.equal(current.providerPayloads.length,1);
    current.providerAccept=true;
   }
   await frame.locator('#sendRequest').evaluate(button=>{button.click();button.click();});
   await frame.locator('#requestSuccess').waitFor({state:'visible'});
   assert.equal(current.providerPayloads.length,scenario.retry?2:1,'Double submit must not duplicate the provider call.');
   const payload=current.apiPayloads.at(-1),provider=current.providerPayloads.at(-1);
   assert.equal(payload.termsAccepted.accepted,true);assert.match(payload.termsAccepted.sha256,/^[a-f0-9]{64}$/);
   assert.equal(payload.quotationDetails.mode,scenario.design==='website'?'suit':'special');
   if(scenario.design==='website'){
    assert.equal(payload.selections.length,1);assert.equal(payload.selections[0].design,designId);
    assert.equal(payload.fabricPreference.choice,scenario.fabric);
    assert.equal(provider['Selected Design Count'],'1');assert(provider['Selected Designs'].includes(design.images[0].url));
   }else{
    assert(!payload.selections?.length);assert.equal(provider['Selected Design Count'],'0');
    assert.equal(provider['Garment Type'],'Shirt');assert(provider['Design Description'].includes('Synthetic customer-provided'));
   }
   assert.equal(provider['Fabric Choice'],scenario.fabric==='now'?'Customer fabric choice':'Customer-Supplied Fabric');
   if(scenario.fabric==='now'){assert(provider['Fabric Reference']);assert(provider['Selected Fabric']);}
   else{assert.equal(provider['Fabric Reference'],undefined);assert.match(provider['Fabric Availability'],/suitability requires assessment/);}
   const signals=await page.evaluate(()=>__enquirySignals);
   assert.equal(signals.length,1);assert.equal(signals[0].outcome,'provider_accepted');assert.equal(signals[0].embedded===true,scenario.design==='website');assert.deepEqual(Object.keys(signals[0]).sort(),scenario.design==='website'?['embedded','eventId','kind','outcome','service']:['eventId','kind','outcome','service']);
   assert(!JSON.stringify(signals).includes('Synthetic'),'Enquiry signals may not carry customer fields.');
   acceptedIds.push(signals[0].eventId);
   assert(!/inbox receipt|order confirmed|appointment confirmed/i.test(await frame.locator('#requestSuccess').innerText()));
   const beforeNegative=current.providerPayloads.length;
   for(const type of ['terms-not-accepted','forged-fabric']){
    const bad=structuredClone(payload);
    if(type==='terms-not-accepted')bad.termsAccepted=false;
    else if(bad.fabricPreference){bad.fabricPreference.fabricRef='unapproved-synthetic-fabric';}
    else if(scenario.fabric==='now')bad.fields['Fabric Reference']='unapproved-synthetic-fabric';
    else bad.fabricPreference={choice:'own',fabricRef:'unapproved-synthetic-fabric'};
    let calls=0;
    const response=await handleSelected(new Request(BASE+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:BASE},body:JSON.stringify(bad)}),'synthetic-injected-provider-key',async()=>{calls++;throw Error('Rejected input may not reach provider.');},NOW);
    assert.equal(response.status,400,type+' must be rejected');assert.equal(calls,0);
    report.negativeValidation.push({case:scenario.id,type,status:'PASS',httpStatus:response.status,providerCalls:calls});
   }
   assert.equal(current.providerPayloads.length,beforeNegative);
   report.combinations.push({id:scenario.id,designSource:scenario.design,fabricSource:scenario.fabric==='now'?'Mr Sewing supplied reference, subject to assessment':'Customer supplied',status:'PASS',apiStatuses:current.statuses,providerCalls:current.providerPayloads.length,acceptedSignals:signals.length,mode:payload.quotationDetails.mode,fabricReference:provider['Fabric Reference']||null,selectedDesignCount:provider['Selected Design Count'],providerFailureRecovery:!!scenario.retry,duplicateSubmissionPrevented:true,termsRequired:true});
   await context.close();
  }
  assert.equal(new Set(acceptedIds).size,4,'Each distinct accepted request retains its own event identity.');
  assert.deepEqual(report.errors,[]);assert.deepEqual(report.missing,[]);assert.deepEqual(report.externalAttempts,[]);
  report.status='PASS';
 }catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;if(page)try{await page.screenshot({path:path.join(OUT,'failure.png')});}catch{}}
 finally{await browser?.close();fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));}
})();
async function fillContact(frame){for(const[id,value]of Object.entries({requestName:'Synthetic Combination Test',requestPhone:'+250780000000',requestCountry:'Rwanda',requestCity:'Kigali',requestEmail:'synthetic@example.invalid'}))await frame.locator('#'+id).fill(value);}
async function fillDeadline(frame){await frame.locator('#requestDate').fill('2026-12-22');await frame.locator('#requestCompletionTime').fill('12:00');}
async function fillHandover(frame){await frame.locator('#requestDeliveryMethod').selectOption('collection');await frame.locator('#requestCollectionLocation').selectOption('workshop');}
