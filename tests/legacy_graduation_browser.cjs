/* Actual local protected Worker and Chromium publication acceptance.
 * Synthetic preview login only; all vendor/provider transports are denied.
 * No customer enquiry, payment, advertising event or hosted verification.
 */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {createHash,randomBytes}=require('node:crypto');
const ROOT=path.resolve(process.env.REVIEW_COMPILED_ROOT||path.join(__dirname,'..'));
const BASE='https://phase-two-qa.mrsewing-staging.pages.dev';
const OUT=path.resolve(process.env.REVIEW_ARTIFACTS||path.join(ROOT,'artifacts/legacy-graduation'));
const DIR=path.join(OUT,'attempts',new Date().toISOString().replace(/[:.]/g,'-'));
const SLUG='legacy-navy-graduation-suit',ID='MS-177';
const PROJECT='/our-work/'+SLUG+'/',SHOP='/shop/'+SLUG+'/';
const COVER='/assets/images/legacy-graduation-03-full-suit.webp';
const SCOPE=process.env.PHOTO_BROWSER_SCOPE||'all';assert(['all','home','shop','services'].includes(SCOPE));
const hash=value=>createHash('sha256').update(value).digest('hex');
const report={startedAt:new Date().toISOString(),scope:SCOPE,testSourceSha256:hash(fs.readFileSync(__filename)),layer:'Actual local compiled protected Worker + Chromium; synthetic normal authentication and denied external transports',
  realEnquiries:false,realPayments:false,realAdvertisingEvents:false,actualHostedOrigin:'NOT TESTED',
  physicalDevicesAndAssistiveTechnology:'NOT TESTED',handbook:'NOT PROVIDED; no unseen-handbook compliance claim',
  cases:[],screenshots:[],pageErrors:[],consoleErrors:[],expectedAuthenticationConsole:[],missing:[],externalAttempts:[],outboundWorkerCalls:0};
