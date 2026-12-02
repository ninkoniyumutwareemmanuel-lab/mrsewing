/* Real protected Worker + Chromium IA acceptance. Synthetic auth and blocked
 * external transports only; no enquiries, pixels or advertising events are sent.
 */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {randomBytes,createHash}=require('node:crypto');
const ROOT=path.resolve(__dirname,'..');
const ORIGIN='https://mrsewing-staging.pages.dev';
const OUT=process.env.REVIEW_ARTIFACTS||'/tmp/mrsewing-information-architecture';
function dependency(names){for(const name of names){try{return require(name);}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;}}throw Error('Existing test dependency unavailable.');}
const {Miniflare,convertV4MiniflareOptions}=dependency(['miniflare','/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare']);
const {chromium}=dependency(['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']);
const compiled=fs.readFileSync(path.join(ROOT,'_worker.js'),'utf8');
const match=compiled.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);
assert(match,'Build the protected preview before this check.');
const config=JSON.parse(match[1]);
const key=randomBytes(32).toString('base64url');
const script=compiled.replace(config.tokenSha256,createHash('sha256').update(key).digest('hex'));
assert(!script.includes(key));
const scopes=[
 ['custom-tailoring','/services/custom-tailoring/'],['suits','/suits/'],
 ['suits','/mensuits/'],['suits','/womensuits/'],
 ['alterations','/services/alterations/'],['garment-care','/services/garment-care/'],
 ['mobile-fitting','/services/mobile-fitting/'],['vip','/services/vip/'],
];
const shared=[['directory','/customer-information/'],['payments','/payments/'],['benefits','/benefits/'],['shipping','/delivery-and-collection/']];
const report={layer:'Local native Workerd + intercepted Chromium; actual protected compiled Worker/static outputs, synthetic verifier only',views:[],linkClicks:[],keyboard:[],axe:[],errors:[],missing:[],externalAttempts:[],outboundWorkerCalls:0,realSubmissions:false,actualCloudflareDeployment:'NOT TESTED',providerReceipt:'NOT TESTED'};
let runtime,browser,page;
function guard(response){const h=response.headers();assert.match(h['x-robots-tag'],/noindex.*noarchive/);assert.match(h['cache-control'],/no-store/);assert.equal(h['referrer-policy'],'no-referrer');assert.match(h['content-security-policy'],/connect-src 'self'/);assert.match(h['content-security-policy'],/form-action 'none'/);}
async function assets(request){assert(['GET','HEAD'].includes(request.method));let relative=decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');if(!relative||relative.endsWith('/'))relative+='index.html';const target=path.resolve(ROOT,relative);assert(target.startsWith(ROOT+path.sep));assert(Object.hasOwn(config.assets,relative),'Unknown sources may not reach ASSETS.');return new Response(request.method==='HEAD'?null:fs.readFileSync(target),{headers:{'Content-Type':config.assets[relative].type}});}
(async()=>{
 fs.mkdirSync(OUT,{recursive:true});
 try{
  runtime=new Miniflare(convertV4MiniflareOptions({modules:true,script,compatibilityDate:'2026-11-01',host:'127.0.0.1',port:0,serviceBindings:{ASSETS:assets},outboundService:async()=>{report.outboundWorkerCalls++;return new Response('External transport disabled',{status:503});}}));
  await runtime.ready;
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||'/usr/bin/chromium',args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:390,height:900},reducedMotion:'reduce',hasTouch:true,timezoneId:'Africa/Kigali'});
  await context.route('**/*',async route=>{
   const request=route.request(),url=new URL(request.url());
   if(url.origin!==ORIGIN){report.externalAttempts.push({origin:url.origin,path:url.pathname});return route.abort();}
   assert(['GET','HEAD'].includes(request.method())||(request.method()==='POST'&&url.pathname==='/__preview/session'),'Only synthetic preview authentication may write.');
   const response=await runtime.dispatchFetch(request.url(),{method:request.method(),headers:await request.allHeaders(),...(request.method()==='POST'?{body:request.postDataBuffer()}:{}),redirect:'manual'});
   const headers=Object.fromEntries(response.headers);delete headers['transfer-encoding'];delete headers.connection;
   await route.fulfill({status:response.status,headers,body:Buffer.from(await response.arrayBuffer())});
  });
  page=await context.newPage();
  page.on('pageerror',e=>report.errors.push({url:page.url(),message:e.message}));
  page.on('response',response=>{const u=new URL(response.url());if(u.origin===ORIGIN&&response.status()>=400&&!['/','/__preview/session','/rebuild-review/'].includes(u.pathname))report.missing.push({path:u.pathname,status:response.status()});});
  try{await page.goto(ORIGIN+'/rebuild-review/#review='+key,{waitUntil:'domcontentloaded'});}catch(e){if(!/ERR_ABORTED/.test(e.message))throw e;}
  await page.waitForURL(u=>u.pathname==='/'&&!u.hash);await page.locator('#hero-title').waitFor();
  const cookie=(await context.cookies(ORIGIN)).find(c=>c.name==='__Host-ms-preview');assert(cookie?.secure&&cookie.httpOnly&&cookie.sameSite==='Strict');
  report.authentication='PASS: actual Worker exchanges synthetic fragment for Secure HttpOnly Strict cookie; browser key removed';
  const visited=new Set();
  async function visit(route){const response=await page.goto(ORIGIN+route,{waitUntil:'load'});assert.equal(response.status(),200,route);guard(response);assert.equal(await page.locator('main h1').count(),1,route);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Overflow: '+route);return response;}
  async function clickDestination(href,source,width){
   const expected=new URL(href,ORIGIN);assert.equal(expected.origin,ORIGIN);assert.notEqual(expected.pathname,'/');
   const panel=page.locator('.service-information-panel');if(!await panel.evaluate(d=>d.open))await panel.locator('summary').click();
   const destination=page.locator('.service-information-panel a[href="'+href+'"]');assert.equal(await destination.count(),1);
   await destination.click();await page.waitForURL(u=>u.pathname===expected.pathname&&u.hash===expected.hash);await page.waitForLoadState('load');
   assert.equal(await page.locator('main h1').count(),1);assert.notEqual(new URL(page.url()).pathname,'/');
   if(expected.hash)assert.equal(await page.locator('[id="'+expected.hash.slice(1)+'"]').count(),1);
   report.linkClicks.push({source,width,href,actual:new URL(page.url()).pathname+new URL(page.url()).hash,status:'PASS'});
  }
  const anonymousReview=await runtime.dispatchFetch(ORIGIN+'/terms-and-conditions/review/');
  assert.equal(anonymousReview.status,401,'Review document must remain inaccessible without protected authentication');
  assert(!((await anonymousReview.text()).includes('termsPdfDialog')));
  await visit('/terms-and-conditions/');
  assert.equal(await page.locator('#termsPdfDialog').count(),0);
  assert((await page.locator('main').innerText()).includes('Identity and scope'));
  await visit('/terms-and-conditions/review/');
  assert.equal(await page.locator('#termsPdfDialog[open]').count(),1);
  const entry=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/policy-documents.json'),'utf8')).documents['terms-and-conditions'].receivedVersions.at(-1);
  const manifest=JSON.parse(fs.readFileSync(path.join(ROOT,'assets/policy-documents/terms-and-conditions/pages/manifest.json'),'utf8'));
  const session=(await context.cookies(ORIGIN)).find(row=>row.name==='__Host-ms-preview');assert(session?.httpOnly&&session.secure);
  const privateHeaders={Cookie:session.name+'='+session.value};
  assert.equal((await runtime.dispatchFetch(ORIGIN+entry.publishedPath)).status,401,'Review PDF must require authentication too');
  const doc=await runtime.dispatchFetch(ORIGIN+entry.publishedPath,{headers:privateHeaders});assert.equal(doc.status,200);assert.equal(doc.headers.get('content-type'),'application/pdf');assert.match(doc.headers.get('x-robots-tag'),/noindex/);assert.match(doc.headers.get('cache-control'),/no-store/);
  assert.equal(createHash('sha256').update(Buffer.from(await doc.arrayBuffer())).digest('hex'),entry.sha256);
  for(const image of manifest.pages){const response=await runtime.dispatchFetch(ORIGIN+image.path,{headers:privateHeaders});assert.equal(response.status,200);assert.match(response.headers.get('content-type'),/^image\/png/);assert.match(response.headers.get('content-security-policy'),/connect-src 'self'/);assert.equal(createHash('sha256').update(Buffer.from(await response.arrayBuffer())).digest('hex'),image.sha256);}
  report.policyRoutes={anonymousReview:401,anonymousPdf:401,authenticatedReview:200,authenticatedPdf:200,authenticatedPageImages:manifest.pages.length,documentAndImageHashes:'PASS',effectiveRoot:200,reviewActivation:false,status:'PASS'};
  for(const width of [320,390,768,1440]){
   await page.setViewportSize({width,height:900});
   for(const [department,route]of scopes){
    await visit(route);
    const panel=page.locator('[data-service-information="'+department+'"]');assert.equal(await panel.count(),1,route);
    assert((await panel.innerText()).includes('Everything you need to know before ordering.'));
    const details=panel.locator('details'),summary=panel.locator('summary');assert.equal(await details.evaluate(d=>d.open),false);
    const intro=page.locator('main .service-hero, main .suit-intro').first();assert.equal(await intro.count(),1);
    assert(await intro.evaluate((node,aside)=>!!(node.compareDocumentPosition(aside)&Node.DOCUMENT_POSITION_FOLLOWING),await panel.elementHandle()),'Panel must follow service introduction/actions.');
    if(width===320){await summary.focus();await page.keyboard.press('Enter');assert(await details.evaluate(d=>d.open));await page.keyboard.press('Space');assert.equal(await details.evaluate(d=>d.open),false);report.keyboard.push({route,enterOpens:true,spaceCloses:true,status:'PASS'});}
    await summary.click();assert(await details.evaluate(d=>d.open));
    const hrefs=await panel.locator('a').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')));
    assert(hrefs.includes('/payments/'));assert(hrefs.includes('/terms-and-conditions/current/'));assert(hrefs.includes('/refund-policy/'));assert(hrefs.includes('/privacy-policy/'));
    assert.equal(hrefs.includes('/benefits/'),['custom-tailoring','suits','garment-care'].includes(department));
    const rect=await panel.boundingBox();const main=await page.locator('.service-information-main').boundingBox();
    if(width>=1100)assert(rect.x>=main.x+main.width-2,'Desktop information panel must be beside service information.');
    else assert(rect.y+rect.height<=main.y+2,'Mobile/tablet panel must precede service details.');
    await panel.locator('a[href="/payments/"]').focus();assert(await panel.locator('a[href="/payments/"]').evaluate(n=>document.activeElement===n));
    if([390,1440].includes(width)){
     await page.evaluate(()=>scrollTo(0,0));
     const name=route.split('/').filter(Boolean).join('-');await page.screenshot({path:path.join(OUT,name+'-'+width+'.png'),fullPage:false});
     const axePath=process.env.AXE_SCRIPT||'/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
     if(fs.existsSync(axePath)){
      await page.addScriptTag({path:axePath});
      const violations=await page.evaluate(async()=>(await axe.run('main',{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,impact:v.impact,targets:v.nodes.map(n=>n.target)})));
      report.axe.push({route,width,violations});assert.deepEqual(violations,[],route+' scoped axe at '+width);
     }
     // Every panel link is clicked at least once in each primary viewport.
     // Shared hrefs use the same component, so duplicate sources need not
     // generate repeated requests to prove the same destination contract.
     for(const href of hrefs){const ident=width+':'+href;if(visited.has(ident))continue;await visit(route);await clickDestination(href,route,width);visited.add(ident);}
    }
    report.views.push({route,department,width,scopedTopics:hrefs,noOverflow:true,prominentPanel:true,status:'PASS'});
   }
   for(const [name,route]of shared){
    await visit(route);
    const canonical=await page.locator('link[rel="canonical"]').getAttribute('href');assert.equal(canonical,'https://mrsewingfashion.com'+route);
    if([390,1440].includes(width)){
     const axePath=process.env.AXE_SCRIPT||'/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
     if(fs.existsSync(axePath)){await page.addScriptTag({path:axePath});const violations=await page.evaluate(async()=>(await axe.run('main',{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,impact:v.impact,targets:v.nodes.map(n=>n.target)})));report.axe.push({route,width,violations});assert.deepEqual(violations,[],route+' scoped axe at '+width);}
     await page.screenshot({path:path.join(OUT,name+'-'+width+'.png'),fullPage:true});
    }
    report.views.push({route,width,canonical,noOverflow:true,status:'PASS'});
   }
   if([390,1440].includes(width)){
    await visit('/customer-information/');
    const hrefs=await page.locator('.service-directory-grid a').evaluateAll(nodes=>[...new Set(nodes.map(n=>n.getAttribute('href')))]);
    for(const href of hrefs){
     const ident=width+':'+href;if(visited.has(ident))continue;
     await visit('/customer-information/');
     const expected=new URL(href,ORIGIN);assert.equal(expected.origin,ORIGIN);assert.notEqual(expected.pathname,'/');
     await page.locator('.service-directory-grid a[href="'+href+'"]').first().click();
     await page.waitForURL(u=>u.pathname===expected.pathname&&u.hash===expected.hash);await page.waitForLoadState('load');
     assert.equal(await page.locator('main h1').count(),1);assert.notEqual(new URL(page.url()).pathname,'/');
     if(expected.hash)assert.equal(await page.locator('[id="'+expected.hash.slice(1)+'"]').count(),1);
     report.linkClicks.push({source:'/customer-information/',width,href,actual:new URL(page.url()).pathname+new URL(page.url()).hash,status:'PASS'});visited.add(ident);
    }
   }
  }
  assert.equal(report.outboundWorkerCalls,0);assert.deepEqual(report.errors,[]);assert.deepEqual(report.missing,[]);
  assert(!report.externalAttempts.some(x=>/google|facebook|doubleclick|web3forms/i.test(x.origin)),'Protected preview must not even attempt advertising/provider SDKs.');
  report.status='PASS';
 }catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;if(page)try{await page.screenshot({path:path.join(OUT,'failure.png')});}catch{}}
 finally{await browser?.close();await runtime?.dispose();fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,views:report.views.length,linkClicks:report.linkClicks.length,keyboard:report.keyboard.length,scopedAxeViews:report.axe.length,outboundWorkerCalls:report.outboundWorkerCalls,errors:report.errors,missing:report.missing,failure:report.failure||null,report:path.join(OUT,'results.json')},null,2));}
})();
