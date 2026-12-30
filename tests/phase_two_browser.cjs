/* Phase Two focused acceptance of the actual protected build.
 * Local compiled Worker, synthetic preview auth and injected provider fixtures only.
 * Never establishes hosted rendering, inbox receipt, payment or ad-platform receipt.
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {randomBytes, createHash, randomUUID} = require('node:crypto');
const {pathToFileURL} = require('node:url');
const {execFileSync} = require('node:child_process');
const ROOT = path.resolve(process.env.REVIEW_COMPILED_ROOT || path.resolve(__dirname, '..'));
// Synthetic branch hostname exercises protected staging rules; every request is intercepted.
const ORIGIN = 'https://phase-two-qa.mrsewing-staging.pages.dev';
const OUT = path.resolve(process.env.REVIEW_ARTIFACTS || '/workspace/mrsewing-rebuild-records/phase-two-corrections-2026-12-04/browser/acceptance');
const attempt = new Date().toISOString().replace(/[:.]/g, '-');
const EVIDENCE = path.join(OUT, 'attempts', attempt);
const scopes = ['all','navigation','categories','journey','onsite','services','submission','visual','media','media-css','media-focus'];
const scope = process.env.PHASE_TWO_QA_SCOPE || 'all';
assert(scopes.includes(scope), 'Known Phase Two QA scope required.');
if (process.argv.includes('--list')) {
  console.log(JSON.stringify({scopes,widths:[320,390,768,1440],artifactRoot:OUT,network:'all real external transports denied',build:'existing compiled Worker only'}));
  process.exit(0);
}
const hash = value => createHash('sha256').update(value).digest('hex');
const report = {
  startedAt:new Date().toISOString(),attempt,evidence:EVIDENCE,scope,compiledRoot:ROOT,
  layer:'Actual local compiled protected Worker + Chromium; synthetic authentication; explicitly injected existing-handler provider fixture',
  realEnquiries:false,realNotifications:false,realPayments:false,realAdvertisingConversions:false,
  actualHostedOrigin:'NOT TESTED',actualProviderInboxReceipt:'NOT TESTED',advertisingPlatformReceipt:'NOT TESTED',
  physicalDevicesAndAssistiveTechnology:'NOT TESTED',fieldCoreWebVitals:'NOT TESTED',effectiveReplacementPDF:'BLOCKED: no effective replacement PDF authorized',
  cases:[],screenshots:[],accessibility:[],pageErrors:[],consoleErrors:[],missing:[],externalAttempts:[],expectedHandoffs:[],
  apiAttempts:[],expectedFailureConsole:[],expectedAuthenticationConsole:[],providerFixtureCalls:0,outboundWorkerCalls:0,submitted:[],
};
let runtime,browser,context,page,catalogue,worker,config,handler;
let fixtureMode = null;
const assetSnapshot = new Map();
const sensitive = {name:'Synthetic Phase Two QA',phone:'+250780000000',email:'phase-two-qa@example.invalid',address:'Synthetic exact address QA-PRIVATE-ADDRESS',requirements:'QA-PRIVATE-FREE-TEXT',order:'QA-PRIVATE-ORDER',payment:'QA-PRIVATE-PAYMENT'};
function dependency(names) {
  for (const name of names.filter(Boolean)) {try {return require(name);}catch(error){if(error.code!=='MODULE_NOT_FOUND')throw error;}}
  throw Error('An established local QA dependency is unavailable.');
}
class Blocked extends Error {}
function required(value, message) {if(!value)throw new Blocked(message);return value;}
function guard(response) {
  const headers = response.headers();
  assert.match(headers['x-robots-tag'] || '', /noindex.*noarchive/);
  assert.match(headers['cache-control'] || '', /no-store/);
  assert.equal(headers['referrer-policy'], 'no-referrer');
  assert.match(headers['content-security-policy'] || '', /connect-src 'self'/);
  assert.match(headers['content-security-policy'] || '', /form-action 'none'/);
}
async function runCase(id, work, details = {}) {
  const result = {id,...details,startedAt:new Date().toISOString()};
  try {const observed=await work();Object.assign(result,observed||{},{status:'PASS'});}
  catch(error) {
    Object.assign(result,{status:error instanceof Blocked?'BLOCKED':'FAIL',message:error.message,stack:error.stack});
    if(page&&!page.isClosed()) {
      const diagnostic='failure-'+id.replace(/[^a-z0-9-]/gi,'-');
      try {
        await page.screenshot({path:path.join(EVIDENCE,diagnostic+'.png')});
        fs.writeFileSync(path.join(EVIDENCE,diagnostic+'.html'),await page.content());
        result.diagnostic={screenshot:diagnostic+'.png',html:diagnostic+'.html'};
      } catch(diagnosticError) {result.diagnosticError=diagnosticError.message;}
    }
  }
  result.finishedAt=new Date().toISOString();report.cases.push(result);
  console.log(JSON.stringify({case:id,status:result.status,...(result.message?{message:result.message}:{})}));
  return result;
}
async function assets(request) {
  assert(['GET','HEAD'].includes(request.method));
  let relative=decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');
  if(!relative||relative.endsWith('/'))relative+='index.html';
  assert(Object.hasOwn(config.assets,relative),'Unlisted files must never reach protected ASSETS: '+relative);
  return new Response(request.method==='HEAD'?null:assetSnapshot.get(relative),{headers:{'Content-Type':config.assets[relative].type}});
}
async function fulfill(route,response) {
  const headers=Object.fromEntries(response.headers);delete headers['transfer-encoding'];delete headers.connection;
  await route.fulfill({status:response.status,headers,body:Buffer.from(await response.arrayBuffer())});
}
async function routeContext(target) {
  await target.route('**/*',async route=>{
    const request=route.request(),url=new URL(request.url());
    const mockEndpoint=fixtureMode && url.pathname==='/api/selected-design-request' && [ORIGIN,catalogue.api?.backendOrigin].includes(url.origin);
    if(mockEndpoint) {
      const mode=fixtureMode;
      assert.equal(request.method(),'POST');
      const body=request.postData();report.submitted.push(JSON.parse(body));
      const api={path:url.pathname,mode};report.apiAttempts.push(api);
      const response=await handler(new Request(ORIGIN+url.pathname,{method:'POST',headers:{'Content-Type':'application/json',Origin:ORIGIN},body}),'phase-two-synthetic-only',async (provider,options)=>{
        assert.equal(provider,'https://api.web3forms.com/submit');
        report.providerFixtureCalls++;
        report.providerPayload=JSON.parse(options.body);
        await new Promise(resolve=>setTimeout(resolve,120));
        return new Response(JSON.stringify({success:mode==='accept'}),{headers:{'Content-Type':'application/json'}});
      });
      api.status=response.status;
      return fulfill(route,response);
    }
    if(url.origin!==ORIGIN) {
      const item={origin:url.origin,path:url.pathname,method:request.method()};
      if(url.origin==='https://wa.me' && /250787411501\/?$/.test(url.pathname))report.expectedHandoffs.push({...item,preparedText:url.searchParams.get('text')||''});
      else report.externalAttempts.push(item);
      return route.abort();
    }
    const allowed=['GET','HEAD'].includes(request.method()) || request.method()==='POST'&&['/__preview/session','/api/selected-design-request'].includes(url.pathname);
    assert(allowed,'Unexpected write blocked: '+request.method()+' '+url.pathname);
    const response=await runtime.dispatchFetch(request.url(),{method:request.method(),headers:await request.allHeaders(),...(request.method()==='POST'?{body:request.postDataBuffer()}:{}),redirect:'manual'});
    if(url.pathname.startsWith('/api/'))report.apiAttempts.push({path:url.pathname,mode:'actual-protected-worker',method:request.method(),status:response.status});
    return fulfill(route,response);
  });
}
async function visit(route) {
  const response=await page.goto(ORIGIN+route,{waitUntil:'load'});
  assert.equal(response.status(),200,route);guard(response);
  await page.waitForFunction(()=>document.readyState==='complete');
  return response;
}
async function ready() {
  await page.locator('.mr-quotation-launcher').waitFor({state:'visible',timeout:15000});
}
async function noOverflow(label) {
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'No horizontal page overflow: '+label);
}
// Drive the real viewport boundary before a full-page photograph assertion.
// A successful decode of the 1px scheduled placeholder is never photo evidence.
async function settleImages(target=page,{restore=true,nativeLoading=false}={}) {
  const original=await target.evaluate(()=>({x:scrollX,y:scrollY}));
  const step=Math.max(180,target.viewportSize().height-180);
  for(let y=0;y<await target.evaluate(()=>document.documentElement.scrollHeight);y+=step) {
    await target.evaluate(y=>scrollTo(0,y),y);await target.waitForTimeout(45);
  }
  await target.evaluate(()=>scrollTo(0,document.documentElement.scrollHeight));
  await target.waitForTimeout(60);
  // Approved mobile portfolios/inspiration rows are horizontally scrollable.
  // An off-screen clipped card has a DOM rect, but is not a visible image yet.
  // Exercise its genuine browser boundary before requiring a full decoded set.
  const tracks=await target.evaluateHandle(()=>[...document.querySelectorAll('*')].filter(n=>{const s=getComputedStyle(n);return n.getClientRects().length&&n.clientWidth>0&&n.scrollWidth>n.clientWidth+1&&/^(auto|scroll)$/.test(s.overflowX);}));
  const trackProperties=await tracks.getProperties();
  for(const track of trackProperties.values()) {
    const element=track.asElement();if(!element)continue;
    const saved=await element.evaluate(n=>({left:n.scrollLeft,width:n.clientWidth,total:n.scrollWidth}));
    await element.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}));
    for(let x=0;x<saved.total;x+=Math.max(100,saved.width-60)) {await element.evaluate((n,x)=>n.scrollTo({left:x,behavior:'instant'}),x);await target.waitForTimeout(45);}
    await element.evaluate((n,x)=>n.scrollTo({left:x,behavior:'instant'}),saved.left);
  }
  await tracks.dispose();

  // Existing native-lazy clipped slides may be decoded for capture, after the
  // actual scroll. Scheduled URLs must have been restored by site behavior.
  if(!nativeLoading)await target.locator('img').evaluateAll(nodes=>nodes.filter(n=>n.getClientRects().length&&!n.hasAttribute('data-image-pending')).forEach(n=>{n.loading='eager';}));
  try {await target.waitForFunction(()=>[...document.images].filter(n=>n.getClientRects().length).every(n=>n.complete&&n.naturalWidth>1&&n.naturalHeight>1&&n.currentSrc&&!/^data:/i.test(n.currentSrc)&&!n.hasAttribute('data-image-pending')),{},{timeout:15000});}
  catch(error) {
    const pending=await target.locator('img').evaluateAll(nodes=>nodes.filter(n=>n.getClientRects().length&&(!n.complete||n.naturalWidth<=1||n.naturalHeight<=1||!n.currentSrc||/^data:/i.test(n.currentSrc)||n.hasAttribute('data-image-pending'))).map(n=>{const r=n.getBoundingClientRect();return {outer:n.outerHTML,rect:{x:r.x,y:r.y,width:r.width,height:r.height},parent:n.parentElement.outerHTML.slice(0,2000)};}));
    fs.writeFileSync(path.join(EVIDENCE,'image-settle-diagnostic-'+report.screenshots.length+'.json'),JSON.stringify({route:new URL(target.url()).pathname,width:target.viewportSize().width,pending},null,2)+'\n');throw error;
  }
  const images=await target.locator('img').evaluateAll(async nodes=>{
    const images=nodes.filter(n=>n.getClientRects().length);await Promise.all(images.map(n=>n.decode()));
    return images.map(n=>({src:n.currentSrc,alt:n.alt,complete:n.complete,width:n.naturalWidth,height:n.naturalHeight}));
  });
  assert(images.every(n=>n.complete&&n.width>1&&n.height>1&&!/^data:/i.test(n.src)),'Every rendered image must display its real asset');
  if(restore)await target.evaluate(position=>scrollTo(position.x,position.y),original);
  return images;
}
async function shot(name,fullPage=false) {
  if(fullPage)await settleImages();
  const file=name+'.png';await page.screenshot({path:path.join(EVIDENCE,file),fullPage});
  report.screenshots.push({file,route:new URL(page.url()).pathname,width:page.viewportSize().width,fullPage});
}
async function axeScope(selector,label) {
  let source=process.env.AXE_SCRIPT;
  if(!source)try{source=require.resolve('axe-core/axe.min.js');}catch{}
  source ||= '/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
  required(fs.existsSync(source),'Configured axe dependency unavailable; accessibility must not silently pass.');
  await page.addScriptTag({path:source});
  const violations=await page.evaluate(async selector=>(await window.axe.run(selector,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)})),selector);
  report.accessibility.push({label,selector,violations,status:violations.length?'FAIL':'PASS'});
  assert.deepEqual(violations,[],'Scoped automated accessibility: '+label);
}
async function storageSnapshot() {
  return page.evaluate(()=>({local:Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)])),session:Object.fromEntries(Object.keys(sessionStorage).map(k=>[k,sessionStorage.getItem(k)]))}));
}
async function safeStorage() {
  const stored=JSON.stringify(await storageSnapshot());
  for(const marker of Object.values(sensitive))assert(!stored.includes(marker),'Sensitive synthetic marker persisted: '+marker);
  return stored;
}
async function formState(locator) {
  return locator.locator('input,select,textarea').evaluateAll(nodes=>nodes.map(n=>({id:n.id,name:n.name,value:n.value,checked:n.checked,valid:n.validity.valid,disabled:n.disabled})));
}
async function setup() {
  required(fs.existsSync(process.env.REVIEW_WORKER_FILE || path.join(ROOT,'_worker.js')),'Integrated compiled protected Worker is not ready.');
  worker=fs.readFileSync(process.env.REVIEW_WORKER_FILE || path.join(ROOT,'_worker.js'),'utf8');
  const match=required(worker.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/),'Protected compiled Worker CONFIG missing.');
  config=JSON.parse(match[1]);const hashes={};
  for(const relative of Object.keys(config.assets)) {
    const file=path.resolve(ROOT,relative);assert(file.startsWith(ROOT+path.sep));
    const bytes=fs.readFileSync(file);assetSnapshot.set(relative,bytes);hashes[relative]=hash(bytes);
  }
  required(assetSnapshot.has('assets/universal-quotation-catalogue.json'),'Integrated universal catalogue asset missing.');
  required(assetSnapshot.has('assets/universal-quotation-engine.mjs'),'Integrated quotation engine MJS is missing from the protected asset closure.');
  catalogue=JSON.parse(assetSnapshot.get('assets/universal-quotation-catalogue.json').toString('utf8'));
  report.workerSha256=hash(worker);report.assetSnapshotSha256=hash(JSON.stringify(hashes));report.assetHashes=hashes;
  report.catalogueSummary={categories:catalogue.categories.length,designs:catalogue.designs.length,fabrics:catalogue.fabrics.length,colours:catalogue.colours.length,educationalFabrics:catalogue.educationalFabrics.length,verifiedMultiImageDesigns:catalogue.designs.filter(d=>d.images.length>1).map(d=>({id:d.id,images:d.images.length}))};
  const key=randomBytes(32).toString('base64url');
  const script=worker.replace(config.tokenSha256,hash(key));assert(!script.includes(key));
  const {Miniflare,convertV4MiniflareOptions}=dependency(['miniflare','/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare']);
  runtime=new Miniflare(convertV4MiniflareOptions({modules:true,script,compatibilityDate:'2026-11-01',host:'127.0.0.1',port:0,serviceBindings:{ASSETS:assets},outboundService:async()=>{report.outboundWorkerCalls++;return new Response('External transport denied',{status:503});}}));
  await runtime.ready;
  const {chromium}=dependency([process.env.PLAYWRIGHT_MODULE,'playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']);
  const executablePath=process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined);
  browser=await chromium.launch({...(executablePath?{executablePath}:{}),args:['--no-sandbox']});
  context=await browser.newContext({viewport:{width:390,height:900},hasTouch:true,reducedMotion:'reduce',timezoneId:'Africa/Kigali',serviceWorkers:'block'});
  if(context.routeWebSocket)await context.routeWebSocket('**/*',socket=>{report.externalAttempts.push({transport:'websocket',url:socket.url()});socket.close();});
  await context.addInitScript(()=>{
    window.__phaseTwoOpened=[];window.__phaseTwoAccepted=[];window.__phaseTwoSupporting=[];
    window.open=(url,target)=>{window.__phaseTwoOpened.push({url:String(url),target});return null;};
    window.addEventListener('mrsewing:enquiry-accepted',event=>window.__phaseTwoAccepted.push(JSON.parse(JSON.stringify(event.detail))));
    window.addEventListener('mrsewing:measurement-input',event=>window.__phaseTwoSupporting.push(JSON.parse(JSON.stringify(event.detail))));
  });
  await routeContext(context);page=await context.newPage();
  page.on('pageerror',error=>report.pageErrors.push({route:new URL(page.url()).pathname,message:error.message}));
  page.on('console',message=>{
    if(message.type()!=='error')return;
    let location=message.location().url;
    try {const url=new URL(location);url.hash='';location=url.href;}catch{}
    const item={route:new URL(page.url()).pathname,text:message.text(),url:location};
    if(item.route==='/rebuild-review/'&&item.url===ORIGIN+'/rebuild-review/'&&/status of 401 \(Unauthorized\)/.test(item.text))report.expectedAuthenticationConsole.push(item);
    else if(fixtureMode&&item.url?.includes('/api/selected-design-request')&&/502|503/.test(item.text))report.expectedFailureConsole.push(item);
    else report.consoleErrors.push(item);
  });
  page.on('response',response=>{const u=new URL(response.url());if(u.origin===ORIGIN&&response.status()>=400&&!['/','/__preview/session','/rebuild-review/','/api/selected-design-request'].includes(u.pathname))report.missing.push({path:u.pathname,status:response.status()});});
  const authentication=await runCase('protected-authentication',async()=>{
    const anonymous=await runtime.dispatchFetch(ORIGIN+'/services/custom-tailoring/');assert.equal(anonymous.status,401);
    assert.match(anonymous.headers.get('X-Robots-Tag')||'',/noindex/);assert.match(anonymous.headers.get('Cache-Control')||'',/no-store/);
    try{await page.goto(ORIGIN+'/rebuild-review/#review='+key,{waitUntil:'domcontentloaded'});}catch(error){if(!/ERR_ABORTED/.test(error.message))throw error;}
    await page.waitForURL(u=>u.pathname==='/'&&!u.hash);await page.locator('main h1').waitFor();
    const cookie=(await context.cookies(ORIGIN)).find(c=>c.name==='__Host-ms-preview');
    assert(cookie?.secure&&cookie.httpOnly&&cookie.sameSite==='Strict');
    const response=await visit('/mensuits/');await ready();
    const api=await runtime.dispatchFetch(ORIGIN+'/api/selected-design-request',{method:'POST',headers:{Cookie:'__Host-ms-preview='+cookie.value,'Content-Type':'application/json'},body:'{}'});
    assert.equal(api.status,503,'Actual staged Worker API is held');
    return {anonymous:401,authenticated:response.status(),api:api.status,fragmentRemoved:true,secureHttpOnlyStrict:true};
  });
  if(authentication.status!=='PASS')throw new Blocked('Authenticated compiled browser context was not established; dependent browser cases were not run.');
}