let runtime,browser,page,context,worker,config,key,catalogue;
const assetsByPath=new Map();
function dependency(names){for(const name of names.filter(Boolean)){try{return require(name);}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;}}throw Error('Established local test dependency unavailable');}
function redact(value){return String(value).replaceAll(key||'__NO_SYNTHETIC_KEY__','[redacted]');}
async function asset(request){
  assert(['GET','HEAD'].includes(request.method));
  let relative=decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');
  if(!relative||relative.endsWith('/'))relative+='index.html';
  assert(Object.hasOwn(config.assets,relative),'Unlisted asset: '+relative);
  return new Response(request.method==='HEAD'?null:assetsByPath.get(relative),{headers:{'Content-Type':config.assets[relative].type}});
}
async function runCase(id,work){
  const row={id,startedAt:new Date().toISOString()};
  try{Object.assign(row,await work(),{status:'PASS'});}
  catch(error){row.status='FAIL';row.message=redact(error.message);row.stack=redact(error.stack);
    if(page&&!page.isClosed())try{const file='failure-'+id+'.png';await page.screenshot({path:path.join(DIR,file)});row.screenshot=file;}catch{}
  }
  row.finishedAt=new Date().toISOString();report.cases.push(row);console.log(JSON.stringify({case:id,status:row.status,...(row.message?{message:row.message}:{})}));
  return row;
}
async function shot(name,fullPage=false){
  const file=path.join(DIR,name+'.png');await page.screenshot({path:file,fullPage});
  const bytes=fs.readFileSync(file);report.screenshots.push({name,path:file,bytes:bytes.length,sha256:hash(bytes),viewport:page.viewportSize(),fullPage});
}
function headers(response){
  const h=response.headers();assert.match(h['x-robots-tag']||'',/noindex.*noarchive/);
  assert.match(h['cache-control']||'',/no-store/);assert.equal(h['referrer-policy'],'no-referrer');
}
async function visit(route){
  const response=await page.goto(BASE+route,{waitUntil:'load'});assert.equal(response.status(),200,route);headers(response);
  await page.locator('main h1').waitFor();assert.equal(await page.locator('main h1').count(),1);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'No page overflow: '+route);
  return response;
}
async function decode(locator){
  await locator.scrollIntoViewIfNeeded();
  await locator.evaluate(async image=>{
    const deadline=performance.now()+10000;
    while(image.hasAttribute('data-image-pending')&&performance.now()<deadline)await new Promise(resolve=>setTimeout(resolve,40));
    if(image.hasAttribute('data-image-pending'))throw Error('Photograph remained a scheduled placeholder');
    await image.decode();if(image.naturalWidth<=1)throw Error('Original photograph is not decoded');
  });
}
async function imageSource(locator,expected){
  const image=locator.locator('img').filter({visible:true}).first();await decode(image);
  const actual=await image.evaluate(image=>({src:image.getAttribute('data-image-src')||image.getAttribute('src'),currentSrc:image.currentSrc,width:image.naturalWidth,height:image.naturalHeight,fit:getComputedStyle(image).objectFit}));
  const entry=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/image-delivery.json'),'utf8'))[expected.replace(/^\//,'')]||{};
  const permitted=new Set([expected,...(entry.variants||[]).map(value=>'/'+value.src.replace(/^\//,''))]);
  assert(permitted.has(actual.src),'Approved original/responsive source: '+actual.src);
  assert(permitted.has(new URL(actual.currentSrc).pathname),'Approved decoded photograph: '+actual.currentSrc);
  return {...actual,approvedOriginal:expected};
}
async function settlePage(){
  const saved=await page.evaluate(()=>({x:scrollX,y:scrollY}));
  for(let y=0;y<await page.evaluate(()=>document.documentElement.scrollHeight);y+=700){await page.evaluate(y=>scrollTo(0,y),y);await page.waitForTimeout(35);}
  await page.evaluate(()=>scrollTo(0,document.documentElement.scrollHeight));await page.waitForTimeout(70);
  await page.locator('img:visible').evaluateAll(async nodes=>{
    for(const image of nodes){if(image.hasAttribute('data-image-pending')||!image.complete||image.naturalWidth<=1)continue;try{await image.decode();}catch{}}
  });
  await page.evaluate(p=>scrollTo(p.x,p.y),saved);
}
async function swipe(locator,direction=-1){
  await locator.scrollIntoViewIfNeeded();const box=await locator.boundingBox();assert(box&&box.width>120);
  const x=box.x+box.width*(direction<0?.75:.25),y=box.y+Math.min(box.height/2,150),end=x+direction*Math.min(150,box.width*.5);
  const cdp=await context.newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});
  await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:end,y}]});
  await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await cdp.detach();
}
async function freshContext(width){
  if(context)await context.close();
  context=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce',hasTouch:width<1000,timezoneId:'Africa/Kigali',serviceWorkers:'block'});
  await context.route('**/*',async route=>{
    const request=route.request(),url=new URL(request.url());
    if(url.origin!==BASE){report.externalAttempts.push({origin:url.origin,path:url.pathname,method:request.method()});return route.abort();}
    assert(['GET','HEAD'].includes(request.method())||(request.method()==='POST'&&url.pathname==='/__preview/session'),'Unexpected write denied: '+request.method()+' '+url.pathname);
    const response=await runtime.dispatchFetch(request.url(),{method:request.method(),headers:await request.allHeaders(),...(request.method()==='POST'?{body:request.postDataBuffer()}:{}),redirect:'manual'});
    const responseHeaders=Object.fromEntries(response.headers);delete responseHeaders['transfer-encoding'];delete responseHeaders.connection;
    await route.fulfill({status:response.status,headers:responseHeaders,body:Buffer.from(await response.arrayBuffer())});
  });
  if(context.routeWebSocket)await context.routeWebSocket('**/*',socket=>{report.externalAttempts.push({transport:'websocket',url:redact(socket.url())});socket.close();});
  page=await context.newPage();
  page.on('pageerror',error=>report.pageErrors.push({path:new URL(page.url()).pathname,message:redact(error.message)}));
  page.on('console',message=>{if(message.type()!=='error')return;const row={path:new URL(page.url()).pathname,message:redact(message.text())};
    if(row.path==='/rebuild-review/'&&/401|Unauthorized/.test(row.message))report.expectedAuthenticationConsole.push(row);else report.consoleErrors.push(row);});
  page.on('response',response=>{const url=new URL(response.url());if(url.origin===BASE&&response.status()>=400&&!['/','/__preview/session','/rebuild-review/'].includes(url.pathname))report.missing.push({path:url.pathname,status:response.status()});});
  try{await page.goto(BASE+'/rebuild-review/#review='+key,{waitUntil:'domcontentloaded'});}catch(error){if(!/ERR_ABORTED/.test(error.message))throw error;}
  await page.waitForURL(url=>url.pathname==='/'&&!url.hash);await page.locator('main h1').waitFor();
  const cookie=(await context.cookies(BASE)).find(cookie=>cookie.name==='__Host-ms-preview');assert(cookie?.secure&&cookie.httpOnly&&cookie.sameSite==='Strict');
}
async function catalogueSurfaces(width){
  if(SCOPE==='services'){await serviceSurfaces(width);return;}
  if(SCOPE==='shop'){await shopDetail(width);return;}
  await runCase('home-'+width,async()=>{
    await visit('/');const hero=await page.locator('main h1').innerText();assert.match(hero,/Professional Tailoring/i,'Approved Main homepage heading retained');
    const men=page.locator('#suit-collections .collection-preview').first().locator('[data-reference]').first();assert.equal(await men.getAttribute('data-reference'),ID);await imageSource(men,COVER);
    const newest=page.locator('#suit-collections .collection-preview').first().locator('[data-reference="'+ID+'"]:not([aria-hidden="true"])');
    assert.equal(await newest.count(),8,'All eight photos lead the existing men travelling gallery');
    assert.deepEqual(await newest.evaluateAll(nodes=>nodes.map(node=>node.getAttribute('data-photo-source'))),catalogue.designs.find(d=>d.id===ID).images.map(image=>image.src));
    await settlePage();if([390,1440].includes(width))await shot('home-newest-'+width,true);
    return{width,heroRetained:hero,newestMen:ID,completedProjectPhotosFirst:8,actualComponent:'Existing men travelling photograph gallery',cover:COVER};
  });
  if(SCOPE==='home')return;
  const surfaces=[
    {name:'outfits',route:'/collections/',card:'#design-grid [data-id]',id:'data-id'},
    {name:'mens-suits',route:'/mensuits/',card:'.p2-design-card:not([data-review-fixture])',id:'data-design-id'},
    {name:'double-breasted',route:'/mensuits/double-breasted/',card:'[data-design-id]',id:'data-design-id'},
    {name:'custom-tailoring',route:'/services/custom-tailoring/',card:'#latest-designs [data-design-id]',id:'data-design-id'},
    {name:'shop',route:'/shop/',card:'[data-product-card]',id:'data-reference-design-id'},
    {name:'shop-men',route:'/shop/category/mens-suits/',card:'[data-product-card]',id:'data-reference-design-id'},
  ];
  for(const row of surfaces)await runCase(row.name+'-'+width,async()=>{
    await visit(row.route);const card=page.locator(row.card).first();await card.waitFor();assert.equal(await card.getAttribute(row.id),ID);const image=await imageSource(card,COVER);
    if(row.name.startsWith('shop')){assert.match(await card.innerText(),/Available on Backorder/);assert(!/Available in Stock/.test(await card.innerText()));}
    if([390,1440].includes(width))await shot(row.name+'-newest-'+width);
    return{width,route:row.route,newest:ID,decoded:image};
  });
  await runCase('our-work-'+width,async()=>{
    await visit('/our-work/');const card=page.locator('.work-project').first();assert.equal(await card.locator('a').getAttribute('href'),PROJECT);await imageSource(card,COVER);
    assert.equal(await page.locator('.work-project a[href="'+PROJECT+'"]').count(),1);if([390,1440].includes(width))await shot('our-work-newest-'+width,true);
    return{width,firstProject:SLUG,oneProjectCard:true};
  });
  await serviceSurfaces(width);
  await shopDetail(width);
}
async function serviceSurfaces(width){
  for(const kind of ['graduation','wedding'])await runCase(kind+'-service-'+width,async()=>{
    await visit('/services/'+kind+'-tailoring/');
    const card=page.locator('.service-completed-projects .work-project').first();
    assert.equal(await card.locator('a').getAttribute('href'),PROJECT);
    const decoded=await imageSource(card,COVER);
    await card.evaluate(node=>node.scrollIntoView({block:'center',behavior:'instant'}));
    const geometry=await card.evaluate(card=>{
      const image=card.querySelector('img'),heading=card.querySelector('h3'),style=getComputedStyle(image);
      const box=node=>{const rect=node.getBoundingClientRect();return{x:rect.x,y:rect.y,width:rect.width,height:rect.height,bottom:rect.bottom};};
      return{card:box(card),image:box(image),heading:box(heading),objectFit:style.objectFit,currentSrc:image.currentSrc,viewport:{width:innerWidth,height:innerHeight}};
    });
    const delivery=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/image-delivery.json'),'utf8'))[COVER.slice(1)];
    const selectedPath=new URL(geometry.currentSrc).pathname;
    const selected=delivery.variants.find(row=>'/'+row.src.replace(/^\//,'')===selectedPath);
    const sourceWidth=selected?.width||catalogue.designs.find(design=>design.id===ID).images[0].width;
    assert(geometry.card.width<=400&&geometry.image.width<=400,'Related project must remain a bounded card, not an intrinsic full-size image');
    assert(geometry.image.width<=sourceWidth+.5,'Selected responsive image must not be upscaled');
    assert.equal(geometry.objectFit,'contain','Full garment must be contained');
    assert(geometry.image.height<=geometry.image.width*1.3,'Related photograph remains a compact portrait');
    assert(geometry.heading.y>=geometry.image.bottom-1,'Project title follows the complete photograph');
    assert(geometry.card.y>=-1&&geometry.card.bottom<=geometry.viewport.height+1,'Full photograph and title fit together in the viewport');
    await shot(kind+'-related-project-fixed-'+width);
    await page.evaluate(()=>scrollTo(0,0));await page.waitForTimeout(50);
    await shot(kind+'-related-project-page-fixed-'+width,true);
    return{width,relatedProject:SLUG,decodedOriginal:COVER,selectedSourceWidth:sourceWidth,geometry,fullGarmentAndTitleVisible:true};
  });
}
async function shopDetail(width){
  await runCase('shop-detail-'+width,async()=>{
    await visit(SHOP);assert.equal(await page.locator('.product-gallery a[data-enlarge]').count(),8);
    const sources=await page.locator('.product-gallery a[data-enlarge]').evaluateAll(nodes=>nodes.map(node=>node.getAttribute('href')));assert.deepEqual(sources,catalogue.designs.find(d=>d.id===ID).images.map(i=>i.src));
    assert.equal(await page.locator('[data-completed-project-link]').getAttribute('href'),PROJECT);assert.match(await page.locator('[data-reference-availability]').innerText(),/Available on Backorder/);
    assert.match(await page.locator('[data-reference-photograph-note]').innerText(),/cream trousers/);assert.equal(await page.locator('[data-quotation-design="'+ID+'"]').count(),1);
    assert.equal(await page.locator('form[data-shop-whatsapp-form],a[href="/shop/checkout/"]').count(),0);
    for(const link of await page.locator('.product-gallery a[data-enlarge]').all())await imageSource(link,await link.getAttribute('href'));
    await settlePage();if([390,1440].includes(width)){await page.evaluate(()=>scrollTo(0,0));await shot('shop-eight-photo-detail-'+width,true);}
    await page.locator('[data-quotation-design="'+ID+'"]').click();const dialog=page.locator('#mrUniversalQuotation');await dialog.waitFor({state:'visible'});await decode(dialog.locator('.mr-q-photo-frame img'));
    assert.match(await dialog.locator('.mr-q-configuration-media').innerText(),/Legacy Navy Graduation Suit/);
    if([390,1440].includes(width))await shot('shop-selected-design-configuration-'+width);
    await dialog.getByRole('button',{name:'Close quotation',exact:true}).click();await dialog.waitFor({state:'hidden'});assert.match(await page.locator('.mr-quotation-launcher').innerText(),/\(0\)/);
    return{width,photos:8,oneDesign:true,backorder:true,checkoutAbsent:true};
  });
}
async function projectInteractions(width){
  await runCase('project-eight-photos-'+width,async()=>{
    await visit(PROJECT);const links=page.locator('[data-project-photo]');assert.equal(await links.count(),8);
    const sources=await links.evaluateAll(nodes=>nodes.map(node=>node.getAttribute('href')));assert.deepEqual(sources,catalogue.designs.find(d=>d.id===ID).images.map(i=>i.src));
    assert.equal(sources[0],COVER);for(const link of await links.all())await imageSource(link,await link.getAttribute('href'));
    assert.equal(await page.locator('meta[property="og:image"]').getAttribute('content'),'https://mrsewingfashion.com'+COVER);
    assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'),'https://mrsewingfashion.com'+PROJECT);
    if([390,1440].includes(width)){await page.evaluate(()=>scrollTo(0,0));await shot('project-eight-originals-'+width,true);}
    await links.first().click();const viewer=page.locator('#project-viewer');await viewer.waitFor({state:'visible'});assert.equal(await page.locator('#project-photo-count').innerText(),'1 / 8');
    await page.keyboard.press('ArrowLeft');assert.equal(await page.locator('#project-photo-count').innerText(),'8 / 8');assert.match(await viewer.locator('img').getAttribute('alt'),/cream trousers/i);await decode(viewer.locator('img'));
    if([390,1440].includes(width))await shot('project-viewer-eighth-styling-'+width);
    if(width<1000){await swipe(viewer.locator('img'),-1);await page.waitForFunction(()=>document.getElementById('project-photo-count').textContent==='1 / 8');}
    else{await page.keyboard.press('ArrowRight');assert.equal(await page.locator('#project-photo-count').innerText(),'1 / 8');}
    await page.keyboard.press('Escape');await viewer.waitFor({state:'hidden'});assert(await links.first().evaluate(node=>document.activeElement===node));
    assert.match(await page.locator('.mr-quotation-launcher').innerText(),/\(0\)/);return{width,photos:8,coverFirst:true,keyboardWrap:true,touchSwipe:width<1000,focusRestored:true,viewDoesNotAdd:true};
  });
}
async function quotationInteractions(width){
  await runCase('design-view-configure-add-'+width,async()=>{
    await visit('/mensuits/');const opener=page.locator('[data-quotation-view="'+ID+'"]').first();await opener.scrollIntoViewIfNeeded();const before=await page.evaluate(()=>({x:scrollX,y:scrollY,url:location.href}));await opener.click();
    const dialog=page.locator('#mrUniversalQuotation');await dialog.waitFor({state:'visible'});const frame=dialog.locator('.mr-q-photo-frame');
    assert.match(await dialog.locator('h3').first().innerText(),/Legacy Navy Graduation Suit/);assert.match(await dialog.locator('.mr-q-image-controls').innerText(),/1 of 8/);
    await frame.focus();await page.keyboard.press('ArrowLeft');assert.match(await dialog.locator('.mr-q-image-controls').innerText(),/8 of 8/);assert.match(await frame.locator('img').getAttribute('alt'),/cream trousers/i);await decode(frame.locator('img'));
    await dialog.getByRole('button',{name:'Zoom image',exact:true}).click();assert(await frame.evaluate(node=>node.classList.contains('mr-q-zoomed')));await dialog.getByRole('button',{name:'Fit image',exact:true}).click();
    if([390,1440].includes(width))await shot('universal-eight-angle-viewer-'+width);
    await dialog.getByRole('button',{name:'Close quotation',exact:true}).click();await dialog.waitFor({state:'hidden'});await page.waitForTimeout(80);
    assert.equal(page.url(),before.url);assert(await opener.evaluate(node=>document.activeElement===node));assert(Math.abs((await page.evaluate(()=>scrollY))-before.y)<=2);
    assert.match(await page.locator('.mr-quotation-launcher').innerText(),/\(0\)/);
    await page.locator('[data-quotation-design="'+ID+'"]').first().click();await dialog.waitFor({state:'visible'});
    assert.match(await dialog.locator('.mr-q-configuration-media').innerText(),/Legacy Navy Graduation Suit/);assert.match(await dialog.locator('.mr-q-image-controls').innerText(),/8 of 8/);
    if([390,1440].includes(width))await shot('selected-design-configuration-'+width,true);
    await dialog.getByRole('button',{name:'Add to My Quotation',exact:true}).click();await dialog.waitFor({state:'hidden'});await page.waitForTimeout(80);
    assert.match(await page.locator('.mr-quotation-launcher').innerText(),/\(1\)/);assert.equal(page.url(),before.url);
    await page.locator('.mr-quotation-launcher').click();await dialog.waitFor({state:'visible'});assert.equal(await dialog.locator('.mr-q-item').count(),1);assert.match(await dialog.locator('.mr-q-item').innerText(),/Legacy Navy Graduation Suit/);
    assert(await dialog.getByRole('button',{name:'Have a Quote Here',exact:true}).isVisible());if([390,1440].includes(width))await shot('single-garment-quotation-eight-photos-'+width);
    await dialog.getByRole('button',{name:'Remove',exact:true}).click();assert.equal(await dialog.locator('.mr-q-item').count(),0);await dialog.getByRole('button',{name:'Close quotation',exact:true}).click();
    return{width,sharedViewerPhotos:8,zoom:true,viewOnlyDoesNotAdd:true,closeRestoresContext:true,explicitAdd:true,quotationItems:1,photosNotSeparateProducts:true,removed:true};
  });
}
(async()=>{
  fs.mkdirSync(DIR,{recursive:true});
  try{
    worker=fs.readFileSync(path.join(ROOT,'_worker.js'),'utf8');const match=worker.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);assert(match,'Run the central build first');config=JSON.parse(match[1]);
    const hashes={};for(const relative of Object.keys(config.assets)){const bytes=fs.readFileSync(path.join(ROOT,relative));assetsByPath.set(relative,bytes);hashes[relative]=hash(bytes);}
    catalogue=JSON.parse(assetsByPath.get('assets/universal-quotation-catalogue.json'));const design=catalogue.designs.find(d=>d.id===ID);assert(design&&design.images.length===8,'Actual compiled eight-photo MS177 required');
    report.workerSha256=hash(worker);report.assetSnapshotSha256=hash(JSON.stringify(hashes));report.assetHashes=hashes;report.design={id:ID,photos:design.images.map(i=>({src:i.src,alt:i.alt})),cover:COVER};
    key=randomBytes(32).toString('base64url');const script=worker.replace(config.tokenSha256,hash(key));assert(!script.includes(key));
    const {Miniflare,convertV4MiniflareOptions}=dependency(['miniflare','/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare']);
    runtime=new Miniflare(convertV4MiniflareOptions({modules:true,script,compatibilityDate:'2026-11-01',host:'127.0.0.1',port:0,serviceBindings:{ASSETS:asset},outboundService:async()=>{report.outboundWorkerCalls++;return new Response('External transport denied',{status:503});}}));await runtime.ready;
    const {chromium}=dependency([process.env.PLAYWRIGHT_MODULE,'playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']);browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||'/usr/bin/chromium',args:['--no-sandbox']});
    assert.equal((await runtime.dispatchFetch(BASE+PROJECT)).status,401,'Anonymous protected project denied');report.anonymousDenied=true;
    for(const width of [390,768,1440]){
      await freshContext(width);await catalogueSurfaces(width);if(SCOPE==='all'){await projectInteractions(width);await quotationInteractions(width);}
    }
    const prior=['off-white-graduation-suit','light-grey-and-navy','soft-ivory-tailoring','cobalt-blue-suit','blue-jacket-black-trousers'];
    if(SCOPE==='all')await runCase('older-projects-retained',async()=>{for(const slug of prior)await visit('/our-work/'+slug+'/');return{projects:prior};});
    assert.deepEqual(report.pageErrors,[]);assert.deepEqual(report.consoleErrors,[]);assert.deepEqual(report.missing,[]);assert.deepEqual(report.externalAttempts,[]);assert.equal(report.outboundWorkerCalls,0);
    assert.equal(hash(fs.readFileSync(path.join(ROOT,'_worker.js'))),report.workerSha256,'Compiled Worker changed during test');
    report.status=report.cases.every(row=>row.status==='PASS')?'PASS':'FAIL';if(report.status!=='PASS')process.exitCode=1;
  }catch(error){report.status='FAIL';report.fatal={message:redact(error.message),stack:redact(error.stack)};process.exitCode=1;}
  finally{
    await context?.close();await browser?.close();await runtime?.dispose();report.finishedAt=new Date().toISOString();report.closed=true;
    report.counts=report.cases.reduce((out,row)=>(out[row.status]=(out[row.status]||0)+1,out),{});
    fs.writeFileSync(path.join(DIR,'RESULTS.json'),JSON.stringify(report,null,2)+'\n');fs.writeFileSync(path.join(OUT,'LATEST_RESULTS.json'),JSON.stringify(report,null,2)+'\n');
    console.log(JSON.stringify({status:report.status,counts:report.counts,screenshots:report.screenshots.length,evidence:DIR,fatal:report.fatal?.message}));
  }
})();
