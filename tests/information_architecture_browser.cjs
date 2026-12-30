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
 ['custom-tailoring','/mensuits/'],['custom-tailoring','/womensuits/'],
 ['alterations','/services/alterations/'],['garment-care','/services/garment-care/'],
 ['mobile-fitting','/services/mobile-fitting/'],['vip','/services/vip/'],
];
const shared=[['directory','/customer-information/'],['payments','/payments/'],['benefits','/benefits/'],['shipping','/delivery-and-collection/']];
const report={paymentNotices:[],directoryTopics:[],layer:'Local native Workerd + intercepted Chromium; actual protected compiled Worker/static outputs, synthetic verifier only',views:[],linkClicks:[],keyboard:[],axe:[],errors:[],missing:[],externalAttempts:[],outboundWorkerCalls:0,realSubmissions:false,actualCloudflareDeployment:'NOT TESTED',providerReceipt:'NOT TESTED'};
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
  async function openInformation(){
   const dialog=page.locator('#mrServiceInformation');
   if(!await dialog.evaluate(node=>node.open))await page.locator('[data-service-information-open]').click();
   await dialog.waitFor({state:'visible'});return dialog;
  }
  async function closeInformation(){
   const dialog=page.locator('#mrServiceInformation');
   if(await dialog.evaluate(node=>node.open))await dialog.locator('[data-service-info-close]').click();
   await dialog.waitFor({state:'hidden'});
   await page.waitForFunction(()=>!history.state?.mrServiceInformation);
  }
  async function clickTopic(row,source,width){
   const original=page.url(),dialog=await openInformation();
   if(await dialog.locator('[data-service-info-home]').isHidden())await dialog.locator('[data-service-info-back]').click();
   const destination=dialog.locator('[data-service-info-home] a[data-service-topic="'+row.id+'"]');
   // Secondary policy documents are reached from the full Policies topic.
   if(row.secondary){
    await dialog.locator('[data-service-info-home] a[data-service-topic="policies"]').click();
    await page.waitForFunction(()=>!document.querySelector('[data-service-info-content]').hasAttribute('aria-busy'));
    await dialog.locator('[data-service-info-article] a[data-service-topic="'+row.id+'"]').click();
   }else await destination.click();
   await page.waitForFunction(()=>!document.querySelector('[data-service-info-content]').hasAttribute('aria-busy'));
   assert.equal(page.url(),original,'Information topics must preserve the service URL');
   assert.equal(await dialog.locator('#mrServiceInfoTitle').innerText(),row.label);
   assert.equal(await dialog.locator('[data-service-info-status]').isHidden(),true);
   const article=dialog.locator('[data-service-info-article]');
   assert.equal(await article.locator('header,footer,script,iframe,form,link,style').count(),0,'No second website chrome, controllers or request form');
   const response=await runtime.dispatchFetch(ORIGIN+row.asset,{headers:privateHeaders});
   assert.equal(response.status,200);const payload=await response.json();assert.equal(payload.id,row.id);assert.equal(payload.route,row.route);
   const exact=await article.evaluate((node,html)=>{const template=document.createElement('template');template.innerHTML=html;const clean=value=>value.replace(/\s+/g,' ').trim();return clean(node.textContent)===clean(template.content.textContent);},payload.html);
   assert(exact,'The complete topic text must match its authoritative compiled fragment');
   await dialog.locator('[data-service-info-back]').click();
   // A secondary document returns to its Policies parent, then to topics.
   if(await dialog.locator('[data-service-info-home]').isHidden())await dialog.locator('[data-service-info-back]').click();
   assert.equal(await dialog.locator('[data-service-info-home]').isVisible(),true);
   assert.equal(page.url(),original);
   report.linkClicks.push({source,width,href:row.route,topic:row.id,mode:'same-panel-full-authoritative-fragment',status:'PASS'});
  }
  const anonymousReview=await runtime.dispatchFetch(ORIGIN+'/terms-and-conditions/review/');
  assert.equal(anonymousReview.status,401,'Review document must remain inaccessible without protected authentication');
  assert(!((await anonymousReview.text()).includes('termsPdfDialog')));
  await visit('/terms-and-conditions/');
  assert.equal(await page.locator('#termsPdfDialog[open]').count(),0);
  assert(await page.locator('[data-terms-prospective]').count());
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
  const effectiveFile=fs.readFileSync(path.join(ROOT,'terms-and-conditions/current/index.html'));
  const approved=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/effective-terms.json'),'utf8'));
  assert.equal(createHash('sha256').update(effectiveFile).digest('hex'),approved.current.sha256);
  assert.equal(createHash('sha256').update(fs.readFileSync(path.join(ROOT,approved.historical[0].archiveRoute.slice(1)))).digest('hex'),'fe399bcc00e0bbec9409bb0228a6f50cc4f9c873d13be4fbeb05ba903b00165e');
  const effective=await runtime.dispatchFetch(ORIGIN+'/terms-and-conditions/current/',{headers:privateHeaders});
  assert.equal(effective.status,200);const effectiveHTML=await effective.text();
  const mainOf=html=>html.match(/<main\b[^>]*>[\s\S]*?<\/main>/i)?.[0];
  assert.equal(mainOf(effectiveHTML),mainOf(effectiveFile.toString()),'Contractual clauses remain byte-exact after the private wrapper');
  assert(!effectiveHTML.includes('termsPdfDialog'));
  for(const route of ['/api/selected-design-request','/api/shop-request','/api/shop-order','/api/customer-requests','/api/customer-requests/upload','/api/staff/customer-requests']){
   for(const method of ['GET','POST']){
    const response=await runtime.dispatchFetch(ORIGIN+route,{method,headers:{...privateHeaders,'Content-Type':'application/json'},...(method==='POST'?{body:'{"synthetic":true}'}:{})});
    assert.equal(response.status,503,route);assert.equal((await response.json()).success,false);
   }
  }
  report.policyRoutes={anonymousReview:401,anonymousPdf:401,authenticatedReview:200,authenticatedPdf:200,authenticatedPageImages:manifest.pages.length,documentAndImageHashes:'PASS',rootReview:200,effectiveConsentCompatibilityUnchanged:true,effectiveHtmlSourceHash:'PASS',realApiMethodsHeld:12,reviewActivation:false,status:'PASS'};
  for(const width of [320,390,768,1440]){
   await page.setViewportSize({width,height:900});
   for(const [department,route]of scopes){
    await visit(route);
    const panel=page.locator('[data-service-experience="'+department+'"]');assert.equal(await panel.count(),1,route);
    const summary=panel.locator('[data-service-information-open]');
    assert((await summary.getAttribute('aria-label')).includes('Service Information & Options'));
    assert((await panel.textContent()).includes('Everything you need to know before ordering.'));
    const intro=page.locator('main .service-hero, main .suit-intro, main .p2-category-hero, main .p2-onsite-hero').first();assert.equal(await intro.count(),1);
    assert(await intro.evaluate((node,aside)=>!!(node.compareDocumentPosition(aside)&Node.DOCUMENT_POSITION_FOLLOWING),await panel.elementHandle()),'The persistent component follows the service introduction in source order.');
    const rows=await page.locator('[data-service-experience-config]').evaluate(node=>JSON.parse(node.textContent).topics);
    const ids=rows.map(row=>row.id),hrefs=rows.map(row=>row.route);
    for(const key of ['payments','benefits','delivery','onsite','measurements','policies','privacy','refund','faq','support'])assert(ids.includes(key),route+' '+key);
    assert.equal(ids.includes('fabric'),['custom-tailoring','suits'].includes(department));
    const rect=await summary.boundingBox();assert(rect&&rect.x>=-1&&rect.y>=0&&rect.x+rect.width<=width+2&&rect.y+rect.height<=900,'Persistent assistance remains visible in viewport: '+JSON.stringify({route,width,rect}));
    if(route==='/services/custom-tailoring/')await page.screenshot({path:path.join(OUT,'persistent-information-control-'+width+'.png'),fullPage:false});
    if(width===320){
     await summary.focus();await page.keyboard.press('Enter');await page.locator('#mrServiceInformation[open]').waitFor();
     await page.keyboard.press('Escape');await page.locator('#mrServiceInformation[open]').waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrServiceInformation);
     assert(await summary.evaluate(node=>document.activeElement===node),'Escape restores trigger focus');
     await page.keyboard.press('Space');await page.locator('#mrServiceInformation[open]').waitFor();await closeInformation();
     report.keyboard.push({route,enterOpens:true,spaceOpens:true,escapeCloses:true,focusRestored:true,status:'PASS'});
    }
    await clickTopic(rows.find(row=>row.id==='payments'),route,width);
    if([390,1440].includes(width)){
     if(['/services/custom-tailoring/','/mensuits/','/womensuits/'].includes(route)){
      const notice=page.locator('.tailoring-payment-notice');assert.equal(await notice.count(),1);
      const text=await notice.innerText();const expected=['70%','30%','individually approved','Express'];for(const value of expected)assert(text.includes(value),route+' approved payment exception '+value);assert(/(?:3|three) calendar days/.test(text),route+' approved three-calendar-day settlement deadline');
      assert.equal(await notice.locator('a').getAttribute('href'),'/payments/#advance');report.paymentNotices.push({route,width,status:'PASS'});
     }
     const name=route.split('/').filter(Boolean).join('-');await page.screenshot({path:path.join(OUT,name+'-'+width+'.png'),fullPage:false});
     const axePath=process.env.AXE_SCRIPT||'/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
     if(fs.existsSync(axePath)){
      await page.addScriptTag({path:axePath});
      const violations=await page.evaluate(async()=>(await axe.run('main',{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,impact:v.impact,targets:v.nodes.map(n=>n.target)})));
      report.axe.push({route,width,violations});assert.deepEqual(violations,[],route+' scoped axe at '+width);
     }
     for(const row of rows){const ident=width+':'+row.id;if(row.id==='payments'||visited.has(ident))continue;await clickTopic(row,route,width);visited.add(ident);}
    }
    await closeInformation();
    report.views.push({route,department,width,scopedTopics:hrefs,noOverflow:true,persistentPanel:true,persistentControlBounds:rect,viewportHeight:900,status:'PASS'});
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
    const buttons=page.locator('.service-hub-topics a');assert.equal(await buttons.count(),13);
    const hrefs=await buttons.evaluateAll(nodes=>nodes.map(node=>node.getAttribute('href')));
    for(const [buttonIndex,href] of hrefs.entries()){
     await visit('/customer-information/');
     const expected=new URL(href,ORIGIN);assert.equal(expected.origin,ORIGIN);assert.notEqual(expected.pathname,'/');
     await page.locator('.service-hub-topics a').nth(buttonIndex).click();
     await page.waitForURL(u=>u.pathname===expected.pathname&&u.hash===expected.hash);await page.waitForLoadState('load');
     assert.equal(await page.locator('main h1').count(),1);assert.notEqual(new URL(page.url()).pathname,'/');
     if(expected.hash)assert.equal(await page.locator('[id="'+expected.hash.slice(1)+'"]').count(),1);
     report.linkClicks.push({source:'/customer-information/',width,href,actual:new URL(page.url()).pathname+new URL(page.url()).hash,mode:'dedicated-directory-navigation',status:'PASS'});
    }
    report.directoryTopics.push({width,count:hrefs.length,status:'PASS'});
   }
  }
  assert.equal(report.outboundWorkerCalls,0);assert.deepEqual(report.errors,[]);assert.deepEqual(report.missing,[]);
  assert(!report.externalAttempts.some(x=>/google|facebook|doubleclick|web3forms/i.test(x.origin)),'Protected preview must not even attempt advertising/provider SDKs.');
  report.status='PASS';
 }catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;if(page)try{await page.screenshot({path:path.join(OUT,'failure.png')});}catch{}}
 finally{await browser?.close();await runtime?.dispose();fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({status:report.status,views:report.views.length,linkClicks:report.linkClicks.length,keyboard:report.keyboard.length,paymentNotices:report.paymentNotices.length,directoryTopics:report.directoryTopics,scopedAxeViews:report.axe.length,outboundWorkerCalls:report.outboundWorkerCalls,errors:report.errors,missing:report.missing,failure:report.failure||null,report:path.join(OUT,'results.json')},null,2));}
})();