async function navigationChecks(width) {
  await page.setViewportSize({width,height:900});await visit('/');await noOverflow('home '+width);
  const nav=page.locator('#home-navigation'),menu=page.locator('.home-menu-toggle');
  if(width<1100)await menu.click();
  const services=nav.locator('[data-nav-group="services"] details');
  assert.equal(await services.count(),1);await services.locator('summary').click();
  assert.deepEqual(await services.locator('a').evaluateAll(nodes=>nodes.map(n=>({label:n.textContent.trim(),href:n.getAttribute('href')}))),[
    {label:'Custom Tailoring',href:'/services/custom-tailoring/'},
    {label:'Alterations & Repairs',href:'/services/alterations/'},
    {label:'Garment Care',href:'/services/garment-care/'},
    {label:'On-site Service',href:'/services/mobile-fitting/'},
  ]);
  for(const link of await services.locator('a').all()) {
    const box=await link.boundingBox();assert(box&&box.width>=44&&box.height>=32,'Service navigation touch target');
  }
  assert.equal(await page.locator('header a[href*="terms-and-conditions"],footer a[href*="terms-and-conditions"]').count(),0,'Terms stays contextual');
  assert(await nav.locator('a[href="/privacy-policy/"]').count());assert(await nav.locator('a[href="/refund-policy/"]').count());
  if(width<1100){await page.keyboard.press('Escape');await page.keyboard.press('Escape');assert.equal(await menu.getAttribute('aria-expanded'),'false');}
  const principal=await page.locator('#services [data-service-card]').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceCard));
  assert.deepEqual(principal.sort(),['custom-tailoring','alterations','garment-care','mobile-fitting'].sort(),'Homepage presents four independent services');
  if([390,1440].includes(width))await shot('home-four-services-'+width,true);
  return {width,services:4,homepageServiceIds:principal,overflow:false};
}

async function categoryChecks(width) {
  await page.setViewportSize({width,height:900});
  const expected={
    'mens-suits':'/mensuits/','womens-suits':'/womensuits/',
    'mens-trousers':'/clothing/mens-trousers/','womens-trousers':'/clothing/womens-trousers/',
    'mens-shirts':'/clothing/mens-shirts/','womens-shirts-blouses':'/clothing/womens-shirts-blouses/',
    'complete-outfits':'/clothing/complete-outfits/','jackets-separates':'/clothing/jackets-separates/',
    'uniforms-group-orders':'/uniforms-group-orders/',
  };
  assert.deepEqual(Object.fromEntries(catalogue.categories.map(c=>[c.id,c.route])),expected,'All nine canonical category routes');
  const rows=[];
  for(const category of catalogue.categories) {
    await visit(category.route);await ready();await noOverflow(category.id+' '+width);
    assert.equal(await page.locator('main h1').count(),1);
    assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'),'https://mrsewingfashion.com'+category.route);
    assert(await page.locator('main').innerText().then(text=>text.length>160),'Useful independent category information');
    assert(await page.locator('[data-quotation-category="'+category.id+'"] [data-quotation-open="garment"]').count(),'Own-design category quotation control');
    assert.equal(await page.locator('input[type="file"]').count(),0,'No native uploads');
    const imageRows=await page.locator('main img').evaluateAll(nodes=>nodes.map(n=>({src:n.getAttribute('src'),alt:n.getAttribute('alt'),width:n.getAttribute('width'),height:n.getAttribute('height')})));
    assert(imageRows.every(i=>i.alt!==null&&i.width&&i.height),'Images have alt and reserved dimensions');
    rows.push({id:category.id,route:category.route,images:imageRows.length});
    if([390,1440].includes(width)&&['mens-suits','mens-trousers'].includes(category.id))await axeScope('main',category.id+' category '+width);
    if([390,1440].includes(width))await shot(category.id+'-'+width,true);
  }
  return {width,categories:rows,overflow:false};
}

