/* Maintained legacy forms controller in isolated raw-page fixtures. All transports intercepted. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
function browserLibrary(){for(const name of [process.env.PLAYWRIGHT_MODULE,'playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core'].filter(Boolean)){try{return require(name);}catch(error){if(error.code!=='MODULE_NOT_FOUND')throw error;}}throw Error('The existing local Playwright dependency is unavailable.');}
const {chromium}=browserLibrary(),root=path.resolve(__dirname,'..');
const read=name=>fs.readFileSync(path.join(root,name),'utf8');
const base='http://localhost',uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const output=process.env.REVIEW_ARTIFACTS||path.join(require('node:os').tmpdir(),'mrsewing-legacy-direct-forms-browser');
const pages=['booking-housecall','booking-workplace','booking-adjustment','measurement-submission'];
const privateValues=['Synthetic Legacy Form Customer','+250780000000','synthetic-legacy@example.invalid','Synthetic private address','Synthetic private garment requirements'];
const sourceFiles=['_templates/enquiry-submission-guard.js','_templates/legacy-forms.js','assets/forms.js','assets/business-hours.js',...pages.map(name=>name+'.html')];
const sourceHashes=Object.fromEntries(sourceFiles.map(name=>[name,require('node:crypto').createHash('sha256').update(read(name)).digest('hex')]));
function pageScripts(name){
 const scripts=[...read(name+'.html').matchAll(/<script\b[^>]*\bsrc=["']([^"']+)["'][^>]*>/gi)].map(match=>new URL(match[1],base+'/'+name+'.html').pathname.slice(1)).filter(file=>['assets/forms.js','assets/business-hours.js','assets/enquiry-submission-guard.js'].includes(file));
 assert(scripts.includes('assets/forms.js'),'The actual legacy page must load its maintained forms controller.');
 const combined=scripts.map(read).join('\n');
 assert(combined.indexOf('window.MrEnquirySubmission||=')>=0&&combined.indexOf('window.MrEnquirySubmission||=')<combined.indexOf('/* Shared consultation/measurement submission controller. */'),'The actual page script chain must register the helper before the forms controller.');
 return scripts;
}
function fixture(name){
 const sanitized=read(name+'.html')
  .replace(/<script\b[^>]*>[\s\S]*?<\/script\s*>/gi,'')
  .replace(/<link\b[^>]*>/gi,'')
  .replace(/<meta\b[^>]*http-equiv\s*=\s*["']?refresh\b[^>]*>/gi,'')
  .replace(/(<input\b[^>]*\bname=["']access_key["'][^>]*\bvalue=)["'][^"']*["']/gi,'$1"synthetic-only"');
 const instrumentation=`window.__advertisingCallbacks=0;window.MrEnquiryMeasurement={providerAccepted(){window.__advertisingCallbacks++},support(){}};window.fbq=window.gtag=()=>window.__advertisingCallbacks++;window.addEventListener('mrsewing:enquiry-accepted',()=>window.__advertisingCallbacks++);`;
 const scripts=[instrumentation,...pageScripts(name).map(read)].map(script=>'<script>'+script+'</script>').join('');
 return sanitized.replace(/<\/body\s*>/i,scripts+'</body>');
}
function assertBusinessFields(body,expected){
 assert.match(body['Request Token'],uuid);assert.equal(body.requestId,undefined,'A direct-provider body must not contain the selected API envelope.');
 const actual={...body};delete actual['Request Token'];assert.deepEqual(actual,expected,'Business and context fields must survive correlation unchanged.');
 assert.equal(body.access_key,'synthetic-only','Fixtures must not retain a real provider identifier.');
}
async function fill(page){
 await page.waitForFunction(()=>!!document.querySelector('#bookingForm [role="status"][aria-live="polite"],#submissionForm [role="status"][aria-live="polite"]'));
 const form=page.locator('#bookingForm,#submissionForm');
 for(const input of await form.locator('input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"])').all()){
  const type=(await input.getAttribute('type')||'text').toLowerCase(),id=await input.getAttribute('id');
  if(type==='date')await input.fill('2027-02-15');
  else if(type==='email')await input.fill(privateValues[2]);
  else if(type==='tel')await input.fill(privateValues[1]);
  else if(type==='number')await input.fill('1');
  else await input.fill(id==='fullName'?privateValues[0]:id==='location'||id==='locationAddress'?privateValues[3]:/^m\d+$/.test(id||'')?'42 cm':'Synthetic private form detail');
 }
 for(const select of await form.locator('select').all()){
  const value=await select.evaluate(element=>[...element.options].find(option=>option.value&&!option.disabled)?.value);if(value!==undefined)await select.selectOption(value);
 }
 for(const textarea of await form.locator('textarea').all())await textarea.fill(privateValues[4]);
 await form.locator('#agreeTerms,#formTermsAgree').check();
 assert(await form.evaluate(element=>element.checkValidity()),'Synthetic business fields must satisfy the actual form constraints.');
 const expected=await form.evaluate(element=>{const value=Object.fromEntries(new FormData(element)),emailKey=element.id==='submissionForm'?'Email':'Email Address',email=(value[emailKey]||'').trim();value[emailKey]=email||'Not provided';if(email)value.replyto=email;return value;});
 return{form,button:form.locator('button[type="submit"]'),terms:form.locator('#agreeTerms,#formTermsAgree'),status:form.locator('[role="status"]').last(),expected};
}
async function storage(page,body){
 const saved=await page.evaluate(()=>Object.fromEntries(Object.entries(sessionStorage)));
 assert.equal(Object.keys(saved).length,1,'Only the direct enquiry pending record is persisted.');
 const [key,value]=Object.entries(saved)[0];assert.match(key,/^mrsewing:direct-enquiry-pending:/);
 assert.deepEqual(JSON.parse(value),{requestId:body['Request Token']},'Unknown direct-provider delivery stores only its UUID.');
 for(const privateValue of privateValues)assert(!JSON.stringify(saved).includes(privateValue),'Pending storage must exclude contact and garment fields.');
 return saved;
}
async function doubleSubmit(form){await form.evaluate(element=>{element.requestSubmit();element.requestSubmit();});}
async function guardRejectedResubmit(form){await form.evaluate(element=>element.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));}
(async()=>{
 fs.mkdirSync(output,{recursive:true});
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox']});
 const evidence={status:'RUNNING',scope:'Local Chromium; maintained raw HTML plus maintained helper/forms controller; every provider/navigation/resource transport intercepted',sourceHashes,realProviderCalls:0,realEmails:0,realAdvertisingEvents:0,cases:[],errors:[]};
 async function scenario(name,kind,initialMode){
   const context=await browser.newContext({viewport:{width:390,height:900},serviceWorkers:'block'}),bodies=[];let mode=initialMode,blockedResources=0,syntheticAcceptedBeforeAckLoss=false;
  try{
   await context.route('**/*',async route=>{
    const request=route.request(),url=new URL(request.url());
    if(url.origin===base&&request.isNavigationRequest()&&url.pathname==='/'+name+'/')return route.fulfill({status:200,contentType:'text/html',body:fixture(name)});
    if(url.origin==='https://api.web3forms.com'&&url.pathname==='/submit'){
     assert.equal(request.method(),'POST');bodies.push(request.postDataJSON());
     if(mode==='network'||mode==='lost-ack'){syntheticAcceptedBeforeAckLoss=mode==='lost-ack';return route.abort('failed');}
     const status=mode==='reject400'||mode==='contradictory400'?400:mode==='reject429'?429:mode==='5xx-true'?500:mode==='5xx-false'?503:200;
     const body=mode==='bad-json'?'synthetic invalid JSON':mode==='missing-ack'?'{}':mode==='null-ack'?'null':mode==='string-ack'?'{"success":"true"}':JSON.stringify({success:mode==='accepted'||mode==='5xx-true'||mode==='contradictory400'});
     return route.fulfill({status,contentType:'application/json',body});
    }
    blockedResources++;return route.abort();
   });
   const page=await context.newPage();page.on('pageerror',error=>evidence.errors.push(name+'/'+kind+': '+error.message));
   await page.goto(base+'/'+name+'/?design=SYNTHETIC-LEGACY-DESIGN&photo=https%3A%2F%2Fexample.invalid%2Fsynthetic-reference.jpg');
   let controls=await fill(page);
   await doubleSubmit(controls.form);
   if(kind==='accepted'){
    await page.locator('#successBox').waitFor({state:'visible'});assert.equal(bodies.length,1);assertBusinessFields(bodies[0],controls.expected);
    await guardRejectedResubmit(controls.form);assert.equal(bodies.length,1,'Accepted form replays must not call the provider again.');
    assert.equal(await page.evaluate(()=>sessionStorage.length),0,'Accepted attempts clear the pending token.');
    await page.screenshot({path:path.join(output,name+'-accepted-390.png'),fullPage:true});
   }else if(kind==='rejected'){
    await page.waitForFunction(()=>document.querySelector('#bookingForm [role="status"][aria-live="polite"],#submissionForm [role="status"][aria-live="polite"]').textContent.includes('rejected'));
    assert.equal(bodies.length,1);assertBusinessFields(bodies[0],controls.expected);assert(await page.locator('#successBox').isHidden());assert.equal(await page.evaluate(()=>sessionStorage.length),0);assert(await controls.button.isEnabled());
    await controls.terms.uncheck();assert(await controls.button.isDisabled());await controls.terms.check();assert(await controls.button.isEnabled());
    mode='accepted';await doubleSubmit(controls.form);await page.locator('#successBox').waitFor({state:'visible'});assert.equal(bodies.length,2);assertBusinessFields(bodies[1],controls.expected);assert.equal(bodies[1]['Request Token'],bodies[0]['Request Token'],'A definite rejection retries the unchanged body with its original token.');
   }else{
    await page.waitForFunction(()=>document.querySelector('#bookingForm [role="status"][aria-live="polite"],#submissionForm [role="status"][aria-live="polite"]').textContent.includes('Contact Customer Support'));
    assert.equal(bodies.length,1);assertBusinessFields(bodies[0],controls.expected);assert(await page.locator('#successBox').isHidden());assert(await controls.button.isDisabled());assert((await controls.status.innerText()).includes(bodies[0]['Request Token']));
    const pending=await storage(page,bodies[0]);
    await controls.terms.uncheck();await controls.terms.check();assert(await controls.button.isDisabled(),'Consent changes must not unlock unknown delivery.');
    await page.locator('#fullName').fill('Synthetic changed name after uncertainty');assert(await controls.button.isDisabled(),'Changed contact fields must not unlock unknown delivery.');
    await guardRejectedResubmit(controls.form);assert.equal(bodies.length,1,'Programmatic retry must respect an uncertainty lock.');
    assert.equal(await page.evaluate(()=>window.__advertisingCallbacks),0,'Unknown delivery must not signal an accepted enquiry or advertising callback.');
    if(initialMode==='network'){await page.screenshot({path:path.join(output,name+'-uncertain-390.png'),fullPage:true});await page.setViewportSize({width:1440,height:900});await page.screenshot({path:path.join(output,name+'-uncertain-1440.png'),fullPage:true});}
    assert.equal(syntheticAcceptedBeforeAckLoss,initialMode==='lost-ack');
    await page.reload();controls=await fill(page);assert(await controls.button.isDisabled(),'Reloading and refilling must preserve the uncertainty lock.');
    assert((await controls.status.innerText()).includes('Contact Customer Support'));assert.deepEqual(await storage(page,bodies[0]),pending);
    await guardRejectedResubmit(controls.form);assert.equal(bodies.length,1,'A restored pending token must block another provider transport.');
   }
   assert.equal(await page.evaluate(()=>window.__advertisingCallbacks),0,'The isolated legacy controller must not invent an advertising callback.');
   evidence.cases.push({page:name,outcome:kind,mode:initialMode,status:'PASS',injectedProviderCalls:bodies.length,blockedResources,businessFieldsPreserved:true,advertisingCallbacks:0,actualPageScriptChain:pageScripts(name),inFlightDoubleSubmitBlocked:true,...(initialMode==='lost-ack'?{syntheticAcceptedBeforeAckLoss:true}:{}),...(kind==='uncertain'?{reloadLock:true,consentToggleLock:true,tokenOnlyStorage:true}:{}),...(kind==='rejected'?{sameTokenRetry:true}:{})});
  }finally{await context.close();}
 }
 try{
  for(const name of pages){
   await scenario(name,'accepted','accepted');
   for(const mode of ['reject200','reject400','reject429'])await scenario(name,'rejected',mode);
   for(const mode of ['network','lost-ack','5xx-true','5xx-false','bad-json','missing-ack','null-ack','string-ack','contradictory400'])await scenario(name,'uncertain',mode);
  }
  assert.deepEqual(evidence.errors,[]);evidence.status='PASS';fs.writeFileSync(path.join(output,'LEGACY_DIRECT_FORMS_BROWSER_RESULTS.json'),JSON.stringify(evidence,null,2)+'\n');console.log(JSON.stringify(evidence,null,2));
 }catch(error){evidence.status='FAIL';evidence.failure={message:error.message,stack:error.stack};fs.writeFileSync(path.join(output,'LEGACY_DIRECT_FORMS_BROWSER_RESULTS.json'),JSON.stringify(evidence,null,2)+'\n');throw error;}
 finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
