/* Actual shared quotation templates in Chromium, with every request intercepted.
 * Synthetic prices/provider outcomes exist only in this private test process.
 * This checks the UI, not protected-origin deployment or provider inbox receipt.
 */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const ROOT = path.resolve(__dirname, '..');
const OUT = path.resolve(process.env.REVIEW_ARTIFACTS || '/workspace/mrsewing-rebuild-records/phase-two-corrections-2026-12-04/configuration');
const ORIGIN = 'https://configuration-qa.mrsewing-staging.pages.dev';
let playwright;
for (const name of [process.env.PLAYWRIGHT_MODULE, 'playwright', 'playwright-core', '/workspace/tools/phase1/node_modules/playwright-core'].filter(Boolean)) { try { playwright = require(name); break; } catch (error) { if (error.code !== 'MODULE_NOT_FOUND') throw error; } }
assert(playwright, 'Established Playwright dependency required.');
const {chromium} = playwright;
const catalogue = JSON.parse(fs.readFileSync(process.env.QUOTATION_QA_CATALOGUE || path.join(ROOT,'assets/universal-quotation-catalogue.json'),'utf8'));
const design = catalogue.designs.find(d => d.images.length > 1);
assert(design, 'Source-backed multi-angle design required.');
const category = catalogue.categories.find(c => c.id === design.categoryIds[0]);
const fabric = catalogue.fabrics.find(f => f.selectable);
const fixture = catalogue.reviewFixtures?.designs[0];
const report = {layer:'Actual template runtime + Chromium, all HTTP intercepted; synthetic commercial/provider fixtures confined to process', actualOrigin:'NOT TESTED', actualProviderInbox:'NOT TESTED', advertisingPlatformReceipt:'NOT TESTED', cases:[], screenshots:[],requests:[],pageErrors:[]};
// This never writes catalogue or generated commercial assets.
catalogue.rules.prices = [{kind:'garment',designId:design.id,fabricId:fabric.id,priority:'standard',patternId:'plain',unitPrice:100000,approvalStatus:'approved',approvalReference:'synthetic-private-fixture-only',quantityDiscountEligible:true}];
fabric.quantityDiscountEligible = true;
design.quantityDiscountEligible = true;
fabric.verifiedCommercialMetadata={approvalStatus:'approved',approvalReference:'synthetic-private-fixture-only',regularPlain:true,appearance:'plain-solid'};
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Isolated configuration test</title><link rel="stylesheet" href="/assets/quotation-shell.css"></head><body data-universal-quotation data-quotation-category="${category.id}" style="margin:0;background:#111;color:#fff;font-family:Arial"><main style="min-height:2600px;padding:20px"><h1>Isolated quotation interaction</h1><nav><button data-quotation-filter="all" aria-pressed="true">All designs</button><button data-quotation-filter="first" aria-pressed="false">First style</button></nav><article data-styles="first" style="margin-top:600px"><button id="view" data-quotation-view="${design.id}">View reference</button><button id="request" data-quotation-design="${design.id}">Request reference</button></article><article data-styles="second">Second style card</article><button id="alter" data-quotation-open="alterations" data-quotation-work="shortening">Request shortening assessment</button><button id="care" data-quotation-open="garment-care" data-quotation-care="assessment">Request care assessment</button>${fixture ? `<button id="fixture" data-quotation-view="${fixture.id}">View protected illustration</button>` : ''}<a href="tel:+250788899100">Call</a></main><script type="module" src="/assets/quotation-bootstrap.js"></script></body></html>`;
const modules = {'/assets/quotation-bootstrap.js':'_templates/quotation-bootstrap.js','/assets/universal-quotation.js':'_templates/universal-quotation.js','/assets/universal-quotation.css':'_templates/universal-quotation.css','/assets/quotation-shell.css':'_templates/quotation-shell.css','/assets/universal-quotation-engine.mjs':'scripts/edge/universal-quotation-engine.mjs'};
let browser, context, page, mode='reject', attempts=[], releaseProvider;
async function setup(width=1440) {
  context = await browser.newContext({viewport:{width,height:1000},reducedMotion:'reduce',timezoneId:'Africa/Kigali',serviceWorkers:'block'});
  await context.addInitScript(() => {
    window.__events=[];window.__accepted=[];
    window.addEventListener('mrsewing:measurement-input',e=>window.__events.push(e.detail));
    window.MrEnquiryMeasurement={providerAccepted:(...args)=>window.__accepted.push({kind:args[1],service:args[2]}),whatsappClick:()=>{}};
  });
  await context.route('**/*',async route=>{
    const url=new URL(route.request().url());report.requests.push(url.pathname);
    if(url.origin!==ORIGIN) return route.abort('blockedbyclient');
    if(url.pathname===catalogue.api.endpoint && route.request().method()==='POST') {
      const body=route.request().postDataJSON();attempts.push(body);
      if(mode==='pending-reject') {
        await new Promise(resolve=>{releaseProvider=resolve;});
        return route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({success:false,code:'SUBMISSION_REJECTED',retryAllowed:true,operatorFollowUp:false,reference:'MSQ-QA-REJECTED',error:'Synthetic provider rejection.'})});
      }
      if(mode==='network')return route.abort('failed');
      if(mode==='uncertain')return route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({success:false,code:'SUBMISSION_UNCERTAIN',retryAllowed:false,operatorFollowUp:true,reference:'MSQ-QA-UNCERTAIN',error:'Provider acceptance is uncertain.'})});
      if(mode==='reject')return route.fulfill({status:502,contentType:'application/json',body:JSON.stringify({success:false,code:'SUBMISSION_REJECTED',retryAllowed:true,operatorFollowUp:false,reference:'MSQ-QA-REJECTED',error:'Synthetic provider rejection.'})});
      return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({success:true,reference:'MSQ-QA-ACCEPTED'})});
    }
    if(url.pathname==='/')return route.fulfill({contentType:'text/html',body:html});
    if(url.pathname==='/assets/universal-quotation-catalogue.json')return route.fulfill({contentType:'application/json',body:JSON.stringify(catalogue)});
    if(modules[url.pathname])return route.fulfill({contentType:url.pathname.endsWith('.css')?'text/css':'text/javascript',body:fs.readFileSync(path.join(ROOT,modules[url.pathname]))});
    const file=path.resolve(ROOT,decodeURIComponent(url.pathname).slice(1));
    if(file.startsWith(ROOT+path.sep)&&fs.existsSync(file)&&fs.statSync(file).isFile())return route.fulfill({path:file});
    return route.fulfill({status:404,body:'Unavailable isolated asset'});
  });
  page=await context.newPage();page.on('pageerror',e=>report.pageErrors.push(e.message));await page.goto(ORIGIN);await page.locator('.mr-quotation-launcher').waitFor();
}
const q=()=>page.locator('#mrUniversalQuotation');
const label=text=>q().getByLabel(text,{exact:true});
const click=async text=>q().getByRole('button',{name:text,exact:true}).click();
const photographedAngles=new Set();
async function assertDisplayedAngle(index) {
 const image=q().locator('.mr-q-photo-frame img'), expected=design.images[index];
 assert.equal(await image.getAttribute('data-public-photo-index'),String(index));
 assert.equal(await image.getAttribute('srcset') || '', expected.srcset || '', 'Responsive candidates must belong to the current angle');
 const actual=await image.evaluate(async img=>{await img.decode();return {src:img.currentSrc,width:img.naturalWidth};});
 const candidates=(expected.srcset ? expected.srcset.split(',').map(value=>value.trim().split(/\s+/)[0]) : [expected.src]).map(src=>decodeURI(new URL(src,ORIGIN).href));
 assert(actual.width>0,'Selected angle must decode');
 assert(candidates.includes(decodeURI(actual.src)), 'Displayed photograph must match the selected angle: '+actual.src);
 const key=index+'-'+page.viewportSize().width;
 if(!photographedAngles.has(key)){photographedAngles.add(key);await screenshot('verified-angle-'+key);}
}
async function screenshot(name) {const file=path.join(OUT,name+'.png');await page.screenshot({path:file,fullPage:false});report.screenshots.push(file);}
async function check(name,fn){await fn();report.cases.push({name,status:'PASS'});console.log('PASS '+name);}
async function addService() {await page.locator('#alter').click();await q().getByRole('heading',{name:'Alterations & Repairs',exact:true}).waitFor();await click('Add to My Quotation');await page.locator('.mr-quotation-launcher').click();await click('Have a Quote Here');}
async function fillContact() {await label('Full name').fill('PRIVATE-SYNTHETIC-NAME');await label('Phone / WhatsApp number').fill('+250780000000');await q().getByLabel('I have read and agree to the current Terms & Conditions and Privacy Policy.',{exact:true}).check();}
(async()=>{
 fs.mkdirSync(OUT,{recursive:true});browser=await chromium.launch({...(process.env.CHROMIUM_BINARY || fs.existsSync('/usr/bin/chromium') ? {executablePath:process.env.CHROMIUM_BINARY || '/usr/bin/chromium'} : {}),args:['--no-sandbox']});
 await setup();
 await check('Initial shell and DOM style filters do not fetch full UI, modal CSS, catalogue or engine',async()=>{await page.waitForTimeout(350);await page.getByRole('button',{name:'First style',exact:true}).click();assert.equal(await page.locator('[data-styles="second"]').isVisible(),false);for(const asset of ['universal-quotation.js','universal-quotation.css','universal-quotation-catalogue.json','universal-quotation-engine.mjs'])assert(!report.requests.some(r=>r.endsWith('/'+asset)),asset);});
 await check('Actual viewer multi-angle, zoom, explicit opening events and preserved angle in selected configuration',async()=>{await page.locator('#view').click();await q().getByRole('heading',{name:design.name,exact:true}).first().waitFor();assert.equal(await q().locator('.mr-q-photo-frame img').count(),1);await assertDisplayedAngle(0);await click('Next image');await assertDisplayedAngle(1);if(design.images.length>2){await click('Next image');await assertDisplayedAngle(2);await click('Previous image');await assertDisplayedAngle(1);}await click('Zoom image');assert.equal(await q().getByRole('button',{name:'Fit image'}).getAttribute('aria-pressed'),'true');const events=await page.evaluate(()=>window.__events);assert.equal(events.filter(e=>e.eventName==='design_view').length,1);assert.equal(events.filter(e=>e.eventName==='photo_open').length,1);await click('Request This Design');await assertDisplayedAngle(1);assert(!await label('Clothing category').isVisible());const [photo,form]=await Promise.all([q().locator('.mr-q-photo-frame').boundingBox(),q().locator('form').boundingBox()]);assert(photo.width>300&&photo.height>300);assert(form.x>photo.x+photo.width);assert((await q().innerText()).includes(category.name));});
 await check('Configuration quantity controls and live engine discounts; direct variants persist as separate configurations',async()=>{await label('How would you like to choose fabric?').selectOption('select');await label('Fabric reference').selectOption(fabric.id);await label('Appearance preference (optional)').selectOption('plain');await q().getByRole('button',{name:'Increase quantity',exact:true}).click();assert.equal(await label('Quantity').inputValue(),'2');let text=await q().locator('.mr-q-live-price').innerText();assert(text.includes('200,000 RWF')&&text.includes('10,000 RWF'),text);await q().getByLabel('Request delivery / collection assessment',{exact:true}).check();assert((await q().locator('.mr-q-live-price').innerText()).includes('Delivery eligibility'));await screenshot('desktop-configuration');await click('Add Another Colour or Fabric');assert.equal(await label('Quantity').inputValue(),'1');await label('Illustrative colour preference (optional)').selectOption('black');await click('Add to My Quotation');assert(!await q().isVisible());assert.equal(await page.locator('.mr-quotation-launcher').innerText(),'My Quotation (2)');assert.equal(await page.getByRole('button',{name:'First style',exact:true}).getAttribute('aria-pressed'),'true');await page.locator('.mr-quotation-launcher').click();assert.equal(await q().locator('.mr-q-item').count(),2);assert.equal(await q().locator('.mr-q-item-price').count(),2);assert((await q().locator('.mr-q-item').first().innerText()).includes('Quantity: 2'));await screenshot('desktop-basket');await click('Close quotation');});
 await check('Large mobile gallery, fabric cards/swatches, separate shared-guide popup with focus restoration',async()=>{await page.setViewportSize({width:390,height:900});await page.locator('#request').click();const frame=await q().locator('.mr-q-photo-frame').boundingBox();assert(frame.width>=320&&frame.height>=290);await label('How would you like to choose fabric?').selectOption('select');await label('Fabric reference').selectOption(fabric.id);await q().getByText('Browse fabric references',{exact:true}).click();assert((await q().locator('.mr-q-fabric-card').count())>0);await q().locator('.mr-q-swatch').first().click();await click('About This Fabric');const popup=page.locator('.mr-q-popup');await popup.waitFor();assert((await popup.innerText()).includes('From the shared Fabric Guide'));await popup.getByRole('button',{name:'Close',exact:true}).click();assert.equal(await page.evaluate(()=>document.activeElement.textContent),'About This Fabric');await click('Fabric Guide');await page.keyboard.press('Escape');assert.equal(await page.evaluate(()=>document.activeElement.textContent),'Fabric Guide');await screenshot('mobile-configuration');await click('Close quotation');});
 await check('Reopening a real viewer emits fresh paired IDs; protected illustration emits neither and cannot be added',async()=>{const before=await page.evaluate(()=>window.__events.filter(e=>e.eventName==='photo_open').map(e=>e.eventId));await page.locator('#view').click();await q().getByRole('heading',{name:design.name,exact:true}).first().waitFor();await click('Close quotation');const after=await page.evaluate(()=>window.__events.filter(e=>e.eventName==='photo_open').map(e=>e.eventId));assert.equal(after.length,before.length+1);assert.equal(new Set(after).size,after.length);if(fixture){const count=await page.evaluate(()=>window.__events.length);await page.locator('#fixture').click();await q().getByRole('heading',{name:fixture.name,exact:true}).first().waitFor();assert.equal(await page.evaluate(()=>window.__events.length),count);await click('Request This Design');assert(await q().getByRole('button',{name:'Add to My Quotation',exact:true}).isDisabled());assert((await q().innerText()).includes('not an approved design'));await click('Close quotation');}});
 await check('Every browsable fabric has a visible information action without changing the selected configuration',async()=>{
   await page.locator('#request').click();await label('How would you like to choose fabric?').selectOption('select');
   await label('Fabric reference').selectOption(fabric.id);await q().locator('summary').filter({hasText:'Browse fabric references'}).click();
   const options=q().locator('.mr-q-fabric-option');assert((await options.count())>1);
   assert.equal(await options.count(),await options.locator('[data-fabric-information]').count());
   const action=options.nth(1).locator('[data-fabric-information]');const expected=await action.getAttribute('data-fabric-information');
   await action.click();const popup=page.locator('dialog.mr-q-popup[open]');
   assert.equal(await popup.locator('#mrQuotationPopupTitle').innerText(),catalogue.fabrics.find(f=>f.id===expected).name);
   assert(await popup.locator('#mrQuotationPopupTitle').evaluate(n=>n===document.activeElement));
   assert.equal(await popup.evaluate(n=>n.scrollTop),0);
   await screenshot('fabric-option-information');await popup.getByRole('button',{name:'Close',exact:true}).click();
   assert(await action.evaluate(n=>n===document.activeElement));assert.equal(await label('Fabric reference').inputValue(),fabric.id);
   await click('Close quotation');
 });
 await context.close();await setup(390);
 await check('Service card presets, multiple work codes, Not Sure material and Express disclosure in both enquiry channels',async()=>{await page.locator('#alter').click();assert(await q().getByLabel('Shortening',{exact:true}).isChecked());await q().getByLabel('Seam & Stitch Repairs',{exact:true}).check();await label('Material description (optional)').fill('PRIVATE-SYNTHETIC-MATERIAL');await label('Service priority').selectOption('express');await click('Add to My Quotation');await page.locator('.mr-quotation-launcher').click();assert((await q().innerText()).includes('Not Sure'));await click('Request Quote on WhatsApp');assert((await label('Review and edit your message').inputValue()).includes('Express is a preference for staff assessment'));await click('Back to My Quotation');await click('Have a Quote Here');assert((await q().innerText()).includes('Express is a preference for staff assessment'));const stored=await page.evaluate(()=>localStorage.getItem('mrsewing.quotation.v1'));assert(!stored.includes('PRIVATE-SYNTHETIC-MATERIAL'));await click('Close quotation');});
 await check('Ambiguous provider response preserves fields and locks repeats across reopening and refresh without persisting PII',async()=>{await page.locator('.mr-quotation-launcher').click();await click('Have a Quote Here');await fillContact();mode='uncertain';await click('Submit Quotation Request for Review');await q().locator('.mr-q-submission-uncertain').waitFor();assert(await q().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).isDisabled());assert.equal(await label('Full name').inputValue(),'PRIVATE-SYNTHETIC-NAME');const before=attempts.length;await click('Back to My Quotation');await click('Have a Quote Here');assert(await q().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).isDisabled());assert.equal(attempts.length,before);const storage=await page.evaluate(()=>JSON.stringify({local:{...localStorage},session:{...sessionStorage}}));assert(!storage.includes('PRIVATE-SYNTHETIC'));assert(storage.includes('MSQ-QA-UNCERTAIN'));assert.equal((await page.evaluate(()=>window.__accepted)).length,0);await screenshot('mobile-uncertain-submission');await page.reload();await page.locator('.mr-quotation-launcher').click();await click('Have a Quote Here');assert(await q().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).isDisabled());});
 await context.close();await setup(390);attempts=[];
 await check('An in-flight provider attempt freezes all fields, blocks closing and duplicate submissions, and records only a non-PII uncertainty token',async()=>{await addService();await fillContact();mode='pending-reject';await click('Submit Quotation Request for Review');await q().locator('form[aria-busy="true"]').waitFor();assert.equal(attempts.length,1);assert.equal(await q().locator('form input:enabled,form select:enabled,form textarea:enabled,form button:enabled').count(),0);await click('Close quotation');assert(await q().isVisible());await q().getByRole('button',{name:'My Quotation',exact:true}).first().click();assert(await q().getByRole('heading',{name:'Have a Quote Here',exact:true}).isVisible());await page.keyboard.press('Escape');assert(await q().isVisible());await q().locator('form').dispatchEvent('submit');assert.equal(attempts.length,1);const storage=await page.evaluate(()=>JSON.stringify({local:{...localStorage},session:{...sessionStorage}}));assert(storage.includes('mrsewing.quotation.submission.v1'));assert(!storage.includes('PRIVATE-SYNTHETIC'));assert.equal((await page.evaluate(()=>window.__accepted)).length,0);await screenshot('in-flight-controls-frozen-390');releaseProvider();await q().getByText('Synthetic provider rejection.',{exact:true}).waitFor();assert(!await label('Full name').isDisabled());assert(!await q().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).isDisabled());});
 await context.close();await setup(320);attempts=[];
 await check('Definite rejection permits same-token retry; accepted provider response emits exactly one accepted signal',async()=>{await addService();await fillContact();mode='reject';await click('Submit Quotation Request for Review');await q().getByText('Synthetic provider rejection.',{exact:true}).waitFor();assert(!await q().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).isDisabled());assert.equal((await page.evaluate(()=>window.__accepted)).length,0);mode='accept';await click('Submit Quotation Request for Review');await q().getByRole('heading',{name:'Quotation Request Accepted for Review',exact:true}).waitFor();assert.equal(attempts.length,2);assert.equal(attempts[0].requestId,attempts[1].requestId);assert.equal((await page.evaluate(()=>window.__accepted)).length,1);assert(await q().getByRole('button',{name:'Pay Now',exact:true}).isDisabled());await screenshot('narrow-accepted-payment-hold');});
 await context.close();await setup(1440);
 await check('Garment-specific preferences and coordinated outfit components remain explicit manual assessments',async()=>{
   await page.locator('#request').click();await click('Change Design');await label('Clothing category').selectOption('mens-shirts');
   assert((await q().innerText()).includes('Customization preferences'));
   await label('Clothing category').selectOption('complete-outfits');await label('Design source').selectOption('advice');await click('Add Outfit Component');
   await label('Component clothing category').selectOption('mens-shirts');
   await label('Requested component units per outfit — for assessment').fill('2');
   await label('Component design and requirements (optional)').fill('PRIVATE-COMPONENT-DETAIL');
   await screenshot('desktop-outfit-components-manual-assessment');await click('Add to My Quotation');
   await page.locator('.mr-quotation-launcher').click();assert((await q().innerText()).includes('Manufactured count requires staff assessment'));
   const stored=await page.evaluate(()=>localStorage.getItem('mrsewing.quotation.v1'));assert(!stored.includes('PRIVATE-COMPONENT-DETAIL'));
   assert((await q().innerText()).includes('requested units per outfit: 2'));
   await screenshot('desktop-outfit-basket-count-held');await click('Close quotation');
 });
 assert.deepEqual(report.pageErrors,[]);report.status='PASS';
})().catch(error=>{report.status='FAIL';report.error=error.stack;console.error(error.stack);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();fs.mkdirSync(OUT,{recursive:true});fs.writeFileSync(path.join(OUT,'configuration-results.json'),JSON.stringify(report,null,2)+'\n');});