function quotation() {return page.locator('#mrUniversalQuotation');}
async function quotationView(heading) {
  const dialog=quotation();await dialog.waitFor({state:'visible'});
  await page.waitForFunction(()=>{
    const dialog=document.querySelector('#mrUniversalQuotation[open]');
    return dialog && !/Loading quotation options/.test(dialog.textContent) && dialog.querySelector('.mr-q-content')?.children.length;
  });
  assert(!/Quotation options unavailable/.test(await dialog.innerText()),'Universal quotation catalogue and engine loaded');
  if(heading)await dialog.locator('#mrQuotationTitle').filter({hasText:heading}).waitFor();
  for(const control of await dialog.locator('.mr-q-header a,.mr-q-header button').all()) {
    const bounds=await control.boundingBox(),viewport=page.viewportSize();
    assert(bounds&&bounds.x>=-1&&bounds.y>=-1&&bounds.x+bounds.width<=viewport.width+1&&bounds.y+bounds.height<=viewport.height+1,'Permanent quotation actions remain inside the usable viewport');
  }
  return dialog;
}
async function openBasket() {
  if(await quotation().isVisible()) {
    const back=quotation().getByRole('button',{name:'Back to My Quotation',exact:true});
    if(await back.count())await back.click();
    else {
      const direct=quotation().getByRole('button',{name:'My Quotation',exact:true}).first();
      if(await direct.count())await direct.click();
      else if((await quotation().locator('#mrQuotationTitle').innerText())!=='My Quotation')await closeQuotation();
    }
  }
  if(!(await quotation().isVisible()))await page.locator('.mr-quotation-launcher').click();
  return quotationView('My Quotation');
}
async function closeQuotation(method='button') {
  if(!(await quotation().isVisible()))return;
  if(method==='escape')await page.keyboard.press('Escape');
  else if(method==='back')await page.evaluate(()=>history.back());
  else await quotation().getByRole('button',{name:'Close quotation',exact:true}).click();
  await quotation().waitFor({state:'hidden'});
  await page.waitForFunction(()=>!history.state?.mrQuotation);
}
async function resetQuotation() {
  const dialog=await openBasket();
  if(await dialog.getByRole('button',{name:'Clear Quotation',exact:true}).count()) {
    await dialog.getByRole('button',{name:'Clear Quotation',exact:true}).click();
    const popup=page.locator('dialog.mr-q-popup[open]');await popup.waitFor();
    await popup.getByRole('button',{name:'Yes, Clear Quotation',exact:true}).click();
    await page.waitForFunction(()=>!document.querySelector('#mrUniversalQuotation .mr-q-item'));
  }
  await closeQuotation();
}
async function persistedItems() {
  const raw=await page.evaluate(()=>JSON.parse(localStorage.getItem('mrsewing.quotation.v1')||'{"version":1,"items":[]}'));
  assert.deepEqual(Object.keys(raw).sort(),['items','version']);assert.equal(raw.version,1);
  const engine=await import(pathToFileURL(path.join(ROOT,'scripts/edge/universal-quotation-engine.mjs')).href);
  assert.deepEqual(raw.items,engine.recoverableQuotation(raw.items,catalogue),'Recovery storage must equal the canonical strict allowlist, including neutral IDs');
  await safeStorage();return raw.items;
}
async function openDesign(design,view=false,{openCookiePreferences=false}={}) {
  const category=catalogue.categories.find(c=>c.id===design.categoryIds[0]);
  await visit(category.route);await ready();
  if(openCookiePreferences)await page.getByRole('button',{name:'Cookie preferences',exact:true}).click();
  const trigger=page.locator('[data-quotation-'+(view?'view':'design')+'="'+design.id+'"]').first();
  assert(await trigger.count(),'Published actual design control: '+design.id);
  await trigger.scrollIntoViewIfNeeded();await trigger.click();await quotationView(view?design.name:'Configure Your Garment');
  return trigger;
}
async function openAnother(kind) {
  const dialog=await openBasket(),details=dialog.locator('.mr-q-add-another');
  if(!(await details.evaluate(node=>node.open)))await details.locator('summary').click();
  const label={garment:'Custom garment',alterations:'Alterations & Repairs','garment-care':'Garment Care',onsite:'On-site Service'}[kind];
  await details.getByRole('button',{name:label,exact:true}).click();
  return quotationView(kind==='garment'?'Configure Your Garment':label);
}
async function addDesign(design,{quantity=1,colour,requirements='',fabricChoice='advice',samePage=false}={}) {
  if(samePage) {
    const dialog=await openAnother('garment');
    await dialog.getByRole('combobox',{name:'Clothing category',exact:true}).selectOption(design.categoryIds[0]);
    await dialog.getByRole('combobox',{name:'Design source',exact:true}).selectOption('catalogue');
    await dialog.getByRole('combobox',{name:'Design reference',exact:true}).selectOption(design.id);
  } else await openDesign(design);
  const dialog=quotation();
  await dialog.getByLabel('Quantity',{exact:true}).fill(String(quantity));
  await dialog.getByRole('combobox',{name:'How would you like to choose fabric?',exact:true}).selectOption(fabricChoice);
  if(fabricChoice==='select') {
    const category=await dialog.getByLabel('Clothing category',{exact:true}).inputValue();
    const fabric=catalogue.fabrics.find(f=>f.selectable===true&&(!f.suitableCategories?.length||f.suitableCategories.includes(category)));
    required(fabric,'No source-approved eligible selectable fabric for tested category.');
    await dialog.getByRole('combobox',{name:'Fabric reference',exact:true}).selectOption(fabric.id);
    if(colour)await dialog.getByRole('combobox',{name:'Illustrative colour preference (optional)',exact:true}).selectOption(colour);
  }
  if(requirements)await dialog.getByLabel('Additional requirements (optional)',{exact:true}).fill(requirements);
  await dialog.getByRole('button',{name:'Add to My Quotation',exact:true}).click();
  await dialog.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrQuotation);
}

async function filterChecks() {
  const track=page.locator('.p2-style-filters');required(await track.count(),'Horizontal style filters unavailable.');
  const before=await persistedItems(),all=track.locator('[data-quotation-filter="all"]');
  const buttons=track.locator('[data-quotation-filter]');assert(await buttons.count()>1,'Useful source-backed style filters');
  const chosen=buttons.nth(1),style=await chosen.getAttribute('data-quotation-filter');await chosen.click();
  assert.equal(await chosen.getAttribute('aria-pressed'),'true');
  const visible=page.locator('.p2-design-card:visible');assert(await visible.count()>0);
  assert(await visible.evaluateAll((nodes,style)=>nodes.every(n=>n.dataset.styles.split(/\s+/).includes(style)),style));
  await shot('style-filter-selected-'+page.viewportSize().width);
  await all.click();assert.equal(await page.locator('.p2-design-card[hidden]').count(),0,'All Designs resets filter');
  await all.focus();await page.keyboard.press('ArrowRight');
  assert.equal(await chosen.evaluate(n=>document.activeElement===n),true,'ArrowRight moves and activates the next style filter');
  await page.keyboard.press('Home');assert.equal(await all.evaluate(n=>document.activeElement===n),true);
  assert.equal(await page.locator('.p2-design-card[hidden]').count(),0,'Home returns to All Designs');
  assert.deepEqual(await persistedItems(),before,'Filtering leaves basket unchanged');
  await buttons.last().focus();
  const box=await buttons.last().boundingBox();assert(box&&box.x>=-1&&box.x+box.width<=page.viewportSize().width+1,'Keyboard-focused style tab is visible');
  let actualTouch='NOT TESTED: no overflowing filter track';
  if(await track.evaluate(n=>n.scrollWidth>n.clientWidth+10)) {
    await track.evaluate(n=>{n.scrollLeft=0;});
    await page.locator('[data-quotation-style-next]').click();
    const right=await track.evaluate(n=>n.scrollLeft);assert(right>0,'Explicit right arrow scrolls style filters');
    await page.locator('[data-quotation-style-prev]').click();assert((await track.evaluate(n=>n.scrollLeft))<right,'Explicit left arrow scrolls style filters back');
    await track.evaluate(n=>{n.scrollLeft=0;});
    const bounds=await track.boundingBox(),session=await context.newCDPSession(page);
    const y=Math.min(bounds.y+bounds.height/2,page.viewportSize().height-5),x1=bounds.x+bounds.width-25,x2=bounds.x+25;
    await session.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:x1,y}]});
    for(let i=1;i<=6;i++)await session.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x1+(x2-x1)*i/6,y}]});
    await session.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
    await page.waitForTimeout(160);assert(await track.evaluate(n=>n.scrollLeft>0),'Actual emulated touch scrolls horizontal style filters');
    await session.detach();actualTouch='PASS';
  }
  return {reset:true,basketUnchanged:true,keyboardFocusedTabVisible:true,actualTouch};
}

