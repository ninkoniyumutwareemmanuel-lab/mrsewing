/* Actual rendered pages and maintained controllers; every external request intercepted. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require('/workspace/tools/phase1/node_modules/playwright-core');
const ROOT=path.resolve(__dirname,'..'),OUT=process.env.CONSENT_BROWSER_EVIDENCE;
const terms=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/effective-terms.json'))).current;
const expected={accepted:true,id:terms.id,sha256:terms.sha256};
const mime={'.html':'text/html','.js':'application/javascript','.mjs':'application/javascript','.json':'application/json','.css':'text/css','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.svg':'image/svg+xml','.pdf':'application/pdf','.woff2':'font/woff2'};
const origin='https://consent-local.invalid',report={status:'RUNNING',checks:[],errors:[],realRequests:0,realSubmissions:0,realAdvertisingEvents:0};
(async()=>{fs.mkdirSync(OUT,{recursive:true});const browser=await chromium.launch({headless:true,executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
try{for(const width of [390,1363]){
 const context=await browser.newContext({viewport:{width,height:900},isMobile:width<600,hasTouch:width<600,reducedMotion:'reduce'});let sent=[],apiCount=0;
 await context.route('**/*',async route=>{const req=route.request(),u=new URL(req.url());
  if(req.method()==='POST'&&u.pathname==='/api/selected-design-request'){
   const body=req.postDataJSON();sent.push({transport:'mockAPI',termsAccepted:body.termsAccepted});apiCount++;
   return route.fulfill({status:apiCount===1?400:200,contentType:'application/json',body:JSON.stringify(apiCount===1?{success:false,code:'SUBMISSION_NOT_SENT',termsReviewRequired:true,retryAllowed:true,operatorFollowUp:false,error:'Synthetic stale agreement: review Terms again. Nothing sent.'}:{success:true,reference:'MSQ-20261230-12345678-1234-4234-8234-123456789abc'})});
  }
  if(req.method()==='POST'&&u.origin==='https://api.web3forms.com'){
   const body=req.postDataJSON();sent.push({transport:'mockProvider',id:body['Terms Version'],sha256:body['Terms Document SHA256'],route:body['Terms Document Route'],snapshot:body['Agreement Snapshot']});return route.fulfill({status:200,contentType:'application/json',body:'{"success":true}'});
  }
  if(u.origin!==origin)return route.abort();
  if(req.method()!=='GET')return route.abort();
  let f=path.join(ROOT,decodeURIComponent(u.pathname));if(fs.existsSync(f)&&fs.statSync(f).isDirectory())f=path.join(f,'index.html');
  if(!f.startsWith(ROOT+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile())return route.fulfill({status:404,body:'Missing local fixture'});
  return route.fulfill({status:200,contentType:mime[path.extname(f)]||'application/octet-stream',body:fs.readFileSync(f)});
 });
 const page=await context.newPage();page.on('pageerror',e=>report.errors.push({width,error:e.message}));
 await page.goto(origin+'/',{waitUntil:'load'});await page.waitForFunction(()=>!!window.MrTermsConsent);
 assert.equal(await page.locator('#supportConsent').isChecked(),false);
 await page.locator('#supportName').fill('Synthetic QA');await page.locator('#supportPhone').fill('+250780000000');await page.locator('#supportMessage').fill('Synthetic support context; mock only.');await page.locator('#supportTopic').selectOption({index:1});await page.locator('#supportConsent').check();
 assert.deepEqual(await page.evaluate(()=>MrTermsConsent.forForm(document.getElementById('supportForm'))),expected);
 await page.evaluate(()=>MrTermsReader.open({trigger:document.getElementById('supportConsent')}));await page.waitForFunction(()=>document.querySelector('#mrTermsReader[data-document-kind="current"]')&&!document.getElementById('mrTermsReaderFrame').hasAttribute('aria-busy'));
 assert.equal(new URL(page.frames().find(f=>f.url().includes(terms.immutableRoute)).url()).pathname,terms.immutableRoute);
 await page.screenshot({path:path.join(OUT,'terms-bound-'+width+'.jpg'),type:'jpeg',quality:75});
 await page.getByRole('button',{name:'Close Terms & Conditions',exact:true}).click();await page.locator('#mrTermsReader').waitFor({state:'hidden'});
 assert.equal(await page.locator('#supportMessage').inputValue(),'Synthetic support context; mock only.');assert.equal(await page.locator('#supportConsent').isChecked(),true);
 await page.locator('#supportForm').evaluate(f=>f.requestSubmit());await page.waitForFunction(()=>!document.getElementById('supportSuccess').hidden);
 assert.equal(sent.at(-1).id,terms.id);assert.equal(sent.at(-1).sha256,terms.sha256);assert.equal(sent.at(-1).route,terms.immutableRoute);
 report.checks.push({width,check:'Home actual form + immutable reader + explicit acceptance + mocked submit',status:'PASS'});
 await page.goto(origin+'/services/curtains/',{waitUntil:'load'});await page.waitForFunction(()=>!!window.MrTermsConsent);
 for(const [id,value]of Object.entries({curtainNeighborhood:'Synthetic Kigali',curtainRooms:'1',curtainWindows:'2',curtainDetails:'Synthetic curtain context',requestName:'Synthetic QA',requestPhone:'+250780000000'}))await page.locator('#'+id).fill(value);
 for(const id of ['curtainProperty','curtainProject','curtainRail'])await page.locator('#'+id).selectOption({index:1});await page.locator('#curtainConsent').check();await page.locator('#curtainEnquiryForm').evaluate(f=>f.requestSubmit());await page.locator('[data-curtain-send]').click();await page.waitForFunction(()=>!document.getElementById('curtainSuccess').hidden);
 assert.equal(sent.at(-1).sha256,terms.sha256);assert.equal(sent.at(-1).snapshot,terms.sha256);assert.equal(sent.at(-1).route,terms.immutableRoute);
 report.checks.push({width,check:'Curtains actual review + unchanged fields + exact snapshot + mocked provider',status:'PASS'});
 await page.goto(origin+'/request/alterations/',{waitUntil:'load'});await page.waitForFunction(()=>!!window.MrTermsConsent);await page.locator('#requestName').fill('Synthetic retained context');await page.locator('#requestConsent').check();
 assert.deepEqual(await page.evaluate(()=>MrTermsConsent.forForm(document.getElementById('customerRequestForm'))),expected);
 const failures=await page.evaluate(()=>{const node=document.getElementById('mrTermsAgreement'),original=node.textContent,input=document.getElementById('requestConsent');const result=[];for(const mutation of ['missing','tampered','duplicate']){if(mutation==='missing')node.remove();if(mutation==='tampered')node.textContent=JSON.stringify({...JSON.parse(original),id:'unknown'});let extra;if(mutation==='duplicate'){extra=node.cloneNode(true);document.body.append(extra);}try{MrTermsConsent.forForm(document.getElementById('customerRequestForm'));result.push(false);}catch{result.push(true);}if(mutation==='missing')document.body.append(node);node.textContent=original;extra?.remove();}return result;});
 assert.deepEqual(failures,[true,true,true]);assert.equal(await page.locator('#requestName').inputValue(),'Synthetic retained context');
 report.checks.push({width,check:'Rendered request page: missing/stale/ambiguous metadata fails with customer context retained',status:'PASS'});
 // Actual catalogue recovery -> quotation form; no customer information persisted.
 await page.goto(origin+'/mensuits/',{waitUntil:'load'});
 await page.evaluate(()=>localStorage.setItem('mrsewing.quotation.v1',JSON.stringify({version:1,items:[{id:'synthetic-consent-item',kind:'alterations',categoryId:'trousers',quantity:1,options:{priority:'standard',workCodes:['shortening']}}]})));
 await page.reload({waitUntil:'load'});await page.evaluate(async()=>{const m=await import('/assets/universal-quotation.js?v=terms-binding1');await m.startQuotation().open('basket',null,document.querySelector('h1'));});
 await page.getByRole('button',{name:'Have a Quote Here',exact:true}).click();
 const form=page.locator('#mrUniversalQuoteForm');await form.locator('[name="Full Name"]').fill('Synthetic retained contact');await form.locator('[name="Phone Number"]').fill('+250780000000');await form.locator('[data-terms-consent]').check();
 await form.evaluate(f=>f.requestSubmit());await page.waitForFunction(()=>document.querySelector('#mrUniversalQuoteForm [data-terms-consent]')?.checked===false);
 assert.equal(await form.locator('[name="Full Name"]').inputValue(),'Synthetic retained contact');assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('mrsewing.quotation.v1')).items.length),1);
 await form.locator('[data-terms-consent]').check();await form.evaluate(f=>f.requestSubmit());await page.waitForFunction(()=>JSON.parse(localStorage.getItem('mrsewing.quotation.v1')).items.length===0);
 for(const event of sent.filter(x=>x.transport==='mockAPI'))assert.deepEqual(event.termsAccepted,expected);
 report.checks.push({width,check:'Actual recovered basket -> quote: stale refusal unchecks only consent, retains fields/basket; explicit retry accepted by mock',status:'PASS'});
 assert.equal(await page.evaluate(()=>Object.values(localStorage).some(x=>String(x).includes('Synthetic retained contact'))),false);
 await context.close();
}}finally{await browser.close();report.status=report.errors.length||report.checks.length!==8?'FAIL':'PASS';fs.writeFileSync(path.join(OUT,'BROWSER.json'),JSON.stringify(report,null,2));}assert.equal(report.status,'PASS',JSON.stringify(report.errors));console.log('PASS '+report.checks.length+' actual phone/desktop consent/reader/form/mock-retry checks;zero real sends');})().catch(e=>{report.status='FAIL';report.failure=e.message;if(OUT)fs.writeFileSync(path.join(OUT,'BROWSER.json'),JSON.stringify(report,null,2));console.error(e);process.exitCode=1;});
