/* Current Phase One browser QA; all external traffic and real writes blocked.
 * Prior R59 video/two-row layout snapshots are superseded by the approved
 * photo-led seven-section Home. Media publication gates remain separate tests. */
'use strict';
const {chromium}=(()=>{if(process.env.PLAYWRIGHT_MODULE)return require(process.env.PLAYWRIGHT_MODULE);try{return require('playwright');}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;return require('playwright-core');}})();
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const base=process.env.REVIEW_BASE_URL||'http://127.0.0.1:8020',dest=process.env.REVIEW_ARTIFACTS||'artifacts/r59-browser';
const shell=require('../_data/site-shell.json'),labels=require('../_data/customer-interface-labels.json');
assert.deepEqual(shell.serviceNavigation,['custom-tailoring','alterations','garment-care'],'exact approved principal services');
const report={scope:'Local Chromium; external requests and real customer submissions blocked',views:[],checks:[],errors:[],realSubmissions:false,realProviderReceipt:'NOT TESTED'};
(async()=>{fs.mkdirSync(dest,{recursive:true});const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_BINARY?{executablePath:process.env.CHROMIUM_BINARY}:{}),args:['--no-sandbox']});
try{
 for(const width of [320,390,768,1440]){
  const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'no-preference',hasTouch:width<600,isMobile:width<600});
  await context.route('**/*',route=>new URL(route.request().url()).origin===base&&route.request().method()==='GET'?route.continue():route.abort());
  const page=await context.newPage();page.on('pageerror',e=>report.errors.push(e.message));
  const response=await page.goto(base+'/',{waitUntil:'load'});assert.equal(response.status(),200);
  assert.equal((await page.locator('h1').innerText()).trim(),'Tailored to Your Style');
  assert.deepEqual(await page.locator('main [data-phase-section]').evaluateAll(nodes=>nodes.map(n=>n.dataset.phaseSection)),['hero','clothing','latest-designs','services','onsite','our-work','outfit-inspiration']);
  assert.equal(await page.locator('main video').count(),0,'new photo-led Home does not introduce unrelated video sections');
  assert.equal(await page.locator('.p1-service-card').count(),3);
  assert.equal(await page.locator('.p1-service-primary[href="/services/custom-tailoring/"]').count(),1);
  assert.equal(await page.locator('[data-clothing-card]').count(),4);
  assert.deepEqual(await page.locator('.p1-latest-card').evaluateAll(cards=>cards.slice(0,3).map(card=>card.dataset.designId)),['MS-174','MS-175','MS-176']);
  for(const image of await page.locator('.p1-latest-card img').all())assert.equal(await image.evaluate(i=>getComputedStyle(i).objectFit),'contain','reference outfit framing retained');
  for(const image of await page.locator('.p1-latest-card img').all())assert(await image.getAttribute('alt'));
  assert.equal(await page.locator('.p1-work-card').count(),3);
  for(const link of await page.locator('.p1-work-card').all())assert((await link.getAttribute('href')).startsWith('/our-work/'),'verified work remains distinct from reference designs');
  assert.equal(await page.locator('#customer-support form').count(),1,'existing support form retained in its compact disclosure');
  assert.equal(await page.locator('.homepage-header a[href="/shop/"]').count(),1,'Shop remains available only within protected-review navigation');
  assert.equal(await page.locator('.homepage-footer a[href*="terms-and-conditions"]').count(),0,'Terms is contextual, not ordinary navigation');
  for(const href of ['/privacy-policy/','/refund-policy/'])assert(await page.locator('.homepage-footer a[href="'+href+'"]').count()>0);
  const menu=page.locator('#home-navigation .services-dropdown'),disclosure=menu.locator('details');
  assert.equal(await menu.locator('a').count(),3);
  for(const [index,key]of shell.serviceNavigation.entries()){
   assert.equal((await menu.locator('a').nth(index).textContent()).trim(),shell.destinations[key].navLabel||labels.services[shell.destinations[key].serviceId]);
   assert.equal(await menu.locator('a').nth(index).getAttribute('href'),shell.destinations[key].href);
  }
  if(width<1100)await page.locator('.home-menu-toggle').click();
  await disclosure.locator('summary').focus();await page.keyboard.press('Enter');assert(await disclosure.evaluate(n=>n.open));
  await page.keyboard.press('ArrowDown');assert(await menu.locator('a').first().evaluate(n=>n===document.activeElement));
  await page.keyboard.press('Escape');assert(!(await disclosure.evaluate(n=>n.open)));
  if(width<1100)await page.keyboard.press('Escape');
  const track=page.locator('[data-phase-gallery-track]'),pause=page.locator('[data-phase-gallery-pause]');
  await track.scrollIntoViewIfNeeded();await pause.click();assert.equal(await pause.getAttribute('aria-pressed'),'true');
  await pause.click();assert.equal(await pause.getAttribute('aria-pressed'),'false');
  await track.focus();await page.keyboard.press('ArrowRight');assert.equal(await pause.getAttribute('aria-pressed'),'true');
  await page.keyboard.press('ArrowLeft');await page.keyboard.press('Escape');assert.equal(await pause.getAttribute('aria-pressed'),'true');
  assert.deepEqual(await page.locator('.p1-latest-card').evaluateAll(cards=>cards.slice(0,3).map(card=>card.dataset.designId)),['MS-174','MS-175','MS-176'],'manual browsing does not reverse publication order');
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Home no horizontal overflow '+width);
  if([390,1440].includes(width))await page.screenshot({path:path.join(dest,'homepage-'+width+'.png'),fullPage:true});
  if(width===390){
   await page.locator('.hero-actions a[href="/services/custom-tailoring/special-order/"]').click();await page.locator('#mrCustomerFormPopup').waitFor({state:'visible'});
   const quote=page.frameLocator('#mrCustomerFormFrame');await quote.locator('#customerRequestForm').waitFor();
   assert.equal(await quote.locator('#customerRequestForm').getAttribute('data-kind'),'quotation');assert.equal(await quote.locator('#requestConsent').isChecked(),false);
   assert.equal(await quote.locator('#site-header').evaluate(n=>getComputedStyle(n).display),'none');assert.equal(await quote.locator('footer').first().evaluate(n=>getComputedStyle(n).display),'none');
   assert.equal(await quote.locator('#requestReview').count(),1);await page.screenshot({path:path.join(dest,'quotation-popup-390.png')});await page.locator('.mr-customer-popup-close').click();
   await page.goto(base+'/contact/',{waitUntil:'load'});await page.getByRole('link',{name:/Book a Consultation/}).click();await page.locator('#mrCustomerFormPopup').waitFor({state:'visible'});
   const consult=page.frameLocator('#mrCustomerFormFrame');await consult.locator('#customerRequestForm').waitFor();assert.equal(await consult.locator('#customerRequestForm').getAttribute('data-kind'),'consultation');
   for(const selector of ['#consultationMethod','#requestDate','#requestTime'])assert.equal(await consult.locator(selector).count(),1);
   assert.equal(await consult.locator('#site-header').evaluate(n=>getComputedStyle(n).display),'none');assert.equal(await consult.locator('footer').first().evaluate(n=>getComputedStyle(n).display),'none');
   await page.screenshot({path:path.join(dest,'consultation-popup-390.png')});await page.locator('.mr-customer-popup-close').click();
  }
  await page.goto(base+'/services/custom-tailoring/',{waitUntil:'load'});assert.equal((await page.locator('h1').innerText()).trim(),'Tailored to Your Style');
  assert.deepEqual(await page.locator('main [data-phase-section]').evaluateAll(nodes=>nodes.map(n=>n.dataset.phaseSection)),['hero','clothing','latest-designs','fabric-design','order-process','standard-express','pricing','onsite','other-services','our-work','outfit-inspiration']);
  assert.equal(await page.locator('[data-tailoring-combination]').count(),4,'all company/customer fabric and design combinations retained');
  assert.equal(await page.locator('.p1-process li').count(),6);const timing=await page.locator('[data-phase-section="standard-express"]').innerText();assert(timing.includes('1–3 weeks')&&timing.includes('2–3 days'));
  assert((await page.locator('.tailoring-payment-notice').innerText()).includes('70% advance'));
  await page.locator('[data-service-information-open]').click();await page.locator('#mrServiceInformation').waitFor({state:'visible'});
  await page.locator('.mr-service-topic-menu a[data-service-topic="payments"]').click();await page.waitForFunction(()=>document.querySelector('[data-service-info-status]').hidden);
  const payment=await page.locator('[data-service-info-article]').innerText();assert(payment.includes('70%')&&payment.includes('100%'));assert(/(?:three|3) calendar days/.test(payment));assert(payment.includes('35%'));
  assert.equal(new URL(page.url()).pathname,'/services/custom-tailoring/','shared information stays in the service context');
  await page.locator('[data-service-info-close]').click();
  for(const href of ['/guides/fabrics/','/measurements/','/services/alterations/','/services/garment-care/'])assert(await page.locator('a[href="'+href+'"]').count()>0,'retained guidance '+href);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Custom no horizontal overflow '+width);
  if([390,1440].includes(width))await page.screenshot({path:path.join(dest,'tailoring-services-'+width+'.png'),fullPage:true});
  for(const gender of ['men','women']){
   await page.goto(base+'/collections/?gender='+gender,{waitUntil:'load'});const data=await page.locator('#showroom-data').evaluate(n=>JSON.parse(n.textContent).designs);const expected=data.filter(d=>d.gender===gender);
   await page.waitForFunction(n=>document.querySelector('#gallery-status')?.textContent.startsWith(n+' designs'),expected.length);assert.equal(await page.locator('.show-card').count(),Math.min(12,expected.length));
  }
  await page.goto(base+'/collections/',{waitUntil:'load'});assert.equal((await page.locator('h1').innerText()).trim(),'Outfits');assert.equal(await page.locator('.show-collection-links a').count(),3);
  await page.goto(base+'/shop/',{waitUntil:'load'});assert(await page.locator('#shop-inspiration-title').isVisible());assert((await page.locator('.shop-tailoring-inspiration').innerText()).includes('Reference designs are not Shop stock'));
  if(width===390){
   await page.goto(base+'/terms-and-conditions/',{waitUntil:'load'});assert.equal(await page.locator('#termsPdfDialog[open]').count(),1);assert.equal(await page.locator('.terms-popup-page').count(),require('../_data/policy-documents.json').documents['terms-and-conditions'].receivedVersions.at(-1).technicalInspection.pages);
   assert((await page.locator('body').innerText()).includes('not the officially effective Terms'));
   await page.goto(base+'/terms-and-conditions/current/',{waitUntil:'load'});assert.equal(await page.locator('#termsPdfDialog').count(),0);assert((await page.locator('main').innerText()).includes('Identity and scope'));assert.equal(await page.locator('main [id="1"]').count(),1);
  }
  report.views.push({width,status:'PASS'});await context.close();
 }
 const reduced=await browser.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});await reduced.route('**/*',route=>new URL(route.request().url()).origin===base&&route.request().method()==='GET'?route.continue():route.abort());
 const page=await reduced.newPage();await page.goto(base+'/',{waitUntil:'load'});assert.equal(await page.locator('[data-phase-gallery-pause]').getAttribute('aria-pressed'),'true');
 assert.equal(await page.locator('main video').count(),0);await reduced.close();report.checks.push({name:'Reduced motion starts new gallery paused; no audible/autoplay media added',status:'PASS'});
 assert.deepEqual(report.errors,[]);report.status='PASS';
}catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;}finally{await browser.close();fs.writeFileSync(path.join(dest,'results.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));}
})();