async function journeyChecks() {
  await page.setViewportSize({width:390,height:900});await visit('/mensuits/');await ready();await resetQuotation();
  await shot('initial-category-style-filters-390');
  for(const [alias,canonical] of Object.entries(catalogue.designAliases||{})) {
    const legacy=catalogue.designAliasEvidence[alias].legacyRoute;
    await visit(legacy);await ready();
    await page.locator('[data-quotation-design="'+alias+'"]').first().click();await quotationView('Configure Your Garment');
    assert.equal(await quotation().getByLabel('Design reference',{exact:true}).inputValue(),canonical,'Legacy photograph URL uses its verified design identity');
    assert.equal((await persistedItems()).length,0,'Opening a legacy photograph does not add another design');
    await closeQuotation();
  }
  const single=required(catalogue.designs.find(d=>d.images.length===1),'No actual single-image design available.');
  const multi=catalogue.designs.find(d=>d.images.length>1);
  const viewer=[];
  for(const width of [320,390,768,1440]) {
    await page.setViewportSize({width,height:900});const trigger=await openDesign(single,true,{openCookiePreferences:width===320});
    const dialog=quotation(),before=await persistedItems();
    if(width===320) {
      const reject=dialog.locator('.mr-q-consent-footer .mr-tracking-consent').getByRole('button',{name:'Reject',exact:true});
      await reject.waitFor({state:'visible'});await reject.click();
      assert(await dialog.isVisible(),'Rejecting optional tracking keeps essential quotation viewer open');
      report.optionalTrackingRejected=true;
    }
    assert.equal(await dialog.getByRole('button',{name:'Previous image',exact:true}).isVisible(),false);
    assert.equal(await dialog.getByRole('button',{name:'Next image',exact:true}).isVisible(),false);
    await dialog.getByRole('button',{name:'Zoom image',exact:true}).click();
    assert.equal(await dialog.getByRole('button',{name:'Fit image',exact:true}).getAttribute('aria-pressed'),'true');
    await dialog.getByRole('button',{name:'Fit image',exact:true}).click();
    assert.deepEqual(await persistedItems(),before,'Viewing/zooming does not add a line');
    await noOverflow('viewer '+width);if([390,1440].includes(width)){await shot('single-image-viewer-'+width);await axeScope('#mrUniversalQuotation','single-image viewer '+width);}
    const original=await page.evaluate(()=>({x:scrollX,y:scrollY}));
    await closeQuotation(width===320?'escape':width===768?'back':'button');
    await page.waitForFunction(id=>document.activeElement?.getAttribute('data-quotation-view')===id,single.id);
    assert(await trigger.evaluate(n=>document.activeElement===n),'Viewer close restores triggering control focus');
    const restored=await page.evaluate(()=>({x:scrollX,y:scrollY}));assert(Math.abs(restored.y-original.y)<3,'Viewer close preserves page scroll');
    viewer.push({width,viewOnly:true,singleImageControlsHidden:true,zoom:true,focusRestored:true});
  }
  if(multi) {
    await openDesign(multi,true);const image=quotation().locator('.mr-q-photo-frame img');
    async function displayedAngle(index) {
      const expected=multi.images[index];
      assert.equal(await image.getAttribute('srcset')||'',expected.srcset||'','Responsive candidates must change with the selected angle');
      const actual=await image.evaluate(async img=>{await img.decode();return {src:img.currentSrc,width:img.naturalWidth};});
      const candidates=(expected.srcset?expected.srcset.split(',').map(s=>s.trim().split(/\s+/)[0]):[expected.src]).map(src=>decodeURI(new URL(src,ORIGIN).href));
      assert(actual.width>0&&candidates.includes(decodeURI(actual.src)),'The browser must display the actual selected photograph');
    }
    await displayedAngle(0);const first=await image.getAttribute('src');
    await quotation().getByRole('button',{name:'Next image',exact:true}).click();assert.notEqual(await image.getAttribute('src'),first);await displayedAngle(1);
    await shot('multi-angle-viewer-next-image-'+page.viewportSize().width);
    if(multi.images.length>2){await quotation().getByRole('button',{name:'Next image',exact:true}).click();await displayedAngle(2);await shot('multi-angle-viewer-third-image-'+page.viewportSize().width);await quotation().getByRole('button',{name:'Previous image',exact:true}).click();await displayedAngle(1);}
    await quotation().getByRole('button',{name:'Previous image',exact:true}).click();assert.equal(await image.getAttribute('src'),first);await displayedAngle(0);
    await quotation().locator('.mr-q-photo-frame').focus();await page.keyboard.press('ArrowRight');assert.notEqual(await image.getAttribute('src'),first);await displayedAngle(1);
    await closeQuotation();
  } else report.cases.push({id:'verified-multi-image-viewer',status:'NOT TESTED',reason:'No source-backed multi-angle design in actual catalogue. No fixture relation was presented as real.'});
  await page.setViewportSize({width:390,height:900});await openDesign(single);
  const dialog=quotation();await dialog.getByLabel('Quantity',{exact:true}).fill('2');
  await dialog.getByRole('combobox',{name:'How would you like to choose fabric?',exact:true}).selectOption('select');
  const category=await dialog.getByLabel('Clothing category',{exact:true}).inputValue();
  const fabric=required(catalogue.fabrics.find(f=>f.selectable===true&&(!f.suitableCategories?.length||f.suitableCategories.includes(category))),'No selectable source fabric.');
  await dialog.getByRole('combobox',{name:'Fabric reference',exact:true}).selectOption(fabric.id);
  const colours=catalogue.colours.slice(0,2);required(colours.length===2,'Two approved illustrative colours required for variant test.');
  await dialog.getByRole('combobox',{name:'Illustrative colour preference (optional)',exact:true}).selectOption(colours[0].id);
  await dialog.getByLabel('Additional requirements (optional)',{exact:true}).fill(sensitive.requirements);
  assert.equal((await persistedItems()).length,0,'Configuration changes alone never save');
  const beforePopup=await formState(dialog);const fabricButton=dialog.getByRole('button',{name:'About This Fabric',exact:true});
  await fabricButton.click();await page.locator('dialog.mr-q-popup[open]').waitFor();
  assert.match(await page.locator('dialog.mr-q-popup[open]').innerText(),/confirm|assessment|availability|quotation/i);
  await shot('fabric-information-popup-390');
  await page.keyboard.press('Escape');await page.locator('dialog.mr-q-popup[open]').waitFor({state:'hidden'});
  assert.deepEqual(await formState(dialog),beforePopup,'Fabric popup preserves live configurator values');
  await page.waitForFunction(()=>document.activeElement?.textContent==='About This Fabric');
  assert(await fabricButton.evaluate(n=>document.activeElement===n),'Fabric popup restores focus');
  await axeScope('#mrUniversalQuotation','garment configurator 390');await shot('garment-configurator-390');
  await dialog.getByRole('button',{name:'Add to My Quotation',exact:true}).click();await dialog.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrQuotation);
  assert.equal((await persistedItems()).length,1);assert.match(await page.locator('.mr-q-announcement').innerText(),/Added to My Quotation/);
  await shot('explicit-add-return-to-category-390');
  // The visible variant shortcut retains the authoritative design identity but
  // never saves a second configuration until explicit customer confirmation.
  await openBasket();
  await quotation().getByRole('button',{name:'Add Another Colour or Fabric',exact:true}).click();
  assert.equal((await persistedItems()).length,1,'Variant shortcut alone does not add an item');
  await quotation().getByLabel('Quantity',{exact:true}).fill('3');
  await quotation().getByRole('combobox',{name:'Illustrative colour preference (optional)',exact:true}).selectOption(colours[1].id);
  await shot('second-colour-configuration-before-explicit-add-390');
  await quotation().getByRole('button',{name:'Add to My Quotation',exact:true}).click();
  await quotation().waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrQuotation);
  let basket=await openBasket();assert.equal(await basket.locator('.mr-q-item').count(),2,'Same-design variants retain distinct configurations');
  let saved=await persistedItems();assert.deepEqual(saved.map(i=>i.quantity),[2,3]);assert.equal(new Set(saved.map(i=>i.designId)).size,1);
  await shot('same-design-colour-variants-390');
  assert.equal(await basket.getByRole('heading',{name:'Special group quotation',exact:true}).count(),0);
  const firstRow=basket.locator('.mr-q-item').first();await firstRow.getByLabel('Quantity',{exact:true}).fill('4');await firstRow.getByLabel('Quantity',{exact:true}).dispatchEvent('change');
  await basket.getByRole('heading',{name:'Special group quotation',exact:true}).waitFor();assert.deepEqual((await persistedItems()).map(i=>i.quantity),[4,3]);
  await shot('group-quotation-retained-selections-390');
  await basket.locator('.mr-q-item').first().getByRole('button',{name:'Decrease quantity for '+single.name,exact:true}).click();
  assert.deepEqual((await persistedItems()).map(i=>i.quantity),[3,3]);
  await basket.locator('.mr-q-item').first().getByRole('button',{name:'Increase quantity for '+single.name,exact:true}).click();
  assert.deepEqual((await persistedItems()).map(i=>i.quantity),[4,3]);
  await basket.locator('.mr-q-item').first().getByLabel('Quantity',{exact:true}).fill('2');await basket.locator('.mr-q-item').first().getByLabel('Quantity',{exact:true}).dispatchEvent('change');
  await basket.getByRole('heading',{name:'Quotation overview',exact:true}).waitFor();
  await basket.locator('.mr-q-item').first().getByRole('button',{name:'Edit',exact:true}).click();
  assert.equal(await quotation().getByLabel('Quantity',{exact:true}).inputValue(),'2');
  await shot('edit-quotation-item-390');
  await quotation().getByLabel('Quantity',{exact:true}).fill('1');await quotation().getByRole('button',{name:'Save Changes to My Quotation',exact:true}).click();await quotation().waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrQuotation);
  await visit('/mensuits/');const filters=await filterChecks();await openBasket();
  await quotation().getByRole('button',{name:'Clear Quotation',exact:true}).click();let popup=page.locator('dialog.mr-q-popup[open]');await popup.getByRole('button',{name:'Close',exact:true}).click();
  assert.equal((await persistedItems()).length,2,'Cancel clear preserves every item');
  await closeQuotation();await visit('/womensuits/');await page.reload();await ready();await openBasket();
  assert.equal(await quotation().locator('.mr-q-item').count(),2,'Basket survives cross-page navigation and refresh');
  await quotation().locator('.mr-q-item').last().getByRole('button',{name:'Remove',exact:true}).click();assert.equal((await persistedItems()).length,1);
  await shot('remove-quotation-item-390');
  await axeScope('#mrUniversalQuotation','quotation basket 390');await shot('quotation-basket-390');
  await resetQuotation();assert.equal((await persistedItems()).length,0,'Confirmed clear removes all selections');
  return {viewer,multiImageDesign:multi?.id||null,fabricPopupPreserved:true,sameDesignVariants:true,groupAboveFiveRetained:true,reducedToOrdinary:true,editRemoveConfirmedClear:true,crossPageRefreshRecovery:true,strictRecoveryAllowlist:true,filters};
}

async function fillContact() {
  const dialog=quotation();
  await dialog.getByLabel('Full name',{exact:true}).fill(sensitive.name);
  await dialog.getByLabel('Phone / WhatsApp number',{exact:true}).fill(sensitive.phone);
  await dialog.getByLabel('Email address (optional)',{exact:true}).fill(sensitive.email);
  await dialog.getByLabel('Country',{exact:true}).fill('Rwanda');
  await dialog.getByLabel('Delivery / collection location (optional)',{exact:true}).fill(sensitive.address);
  await dialog.getByLabel('Remaining requirements / message (optional)',{exact:true}).fill(sensitive.requirements);
}
function agreement() {return quotation().getByLabel('I have read and agree to the current Terms & Conditions and Privacy Policy.',{exact:true});}

