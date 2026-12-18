/* Current approved enquiry storefront, not obsolete empty-catalogue fixture UI. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
const ROOT=path.resolve(__dirname,'..');
// Expected records come from the existing permission/publication-gated source,
// so future approved photographs do not require another fixed card-count edit.
const referenceEntries=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'scripts');from public_enquiries import design_references;print(json.dumps(design_references()))"],{cwd:ROOT,encoding:'utf8'}));
const referenceIds=referenceEntries.map(d=>d.id);
assert.equal(new Set(referenceIds).size,referenceIds.length);
for(const id of ['MS-174','MS-175','MS-176','MS-177'])assert(referenceIds.includes(id),'Preserved owner-approved reference '+id);
const legacy=referenceEntries.find(d=>d.id==='MS-177');
assert.equal(legacy.images.length,8);assert.equal(legacy.images[0].src,'/assets/images/legacy-graduation-03-full-suit.webp');
function library(){for(const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']){try{return require(name)}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e}}throw Error('Install Playwright.');}
const {chromium}=library(),BASE=process.env.REVIEW_BASE_URL||'http://127.0.0.1:8020',OUT=process.env.REVIEW_ARTIFACTS||path.resolve(__dirname,'../artifacts/shop-customer');
const result={layer:'Current local published enquiry UI; WhatsApp mocked, no purchase, payment, message or provider submission',views:[],errors:[],realMessages:false};
(async()=>{fs.mkdirSync(OUT,{recursive:true});const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox']});try{const context=await browser.newContext({reducedMotion:'reduce'});await context.addInitScript(()=>{window.__opened=[];window.open=url=>{window.__opened.push(String(url));return null;}});await context.route('**/*',r=>new URL(r.request().url()).origin===BASE&&r.request().method()==='GET'?r.continue():r.abort());const page=await context.newPage();page.on('pageerror',e=>result.errors.push(e.message));const entries=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../_data/shop-public-enquiries.json'))).products;const expectedCount=entries.length+referenceEntries.length;
for(const width of [320,390,768,1440]){
 await page.setViewportSize({width,height:900});await page.goto(BASE+'/shop/');
 assert.equal(await page.locator('[data-product-card]').count(),expectedCount);
 assert.deepEqual(await page.locator('[data-reference-design-id]').evaluateAll(nodes=>nodes.map(node=>node.dataset.referenceDesignId)),referenceIds,'Rendered reference order follows the reviewed newest-first source');
 assert.equal(await page.locator('[data-product-card]').first().getAttribute('data-reference-design-id'),referenceIds[0]);
 for(const card of await page.locator('[data-reference-design-id]').all())assert.match(await card.innerText(),/Available on Backorder/);
 assert.equal(await page.locator('a[href="/shop/cart/"],[data-commerce-form]').count(),0);
 await page.fill('#shopSearch','skyline');assert.equal(await page.locator('[data-product-card]:visible').count(),1);
 await page.fill('#shopSearch','');await page.locator('[data-product-card]:not([data-reference-design-id])').first().click();
 const form=page.locator('[data-shop-whatsapp-form]');await form.waitFor();
 const name=await page.locator('h1').innerText(),productURL=await form.getAttribute('data-product-url');
 assert.equal(await form.locator('[type=submit]').innerText(),'Contact Us on WhatsApp');assert(await form.getAttribute('data-product-id'));
 assert.equal(await page.locator('#productSelection,[data-commerce-form],a[href="/shop/cart/"]').count(),0);
 const terms=page.locator('#shopEnquiryTerms');
 await page.fill('#enquiryQuantity','0');await form.locator('[type=submit]').click();
 assert.equal(await page.evaluate(()=>__opened.length),0);assert.equal(await terms.isVisible(),false);
 await page.fill('#enquiryQuantity','2');await page.selectOption('#enquiryPayment','Bank Transfer');
 await page.fill('#enquiryPreferences','Synthetic colour and sizing enquiry only.');await form.locator('[type=submit]').click();
 assert(await terms.isVisible());assert(await terms.locator('[data-shop-terms-continue]').isDisabled());
 assert.equal(await terms.locator('[data-shop-terms-accept]').isChecked(),false);
 assert.equal(await terms.locator('a').first().getAttribute('href'),'/terms-and-conditions/current/');
 assert((await terms.locator('[data-shop-terms-summary]').innerText()).includes(name));
 assert.equal(await page.evaluate(()=>__opened.length),0,'Reviewing Terms never opens WhatsApp.');
 await page.keyboard.press('Escape');assert.equal(await terms.isVisible(),false);
 assert.equal(await form.locator('[type=submit]').evaluate(el=>document.activeElement===el),true);
 assert.equal(await page.locator('#enquiryQuantity').inputValue(),'2');
 await form.locator('[type=submit]').click();assert(await terms.locator('[data-shop-terms-continue]').isDisabled());
 await terms.locator('[data-shop-terms-accept]').check();await terms.locator('[data-shop-terms-continue]').click();
 assert.equal(await page.evaluate(()=>__opened.length),1);
 const url=new URL(await page.evaluate(()=>__opened.at(-1))),text=url.searchParams.get('text');
 assert.equal(url.hostname,'wa.me');assert.equal(url.pathname,'/250787411501');
 assert(text.includes(name)&&text.includes(productURL)&&text.includes('Requested quantity: 2')&&text.includes('Preferred payment: Bank Transfer')&&text.includes('Synthetic colour and sizing enquiry only.'));
 assert(!/SHOP-DRAFT|MS-\d+/.test(text));
 await form.locator('[type=submit]').click();assert.equal(await terms.locator('[data-shop-terms-accept]').isChecked(),false);
 assert(await terms.locator('[data-shop-terms-continue]').isDisabled());await page.keyboard.press('Escape');
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 await page.screenshot({path:path.join(OUT,'shop-enquiry-'+width+'.png'),fullPage:true});
 result.views.push({width,status:'PASS',publishedEnquiries:expectedCount,legacyEnquiries:entries.length,referenceEnquiries:referenceEntries.length,quantityValidation:true,termsCancelAndReset:true,exactProductLink:true,manualMessageOnly:true});
}
assert.deepEqual(result.errors,[]);result.status='PASS';}catch(e){result.status='FAIL';result.failure={message:e.message,stack:e.stack};process.exitCode=1;}finally{fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(result,null,2));console.log(JSON.stringify(result,null,2));await browser.close()}})();
