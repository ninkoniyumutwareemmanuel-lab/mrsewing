/* Phase One actual protected-Worker and Chromium acceptance.
 * All external requests are denied; only synthetic preview authentication writes.
 * This test does not establish actual Cloudflare, provider inbox or ad receipt.
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {randomBytes, createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const ROOT = path.resolve(__dirname, '..');
const publicationExpected=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'scripts');from universal_quotation import catalogue;from public_enquiries import approved,design_references;print(json.dumps({'men':next(c['designIds'] for c in catalogue()['categories'] if c['id']=='mens-suits'),'references':design_references(),'legacyShopCount':len(approved())}))"],{cwd:ROOT,encoding:'utf8'}));
const referenceIds=publicationExpected.references.map(item=>item.id);
for(const id of ['MS-174','MS-175','MS-176','MS-177'])assert(referenceIds.includes(id),'Preserved approved Shop reference '+id);
const restoredHome = require('./homepage_restoration_assertions.cjs');
const ORIGIN = 'https://mrsewing-staging.pages.dev';
const OUT = path.resolve(process.env.REVIEW_ARTIFACTS || path.join(ROOT, 'artifacts/phase-one-acceptance'));
const attempt = new Date().toISOString().replace(/[:.]/g, '-');
const EVIDENCE = path.join(OUT, 'attempts', attempt);
function dependency(names) {
  for (const name of names) {try {return require(name);} catch (e) {if (e.code !== 'MODULE_NOT_FOUND') throw e;}}
  throw Error('An established local QA dependency is unavailable.');
}
const {chromium} = dependency(['playwright', 'playwright-core', '/workspace/tools/phase1/node_modules/playwright-core']);
const {Miniflare, convertV4MiniflareOptions} = dependency(['miniflare', '/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare']);
const worker = fs.readFileSync(path.join(ROOT, '_worker.js'), 'utf8');
const match = worker.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);
assert(match, 'Generate the protected preview before running Phase One acceptance.');
const config = JSON.parse(match[1]);
const scope=process.env.PHASE_ONE_QA_SCOPE||'all';
assert(['all','requests'].includes(scope),'Known acceptance scope only.');
const assetSnapshot=new Map(),assetHashes={};
for(const relative of Object.keys(config.assets)) {
  const file=path.resolve(ROOT,relative);assert(file.startsWith(ROOT+path.sep));
  const bytes=fs.readFileSync(file);assetSnapshot.set(relative,bytes);assetHashes[relative]=createHash('sha256').update(bytes).digest('hex');
}
const key = randomBytes(32).toString('base64url');
const script = worker.replace(config.tokenSha256, createHash('sha256').update(key).digest('hex'));
assert(!script.includes(key));
const business = JSON.parse(fs.readFileSync(path.join(ROOT, '_data/business.json'), 'utf8'));
const publicPolicy = JSON.parse(fs.readFileSync(path.join(ROOT, '_data/public-content-policy.json'), 'utf8'));
const report = {
  startedAt: new Date().toISOString(), attempt, evidence: EVIDENCE, scope, workerSha256:createHash('sha256').update(worker).digest('hex'), assetSnapshotSha256:createHash('sha256').update(JSON.stringify(assetHashes)).digest('hex'),
  layer: 'Native local compiled protected Worker + real Chromium interactions, synthetic authentication and blocked external transports',
  actualCloudflareOrigin: 'NOT TESTED', providerInboxReceipt: 'NOT TESTED', advertisingPlatformReceipt: 'NOT TESTED',
  physicalAndroidIPhoneAndAssistiveTechnology: 'NOT TESTED', fieldCoreWebVitals: 'NOT TESTED',
  realEnquiries: false, realAdvertisingConversions: false,
  authentication: {}, pages: [], navigation: [], topics: [], contacts: [], pricing: [], onsite: [], gallery: [], terms: [], guides: [], shop: [], accessibility: [], requestLifecycle: [],
  errors: [], missing: [], externalAttempts: [], expectedContactHandoffs: [], outboundWorkerCalls: 0,
};
const pages = [
  {id:'home',route:'/',service:null,restoredSections:restoredHome.sectionIds},
  {id:'custom-tailoring',route:'/services/custom-tailoring/',service:'custom-tailoring',sections:['hero','clothing','latest-designs','fabric-design','order-process','standard-express','pricing','onsite','other-services','our-work','outfit-inspiration']},
  {id:'alterations',route:'/services/alterations/',service:'alterations',sections:['hero','how-it-works','garment-assessment','collection-dropoff','measurements-fittings','standard-express','pricing','combined-arrangements','onsite','other-services','our-work','outfit-inspiration']},
  {id:'garment-care',route:'/services/garment-care/',service:'garment-care',sections:['hero','garment-care-services','how-to-request','collection-dropoff','garment-assessment','standard-express','pricing','combined-arrangements','onsite','other-services','our-work','outfit-inspiration']},
];
let runtime, browser, context, page;
function progress(step){report.progress={step,at:new Date().toISOString(),url:page?.url()};fs.writeFileSync(path.join(EVIDENCE,'partial-results.json'),JSON.stringify(report,null,2)+'\n');console.log('[phase-one] '+step);}
async function decodedPhoto(image,label,{scroll=true}={}){
  progress('photograph '+label);
  if(scroll)await image.scrollIntoViewIfNeeded();
  await page.waitForFunction(n=>!n.hasAttribute('data-image-pending')&&n.complete&&n.naturalWidth>0&&n.currentSrc&&!n.currentSrc.startsWith('data:'),await image.elementHandle(),{timeout:15000});
  await image.evaluate(n=>n.decode());
}

function guard(response) {
  const h = response.headers();
  assert.match(h['x-robots-tag'] || '', /noindex.*noarchive/, 'Protected staging indexing header');
  assert.match(h['cache-control'] || '', /no-store/);
  assert.equal(h['referrer-policy'], 'no-referrer');
  assert.match(h['content-security-policy'] || '', /connect-src 'self'/);
  assert.match(h['content-security-policy'] || '', /form-action 'none'/);
}
async function assets(request) {
  assert(['GET','HEAD'].includes(request.method));
  let relative = decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');
  if (!relative || relative.endsWith('/')) relative += 'index.html';
  assert(Object.hasOwn(config.assets, relative), 'Unlisted source must not reach ASSETS.');
  const file = path.resolve(ROOT, relative);
  assert(file.startsWith(ROOT + path.sep));
  return new Response(request.method === 'HEAD' ? null : assetSnapshot.get(relative), {headers:{'Content-Type':config.assets[relative].type}});
}
async function routeContext(target) {
  await target.route('**/*', async route => {
    const request = route.request(), url = new URL(request.url());
    if (url.origin !== ORIGIN) {
      const item = {origin:url.origin,path:url.pathname};
      if (url.origin === 'https://wa.me' && url.pathname.replace(/\/$/, '') === '/250787411501') {
        report.expectedContactHandoffs.push({...item, preparedText:url.searchParams.get('text') || ''});
      } else report.externalAttempts.push(item);
      return route.abort();
    }
    assert(['GET','HEAD'].includes(request.method()) || request.method() === 'POST' && url.pathname === '/__preview/session', 'No real request submissions are permitted.');
    const response = await runtime.dispatchFetch(request.url(), {
      method:request.method(), headers:await request.allHeaders(),
      ...(request.method() === 'POST' ? {body:request.postDataBuffer()} : {}), redirect:'manual',
    });
    const headers = Object.fromEntries(response.headers);delete headers['transfer-encoding'];delete headers.connection;
    await route.fulfill({status:response.status,headers,body:Buffer.from(await response.arrayBuffer())});
  });
}
async function visit(route) {
  progress('visit '+route);
  const r = await page.goto(ORIGIN + route, {waitUntil:'load'});
  assert.equal(r.status(), 200, route);guard(r);
  await page.waitForFunction(() => document.readyState === 'complete');
  return r;
}
async function noOverflow() {
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'Unintended horizontal page overflow: ' + page.url());
}
async function shot(name, fullPage = false) {
  if(fullPage) {
    // Exercise ordinary scrolling so browser-native lazy photographs are loaded
    // before a complete-layout capture; do not change loading attributes.
    const original=await page.evaluate(()=>({x:scrollX,y:scrollY}));
    const height=await page.evaluate(()=>document.documentElement.scrollHeight);
    for(let y=0;y<height;y+=700){await page.evaluate(y=>scrollTo(0,y),y);await page.waitForTimeout(35);}
    await page.evaluate(position=>scrollTo(position.x,position.y),original);
    await page.locator('main img').evaluateAll(async nodes=>{for(const image of nodes){if(image.complete&&image.naturalWidth)await image.decode();}});
  }
  await page.screenshot({path:path.join(EVIDENCE,name + '.png'), fullPage});
}
async function frameState(frame = page) {
  return frame.evaluate(() => [...document.querySelectorAll('input,select,textarea')]
    .filter(n => n.type !== 'hidden' && n.name !== 'botcheck')
    .map(n => ({id:n.id,name:n.name,value:n.value,checked:n.checked,disabled:n.disabled,valid:n.validity.valid,customError:n.validity.customError,validationMessage:n.validationMessage})));
}
async function waitHistoryClosed(keyName) {
  await page.waitForFunction(k => !history.state?.[k], keyName);
}
async function expectInViewport(locator, label) {
  assert(await locator.isVisible(), label + ' must be visible');
  const b = await locator.boundingBox(), view = page.viewportSize();
  assert(b && b.x >= -1 && b.y >= -1 && b.x + b.width <= view.width + 2 && b.y + b.height <= view.height + 2, label + ' must fit the usable viewport');
  return b;
}
async function headerChecks(width) {
  await visit('/');await noOverflow();
  const nav = page.locator('#home-navigation');
  const menu = page.locator('.home-menu-toggle');
  if (width < 1100) {await menu.click();assert.equal(await menu.getAttribute('aria-expanded'),'true');}
  const services = nav.locator('[data-nav-group="services"] details');
  const guides = nav.locator('[data-nav-group="guides"] details');
  assert.equal(await services.count(),1);assert.equal(await guides.count(),1);
  await services.locator('summary').click();
  assert.deepEqual(await services.locator('a').evaluateAll(nodes => nodes.map(n => ({label:n.textContent.trim(),href:n.getAttribute('href')}))), [
    {label:'Custom Tailoring',href:'/services/custom-tailoring/'},
    {label:'Alterations & Repairs',href:'/services/alterations/'},
    {label:'Garment Care',href:'/services/garment-care/'},
    {label:'On-site Service',href:'/services/mobile-fitting/'},
  ]);
  for (const link of await services.locator('a').all()) {
    const b=await link.boundingBox();assert(b && b.width >= 44 && b.height >= 32, 'Readable Services item');
  }
  await guides.locator('summary').click();
  assert.deepEqual(await guides.locator('a').evaluateAll(nodes => nodes.map(n => n.textContent.trim())), ['Measurement Guide','Fabric Guide','Loyalty Programme','Referral Programme']);
  assert.deepEqual(await guides.locator('a').evaluateAll(nodes => nodes.map(n => n.getAttribute('href'))), ['/measurements/','/guides/fabrics/','/loyalty-program/','/referral-program/']);
  const ordinary = await page.locator('header a,footer a').evaluateAll(nodes => nodes.filter(n => /terms-and-conditions/.test(n.getAttribute('href') || '')).map(n => n.getAttribute('href')));
  assert.deepEqual(ordinary, [], 'Terms is contextual, not ordinary navigation.');
  const names=await nav.locator('a').evaluateAll(nodes=>nodes.map(n=>({href:n.getAttribute('href'),label:n.textContent.trim()})));
  assert(names.some(n=>n.href==='/collections/'&&n.label==='Outfits'));
  assert(names.some(n=>n.href==='/privacy-policy/'));
  assert(names.some(n=>n.href==='/refund-policy/'));
  if(width<1100) {await page.keyboard.press('Escape');await page.keyboard.press('Escape');assert.equal(await menu.getAttribute('aria-expanded'),'false');}
  else {
    const mainLinks=await nav.locator(':scope>ul>li').evaluateAll(nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height}}));
    assert(mainLinks.every(b=>b.x>=0&&b.x+b.w<=width+1), 'Desktop navigation must not clip.');
  }
  report.navigation.push({width,services:4,guides:4,ordinaryTerms:0,OutfitsRoutePreserved:true,status:'PASS'});
}
async function pageChecks(item,width) {
  await visit(item.route);await noOverflow();
  assert.equal(await page.locator('main h1').count(),1,item.id+' one main heading');
  const canonical=await page.locator('link[rel=canonical]').getAttribute('href');
  assert.equal(canonical,'https://mrsewingfashion.com'+item.route);
  const sections=item.id==='home'?await page.locator('main section').evaluateAll(nodes=>nodes.filter(n=>!n.parentElement.closest('main section')&&!n.closest('dialog')).map(n=>n.id||n.dataset.phaseSection)):await page.locator('main [data-phase-section]').evaluateAll(nodes=>nodes.map(n=>n.dataset.phaseSection));
  if(item.restoredSections)assert.deepEqual(sections,item.restoredSections,'Restored original Main sequence');
  if(item.sections)assert.deepEqual(sections,item.sections,item.id+' approved section sequence');
  assert.equal(sections.length,new Set(sections).size,'No repeated phase section IDs');
  const hero=page.locator('[data-phase-section="hero"]');
  assert.equal(await hero.locator('img').count(),1);
  await decodedPhoto(hero.locator('img'),item.id+' hero',{scroll:false});
  assert.notEqual(await hero.locator('img').getAttribute('loading'),'lazy');
  assert.equal(await hero.locator('img').getAttribute('fetchpriority'),'high','Visible hero retains high fetch priority');
  assert.equal(await hero.locator('img').getAttribute('data-image-scheduled'),null,'Visible hero is never deferred');
  if(item.id==='home')await restoredHome.structure(page);
  else assert(await hero.getByRole('link',{name:'Request a Quotation',exact:true}).count()>=1);
  if(item.id==='custom-tailoring')assert.equal((await page.locator('main h1').innerText()).trim(),'Tailored to Your Style');
  if(item.id==='custom-tailoring') {
    assert.deepEqual(await page.locator('[data-clothing-card]').evaluateAll(nodes=>nodes.map(n=>n.dataset.clothingCard)),['mensuits','womensuits','shirts','complete-outfits']);
    for (const link of await page.locator('[data-clothing-card]').all()) {
      const href=await link.getAttribute('href');assert(href&&href.startsWith('/'));
      assert.notEqual(href,'#');
    }
  }
  if(item.service) {
    const footer=page.locator('footer[data-service-minimal-footer]');assert.equal(await footer.count(),1);
    assert.equal(await footer.locator('.footer-col,ul,.footer-services,.footer-info').count(),0,'Minimal footer has no large directories');
    assert(await footer.locator('a').count()>=1,'Social links remain');
    assert((await footer.innerText()).includes('2026'));
    const others=await page.locator('[data-phase-section="other-services"] [data-service-card]').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceCard));
    assert.deepEqual(others.filter(id=>id!==item.service).sort(),['custom-tailoring','alterations','garment-care','mobile-fitting'].filter(id=>id!==item.service).sort());
  }
  const first=page.locator('[data-phase-gallery-track] [data-design-id]').first();
  if(await first.count()) {
    const firstImage=first.locator('img');
    const before=await firstImage.evaluate(n=>({top:n.getBoundingClientRect().top,loading:n.loading,pending:n.hasAttribute('data-image-pending'),deferred:n.getAttribute('data-image-src'),src:n.getAttribute('src'),viewport:innerHeight}));
    if(before.top>before.viewport+120){assert.equal(before.loading,'lazy','Below-fold first gallery photo retains native lazy loading');assert(before.pending&&before.deferred&&!before.deferred.startsWith('data:')&&before.src.startsWith('data:'),'Below-fold photo retains its real deferred source before entry');}
    await decodedPhoto(firstImage,item.id+' first gallery');
    report.gallery.push({page:item.id,width,firstPhotoBeforeEntry:before,firstPhotoDecodedAfterActualScroll:true,status:'PASS'});
  }
  const images=await page.locator('main img').evaluateAll(nodes=>nodes.map(n=>({src:n.getAttribute('src'),alt:n.getAttribute('alt'),width:n.getAttribute('width'),height:n.getAttribute('height')})));
  assert(images.every(i=>i.alt!==null&&i.width&&i.height),'Explicit alt and reserved image dimensions');
  if([390,1440].includes(width))await shot(item.id+'-layout-'+width,true);
  report.pages.push({id:item.id,route:item.route,width,sections,canonical,images:images.length,status:'PASS'});
}
async function pricingAndOnsite(item,width) {
  if(!item.service)return;
  const price=page.locator('[data-phase-section="pricing"] details[data-service-pricing]');assert.equal(await price.count(),1);
  assert.equal(await price.evaluate(n=>n.open),false);
  await price.locator('summary').click();assert(await price.evaluate(n=>n.open));
  const pricingText=await price.innerText();assert(pricingText.includes('Request a Quotation'));
  if(publicPolicy.servicePricesVisible===false)assert(!/[\d,]+\s*RWF\b/.test(pricingText),'Current service-rate publication hold remains');
  const onsite=page.locator('details[data-service-onsite]');assert.equal(await onsite.count(),1);
  await onsite.locator(':scope>summary').click();assert(await onsite.evaluate(n=>n.open));
  for(const details of await onsite.locator('details').all())if(!await details.evaluate(n=>n.open))await details.locator(':scope>summary').click();
  await noOverflow();
  assert(await onsite.locator('.mr-onsite-information p,.p2-rate-table').evaluateAll(nodes=>nodes.every(n=>{const r=n.getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1;})),'Expanded On-site paragraphs and table scroller stay inside the viewport; only the table itself may scroll horizontally');
  const expandedBounds=await onsite.evaluate(n=>{const grid=n.closest('.mr-onsite-component'),item=grid.querySelector(':scope>div'),table=n.querySelector('.p2-rate-table');const bounds=x=>{const r=x.getBoundingClientRect();return{left:r.left,width:r.width,right:r.right,clientWidth:x.clientWidth,scrollWidth:x.scrollWidth,minWidth:getComputedStyle(x).minWidth,overflowX:getComputedStyle(x).overflowX};};return{viewport:innerWidth,documentScrollWidth:document.documentElement.scrollWidth,grid:bounds(grid),gridItem:bounds(item),tableScroller:bounds(table)};});
  const onsiteText=await onsite.innerText();
  assert.match(onsiteText,/independently or in connection/i);
  assert.match(onsiteText,/All seven activities/i);
  for(const activity of ['Measurement taking','Fabric sample collection','Fabric guidance and selection','Garment design consultation','Fitting and garment assessment','Corporate uniform consultation','Garment order assessment'])assert(onsiteText.includes(activity),activity);
  assert.match(onsiteText,/without an activity or personnel surcharge/i);
  assert.match(onsiteText,/10:00–16:00.*Africa\/Kigali/);
  assert.match(onsiteText,/100% of the agreed appointment fee before attendance or dispatch/i);
  assert.match(onsiteText,/Unknown tax.*not treated as zero/i);
  assert.match(onsiteText,/payment claim or screenshot does not establish eligibility/i);
  const rows=await onsite.locator('table tbody tr').evaluateAll(nodes=>nodes.map(n=>n.textContent.replace(/\s+/g,' ').trim()));
  assert.equal(rows.length,6,'All twelve approved regional/duration base fees remain available');
  for(let i=0;i<6;i++){assert(rows[i].includes((100000+i*10000).toLocaleString('en-US')+' RWF'));assert(rows[i].includes((150000+i*10000).toLocaleString('en-US')+' RWF'));}
  if([390,1440].includes(width)) {
    await price.scrollIntoViewIfNeeded();await shot(item.id+'-pricing-'+width);
    await onsite.scrollIntoViewIfNeeded();await shot(item.id+'-onsite-'+width);
  }
  await price.locator('summary').click();await onsite.locator(':scope>summary').click();
  report.pricing.push({service:item.service,width,expanded:true,publicRateVisibility:publicPolicy.servicePricesVisible,quotationFallback:true,status:'PASS'});
  report.onsite.push({service:item.service,width,independentAndLinked:true,sevenActivities:true,twelveBaseFees:true,paymentAndEligibilityAwaitVerification:true,expandedContentWithinViewport:true,expandedBounds,status:'PASS'});
}
async function infoAndContactChecks(item,width) {
  await visit(item.route);
  const assistance=page.locator('[data-service-information-open]'),dialog=page.locator('#mrServiceInformation');
  assert.equal(await assistance.count(),1);
  const outer=page.locator('.mr-service-contact-bar[data-service-contact-bar]');assert.equal(await outer.count(),1);
  const actions=await outer.locator('a').evaluateAll(nodes=>nodes.map(n=>({action:n.dataset.serviceContact,label:n.textContent.trim(),href:n.getAttribute('href')})));
  assert.deepEqual(actions.map(n=>n.action),['call','whatsapp','quote']);assert.deepEqual(actions.map(n=>n.label),['Call Us','WhatsApp','Request Quote']);
  assert.equal(actions[0].href,'tel:'+business.telephone);
  const whatsapp=new URL(actions[1].href,ORIGIN);assert.equal(whatsapp.pathname,'/whatsapp/');assert(whatsapp.searchParams.get('text'));
  const quoteExpected=item.service==='custom-tailoring'?'/services/custom-tailoring/special-order/':'/request/'+item.service+'/';assert.equal(actions[2].href,quoteExpected);
  for(const position of ['top','middle','bottom']) {
    await page.evaluate(position=>scrollTo(0,position==='top'?0:position==='middle'?(document.documentElement.scrollHeight-innerHeight)/2:document.documentElement.scrollHeight),position);
    await page.waitForTimeout(40);await expectInViewport(outer,item.service+' '+position+' contact bar');await expectInViewport(assistance,item.service+' '+position+' information control');
  }
  if(item.service==='custom-tailoring'&&width===390) {
    // Isolated obstruction fixture uses the existing controller's real DOM
    // detection. It does not change cookie choices or invoke vendor tracking.
    // Open essential information first; compact fixed controls yield while a cookie banner is present.
    await assistance.click();await dialog.waitFor({state:'visible'});
    await page.evaluate(()=>{const banner=document.createElement('section');banner.className='mr-tracking-consent';banner.id='phaseOneQaConsent';banner.textContent='Synthetic consent obstruction check';const button=document.createElement('button');button.type='button';button.textContent='Synthetic choice';button.onclick=()=>banner.dataset.sameHandler='retained';banner.append(button);document.body.append(banner);});
    await page.waitForFunction(()=>document.body.classList.contains('mr-service-consent-visible'));
    assert.equal(await outer.isVisible(),false,'Floating contacts do not cover cookie choices.');
    assert.equal(await dialog.locator('#phaseOneQaConsent').count(),1,'Existing cookie UI is moved into the top layer, not duplicated.');
    assert.equal(await page.locator('#phaseOneQaConsent').count(),1);
    await dialog.locator('#phaseOneQaConsent button').click();
    assert.equal(await dialog.locator('#phaseOneQaConsent').getAttribute('data-same-handler'),'retained');
    await dialog.locator('[data-service-info-close]').click();await dialog.waitFor({state:'hidden'});await waitHistoryClosed('mrServiceInformation');
    assert.equal(await page.locator('body>#phaseOneQaConsent').count(),1,'Original cookie UI is restored after closing assistance.');
    await page.locator('#phaseOneQaConsent').evaluate(node=>node.remove());
    await page.waitForFunction(()=>!document.body.classList.contains('mr-service-consent-visible'));
    await page.evaluate(()=>{const input=document.createElement('input');input.id='phaseOneQaInput';input.setAttribute('aria-label','Synthetic focus obstruction');document.body.append(input);input.focus();});
    await page.waitForFunction(()=>document.body.classList.contains('mr-service-input-active'));
    assert.equal(await outer.isVisible(),false,'Contacts yield while a mobile text input is active.');
    await page.locator('#phaseOneQaInput').evaluate(node=>node.remove());
    await page.waitForFunction(()=>!document.body.classList.contains('mr-service-input-active'));
    assert.equal(await outer.isVisible(),true);
    report.contacts.push({service:item.service,width,check:'Synthetic cookie and keyboard obstruction fixtures over real controller/CSS',cookieUiSingleInstanceAndHandlersRetained:true,keyboardFocusYieldsBar:true,physicalKeyboard:'NOT TESTED',status:'PASS'});
  }
  const position=await page.evaluate(()=>({x:scrollX,y:scrollY})),url=page.url();
  await assistance.click();await dialog.waitFor({state:'visible'});
  assert.equal(page.url(),url,'Opening information does not navigate.');
  assert.equal(await dialog.locator('[data-service-panel-contact] a').count(),3,'Contact actions remain inside information overlay');
  const keys=await dialog.locator('[data-service-info-home] a[data-service-topic]').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceTopic));
  for(const expected of ['payments','benefits','delivery','onsite','measurements','policies','faq','support'])assert(keys.includes(expected),'Required info topic '+expected);
  if(item.service==='custom-tailoring')assert(keys.includes('fabric'));
  for(const topic of keys) {
    await dialog.locator('[data-service-info-home] a[data-service-topic="'+topic+'"]').click();
    await page.waitForFunction(()=>document.querySelector('[data-service-info-article]')?.textContent.trim().length>30&&document.querySelector('[data-service-info-status]')?.hidden===true);
    const article=dialog.locator('[data-service-info-article]');
    assert.equal(page.url(),url,topic+' stays in original service page');
    assert.equal(await article.locator('script,iframe,.homepage-header,#site-header,footer,#site-footer,form').count(),0,'Information contains no second website chrome/scripts/forms');
    assert((await article.innerText()).length>80,topic+' full information, not only heading');
    if(topic==='payments') {const t=await article.innerText();assert(t.includes('70%')&&t.includes('30%'));assert.match(t,/three calendar days/i);assert.match(t,/Express/);}
    const dimensions=await dialog.locator('[data-service-info-content]').evaluate(n=>({height:n.clientHeight,scroll:n.scrollHeight,overflow:getComputedStyle(n).overflowY}));
    assert(dimensions.height>100);assert(/auto|scroll/.test(dimensions.overflow),'Internal scrolling region');
    if([390,1440].includes(width)&&['payments','fabric','policies'].includes(topic))await shot(item.id+'-information-'+topic+'-'+width);
    report.topics.push({service:item.service,width,topic,insideSamePanel:true,fullInformation:true,secondWebsiteChrome:false,status:'PASS'});
    await dialog.locator('[data-service-info-back]').click();await dialog.locator('[data-service-info-home]').waitFor({state:'visible'});
  }
  await dialog.locator('[data-service-info-close]').click();await dialog.waitFor({state:'hidden'});
  await page.waitForFunction(p=>Math.abs(scrollY-p.y)<4,position);assert.equal(page.url(),url);
  await page.waitForFunction(()=>document.activeElement?.matches('[data-service-information-open]'));
  await assistance.focus();await page.keyboard.press('Enter');await dialog.waitFor({state:'visible'});await page.keyboard.press('Escape');await dialog.waitFor({state:'hidden'});
  await assistance.click();await dialog.waitFor({state:'visible'});await page.evaluate(()=>history.back());await dialog.waitFor({state:'hidden'});
  assert.equal(page.url(),url);
  report.contacts.push({service:item.service,width,topMiddleBottom:true,correctCallWhatsappQuote:true,insidePanel:true,panelEscapeAndBack:true,positionAndFocusRestored:true,status:'PASS'});
}
async function galleryChecks(width) {
  await visit('/');await restoredHome.structure(page);await restoredHome.motion(page,true);
  const rows=await page.locator('#suit-collections [data-moving-gallery]').evaluateAll(nodes=>nodes.map(n=>({title:n.dataset.galleryTitle,ids:[...n.querySelectorAll('.moving-gallery-card:not([aria-hidden="true"])')].map(c=>c.dataset.reference)})));
  report.gallery.push({width,rows,originalMainGalleries:2,reducedMotionStatic:true,keyboardEscapePausesBoth:true,sourceOrderPreserved:true,status:'PASS'});
}
async function guideFaqAndPreservedCatalogues(width) {
  await visit('/guides/fabrics/');await noOverflow();
  const evaluation=page.locator('[data-fabric-evaluation]');assert.equal(await evaluation.count(),1);
  assert.match(await evaluation.innerText(),/not confirmed stock|not.*stock/i);
  assert.equal(await evaluation.locator('details[id^="fabric-evaluation-"]').count(),48,'All reviewed fibre/construction/pattern examples are visible as evaluation records.');
  assert.equal(await evaluation.locator('.fabric-classification-photos img').count(),2);
  const fabricText=await page.locator('main').innerText();
  assert(fabricText.includes('Elegra Fabrics'));assert(fabricText.includes('Patterned & Special Fabrics'));
  if([390,1440].includes(width))await shot('fabric-evaluation-'+width,true);
  await visit('/faq/');await noOverflow();
  const faq=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/customer-faqs.json'),'utf8'));
  const topics=faq.topics.filter(topic=>topic.published!==false);
  assert.equal(await page.locator('.faq-card').count(),topics.length);
  assert.equal(topics.length,21);assert.equal(Object.keys(faq.questions).length,156);
  for(const id of ['onsite-package','onsite-payment'])assert(topics.find(topic=>topic.slug==='mobile-fitting').questions.includes(id),'Approved Phase Two On-site FAQ '+id);
  await page.locator('#faq-query').fill('Elegra');
  await page.waitForFunction(()=>document.querySelectorAll('#faq-result-list li').length>0);
  assert.match(await page.locator('#faq-result-list').innerText(),/Elegra/i);
  if([390,1440].includes(width))await shot('faq-search-'+width);
  const fabricTopic=topics.find(topic=>topic.slug==='fabrics-elegra');assert(fabricTopic);
  await visit('/faq/'+fabricTopic.slug+'/');
  const question=page.locator('details.faq-question').first();await question.locator('summary').click();
  assert.equal(await question.evaluate(node=>node.open),true);assert((await question.innerText()).includes('Elegra'));
  report.guides.push({width,reviewFabricExamples:48,illustrations:2,confirmedStock:false,faqTopics:21,faqQuestions:156,searchAndDisclosure:true,status:'PASS'});
  await visit('/mensuits/');
  const men=await page.locator('.p2-design-grid>.p2-design-card').evaluateAll(nodes=>nodes.map(node=>node.dataset.designId));
  assert.deepEqual(men,publicationExpected.men,'Men’s catalogue follows the canonical newest-first eligible category');for(const id of ['MS-117','MS-029','MS-030','MS-177'])assert(men.includes(id),'Preserved approved men’s design '+id);assert.equal(men.length,new Set(men).size);assert(await page.locator('[data-quotation-filter]').count()>0);
  await visit('/womensuits/');
  assert.deepEqual(await page.locator('.p2-design-grid>.p2-design-card').evaluateAll(nodes=>nodes.slice(0,3).map(node=>node.dataset.designId)),['MS-174','MS-175','MS-176']);
  await visit('/shop/');await noOverflow();
  assert.equal(await page.locator('#shopGrid [data-product-card]').count(),publicationExpected.legacyShopCount+referenceIds.length);
  const references=page.locator('#shopGrid [data-reference-design-id]');
  assert.deepEqual(await references.evaluateAll(nodes=>nodes.map(node=>node.dataset.referenceDesignId)),referenceIds);
  for(const card of await references.all())assert.equal((await card.locator('[data-reference-availability]').innerText()).trim(),'Available on Backorder');
  assert.equal(await page.locator('[data-commerce-form],#productSelection,a[href="/shop/cart/"]').count(),0);
  if([390,1440].includes(width))await shot('protected-shop-'+width);
  const designs=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/collection-designs.json'),'utf8')).designs;
  for(const id of referenceIds) {
    const record=designs.find(row=>row.id===id),href='/shop/'+record.slug+'/';await visit(href);
    assert.equal((await page.locator('main h1').innerText()).trim(),record.name);
    assert.equal((await page.locator('.product-detail-description').innerText()).trim(),record.description);
    assert.equal((await page.locator('.product-summary [data-reference-availability]').innerText()).trim(),'Available on Backorder');
    assert.equal(await page.locator('[data-reference-design-link]').getAttribute('href'),'/collections/designs/'+record.slug+'/');
    const configure=page.locator('[data-quotation-design="'+id+'"]');
    assert.equal(await configure.count(),1,'Approved made-to-order reference uses the shared configurator');
    assert.equal((await configure.innerText()).trim(),'Request This Design');
    assert.equal(await page.locator('[data-shop-whatsapp-form][data-enquiry-kind="tailoring-reference"]').count(),0,'The replaced reference-only form is not a second quotation engine');
    assert.equal(await page.locator('#productSelection,[data-commerce-form]').count(),0);
  }
  report.shop.push({width,approvedReferences:referenceIds,availability:'Available on Backorder',exactDescriptions:true,actualStockOrCheckout:false,menStableUnknownOrder:men,status:'PASS'});
}