async function onsiteNativeChecks() {
  await resetQuotation();await addDesign(catalogue.designs[0]);
  const rows=[];
  for(const width of [390,1440]) {
    await page.setViewportSize({width,height:900});await visit('/services/mobile-fitting/');await ready();
    const originalURL=page.url(),basket=await persistedItems();assert.equal(basket.length,1,'A real saved selection exercises preservation.');
    assert.equal((await page.locator('main h1').innerText()).trim(),'On-site Service');
    assert.equal(await page.locator('img[data-image-scheduled],img[data-image-pending]').count(),0);
    assert.equal(await page.locator('script[src*="image-scheduling.js"]').count(),0);
    assert.equal(await page.evaluate(()=>!!window.MrImageScheduling),false,'On-site photos must not depend on the scheduled-image controller.');
    const hero=page.locator('main img[src="/hero-mobile-tailoring.webp"]');assert.equal(await hero.count(),1);
    const heroImage=await hero.evaluate(async img=>{await img.decode();return {src:img.getAttribute('src'),current:img.currentSrc,loading:img.loading,priority:img.fetchPriority,width:img.naturalWidth,height:img.naturalHeight};});
    assert.equal(heroImage.src,'/hero-mobile-tailoring.webp');assert.equal(heroImage.loading,'eager');assert.equal(heroImage.priority,'high');
    assert(heroImage.width>1&&heroImage.height>1&&!/^data:/i.test(heroImage.current));
    const below=page.locator('main img[loading="lazy"]');assert.equal(await below.count(),9,'Nine unchanged below-fold native-lazy photographs.');
    const nativeBefore=await below.evaluateAll(nodes=>nodes.map(img=>({src:img.getAttribute('src'),srcset:img.getAttribute('srcset'),sizes:img.getAttribute('sizes'),alt:img.alt,width:img.getAttribute('width'),height:img.getAttribute('height'),loading:img.getAttribute('loading'),moving:!!img.closest('[data-moving-gallery],[data-phase-gallery]')})));
    assert(nativeBefore.every(img=>img.src&&!/^data:/i.test(img.src)&&img.srcset&&img.sizes&&img.alt&&img.width&&img.height&&!img.moving),'Native photographs retain direct candidates, dimensions, alt text and static rows.');
    // Keep native loading untouched: real vertical/horizontal scrolling must
    // deliver the photographs before capture, including clipped mobile cards.
    const decoded=await settleImages(page,{nativeLoading:true});
    assert.equal(await below.count(),9,'The browser proof must not force native-lazy photographs eager.');
    const nativeAfter=await below.evaluateAll(nodes=>nodes.map(img=>({src:img.getAttribute('src'),srcset:img.getAttribute('srcset'),sizes:img.getAttribute('sizes'),alt:img.alt,width:img.getAttribute('width'),height:img.getAttribute('height'),loading:img.getAttribute('loading'),moving:!!img.closest('[data-moving-gallery],[data-phase-gallery]')})));
    assert.deepEqual(nativeAfter,nativeBefore,'Viewport traversal must not rewrite image attributes.');
    await noOverflow('On-site native photographs '+width);await shot('onsite-native-viewport-'+width);
    let file='onsite-native-full-'+width+'.png';await page.screenshot({path:path.join(EVIDENCE,file),fullPage:true});report.screenshots.push({file,route:'/services/mobile-fitting/',width,fullPage:true});

    const topics=await page.locator('[data-service-experience-config]').evaluate(node=>JSON.parse(node.textContent).topics);
    const measurement=required(topics.find(topic=>topic.id==='measurements'&&!topic.secondary),'The scoped Measurements & Fittings topic must remain available.');
    const trigger=page.locator('[data-service-information-open]');await trigger.scrollIntoViewIfNeeded();
    const position=await page.evaluate(()=>({x:scrollX,y:scrollY}));await trigger.click();
    const info=page.locator('#mrServiceInformation');await info.waitFor({state:'visible'});
    assert.equal(await info.locator('[data-service-info-home] a[data-service-topic]').count(),topics.filter(topic=>!topic.secondary).length,'Use the existing service-scoped topic menu.');
    await info.locator('[data-service-info-home] a[data-service-topic="measurements"]').click();
    await page.waitForFunction(()=>!document.querySelector('[data-service-info-content]').hasAttribute('aria-busy'));
    assert.equal(await info.locator('#mrServiceInfoTitle').innerText(),measurement.label);assert(await info.locator('[data-service-info-status]').isHidden());
    const article=info.locator('[data-service-info-article]'),fragment=JSON.parse(assetSnapshot.get(measurement.asset.slice(1)).toString('utf8'));
    assert(await article.evaluate((node,html)=>{const template=document.createElement('template');template.innerHTML=html;const clean=text=>text.replace(/\s+/g,' ').trim();return clean(node.textContent)===clean(template.content.textContent);},fragment.html),'The full authoritative article must load inside the panel.');
    assert.equal(await article.locator('script,iframe,form,style,link,img[data-image-scheduled],img[data-image-pending]').count(),0);
    const panelImages=await article.locator('img').count();assert(panelImages>0,'Measurements provide actual native image coverage.');
    assert.equal(await article.locator('img[loading="lazy"]').count(),panelImages);
    const body=info.locator('[data-service-info-content]'),panelGeometry=await body.evaluate(node=>({height:node.clientHeight,total:node.scrollHeight}));
    for(let y=0;y<panelGeometry.total;y+=Math.max(100,panelGeometry.height-100)){await body.evaluate((node,y)=>node.scrollTo({top:y,behavior:'instant'}),y);await page.waitForTimeout(45);}
    await body.evaluate(node=>node.scrollTo({top:node.scrollHeight,behavior:'instant'}));
    await settleImages(page,{nativeLoading:true});
    const panelDecoded=await article.locator('img').evaluateAll(async nodes=>{await Promise.all(nodes.map(img=>img.decode()));return nodes.map(img=>({src:img.currentSrc,width:img.naturalWidth,height:img.naturalHeight,loading:img.loading}));});
    assert(panelDecoded.every(img=>img.width>1&&img.height>1&&!/^data:/i.test(img.src)&&img.loading==='lazy'),'Panel photographs must decode through actual scrolling without helper dependency or attribute changes.');
    assert.equal(await page.evaluate(()=>!!window.MrImageScheduling),false);
    await article.locator('img').first().scrollIntoViewIfNeeded();await shot('onsite-measurements-native-panel-'+width);
    await info.locator('[data-service-info-close]').click();await info.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrServiceInformation);
    await page.waitForFunction(position=>Math.abs(scrollX-position.x)<=1&&Math.abs(scrollY-position.y)<=1,position);
    assert.equal(page.url(),originalURL);assert.deepEqual(await persistedItems(),basket,'Closing Service Information preserves the saved quotation.');
    await page.locator('[data-quotation-open="onsite"]').first().click();await quotationView('On-site Service');
    assert.equal(page.url(),originalURL,'The underlying request continues in the On-site page context.');await closeQuotation();
    assert.deepEqual(await persistedItems(),basket,'Viewing an On-site request does not add or alter saved items.');
    rows.push({width,route:'/services/mobile-fitting/',hero:heroImage,nativeLazyPhotographs:9,decodedPageImages:decoded.length,scheduledImages:0,imageSchedulingScript:0,topicInventory:topics.map(topic=>topic.id),topic:measurement.id,nativePanelImages:panelDecoded,pageAndBasketPreserved:true,requestContext:'On-site Service'});
  }
  await resetQuotation();report.onsiteNativeDelivery=rows;
  return {widths:[390,1440],nativePagePhotographs:9,realDecodedPhotos:true,nativePanelTopic:'measurements',attributesUnchanged:true,pageAndBasketPreserved:true};
}

async function onsiteChecks() {
  await page.setViewportSize({width:390,height:900});await visit('/services/mobile-fitting/');await ready();await resetQuotation();
  assert.equal((await page.locator('main h1').innerText()).trim(),'On-site Service');
  await shot('onsite-independent-service-page-390',true);
  await page.setViewportSize({width:1440,height:900});await shot('onsite-independent-service-page-1440',true);
  await page.setViewportSize({width:390,height:900});
  const publicText=await page.locator('main').innerText();assert.match(publicText,/100%/);assert.match(publicText,/70%/);assert.match(publicText,/verification|verified/i);
  await page.locator('[data-quotation-open="onsite"]').first().click();let dialog=await quotationView('On-site Service');
  await dialog.getByLabel('Preferred date',{exact:true}).fill('2027-03-01');
  await dialog.getByLabel('Appointment address',{exact:true}).fill(sensitive.address);
  await dialog.getByLabel('Participants, garments and expected workload',{exact:true}).fill(sensitive.requirements);
  const included=dialog.locator('details').filter({hasText:'All seven included activities'});
  await included.locator('summary').click();
  assert.deepEqual(await included.locator('li').allTextContents(),catalogue.onsite.activities.map(a=>a.name));
  assert.equal(await included.locator('input').count(),0,'Included activities cannot be sold separately');
  const rates=[];
  for(const region of ['kigali','outside'])for(let duration=1;duration<=6;duration++) {
    await dialog.getByRole('combobox',{name:'Region',exact:true}).selectOption(region);
    await dialog.getByRole('combobox',{name:'Reserved service duration',exact:true}).selectOption(String(duration));
    await dialog.getByLabel('Preferred start time (Africa/Kigali)',{exact:true}).fill('10:00');
    await dialog.getByLabel('Preferred start time (Africa/Kigali)',{exact:true}).dispatchEvent('input');
    const fee=catalogue.onsite.rates[region][duration-1],text=await dialog.innerText();
    assert(text.includes(new Intl.NumberFormat('en-RW').format(fee)+' RWF'),'Actual UI base fee '+region+' '+duration);
    assert.equal(await dialog.getByLabel('Estimated reserved end time',{exact:true}).inputValue(),String(10+duration).padStart(2,'0')+':00');
    assert.equal(await dialog.getByLabel('Preferred start time (Africa/Kigali)',{exact:true}).getAttribute('max'),String(16-duration).padStart(2,'0')+':00');
    rates.push({region,duration,baseFee:fee,end:String(10+duration).padStart(2,'0')+':00'});
  }
  await dialog.getByLabel('Expected participants',{exact:true}).fill('12');await dialog.getByLabel('Expected participants',{exact:true}).dispatchEvent('input');
  assert((await dialog.innerText()).includes('200,000 RWF'),'Participants add no personnel surcharge');
  assert.match(await dialog.innerText(),/no personnel surcharge|no task or personnel surcharge/i);
  const linked=[];
  for(const purpose of ['custom-tailoring','alterations','garment-care']) {
    await dialog.getByRole('combobox',{name:'Appointment purpose',exact:true}).selectOption(purpose);
    await dialog.getByLabel('Existing order reference (if applicable)',{exact:true}).fill(sensitive.order);
    const text=await dialog.innerText();assert.match(text,/individual quotation.*staff verification|staff verification.*individual quotation/i);
    assert(!text.includes('Known appointment base fee:'),'Linked self-claim cannot activate an approved charge or free eligibility');
    if(purpose==='custom-tailoring')await shot('onsite-order-linked-verification-required-390');
    linked.push({purpose,automaticBenefit:false});
  }
  await dialog.getByLabel('Existing order reference (if applicable)',{exact:true}).fill('');
  await dialog.getByRole('combobox',{name:'Appointment purpose',exact:true}).selectOption('independent');
  await dialog.getByLabel('Preferred start time (Africa/Kigali)',{exact:true}).fill('10:30');
  await dialog.getByRole('button',{name:'Add to My Quotation',exact:true}).click();
  assert(await dialog.isVisible(),'Appointment ending after 16:00 cannot be added');assert.equal((await persistedItems()).length,0);
  await dialog.getByLabel('Preferred start time (Africa/Kigali)',{exact:true}).fill('10:00');
  await axeScope('#mrUniversalQuotation','On-site configurator 390');await shot('onsite-six-hour-configurator-390');
  for(const width of [320,768,1440]){await page.setViewportSize({width,height:900});await noOverflow('On-site configurator '+width);if(width===1440){await axeScope('#mrUniversalQuotation','On-site configurator 1440');await shot('onsite-six-hour-configurator-1440');}}
  await dialog.getByRole('button',{name:'Add to My Quotation',exact:true}).click();await dialog.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrQuotation);
  assert.equal((await persistedItems()).length,1);
  // An appointment has no quantity control. A later garment must still regain
  // the correct focus after a quantity redraw, rather than using array indices.
  const mixedDesign=catalogue.designs[0];await addDesign(mixedDesign,{samePage:true});await openBasket();
  const increase=quotation().getByRole('button',{name:'Increase quantity for '+mixedDesign.name,exact:true});
  await increase.click();assert.deepEqual((await persistedItems()).map(i=>i.quantity),[1,2]);
  await page.waitForFunction(name=>document.activeElement?.getAttribute('aria-label')==='Increase quantity for '+name,mixedDesign.name);
  assert(await increase.evaluate(n=>n===document.activeElement),'Mixed basket quantity control restores its own focus');
  await quotation().locator('.mr-q-item').last().getByRole('button',{name:'Remove',exact:true}).click();await closeQuotation();
  await page.reload();await ready();await openBasket();
  await quotation().getByRole('button',{name:'Have a Quote Here',exact:true}).click();await quotationView('Have a Quote Here');await fillContact();await agreement().check();
  const attempts=report.apiAttempts.length;
  await quotation().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).click();
  await page.waitForFunction(()=>/address|participants|date/.test(document.querySelector('#mrUniversalQuotation .mr-q-error')?.textContent||''));
  assert.equal(report.apiAttempts.length,attempts,'Restored appointment cannot submit without exact address/participants/date');
  assert.equal(await quotation().getByRole('button',{name:'Pay Now',exact:true}).count(),0);
  await safeStorage();await resetQuotation();
  return {rates,sevenActivitiesIncluded:true,participantsSurcharge:false,linked,window:'10:00–16:00 Africa/Kigali',independentPayment:'100% after staff confirmation',restoredSensitiveAppointmentFieldsRequireCompletion:true};
}

