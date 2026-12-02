/* R59 staging browser QA: no real customer enquiries or external requests. */
'use strict';
const {chromium}=(()=>{if(process.env.PLAYWRIGHT_MODULE)return require(process.env.PLAYWRIGHT_MODULE);try{return require('playwright');}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;return require('playwright-core');}})();
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const base=process.env.REVIEW_BASE_URL||'http://127.0.0.1:8020';
const dest=process.env.REVIEW_ARTIFACTS||'artifacts/r59-browser';
const shell=require('../_data/site-shell.json'),labels=require('../_data/customer-interface-labels.json'),homepageContent=require('../_data/homepage-content.json');
const serviceMessages=require('../_data/service-contact-actions.json').messages;
assert.deepEqual(shell.serviceNavigation,['custom-tailoring','suits','alterations','garment-care'],'Phase1 primary services approved in central projection');
(async()=>{
 fs.mkdirSync(dest,{recursive:true});
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_BINARY?{executablePath:process.env.CHROMIUM_BINARY}:{}),args:['--no-sandbox']});
 try{
  for(const width of [320,390,768,1440]){
   const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'no-preference',hasTouch:width<600,isMobile:width<600});
   await context.route('**/*',route=>new URL(route.request().url()).origin===base?route.continue():route.abort());
   const page=await context.newPage(),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   const home=await page.goto(base+'/',{waitUntil:'domcontentloaded'});
   assert.equal(home.status(),200);
   assert.equal((await page.locator('h1').innerText()).replace(/\s+/g,' ').trim(),'Professional Tailoring & Custom-Made Clothing');
   assert.equal(await page.locator('.tailoring-photo-duo video').count(),2,'two authorized suit videos');
   assert.equal(await page.locator('.tailoring-photo-duo video[muted][loop][playsinline]').count(),2);
   assert.equal(await page.locator('.tailoring-photo-duo [data-video-toggle]').count(),0,'no video pause buttons');
   assert.equal(await page.locator('.tailoring-photo-duo figcaption').count(),0,'no video captions visible');
   assert.equal(await page.locator('.tailoring-photo-duo video[controls]').count(),0,'no native video controls');
   assert.equal(await page.locator('.tailoring-photo-duo video[role="button"][tabindex="0"]').count(),2,'videos remain tap/keyboard controllable');

   if(width===390){
     const quoteLink=page.locator('#tailoring-final a[href^="/request/"]').first();
     assert.equal(await quoteLink.count(),1,'quotation CTA remains on homepage');
     await quoteLink.click();
     const modal=page.locator('#mrCustomerFormPopup');
     await modal.waitFor({state:'visible'});
     const quote=page.frameLocator('#mrCustomerFormFrame');
     await quote.locator('form#customerRequestForm').waitFor();
     assert.equal(await quote.locator('form#customerRequestForm').getAttribute('data-kind'),'quotation','existing quotation form loaded');
     assert.equal(await quote.locator('#site-header').evaluate(el=>getComputedStyle(el).display),'none','no inner page header');
     assert.equal(await quote.locator('footer').first().evaluate(el=>getComputedStyle(el).display),'none','no inner footer');
     assert(await quote.locator('#requestReview').count()===1,'existing review step preserved');
     assert(await quote.locator('#requestConsent').count()===1,'existing consent preserved');
     await page.screenshot({path:path.join(dest,'quotation-popup-390.png')});
     await page.locator('.mr-customer-popup-close').click();
     assert.equal(await modal.isVisible(),false,'quotation popup closed');
     await page.goto(base+'/contact/',{waitUntil:'domcontentloaded'});
     await page.getByRole('link',{name:/Book a Consultation/}).click();
     const consultationPopup=page.locator('#mrCustomerFormPopup');
     await consultationPopup.waitFor({state:'visible'});
     const consult=page.frameLocator('#mrCustomerFormFrame');
     await consult.locator('form#customerRequestForm').waitFor();
     assert.equal(await consult.locator('form#customerRequestForm').getAttribute('data-kind'),'consultation');
     assert.equal(await consult.locator('#site-header').evaluate(el=>getComputedStyle(el).display),'none','no consultation header');
     assert.equal(await consult.locator('footer').first().evaluate(el=>getComputedStyle(el).display),'none','no consultation footer');
     assert(await consult.locator('#consultationMethod').count()===1,'existing visit/phone methods intact');
     assert(await consult.locator('#requestDate').count()===1,'existing date selection intact');
     assert(await consult.locator('#requestTime').count()===1,'existing time selection intact');
     await page.screenshot({path:path.join(dest,'consultation-popup-390.png')});
     await page.locator('.mr-customer-popup-close').click();
     // Return to the homepage before the existing gallery and layout assertions.
     await page.goto(base+'/',{waitUntil:'domcontentloaded'});
   }
   const servicesMenu=page.locator('#home-navigation > ul > li.services-dropdown');
   assert.equal(await servicesMenu.count(),1,'one shared Services menu');
   assert.equal(await servicesMenu.locator('a').count(),shell.serviceNavigation.length,'exact central service destinations');
   for(const[index,key]of shell.serviceNavigation.entries()){
    const item=shell.destinations[key],link=servicesMenu.locator('a').nth(index),url=new URL(await link.getAttribute('href'),base);
    assert.equal(await link.textContent(),item.navLabel||labels.services[item.serviceId]||item.label);
    if(item.whatsappMessageId){assert.equal(url.pathname,'/whatsapp/');assert.equal(url.searchParams.get('text'),serviceMessages[item.whatsappMessageId]);}
    else assert.equal(url.pathname,item.href);
   }
   const navToggle=page.locator('.home-menu-toggle'),serviceDisclosure=servicesMenu.locator('details'),serviceSummary=serviceDisclosure.locator('summary');
   if(width<1100)await navToggle.click();
   await serviceSummary.focus();await page.keyboard.press('Enter');
   assert(await serviceDisclosure.evaluate(e=>e.open),'Services opens with keyboard');
   await page.keyboard.press('ArrowDown');assert(await servicesMenu.locator('a').first().evaluate(e=>e===document.activeElement),'Services keyboard focuses first destination');
   await page.keyboard.press('Escape');assert(!(await serviceDisclosure.evaluate(e=>e.open)),'Escape closes Services');
   if(width<1100)await page.keyboard.press('Escape');
   assert.equal(await page.locator('.tailoring-primary-card[href="/services/custom-tailoring/"]').count(),1,'Tailoring & Clothing Services remains available from home');
   assert.equal(await page.locator('.homepage-header a[href^="/shop"]').count(),1,'approved private Shop navigation visible; production projection remains held');
   assert.equal(await page.locator('.homepage-footer a[href^="/shop"]').count(),0,'no prominent Shop footer entry');
   assert.equal(await page.locator('.homepage-footer a[href="/terms-and-conditions/"]').count(),1);
   assert.equal(await page.locator('.footer-bottom a[href="/terms-and-conditions/"]').count(),0,'no extra Terms after copyright');
   const videoGridColumns=await page.locator('.tailoring-photo-duo').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').filter(Boolean).length);
   assert.equal(videoGridColumns,width<=760?1:2,'video grid width '+width);
   for(const id of ['#tailor-essentials-title','#tailor-process-title','#tailor-benefits-title','#tailor-options-title','#tailor-programs-title','#tailor-final-title'])assert(await page.locator(id).isVisible(),id+' absent');
   assert(await page.locator('#payment-methods h2').isVisible());
   assert.equal(await page.locator('#customer-support form').count(),1);
   assert.equal(await page.locator('.tailoring-primary-card').count(),homepageContent.services.cards.length);
   assert.equal(homepageContent.services.cards.length,4,'four approved primary service summaries');
   assert.equal(await page.locator('.home-work-card').count(),2,'two source-gated completed-work preview cards');
   for(const link of await page.locator('.home-work-card').all())assert((await link.getAttribute('href')).startsWith('/our-work/'),'work proof remains separate from inspiration');
   assert.equal(await page.locator('[data-moving-gallery]').count(),2);
   const motion=await page.locator('.moving-gallery-track').evaluateAll(x=>x.map(e=>getComputedStyle(e).animationName));
   assert.equal(motion[0],'gallery-drift','first moving row right to left');
   assert.equal(motion[1],'gallery-drift-right','second moving row left to right');
   assert.equal(await page.locator('[data-gallery-pause]').count(),0,'gallery pause buttons removed');
   assert.equal(await page.locator('.gallery-motion-note').count(),0,'technical motion instructions removed');
   const gallery=page.locator('[data-moving-gallery]').first();
   // The earlier keyboard Escape intentionally pauses both rows; resume first.
   if(await gallery.getAttribute('data-gallery-paused')==='true'){await gallery.focus();await page.keyboard.press('Enter');}
   await gallery.click();
   assert.equal(await gallery.getAttribute('data-gallery-paused'),'true','tap pauses gallery');
   assert.equal(await gallery.locator('[data-gallery-motion-control]').getAttribute('aria-pressed'),'true','accessible gallery state');
   await gallery.focus();
   await page.keyboard.press('Enter');
   assert.equal(await gallery.getAttribute('data-gallery-paused'),'false','keyboard resumes gallery');
   await page.keyboard.press('Escape');
   assert.equal(await page.locator('[data-moving-gallery]').last().getAttribute('data-gallery-paused'),'true','Escape pauses both galleries');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'homepage horizontal overflow '+width);
   if(width===390||width===1440){
    await page.screenshot({path:path.join(dest,'homepage-'+width+'.png'),fullPage:true});
   }
   await page.goto(base+'/services/custom-tailoring/',{waitUntil:'domcontentloaded'});
   assert.equal((await page.locator('h1').innerText()).trim(),'Custom Tailoring & Clothing Services');
   assert.equal(await page.locator('.tailoring-hub-category').count(),0,'S01 delegates suit browsing to its independent hub');
   assert.equal(await page.locator('.related-service').count(),3,'three contextual related services');
   assert.equal(await page.locator('.related-service a[href="/suits/"]').count(),1);
   assert.equal(await page.locator('.tailoring-hub-service').count(),0,'S01 is custom clothing, not another service overview');
   assert.equal(await page.locator('.tailoring-hub-fact').count(),2,'service-specific Standard and Express estimates remain on S01');
   assert.equal(await page.locator('.s01-steps li').count(),6,'six actual enquiry-to-handover journey steps');
   assert.equal(await page.locator('#fabric-and-fitting').locator('..').locator('.s01-columns article').count(),2,'fabric and fitting guidance');
   assert.equal(await page.locator('.s01-conditions a').count(),6,'scoped shared conditions');
   assert(await page.locator('.tailoring-hub-fact-grid').innerText().then(t=>t.includes('1–3 weeks')&&t.includes('2–3 days')),'approved service-specific tailoring estimates are visible');
   assert.equal(await page.locator('#service-info-charges a').getAttribute('href'),'/payments/#after-hours','shared charges have one dedicated home');
   await page.locator('#service-info-charges a').click();
   assert((await page.locator('#after-hours').locator('..').innerText()).includes('35%'),'approved surcharge available at shared destination');
   assert((await page.locator('.service-hub-section[aria-labelledby="standard"]').innerText()).includes('100%'),'international prepayment remains available at its authoritative destination');
   await page.goBack();
   assert((await page.locator('.tailoring-payment-notice').innerText()).includes('70% advance'),'concise normal payment discoverability remains on S01');
   for(const href of ['/guides/fabrics/','/measurements/','/customer-information/','/services/custom-tailoring/special-order/','/services/alterations/','/services/garment-care/','/services/mobile-fitting/']){
    assert(await page.locator('a[href="'+href+'"]').count()>0,'missing customer guidance/service route '+href);
   }
   const factsColumns=await page.locator('.tailoring-hub-fact-grid').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').filter(Boolean).length);
   assert.equal(factsColumns,width<=320?1:2,'service estimate layout '+width);
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'hub horizontal overflow '+width);
   if(width===390||width===1440)await page.screenshot({path:path.join(dest,'tailoring-services-'+width+'.png'),fullPage:true});
   await page.goto(base+'/collections/?gender=men',{waitUntil:'domcontentloaded'});
   const available=await page.locator('#showroom-data').evaluate(x=>JSON.parse(x.textContent).designs);
   let expected=available.filter(d=>d.gender==='men');
   await page.waitForFunction(n=>document.querySelector('#gallery-status')?.textContent.startsWith(n+' designs'),expected.length);
   assert.equal(await page.locator('.show-card').count(),Math.min(12,expected.length));
   await page.goto(base+'/collections/?gender=women',{waitUntil:'domcontentloaded'});
   expected=available.filter(d=>d.gender==='women');
   await page.waitForFunction(n=>document.querySelector('#gallery-status')?.textContent.startsWith(n+' designs'),expected.length);
   assert.equal(await page.locator('.show-card').count(),Math.min(12,expected.length));
   await page.goto(base+'/collections/',{waitUntil:'domcontentloaded'});
   await page.waitForFunction(()=>document.querySelector('#gallery-status')?.textContent.includes(' designs'));
   assert.equal((await page.locator('h1').innerText()).trim(),'Showroom');
   assert.equal(await page.locator('.show-collection-links a').count(),3);
   await page.goto(base+'/shop/',{waitUntil:'domcontentloaded'});
   assert(await page.locator('#shop-inspiration-title').isVisible());
   assert((await page.locator('.shop-tailoring-inspiration').innerText()).includes('Reference designs are not Shop stock'));
   if(width===390||width===1440)await page.screenshot({path:path.join(dest,'shop-'+width+'.png'),fullPage:true});
   if(width===390){
    await page.goto(base+'/terms-and-conditions/',{waitUntil:'domcontentloaded'});
    assert.equal(await page.locator('#termsPdfDialog').count(),0,'customer Terms root uses preserved effective HTML, not a review PDF');
    assert((await page.locator('main').innerText()).includes('Identity and scope'),'complete effective legal document remains available');
    assert.equal(await page.locator('main [id="1"]').count(),1,'effective section numbering retained');
    await page.screenshot({path:path.join(dest,'effective-terms-390.png')});
    await page.goto(base+'/terms-and-conditions/review/',{waitUntil:'domcontentloaded'});
    assert(await page.locator('#termsPdfDialog').isVisible(),'unchanged PDF reader remains available only for explicit protected review');
    assert.equal(await page.locator('.terms-popup-page').count(),require('../_data/policy-documents.json').documents['terms-and-conditions'].receivedVersions.at(-1).technicalInspection.pages);
    await page.screenshot({path:path.join(dest,'terms-390.png')});
   }
   assert.deepEqual(errors,[],'Page JavaScript errors at '+width);
   await context.close();
   console.log('PASS R59 local Chromium '+width+'px: homepage, gallery tap-to-pause, clean autoplay videos, hub, Showroom filters, Shop, '+(width===390?'Terms':'no Terms rerun'));
  }
  const reduced=await browser.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});
  await reduced.route('**/*',route=>new URL(route.request().url()).origin===base?route.continue():route.abort());
  const page=await reduced.newPage();await page.goto(base+'/',{waitUntil:'domcontentloaded'});
  const styles=await page.locator('.moving-gallery-track').evaluateAll(x=>x.map(e=>getComputedStyle(e).animationName));
  assert(styles.every(x=>x==='none'),'reduced-motion disables both moving galleries');
  assert(await page.locator('.tailoring-video-card video').evaluateAll(v=>v.length===2&&v.every(video=>video.paused)),'reduced motion prevents video autoplay');
  await reduced.close();console.log('PASS: reduced-motion static photo fallback');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