async function termsAbovePanel() {
  await page.setViewportSize({width:390,height:900});await visit('/services/custom-tailoring/');
  await page.locator('[data-service-information-open]').click();const panel=page.locator('#mrServiceInformation');await panel.waitFor({state:'visible'});
  await panel.locator('[data-service-info-home] a[data-service-topic="policies"]').click();
  const terms=panel.locator('[data-service-info-article] a[href="/terms-and-conditions/current/"]');await terms.first().waitFor();
  const before=page.url();await terms.first().click();await page.locator('#mrTermsReader[open]').waitFor();
  await page.waitForFunction(()=>!document.querySelector('#mrTermsReaderFrame')?.hasAttribute('aria-busy'));
  assert.equal(await panel.evaluate(n=>n.open),true,'Information stays open beneath Terms');
  assert.equal(page.url(),before);
  const current=page.frameLocator('#mrTermsReaderFrame');assert.equal(await current.locator('#termsPdfDialog').count(),0,'Review-only PDF is not the accepted agreement.');
  assert((await current.locator('main').innerText()).includes('Identity and scope'));
  const bar=page.locator('.mr-service-contact-bar');assert(!(await bar.isVisible()),'Permanent service contacts must not cover full-screen Terms.');
  await page.locator('#mrTermsReader button[aria-label="Close Terms & Conditions"]').click();await page.locator('#mrTermsReader[open]').waitFor({state:'hidden'});
  assert.equal(await panel.evaluate(n=>n.open),true);await panel.locator('[data-service-info-close]').click();await panel.waitFor({state:'hidden'});
  report.terms.push({check:'Contextual current Terms above service panel',sameService:true,panelRetained:true,contactDoesNotObscure:true,reviewPdfNotActivated:true,status:'PASS'});
}
async function quoteActionProgress() {
  for(const item of pages.filter(p=>p.service)) {
    await visit(item.route);
    const quote=page.locator('.mr-service-contact-bar [data-service-contact="quote"]');
    const expected=item.service==='custom-tailoring'?'/services/custom-tailoring/special-order/':'/request/'+item.service+'/';
    assert.equal(await quote.getAttribute('href'),expected,'Existing intake compatibility URL remains recoverable');
    const original=page.url();await quote.click();
    const shared=page.locator('#mrUniversalQuotation[open]');await shared.waitFor();
    assert.equal(page.url(),original,'The approved shared quotation stays on the service page');
    assert.equal(await page.locator('#mrCustomerFormPopup[open],.tailoring-request-dialog[open]').count(),0,'One quotation action opens one shared drawer');
    assert(!(await page.locator('.mr-service-contact-bar').isVisible()),'Permanent service contacts yield to the shared quotation');
    await shared.getByRole('button',{name:'Close quotation',exact:true}).click();await shared.waitFor({state:'hidden'});
    await page.waitForFunction(()=>!history.state?.mrQuotation);
    // The former contact action now opens the shared Phase Two configurator.
    // Exercise the retained intake through its genuine existing URL, without
    // fabricating controls or changing the new customer interaction.
    await visit(expected);await page.locator('#customerRequestForm').waitFor();
    const candidate=page.locator('textarea:not([disabled]),input[type="text"]:not([disabled])').filter({visible:true}).first();
    if(await candidate.count())await candidate.fill('Synthetic compatibility request progress');
    const consent=page.locator('#requestConsent');assert.equal(await consent.isChecked(),false);
    const old=await frameState(page),identity=randomBytes(5).toString('hex');await page.evaluate(v=>window.__phaseOneQaIdentity=v,identity);
    const termsLink=page.locator('a[href^="/terms-and-conditions/current/"]').filter({visible:true}).last();
    assert(await termsLink.count(),'Existing request retains contextual effective Terms');
    await termsLink.scrollIntoViewIfNeeded();await termsLink.click();
    await page.locator('#mrTermsReader[open][data-document-kind="current"]').waitFor();
    await page.waitForFunction(()=>!document.querySelector('#mrTermsReaderFrame')?.hasAttribute('aria-busy'));
    assert.equal(await page.locator('#mrTermsReader[data-document-kind="error"]').count(),0);
    assert.equal(await page.frameLocator('#mrTermsReaderFrame').locator('#termsPdfDialog').count(),0,'Review PDF never substitutes for the effective agreement');
    assert.equal(await consent.isChecked(),false,'Opening Terms does not accept the request');
    const closeMethod=item.service==='custom-tailoring'?'button':item.service==='alterations'?'escape':'back';
    if(closeMethod==='escape')await page.frameLocator('#mrTermsReaderFrame').locator('body').press('Escape');
    else if(closeMethod==='back')await page.evaluate(()=>history.back());
    else await page.locator('#mrTermsReader button[aria-label="Close Terms & Conditions"]').click();
    await page.locator('#mrTermsReader[open]').waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrTermsReader);
    assert.deepEqual(await frameState(page),old,'Terms close preserves values, explicit choices and validation');
    assert.equal(await page.evaluate(()=>window.__phaseOneQaIdentity),identity,'Terms never reloads the live compatibility request');
    assert(await page.evaluate(()=>document.activeElement?.tagName==='A'&&/terms-and-conditions/.test(document.activeElement.href)),'Focus returns to the request Terms action');
    report.terms.push({service:item.service,check:'Real existing compatibility intake preserves live values, validity, focus and unchecked consent through contextual Terms',closeMethod,effectiveFallback:'preserved-current-HTML',reviewPdfNotActivated:true,status:'PASS'});
    report.requestLifecycle.push({service:item.service,quoteHref:expected,newSharedDrawerSamePage:true,singleActiveQuotation:true,compatibilityIntakeRoute:expected,liveTermsPreserved:true,status:'PASS'});
  }
}