async function addService(kind,{quantity=1,work=[],care=[],checkFix=false,requirements='',priority='standard',samePage=false}={}) {
  const route=kind==='alterations'?'/services/alterations/':'/services/garment-care/';
  if(samePage)await openAnother(kind);
  else {
    await visit(route);await ready();
    const control=page.locator('[data-quotation-open="'+kind+'"]').first();required(await control.count(),'Shared '+kind+' configuration control unavailable.');await control.click();
  }
  const dialog=await quotationView(kind==='alterations'?'Alterations & Repairs':'Garment Care');
  await dialog.getByRole('combobox',{name:'Garment',exact:true}).selectOption('shirt');
  await dialog.getByLabel('Quantity',{exact:true}).fill(String(quantity));
  await dialog.getByRole('combobox',{name:'Service priority',exact:true}).selectOption(priority);
  const service=catalogue.services.find(s=>s.id===kind);
  for(const code of work)await dialog.getByLabel(service.workOptions.find(o=>o.id===code).name,{exact:true}).check();
  for(const code of care)await dialog.getByLabel(service.careOptions.find(o=>o.id===code).name,{exact:true}).check();
  if(checkFix)await dialog.getByLabel('Request Check & Fix inspection and a repair quotation',{exact:true}).check();
  if(requirements)await dialog.getByLabel('Garment condition, affected areas and desired result',{exact:true}).fill(requirements);
  assert.match(await dialog.innerText(),/Inspection does not authorize repairs/);
  await shot(kind+'-assessment-configurator-'+page.viewportSize().width);
  await dialog.getByRole('button',{name:'Add to My Quotation',exact:true}).click();await dialog.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrQuotation);
}
async function serviceChecks() {
  for(const route of ['/services/custom-tailoring/','/services/alterations/','/services/garment-care/']) {
    await visit(route);await ready();
    for(const width of [390,1440]){await page.setViewportSize({width,height:900});await shot(route.split('/').filter(Boolean).pop()+'-service-page-'+width,true);}
  }
  await page.setViewportSize({width:390,height:900});await visit('/services/alterations/');await ready();await resetQuotation();
  const alterations=catalogue.services.find(s=>s.id==='alterations'),care=catalogue.services.find(s=>s.id==='garment-care');
  const workCodes=alterations.workOptions.slice(0,2).map(o=>o.id),careCodes=care.careOptions.slice(0,2).map(o=>o.id);
  await addService('alterations',{quantity:20,work:workCodes,care:[careCodes[0]],checkFix:true,requirements:sensitive.requirements});
  await addService('garment-care',{quantity:30,care:careCodes,checkFix:true,requirements:sensitive.requirements,samePage:true});
  await addDesign(catalogue.designs.find(d=>d.categoryIds.includes('mens-suits')),{quantity:5,samePage:true});
  const dialog=await openBasket();assert.equal(await dialog.locator('.mr-q-item').count(),3);
  assert.equal(await dialog.getByRole('heading',{name:'Special group quotation',exact:true}).count(),0,'Service quantities do not count toward manufactured garment threshold');
  const saved=await persistedItems();assert.deepEqual(saved[0].options.workCodes,workCodes);assert.deepEqual(saved[1].options.careCodes,careCodes);
  assert.match(await dialog.innerText(),/Unknown charges are not zero/);assert.match(await dialog.innerText(),/Check & Fix inspection only/);
  await dialog.getByRole('button',{name:'Request Quote on WhatsApp',exact:true}).click();await quotationView('Request Quote on WhatsApp');
  const draft=await quotation().getByLabel('Review and edit your message',{exact:true}).inputValue();
  assert(draft.includes(sensitive.requirements),'Service condition/work text remains in the live quotation');assert.match(draft,/Check & Fix inspection only/);
  for(const width of [320,390,768,1440]){await page.setViewportSize({width,height:900});await noOverflow('structured service draft '+width);}
  await shot('alterations-care-structured-draft-1440');await safeStorage();await resetQuotation();
  return {multipleWorkCodes:workCodes,multipleCareCodes:careCodes,checkFix:'inspection only; repairs require separate agreement',unknownChargesNotZero:true,serviceQuantitiesExcludedFromManufacturedThreshold:true,transientRequirementsRetained:true};
}

async function websiteServicePriorityChecks() {
  const {handleSelected}=await import(pathToFileURL(path.join(ROOT,'functions/_lib/selected-design-handler.js')).href);handler=handleSelected;
  const results=[];
  try {
    for(const kind of ['alterations','garment-care'])for(const priority of ['standard','express']) {
      await page.setViewportSize({width:390,height:900});await visit('/services/'+kind+'/');await ready();await resetQuotation();
      const service=catalogue.services.find(row=>row.id===kind);
      await addService(kind,{priority,work:kind==='alterations'?[service.workOptions[0].id]:[],care:kind==='garment-care'?[service.careOptions[0].id]:[],requirements:sensitive.requirements});
      await openBasket();assert.match(await quotation().innerText(),/individual quotation required|Unknown charges are not zero/);
      await quotation().getByRole('button',{name:'Have a Quote Here',exact:true}).click();await quotationView('Have a Quote Here');await fillContact();
      await quotation().getByLabel('Preferred garment completion date (optional)',{exact:true}).fill('2027-03-01');
      await quotation().getByLabel('Preferred garment completion time (optional, Africa/Kigali)',{exact:true}).fill('15:00');
      await agreement().check();fixtureMode='accept';const before=report.providerFixtureCalls;
      await quotation().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).click();
      await quotation().getByRole('heading',{name:'Quotation Request Accepted for Review',exact:true}).waitFor();
      assert.equal(report.providerFixtureCalls,before+1,kind+' '+priority+' website enquiry reaches injected provider');
      assert.equal(report.submitted.at(-1).universalQuotation.items[0].options.priority,priority);
      assert.match(report.providerPayload['Quotation Selection Matrix'],priority==='express'?/Express requested/i:/Standard requested/i);
      assert.match(report.providerPayload['Deadline Status'],/requested|feasibility|human review/i);
      const text=await quotation().innerText();assert.match(text,/Thank you/);assert.match(text,/does not confirm a final quotation, production order or appointment/);
      assert.equal(await quotation().getByRole('button',{name:'Pay Now',exact:true}).isDisabled(),true);
      assert.equal(await page.evaluate(()=>window.__phaseTwoAccepted.length),1,'Accepted-only internal enquiry signal');
      const reference=text.match(/MSQ-[A-Z0-9-]+/)?.[0];assert(reference);
      if(priority==='express')await shot(kind+'-express-website-enquiry-accepted-390');
      await safeStorage();await closeQuotation();results.push({kind,priority,status:'PASS',accepted:'enquiry for staff assessment only',reference,paymentEnabled:false,deadlineConfirmed:false,appointmentConfirmed:false,actualProviderReceipt:'NOT TESTED'});
    }
    return {authority:'Owner additional authorization: Standard and Express Alterations/Care website enquiries for staff assessment',cases:results};
  } finally {fixtureMode=null;}
}

async function termsProgressChecks() {
  const dialog=quotation(),before=await formState(dialog);assert.equal(await agreement().isChecked(),false);
  const trigger=dialog.getByRole('button',{name:'Read Current Terms & Conditions',exact:true});await trigger.click();
  await page.locator('#mrTermsReader[open]').waitFor();
  await page.waitForFunction(()=>!document.querySelector('#mrTermsReaderFrame')?.hasAttribute('aria-busy'));
  const frame=page.frameLocator('#mrTermsReaderFrame');
  assert.equal(await frame.locator('#termsPdfDialog').count(),0,'Review PDF is not an effective agreement');
  assert.match(await frame.locator('main').innerText(),/Identity and scope/);
  await shot('contextual-current-terms-reader-'+page.viewportSize().width);
  await frame.locator('body').evaluate(()=>scrollTo(0,Math.min(500,document.documentElement.scrollHeight-innerHeight)));
  const progress=await frame.locator('body').evaluate(()=>scrollY);
  await frame.locator('body').press('Escape');await page.locator('#mrTermsReader[open]').waitFor({state:'hidden'});
  await page.waitForFunction(()=>!history.state?.mrTermsReader);
  assert.deepEqual(await formState(dialog),before,'Terms close preserves form values and unchecked explicit acceptance');
  await page.waitForFunction(()=>document.activeElement?.textContent==='Read Current Terms & Conditions');
  assert(await trigger.evaluate(n=>document.activeElement===n),'Terms restores calling control focus');
  await trigger.click();await page.locator('#mrTermsReader[open]').waitFor();
  await page.waitForFunction(()=>!document.querySelector('#mrTermsReaderFrame')?.hasAttribute('aria-busy'));
  const restored=await frame.locator('body').evaluate(()=>scrollY);assert(Math.abs(restored-progress)<3,'Terms reader preserves progress');
  await page.evaluate(()=>history.back());await page.locator('#mrTermsReader[open]').waitFor({state:'hidden'});
  await page.waitForFunction(()=>!history.state?.mrTermsReader);
  assert.deepEqual(await formState(dialog),before);assert.equal(await agreement().isChecked(),false);
  return {currentHTML:true,reviewPDFInactive:true,progressPreserved:true,explicitAgreementUnchanged:true,focusRestored:true};
}

