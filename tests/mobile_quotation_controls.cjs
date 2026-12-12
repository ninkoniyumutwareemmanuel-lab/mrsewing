/* Existing page markup + current source templates in isolated Chromium.
 * All requests are intercepted; no build, real enquiries or external transport.
 */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
function dependency(names) {
  for (const name of names.filter(Boolean)) {try {return require(name);} catch (error) {if (error.code !== 'MODULE_NOT_FOUND') throw error;}}
  throw Error('An established Chromium QA dependency is unavailable.');
}
const {chromium} = dependency([process.env.PLAYWRIGHT_MODULE, 'playwright', 'playwright-core', '/workspace/tools/phase1/node_modules/playwright-core']);
const ROOT = path.resolve(__dirname, '..');
const OUT = path.resolve(process.env.REVIEW_ARTIFACTS || '/workspace/mrsewing-rebuild-records/phase-two-corrections-2026-12-04/resume-2026-12-10/mobile-controls');
const ORIGIN = 'https://mobile-controls-qa.mrsewing-staging.pages.dev';
const ROUTE = '/clothing/womens-shirts-blouses/';
const report = {layer:'Existing generated markup with source template overrides; Chromium; every request intercepted',actualHostedOrigin:'NOT TESTED',physicalDevices:'NOT TESTED',cases:[],screenshots:[],pageErrors:[],externalRequests:[],nonGetRequests:[]};
const sources = {'/assets/quotation-bootstrap.js':'_templates/quotation-bootstrap.js','/assets/universal-quotation.js':'_templates/universal-quotation.js','/assets/universal-quotation.css':'_templates/universal-quotation.css','/assets/universal-quotation-engine.mjs':'scripts/edge/universal-quotation-engine.mjs','/assets/service-experience.js':'_templates/service-experience.js'};
let browser, context, page, requests = [];
const launcher = () => page.locator('.mr-quotation-launcher');
const bar = () => page.locator('.mr-service-contact-bar[data-service-contact-bar]');
const quotation = () => page.locator('#mrUniversalQuotation');
const intersects = (a,b) => a.x < b.x+b.width && a.x+a.width > b.x && a.y < b.y+b.height && a.y+a.height > b.y;
async function screenshot(name) {const file=path.join(OUT,name+'.png');await page.screenshot({path:file});report.screenshots.push(file);}
async function check(name,work) {const result=await work();report.cases.push({name,status:'PASS',...result});console.log('PASS '+name);}
async function setup(baseline=false) {
  requests=[];
  context=await browser.newContext({viewport:{width:390,height:900},reducedMotion:'reduce',timezoneId:'Africa/Kigali',serviceWorkers:'block'});
  await context.route('**/*',async route=>{
    const request=route.request(), url=new URL(request.url());
    requests.push(url.pathname);
    if(url.origin!==ORIGIN) {report.externalRequests.push(url.origin+url.pathname);return route.abort('blockedbyclient');}
    if(request.method()!=='GET') {report.nonGetRequests.push(url.pathname);return route.abort('blockedbyclient');}
    if(url.pathname==='/no-contact-fixture/')return route.fulfill({contentType:'text/html',body:'<!doctype html><html lang="en"><head><title>No contact bar fixture</title><link rel="stylesheet" href="/assets/quotation-shell.css"></head><body data-universal-quotation><main><h1>No contact bar fixture</h1></main><script type="module" src="/assets/quotation-bootstrap.js"></script></body></html>'});
    if(baseline && ['/assets/quotation-bootstrap.js','/assets/quotation-shell.css'].includes(url.pathname))return route.fulfill({path:path.join(process.env.MOBILE_CONTROLS_BASELINE_DIR,path.basename(url.pathname))});
    if(!baseline && url.pathname==='/assets/quotation-shell.css')return route.fulfill({contentType:'text/css',body:fs.readFileSync(path.join(ROOT,'_templates/quotation-shell.css'),'utf8')+'\n'+fs.readFileSync(path.join(ROOT,'_templates/quotation-integration.css'),'utf8')});
    if(!baseline && sources[url.pathname])return route.fulfill({path:path.join(ROOT,sources[url.pathname])});
    let file=path.resolve(ROOT,decodeURIComponent(url.pathname).slice(1));
    if(!file.startsWith(ROOT+path.sep))return route.abort('blockedbyclient');
    if(fs.existsSync(file)&&fs.statSync(file).isDirectory())file=path.join(file,'index.html');
    if(fs.existsSync(file)&&fs.statSync(file).isFile()) {
      if(!baseline && url.pathname==='/services/custom-tailoring/')return route.fulfill({contentType:'text/html',body:fs.readFileSync(file,'utf8').replace('</head>','<style>'+fs.readFileSync(path.join(ROOT,'_templates/custom-tailoring-landing.css'),'utf8')+'</style></head>')});
      return route.fulfill({path:file});
    }
    return route.fulfill({status:404,body:'Unavailable isolated asset'});
  });
  page=await context.newPage();page.on('pageerror',error=>report.pageErrors.push(error.message));
  await page.goto(ORIGIN+ROUTE);await launcher().waitFor();
}
async function dockingGeometry(width) {
  await page.setViewportSize({width,height:900});
  await page.waitForFunction(()=>document.querySelector('.mr-service-contact-bar')?.hasAttribute('data-quotation-docked'));
  assert.equal(await launcher().count(),1);
  assert.equal(await bar().locator('a[data-service-contact]').count(),3);
  assert.equal(await bar().locator('button.mr-quotation-launcher').count(),1);
  const bounds=await bar().boundingBox(), button=await launcher().boundingBox();
  assert(button.x>=bounds.x && button.x+button.width<=bounds.x+bounds.width+1);
  assert(button.y>=bounds.y && button.y+button.height<=bounds.y+bounds.height+1);
  assert(bounds.height<=await page.evaluate(()=>parseFloat(getComputedStyle(document.body).paddingBottom)),'Contact bar must fit the reserved bottom clearance: '+JSON.stringify(bounds));
  for(const target of await bar().locator('a,button').all()) {const box=await target.boundingBox();assert(box.width>=44 && box.height>=44,JSON.stringify(box));}
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  return {width,bar:bounds,launcher:button};
}
(async()=>{
  fs.mkdirSync(OUT,{recursive:true});
  const executablePath=process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined);
  browser=await chromium.launch({...(executablePath?{executablePath}:{}),args:['--no-sandbox']});
  if(process.env.MOBILE_CONTROLS_BASELINE_DIR) {
    await setup(true);await screenshot('before-womens-shirts-blouses-390');
    const button=await launcher().boundingBox(), actions=await page.locator('.p2-hero-actions').boundingBox();
    report.before={launcher:button,heroActions:actions,overlap:intersects(button,actions)};
    await context.close();
  }
  await setup();
  await check('Information side control occupies the reserved bottom rail and never covers hero text',async()=>{
    for(const width of [320,390,699,768]) {
      await page.setViewportSize({width,height:900});
      const tools=await page.locator('.mr-service-tools').boundingBox(), contacts=await bar().boundingBox();
      assert(tools.width>=44 && tools.height>=44);
      assert(tools.y>=900-await page.evaluate(()=>parseFloat(getComputedStyle(document.body).paddingBottom)));
      assert(contacts.x+contacts.width<=tools.x+1,'Separate information side target must not overlap contact targets');
      const hero=await page.locator('.p2-hero-actions').boundingBox();assert(!intersects(tools,hero));
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    await page.setViewportSize({width:390,height:900});await screenshot('information-control-bottom-rail-390');
  });
  await check('390x900 hero actions clear one docked My Quotation launcher, with original contacts intact',async()=>{
    const geometry=await dockingGeometry(390), actions=await page.locator('.p2-hero-actions').boundingBox();
    assert(!intersects(geometry.launcher,actions));
    assert.equal(await launcher().getAttribute('aria-label'),'My Quotation: 0 saved configurations');
    assert.equal(await launcher().getAttribute('aria-haspopup'),'dialog');
    assert.equal(await bar().locator('[data-service-contact=call]').getAttribute('href'),'tel:+250787411501');
    assert.match(await bar().locator('[data-service-contact=whatsapp]').getAttribute('href'),/^\/whatsapp\//);
    assert.equal(await bar().locator('[data-service-contact=quote]').getAttribute('data-quotation-open'),'garment');
    await screenshot('after-womens-shirts-blouses-390');return {...geometry,heroActions:actions};
  });
  await check('320, 390 and 699px layouts retain four touch targets and no horizontal overflow',async()=>{const geometry=[];for(const width of [320,390,699])geometry.push(await dockingGeometry(width));return {geometry};});
  await check('Launcher remains lazy and pre-runtime cross-tab count and keyboard focus survive viewport moves',async()=>{
    for(const asset of ['universal-quotation.js','universal-quotation.css','universal-quotation-catalogue.json','universal-quotation-engine.mjs'])assert(!requests.includes('/assets/'+asset),asset);
    await page.evaluate(()=>{window.__quotationBadge=document.querySelector('.mr-quotation-launcher');localStorage.setItem('mrsewing.quotation.v1',JSON.stringify({version:1,items:[{}]}));window.dispatchEvent(new StorageEvent('storage',{key:'mrsewing.quotation.v1'}));});
    assert.equal(await launcher().getAttribute('aria-label'),'My Quotation: 1 saved configuration');
    await launcher().focus();
    for(const width of [700,1440,390]) {await page.setViewportSize({width,height:900});await page.waitForFunction(docked=>window.__quotationBadge.parentElement.matches(docked?'.mr-service-contact-bar':'body'),width<700);assert(await page.evaluate(()=>document.activeElement===window.__quotationBadge));}
    assert(await page.evaluate(()=>window.__quotationBadge===document.querySelector('.mr-quotation-launcher')));
    await page.evaluate(()=>{localStorage.removeItem('mrsewing.quotation.v1');window.dispatchEvent(new StorageEvent('storage',{key:'mrsewing.quotation.v1'}));});
    await page.setViewportSize({width:1440,height:900});await page.waitForFunction(()=>window.__quotationBadge.parentElement===document.body);assert.equal(await launcher().evaluate(button=>getComputedStyle(button).position),'fixed');await screenshot('desktop-launcher-1440');await dockingGeometry(390);
  });
  await check('Docked launcher inherits all existing Terms, cookie, input, navigation and modal safeguards',async()=>{
    const states=['mr-service-input-active','mr-service-consent-visible','mr-service-info-open','mr-terms-context-open','mr-service-other-modal','mr-navigation-open','mr-quotation-open'];
    for(const state of states) assert(await page.evaluate(state=>{const badge=document.querySelector('.mr-quotation-launcher'), target=document.createElement('button');target.textContent='Test focus target';document.body.append(target);target.focus();document.body.classList.add(state);const hidden=getComputedStyle(badge).visibility==='hidden';badge.focus();const blocked=document.activeElement!==badge;document.body.classList.remove(state);target.remove();return hidden&&blocked;},state),state);
    assert(await page.evaluate(()=>{document.documentElement.classList.add('home-navigation-open');const hidden=getComputedStyle(document.querySelector('.mr-quotation-launcher')).visibility==='hidden';document.documentElement.classList.remove('home-navigation-open');return hidden;}));
    await page.getByRole('button',{name:'Cookie preferences',exact:true}).click();await page.locator('.mr-tracking-consent').waitFor();assert(!await launcher().isVisible());await page.getByRole('button',{name:'Reject',exact:true}).click();await launcher().waitFor({state:'visible'});
    await page.evaluate(()=>{const input=document.createElement('input');input.id='mobile-controls-focus';input.setAttribute('aria-label','Isolated keyboard test');document.querySelector('main').append(input);input.focus();});
    await page.waitForFunction(()=>document.body.classList.contains('mr-service-input-active'));assert(!await launcher().isVisible());await page.locator('#mobile-controls-focus').evaluate(input=>input.remove());await launcher().waitFor({state:'visible'});
  });
  await check('Full runtime reuses badge, updates saved count, opens basket and restores focus across viewport changes',async()=>{
    await page.locator('.p2-hero-actions [data-quotation-open=garment]').click();await quotation().getByRole('heading',{name:'Configure Your Garment',exact:true}).waitFor();
    await quotation().getByRole('button',{name:'Add to My Quotation',exact:true}).click();await launcher().waitFor({state:'visible'});
    assert.equal(await launcher().innerText(),'My Quotation (1)');assert.equal(await launcher().getAttribute('aria-label'),'My Quotation: 1 saved configuration');
    assert(await page.evaluate(()=>window.__quotationBadge===document.querySelector('.mr-quotation-launcher')));
    await launcher().click();await quotation().getByRole('heading',{name:'My Quotation',exact:true}).waitFor();assert(!await bar().isVisible());
    for(const width of [1440,390]) {await page.setViewportSize({width,height:900});await page.waitForFunction(docked=>window.__quotationBadge.parentElement.matches(docked?'.mr-service-contact-bar':'body'),width<700);assert(!await launcher().isVisible());}
    await quotation().getByRole('button',{name:'Close quotation',exact:true}).click();await launcher().waitFor({state:'visible'});await page.waitForFunction(()=>document.activeElement===window.__quotationBadge);
    await page.keyboard.press('Tab');await launcher().focus();assert.notEqual(await launcher().evaluate(button=>getComputedStyle(button).outlineStyle),'none');await screenshot('runtime-count-and-focus-390');
  });
  await check('Custom Tailoring category links use scoped three, two and one-column grids with all nine destinations',async()=>{
    await page.goto(ORIGIN+'/services/custom-tailoring/');const nav=page.locator('.p2-category-navigation');assert.equal(await nav.locator('a').count(),9);
    const columns=[];for(const [width,count] of [[1440,3],[768,2],[390,1]]) {await page.setViewportSize({width,height:900});const observed=await nav.locator('ul').evaluate(list=>({columns:getComputedStyle(list).gridTemplateColumns.split(' ').length,bullets:getComputedStyle(list).listStyleType}));assert.equal(observed.columns,count);assert.equal(observed.bullets,'none');columns.push({width,...observed});}
    await nav.scrollIntoViewIfNeeded();await page.keyboard.press('Tab');await nav.locator('a').first().focus();assert.notEqual(await nav.locator('a').first().evaluate(link=>getComputedStyle(link).outlineStyle),'none');await screenshot('custom-tailoring-categories-390');return {columns};
  });
  await check('Pages without a permanent contact bar retain the floating launcher',async()=>{await page.goto(ORIGIN+'/no-contact-fixture/');await launcher().waitFor();assert.equal(await launcher().evaluate(button=>button.parentElement.tagName),'BODY');assert.equal(await launcher().evaluate(button=>getComputedStyle(button).position),'fixed');});
  assert.deepEqual(report.pageErrors,[]);assert.deepEqual(report.nonGetRequests,[]);report.status='PASS';
})().catch(error=>{report.status='FAIL';report.error=error.stack;console.error(error.stack);process.exitCode=1;}).finally(async()=>{if(browser)await browser.close();fs.mkdirSync(OUT,{recursive:true});fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');});