async function axeScope(selector,label) {
  const source=process.env.AXE_SCRIPT||'/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
  if(!fs.existsSync(source)){report.accessibility.push({scope:selector,label,status:'NOT TESTED',reason:'axe library unavailable'});return;}
  await page.addScriptTag({path:source});
  const violations=await page.evaluate(async selector=>(await window.axe.run(selector,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)})),selector);
  report.accessibility.push({scope:selector,label,violations,status:violations.length?'FAIL':'PASS'});
}
(async()=>{
  fs.mkdirSync(EVIDENCE,{recursive:true});
  try {
    progress('initialize protected Worker');
    runtime=new Miniflare(convertV4MiniflareOptions({modules:true,script,compatibilityDate:'2026-11-01',host:'127.0.0.1',port:0,serviceBindings:{ASSETS:assets},outboundService:async()=>{report.outboundWorkerCalls++;return new Response('External transport denied',{status:503});}}));await runtime.ready;
    progress('launch Chromium');
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||'/usr/bin/chromium',args:['--no-sandbox']});
    context=await browser.newContext({viewport:{width:390,height:900},hasTouch:true,reducedMotion:'reduce',timezoneId:'Africa/Kigali'});await routeContext(context);page=await context.newPage();
    page.on('pageerror',error=>report.errors.push({url:page.url(),message:error.message}));
    page.on('response',r=>{const u=new URL(r.url());if(u.origin===ORIGIN&&r.status()>=400&&!['/','/__preview/session','/rebuild-review/'].includes(u.pathname))report.missing.push({path:u.pathname,status:r.status()});});
    const anonymous=await runtime.dispatchFetch(ORIGIN+'/services/custom-tailoring/');assert.equal(anonymous.status,401);
    try {await page.goto(ORIGIN+'/rebuild-review/#review='+key,{waitUntil:'domcontentloaded'});}catch(error){if(!/ERR_ABORTED/.test(error.message))throw error;}
    await page.waitForURL(u=>u.pathname==='/'&&!u.hash);await page.locator('main h1').waitFor();
    const cookie=(await context.cookies(ORIGIN)).find(c=>c.name==='__Host-ms-preview');assert(cookie?.secure&&cookie.httpOnly&&cookie.sameSite==='Strict');
    report.authentication={anonymous:401,syntheticSession:true,keyRemoved:true,secureHttpOnlyStrictCookie:true,status:'PASS'};
    if(scope==='all') {
    for(const width of [320,390,768,1440]) {
      await page.setViewportSize({width,height:900});await headerChecks(width);
      for(const item of pages) {progress('page '+item.id+' width '+width);await pageChecks(item,width);if(item.service){await pricingAndOnsite(item,width);if([390,1440].includes(width))await infoAndContactChecks(item,width);}}
      if([390,1440].includes(width))await galleryChecks(width);
      if([390,1440].includes(width))for(const item of pages){await visit(item.route);await axeScope('main',item.id+' '+width);}
    }
    for(const width of [1100,1200]){await page.setViewportSize({width,height:900});await headerChecks(width);}
    for(const width of [390,1440]){await page.setViewportSize({width,height:900});await guideFaqAndPreservedCatalogues(width);}
    } else {
      // Reproduce the valid browsing context preceding a custom request, not
      // a fabricated customer record or hidden persisted personal information.
      await visit('/womensuits/');await visit('/shop/');
    }
    progress('contextual Terms and compatibility request lifecycle');await termsAbovePanel();await quoteActionProgress();
    assert.deepEqual(report.accessibility.filter(row=>row.status==='FAIL'),[],'All scoped automated accessibility checks must pass.');
    assert.equal(report.outboundWorkerCalls,0);assert.deepEqual(report.errors,[]);assert.deepEqual(report.missing,[]);
    assert(!report.externalAttempts.some(r=>/google|facebook|doubleclick|web3forms|googletagmanager|analytics/.test(r.origin)),'No advertising/provider vendor transport attempted.');
    report.status='PASS';
  } catch(error) {report.status='FAIL';report.failure={message:error.message,stack:error.stack};console.error(error);process.exitCode=1;}
  finally {
    report.finishedAt=new Date().toISOString();fs.writeFileSync(path.join(EVIDENCE,'results.json'),JSON.stringify(report,null,2)+'\n');fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');
    if(browser)await browser.close();if(runtime)await runtime.dispose();
  }
  console.log(JSON.stringify({status:report.status,evidence:EVIDENCE,pages:report.pages.length,navigation:report.navigation.length,topics:report.topics.length,contacts:report.contacts.length,pricing:report.pricing.length,onsite:report.onsite.length,terms:report.terms.length,guides:report.guides.length,shop:report.shop.length,accessibility:report.accessibility.length,errors:report.errors.length,missing:report.missing.length,externalRealTransports:report.outboundWorkerCalls}));
})();