async function submissionChecks() {
  await page.setViewportSize({width:390,height:900});await visit('/mensuits/');await ready();await resetQuotation();
  const {handleSelected}=await import(pathToFileURL(path.join(ROOT,'functions/_lib/selected-design-handler.js')).href);handler=handleSelected;
  report.injectedHandlerSha256=hash(fs.readFileSync(path.join(ROOT,'functions/_lib/selected-design-handler.js')));
  report.injectedHelperSha256=hash(fs.readFileSync(path.join(ROOT,'functions/_lib/universal-quotation.js')));
  report.injectedCatalogueSha256=hash(fs.readFileSync(path.join(ROOT,'functions/_lib/universal-quotation-data.js')));
  report.injectedEngineSha256=hash(fs.readFileSync(path.join(ROOT,'scripts/edge/universal-quotation-engine.mjs')));
  report.fixtureLimits='Node-imported existing handler with fake provider, distinct from compiled Worker API503; deployed API host/CORS/provider/inbox receipt NOT TESTED.';
  try {
    const design=required(catalogue.designs.find(d=>d.categoryIds.includes('mens-suits')),'No actual mens-suits design.');
    await addDesign(design,{requirements:sensitive.requirements});await openBasket();
    await quotation().getByRole('button',{name:'Request Quote on WhatsApp',exact:true}).click();await quotationView('Request Quote on WhatsApp');
    const draft=quotation().getByLabel('Review and edit your message',{exact:true}),text=await draft.inputValue();
    assert(text.includes(design.name));assert(text.includes('https://mrsewingfashion.com'+design.route));assert.match(text,/not a confirmed order or appointment/);
    await draft.fill(text+'\nEdited synthetic draft.');
    const openedBefore=await page.evaluate(()=>window.__phaseTwoOpened.length);
    await quotation().getByRole('button',{name:'Open WhatsApp Draft',exact:true}).click();assert.equal(await page.evaluate(()=>window.__phaseTwoOpened.length),openedBefore,'WhatsApp requires explicit agreement');
    await agreement().check();await quotation().getByRole('button',{name:'Open WhatsApp Draft',exact:true}).click();
    const opened=await page.evaluate(()=>window.__phaseTwoOpened.at(-1));assert(opened);
    const url=new URL(opened.url);assert.equal(url.origin,'https://wa.me');assert(url.searchParams.get('text').endsWith('Edited synthetic draft.'));
    assert(!/message (?:has been |was )?sent|successfully sent/i.test(await quotation().innerText()),'Opening draft does not claim sent');
    await quotation().getByRole('button',{name:'Back to My Quotation',exact:true}).click();
    await quotation().getByRole('button',{name:'Have a Quote Here',exact:true}).click();await quotationView('Have a Quote Here');
    assert.equal(await quotation().locator('form#mrUniversalQuoteForm[data-universal-quotation-form][data-quotation-private]').count(),1,'Uses the shared in-page private website form and its existing tracking guard identity');
    assert.equal(await agreement().isChecked(),false,'Agreement is not inherited from WhatsApp');
    const callsBefore=report.providerFixtureCalls,requestsBefore=report.apiAttempts.length;
    await quotation().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).click();assert.equal(report.apiAttempts.length,requestsBefore,'Invalid empty contact never transmits');
    await fillContact();const terms=await termsProgressChecks();await safeStorage();
    await axeScope('#mrUniversalQuotation','website form 390');await shot('website-quotation-form-390');
    await agreement().check();const retained=await formState(quotation());fixtureMode='fail';
    await quotation().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).click();
    await page.waitForFunction(()=>/rejected this request/.test(document.querySelector('#mrUniversalQuotation .mr-q-error')?.textContent||''));
    assert.equal(report.providerFixtureCalls,callsBefore+1);assert.equal(await page.evaluate(()=>window.__phaseTwoAccepted.length),0);
    assert.deepEqual(await formState(quotation()),retained,'Provider rejection preserves entered form progress and explicit agreement');
    assert.equal(await quotation().locator('.mr-q-success').count(),0);assert.equal(await quotation().getByRole('button',{name:'Pay Now',exact:true}).count(),0);
    const firstPayload=report.submitted.at(-1);assert.equal(firstPayload.termsAccepted.accepted,true);assert.match(firstPayload.termsAccepted.sha256,/^[a-f0-9]{64}$/);assert.match(firstPayload.requestId,/^[\da-f-]{36}$/i);
    assert.equal(firstPayload.universalQuotation.version,1);assert.equal(firstPayload.universalQuotation.items.length,1);
    const submissionURL=page.url();fixtureMode='accept';await quotation().getByRole('button',{name:'Submit Quotation Request for Review',exact:true}).dblclick({delay:15});
    await quotation().getByRole('heading',{name:'Quotation Request Accepted for Review',exact:true}).waitFor();
    assert.equal(page.url(),submissionURL,'Accepted result stays in the same-page quotation');
    assert.equal(report.providerFixtureCalls,callsBefore+2,'Rapid double-click starts one accepted provider attempt');
    assert.equal(report.submitted.at(-1).requestId,firstPayload.requestId,'Failure retry uses the same request UUID');
    assert.equal(await page.evaluate(()=>window.__phaseTwoAccepted.length),1,'One internal accepted-enquiry event follows provider acceptance');
    const successText=await quotation().innerText();const reference=successText.match(/MSQ-[A-Z0-9-]+/)?.[0];assert(reference,'Accepted acknowledgement shows server reference');
    assert.match(successText,/Thank you/);assert.match(successText,/does not confirm a final quotation, production order or appointment/);assert.equal(await quotation().getByRole('button',{name:'Pay Now',exact:true}).isDisabled(),true);
    assert.equal(await quotation().getByRole('link',{name:'Call Us for Payment Assistance',exact:true}).getAttribute('href'),'tel:'+catalogue.contacts.telephone);
    const beforeRepeat=report.providerFixtureCalls;
    const repeat=await handler(new Request(ORIGIN+'/api/selected-design-request',{method:'POST',headers:{'Content-Type':'application/json',Origin:ORIGIN},body:JSON.stringify(firstPayload)}),'phase-two-synthetic-only',async()=>{throw Error('Repeated same UUID must not call provider');});
    assert.equal(repeat.status,200);const acknowledgement=await repeat.json();assert.equal(acknowledgement.reference,reference);assert.equal(report.providerFixtureCalls,beforeRepeat);
    assert.equal(acknowledgement.quotation.paymentEnabled,false);assert.equal(acknowledgement.quotation.amount,null);
    assert(!JSON.stringify(acknowledgement).includes(sensitive.name));assert(!JSON.stringify(acknowledgement).includes(sensitive.phone));
    for(const width of [320,390,768,1440]){await page.setViewportSize({width,height:900});await noOverflow('accepted payment gate '+width);}
    await shot('accepted-reference-payment-disabled-1440');await axeScope('#mrUniversalQuotation','accepted payment gate 1440');
    const handoffsBeforePayment=report.expectedHandoffs.length,externalBeforePayment=report.externalAttempts.length;
    await quotation().getByRole('button',{name:'Payment Information',exact:true}).click();await page.locator('dialog.mr-q-popup[open]').waitFor();
    const popup=page.locator('dialog.mr-q-popup[open]');assert.match(await popup.innerText(),/screenshot.*not verified receipt/i);
    await shot('manual-payment-information-held-1440');
    for(const name of ['Bank Transfer — awaiting configuration','MobileMoney — awaiting configuration','MoMo Merchant Code — awaiting configuration','Send Payment Proof on WhatsApp — awaiting verified instructions']){
      const control=popup.getByRole('button',{name,exact:true});assert.equal(await control.count(),1);assert.equal(await control.isDisabled(),true,name+' remains unavailable');
    }
    assert.deepEqual(await popup.locator('button:enabled').allTextContents(),['Close'],'No enabled payment or proof action');
    assert.equal(await popup.locator('a[href]').count(),0,'No external payment destination');
    assert.equal(report.expectedHandoffs.length,handoffsBeforePayment,'Held payment information opens no WhatsApp handover');
    assert.equal(report.externalAttempts.length,externalBeforePayment,'Held payment information opens no external transport');
    await popup.getByRole('button',{name:'Close',exact:true}).click();
    await safeStorage();const events=await page.evaluate(()=>({accepted:window.__phaseTwoAccepted,supporting:window.__phaseTwoSupporting,queue:window.dataLayer||[]}));
    for(const marker of Object.values(sensitive))assert(!JSON.stringify(events).includes(marker),'PII excluded from event detail and queue');
    await closeQuotation();
    return {structuredEditableWhatsApp:true,whatsAppSentClaim:false,inPageWebsiteForm:true,terms,failedProviderPreserved:true,retryUUIDPreserved:true,acceptedReference:reference,rapidClickSingleAttempt:true,repeatedUUIDCachedReference:true,paymentDisabled:true,piiExcludedFromRecoveryAndEvents:true,providerReceipt:'NOT TESTED'};
  } finally {fixtureMode=null;}
}

async function protectedShopChecks() {
  await visit('/shop/');await ready();
  assert.equal(await page.locator('[data-commerce-form],#productSelection,a[href="/shop/cart/"]').count(),0,'Protected Shop cannot expose checkout');
  const records=page.locator('[data-reference-design-id]');
  // Keep the three approved women's references and the one approved completed
  // garment family; future source-gated publications extend the same display.
  const expected=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'scripts');from public_enquiries import design_references;print(json.dumps([item['id'] for item in design_references()]))"],{cwd:ROOT,encoding:'utf8'}));
  assert.equal(new Set(expected).size,expected.length);
  for(const id of ['MS-174','MS-175','MS-176','MS-177'])assert(expected.includes(id),'Preserved owner-approved reference '+id);
  assert.deepEqual(await records.evaluateAll(nodes=>nodes.map(n=>n.dataset.referenceDesignId)),expected);
  for(const card of await records.all())assert.match(await card.innerText(),/Available on Backorder/);
  const hold=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/shop-release.json'),'utf8'));
  // Read the existing release source only; no second server or production build is made.
  assert.equal(hold.publicNavigation,false);assert.equal(hold.publicIndexing,false);assert.equal(hold.productionAccess,'temporary-holding');
  await shot('shop-private-hold',true);
  return {privateReferences:expected.length,checkout:false,publicHoldSourceRetained:true,actualProductionShop:'NOT TESTED'};
}

// This route inventory deliberately captures complete pages. Passing geometry
// and asset checks is not a visual approval: the private screenshot review
// records the assistant's separate image-by-image observations.
async function completePageVisualChecks() {
  const routes = process.env.PHASE_TWO_VISUAL_ROUTES ? JSON.parse(process.env.PHASE_TWO_VISUAL_ROUTES) : [
    '/', '/services/', '/services/custom-tailoring/', '/suits/', '/collections/',
    ...catalogue.categories.map(row=>row.route),
    '/services/alterations/', '/services/garment-care/', '/services/mobile-fitting/',
    '/our-work/', '/shop/', '/guides/fabrics/', '/customer-information/',
    '/payments/', '/benefits/', '/delivery-and-collection/',
    '/faq/', '/faq/shirts-trousers-outfits/', '/privacy-policy/', '/refund-policy/',
    '/terms-and-conditions/current/', '/request/?general=1',
  ];
  assert(Array.isArray(routes)&&routes.every(route=>typeof route==='string'&&route.startsWith('/')&&!route.startsWith('//')),'Only internal page routes may be captured.');
  const rows=[];
  for(const route of [...new Set(routes)]) {
    const row={route,widths:[],screenshots:[],images:[]};
    for(const width of [320,390,768,1440]) {
      await page.setViewportSize({width,height:900});await visit(route);
      await page.evaluate(async()=>{await document.fonts.ready;});
      await noOverflow(route+' '+width);
      assert.equal(await page.locator('main h1').count(),1,'One main H1: '+route);
      assert(await page.locator('main').innerText().then(text=>text.trim().length>100),'Useful visible page text: '+route);
      assert.equal(await page.locator('input[type="file"]').count(),0,'Native upload remains held: '+route);
      const title=await page.title();assert(title.trim(),'Page title: '+route);
      row.widths.push({width,horizontalOverflow:false,mainH1:1,title});
      if([390,1440].includes(width)) {
        const images=await settleImages();
        assert(images.every(image=>image.complete&&image.width>1&&image.height>1&&!/^data:/i.test(image.src)),'Rendered page image must be a real decoded photograph: '+route+' '+width);
        row.images.push({width,count:images.length,decoded:true});
        const slug=(new URL(ORIGIN+route).pathname==='/'?'home':new URL(ORIGIN+route).pathname.replace(/^\/|\/$/g,'').replaceAll('/','-'));
        await shot('page-'+slug+'-'+width+'-viewport');await shot('page-'+slug+'-'+width+'-full',true);
        row.screenshots.push(...report.screenshots.slice(-2).map(s=>s.file));
      }
    }
    rows.push(row);console.log(JSON.stringify({visualRoute:route,status:'CAPTURED',widths:4}));
  }
  report.visualPageInventory=rows;
  report.visualApproval='PENDING separate assistant image inspection; automated screenshot capture is not visual approval';
  return {routes:rows.length,widths:[320,390,768,1440],captureWidths:[390,1440],actualImagesDecoded:true,visualApproval:report.visualApproval};
}

// Actual browser media boundaries, separate from navigation/quotation and from
// laboratory speed results. Every asset still travels through the compiled
// protected Worker and the established synthetic authentication flow.
async function mediaChecks() {
  await page.emulateMedia({reducedMotion:'no-preference'});
  const rows=[];
  const mediaRoutes=process.env.MEDIA_QA_NOJS_ONLY==='1'?[]:['/','/services/custom-tailoring/','/mensuits/'];
  report.mediaInvestigationMode=process.env.MEDIA_QA_NOJS_ONLY==='1'?'No-JavaScript diagnostic only':'Complete media matrix';
  for(const route of mediaRoutes)for(const width of [390,1440]) {
    await page.setViewportSize({width,height:900});
    const imageRequests=[];
    const listen=request=>{if(request.resourceType()==='image')imageRequests.push(new URL(request.url()).pathname);};
    page.on('request',listen);
    try {
      await visit(route);
      await page.waitForTimeout(80);
      const initial=await page.locator('img').evaluateAll(nodes=>nodes.map(n=>{
        const r=n.getBoundingClientRect();return {alt:n.alt,current:n.currentSrc,loading:n.loading,priority:n.fetchPriority,scheduled:n.hasAttribute('data-image-scheduled'),pending:n.hasAttribute('data-image-pending'),deferredSrc:n.getAttribute('data-image-src'),deferredSrcset:n.getAttribute('data-image-srcset'),deferredPictureSources:[...(n.closest('picture')?.querySelectorAll('source[data-image-srcset]')||[])].map(s=>s.getAttribute('data-image-srcset')),top:r.top,left:r.left,width:r.width,height:r.height,naturalWidth:n.naturalWidth};
      }));
      const initialRequests=imageRequests.slice(0);
      const critical=initial.filter(n=>n.priority==='high');
      assert(critical.length>0,'Important initial photograph priority must survive: '+route);
      assert(critical.every(n=>n.loading==='eager'&&!n.scheduled&&!n.pending&&n.naturalWidth>1&&!/^data:/i.test(n.current)),'Critical imagery cannot be deferred or transparent');
      const far=initial.filter(n=>n.scheduled&&n.top>1025);
      assert(far.length>0,'Real below-fold scheduled photographs are required for this check: '+route);
      assert(far.every(n=>(!n.current||/^data:/i.test(n.current))&&n.pending),'Distant photographs stay transparent or unresolved until their visibility boundary');
      const gallery=page.locator('[data-moving-gallery],[data-phase-gallery]').first();
      let galleryEvidence=null;
      if(await gallery.count()) {
        const planned=await gallery.locator('img[data-image-scheduled]').count();
        await gallery.scrollIntoViewIfNeeded();
        await page.waitForFunction(()=>{
          const g=document.querySelector('[data-moving-gallery],[data-phase-gallery]');
          return g&&[...g.querySelectorAll('img')].every(n=>n.complete&&n.naturalWidth>1&&!n.hasAttribute('data-image-pending')&&!/^data:/i.test(n.currentSrc));
        },{},{timeout:15000});
        galleryEvidence=await gallery.locator('img').evaluateAll(nodes=>nodes.map(n=>{
          const r=n.getBoundingClientRect();return {src:n.currentSrc,left:r.left,right:r.right,width:n.naturalWidth,ready:!n.hasAttribute('data-image-pending')};
        }));
        assert(galleryEvidence.every(n=>n.ready&&n.width>1),'The complete strip is ready before clipped incoming frames enter');
        assert(galleryEvidence.some(n=>n.right<0||n.left>width),'Include an actually clipped incoming frame');
        galleryEvidence={initiallyScheduled:planned,frames:galleryEvidence};
        await shot('media-visible-gallery-'+(route==='/'?'home':route.includes('custom-tailoring')?'custom':'mens')+'-'+width);
      }
      const decoded=await settleImages();
      await noOverflow('real photograph delivery '+route+' '+width);
      await shot('media-complete-'+(route==='/'?'home':route.includes('custom-tailoring')?'custom':'mens')+'-'+width,true);
      rows.push({route,width,critical,initialScheduledFar:far.length,initialImageRequests:initialRequests,totalImageRequests:imageRequests.slice(0),gallery:galleryEvidence,realDecodedImages:decoded.length});
    } finally {page.removeListener('request',listen);}
  }
  report.mediaDelivery=rows;
  const noJS=[];
  for(const route of ['/services/custom-tailoring/','/mensuits/']) {
    const targetContext=await browser.newContext({viewport:{width:390,height:900},hasTouch:true,javaScriptEnabled:false,timezoneId:'Africa/Kigali',serviceWorkers:'block',reducedMotion:'reduce'});
    try {
      await targetContext.addCookies(await context.cookies(ORIGIN));
      await routeContext(targetContext);
      const target=await targetContext.newPage();
      const response=await target.goto(ORIGIN+route,{waitUntil:'load'});assert.equal(response.status(),200);guard(response);
      assert.equal(await target.evaluate(()=>!!window.MrImageScheduling),false,'No page JavaScript executes in fallback check');
      const fallbackCount=await target.locator('noscript img').count();assert(fallbackCount>0,'Original photographs must remain actual no-JS DOM');
      const hidden=await target.locator('img[data-image-scheduled]').evaluateAll(nodes=>nodes.map(n=>({display:getComputedStyle(n).display,wrapper:n.parentElement.tagName==='PICTURE'?{height:n.parentElement.getBoundingClientRect().height,width:n.parentElement.getBoundingClientRect().width}:null})));
      assert(hidden.every(n=>n.display==='none'),'Enhanced placeholders must disappear in the no-JS presentation');
      const decoded=await settleImages(target);
      const file='media-no-javascript-'+(route.includes('custom-tailoring')?'custom':'mens')+'-390.png';await target.screenshot({path:path.join(EVIDENCE,file),fullPage:true});
      report.screenshots.push({file,route,width:390,fullPage:true,javaScriptEnabled:false});
      noJS.push({route,fallbackCount,hiddenPlaceholderGeometry:hidden,decodedPhotos:decoded.length,realPhotoBytes:true,authentication:'Existing synthetic normal-login Secure/HttpOnly/Strict cookie copied into a JavaScript-disabled browser context; Worker protections unchanged'});
    } finally {await targetContext.close();}
  }
  report.noJavaScriptDelivery=noJS;
  return {pages:rows.length,noJavaScriptPages:noJS.length,criticalPriorityPreserved:true,boundaryActivation:true,clippedGalleryFramesReady:true,allVisibleImagesReal:true};
}

async function mediaKeyboardChecks() {
  await page.setViewportSize({width:390,height:900});await visit('/services/custom-tailoring/');
  const originalURL=page.url(),anchor=page.locator('.p1-inspiration-card[data-quotation-view]').last(),image=anchor.locator('img');
  assert(await image.getAttribute('data-image-pending')!==null,'Keyboard check starts with an actually deferred distant photograph');
  const position=await page.evaluate(()=>({x:scrollX,y:scrollY}));
  await anchor.evaluate(n=>n.focus({preventScroll:true}));
  await page.waitForFunction(()=>{const n=[...document.querySelectorAll('.p1-inspiration-card[data-quotation-view] img')].at(-1);return n&&n.complete&&n.naturalWidth>1&&n.currentSrc&&!/^data:/i.test(n.currentSrc)&&!n.hasAttribute('data-image-pending');},{},{timeout:15000});
  assert.deepEqual(await page.evaluate(()=>({x:scrollX,y:scrollY})),position,'Native focus intent loads the photograph without forcing page scroll');
  const before=(await page.locator('.mr-quotation-launcher').textContent()).trim();
  await page.keyboard.press('Enter');await page.locator('#mrUniversalQuotation[open] .mr-q-photo-frame').waitFor();
  assert.equal(page.url(),originalURL,'Native keyboard photograph opening keeps service-page context');
  assert.equal((await page.locator('.mr-quotation-launcher').textContent()).trim(),before,'Keyboard viewing never adds a quotation item');
  await shot('media-keyboard-native-viewer-390');
  await page.keyboard.press('Escape');await page.waitForFunction(()=>!document.querySelector('#mrUniversalQuotation[open]'));
  assert.equal((await page.locator('.mr-quotation-launcher').textContent()).trim(),before,'Escape closes without adding anything');
  return {width:390,route:'/services/custom-tailoring/',nativeFocusIntent:true,keyboardEnter:true,escapeClose:true,pageContextRetained:true,quotationAdditions:0};
}

async function mediaCSSChecks() {
  const selectors=['.homepage-header','.home-brand','.home-navigation','main','.home-shell.release-main','.service-hero','.p2-category-hero','main h1','#clothing','#designs','.p1-clothing-card','.p2-design-card','[data-service-information-open]','.mr-service-contact-bar','.service-minimal-footer'];
  const properties=['display','position','font-family','font-size','font-weight','line-height','color','background-color','padding-top','padding-right','padding-bottom','padding-left','margin-top','margin-right','margin-bottom','margin-left','gap','grid-template-columns','border-top-width','border-top-color','border-radius','object-fit','aspect-ratio','box-sizing'];
  const rows=[];
  for(const route of ['/services/custom-tailoring/','/mensuits/'])for(const width of [390,1440]) {
    await page.setViewportSize({width,height:900});await visit(route);await settleImages();
    await page.evaluate(async()=>{await document.fonts.ready;});await noOverflow('CSS delivery '+route+' '+width);
    const computed=await page.evaluate(({selectors,properties})=>selectors.flatMap(selector=>[...document.querySelectorAll(selector)].slice(0,3).map((n,index)=>{
      const s=getComputedStyle(n),r=n.getBoundingClientRect();return {selector,index,text:n.tagName==='H1'?n.textContent.trim():null,box:{x:r.x,y:r.y,width:r.width,height:r.height},styles:Object.fromEntries(properties.map(key=>[key,s.getPropertyValue(key)]))};
    })),{selectors,properties});
    const snapshot=path.join(EVIDENCE,'css-'+(route.includes('custom-tailoring')?'custom':'mens')+'-'+width+'.json');fs.writeFileSync(snapshot,JSON.stringify({route,width,computed},null,2)+'\n');
    await shot('css-'+(route.includes('custom-tailoring')?'custom':'mens')+'-'+width+'-viewport');await shot('css-'+(route.includes('custom-tailoring')?'custom':'mens')+'-'+width+'-full',true);
    rows.push({route,width,computed,snapshot});
  }
  report.cssDeliverySnapshots=rows;
  return {pages:rows.length,computedStylesCaptured:true,fullPageRealImages:true,visualApproval:'Separate comparison and image inspection required'};
}

async function finish() {
  await runCase('network-console-and-storage',async()=>{
    assert.equal(report.outboundWorkerCalls,0,'No Worker outbound calls');
    assert.deepEqual(report.pageErrors,[],'No uncaught browser errors');
    assert.deepEqual(report.missing,[],'No missing protected assets');
    assert.deepEqual(report.externalAttempts,[],'No unexpected real external attempts');
    assert.deepEqual(report.consoleErrors,[],'No browser error console messages');
    const storage=await safeStorage();
    const events=await page.evaluate(()=>({queue:window.dataLayer||[],supporting:window.__phaseTwoSupporting||[]}));
    for(const marker of Object.values(sensitive))assert(!JSON.stringify(events).includes(marker),'Synthetic private marker leaked to tracking queue');
    for(const event of events.supporting)assert(Object.keys(event).every(key=>['eventName','eventId','service','fabricPreference','step','publicDesignId','publicPhotoIndex','publicAction'].includes(key)),'Supporting event uses only the existing bounded non-PII contract');
    return {outboundWorkerCalls:0,pageErrors:0,consoleErrors:0,missing:0,unexpectedExternalAttempts:0,storageBytes:storage.length,advertisingTransport:false};
  });
}

async function writeEvidence() {
  report.finishedAt=new Date().toISOString();
  report.status=report.cases.some(row=>row.status==='FAIL')?'FAIL':report.cases.some(row=>row.status==='BLOCKED')?'BLOCKED':'PASS';
  const index=['# Phase Two browser screenshot index','',...report.screenshots.map(s=>'- ['+s.file+']('+s.file+') — '+s.route+' at '+s.width+'px'+(s.fullPage?' (full page)':'')),''];
  fs.writeFileSync(path.join(EVIDENCE,'SCREENSHOTS.md'),index.join('\n'));
  fs.writeFileSync(path.join(EVIDENCE,'results.json'),JSON.stringify(report,null,2)+'\n');
  fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');
  if(report.status!=='PASS')process.exitCode=1;
}

(async()=>{
  fs.mkdirSync(EVIDENCE,{recursive:true});
  try {
    await setup();
    if(['all','navigation'].includes(scope))for(const width of [320,390,768,1440])await runCase('navigation-'+width,()=>navigationChecks(width));
    if(['all','categories'].includes(scope))for(const width of [320,390,768,1440])await runCase('categories-'+width,()=>categoryChecks(width));
    if(['all','navigation'].includes(scope))await runCase('protected-shop',protectedShopChecks);
    if(['all','journey'].includes(scope))await runCase('quotation-journey',()=>journeyChecks());
    if(['all','onsite'].includes(scope))await runCase('onsite-native-page-and-information',()=>onsiteNativeChecks());
    if(['all','onsite'].includes(scope))await runCase('onsite-twelve-rates-and-gates',()=>onsiteChecks());
    if(['all','services'].includes(scope))await runCase('alterations-care-assessment',()=>serviceChecks());
    if(['all','services','submission'].includes(scope))await runCase('website-alterations-care-standard-express',()=>websiteServicePriorityChecks());
    if(['all','submission'].includes(scope))await runCase('website-provider-lifecycle',()=>submissionChecks());
    if(scope==='visual')await runCase('complete-page-visual-captures',()=>completePageVisualChecks());
    if(scope==='media')await runCase('actual-photo-delivery-and-no-javascript',()=>mediaChecks());
    if(['media','media-focus'].includes(scope))await runCase('keyboard-photo-intent',()=>mediaKeyboardChecks());
    if(scope==='media-css')await runCase('browse-css-delivery-snapshots',()=>mediaCSSChecks());
    await finish();
  } catch(error) {report.cases.push({id:'setup-or-runner',status:error instanceof Blocked?'BLOCKED':'FAIL',message:error.message,stack:error.stack});console.error(error);}
  finally {
    await writeEvidence();
    if(browser)await browser.close();if(runtime)await runtime.dispose();
  }
  console.log(JSON.stringify({status:report.status,evidence:EVIDENCE,cases:report.cases.length,screenshots:report.screenshots.length,providerFixtureCalls:report.providerFixtureCalls,realOutboundCalls:report.outboundWorkerCalls}));
})();
