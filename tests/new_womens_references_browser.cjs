/* Owner-approved references: actual local Chromium, all external traffic blocked. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto'),{execFileSync}=require('node:child_process');
const {chromium}=(()=>{for(const name of [process.env.PLAYWRIGHT_MODULE,'playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core'].filter(Boolean)){try{return require(name);}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;}}throw Error('Existing browser dependency unavailable');})();
const ROOT=path.resolve(__dirname,'..'),BASE=process.env.REVIEW_BASE_URL||'http://127.0.0.1:8020',OUT=process.env.REVIEW_ARTIFACTS||'/tmp/mrsewing-new-womens-references';
const source=require('../_data/collection-designs.json').designs;
const restoredHome=require('./homepage_restoration_assertions.cjs');
const ids=['MS-174','MS-175','MS-176'],records=ids.map(id=>source.find(d=>d.id===id));
const prompt=require('../_data/clothing-category-config.json').referenceEnquiryPrompt;
const allPublished=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'scripts');from build_collections import load;print(json.dumps([item['id'] for item in load()[0]]))"],{cwd:ROOT,encoding:'utf8'}));
for(const id of [...ids,'MS-177'])assert(allPublished.includes(id),'Preserved approved publication '+id);
async function viewedPhoto(image){await image.scrollIntoViewIfNeeded();await image.page().waitForFunction(n=>!n.hasAttribute('data-image-pending')&&n.complete&&n.naturalWidth>0&&n.currentSrc&&!n.currentSrc.startsWith('data:'),await image.elementHandle());await image.evaluate(n=>n.decode());assert(await image.evaluate(n=>n.complete&&n.naturalWidth>0&&!n.currentSrc.startsWith('data:')),'Viewed photograph decodes its real source');}
const report={layer:'Local Chromium; external providers and advertising blocked',views:[],errors:[],missing:[],outbound:[],realSubmissions:false};
(async()=>{fs.mkdirSync(OUT,{recursive:true});const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||'/usr/bin/chromium',args:['--no-sandbox']});
try{
 const context=await browser.newContext({viewport:{width:390,height:900},reducedMotion:'reduce'});
 await context.route('**/*',route=>{if(new URL(route.request().url()).origin!==new URL(BASE).origin){report.outbound.push(new URL(route.request().url()).origin);return route.abort();}assert.equal(route.request().method(),'GET','This test must not submit enquiries');return route.continue();});
 const page=await context.newPage();page.on('pageerror',e=>report.errors.push(e.message));page.on('response',r=>{if(r.url().startsWith(BASE)&&r.status()>=400)report.missing.push({url:r.url(),status:r.status()});});
 for(const width of [320,390,768,1440]){
  await page.setViewportSize({width,height:900});
  await page.goto(BASE+'/collections/?gender=women',{waitUntil:'load'});
  await page.waitForFunction(()=>document.querySelector('#design-grid article')?.dataset.id==='MS-174');
  assert.deepEqual(await page.locator('#design-grid article').evaluateAll(ns=>ns.slice(0,3).map(n=>n.dataset.id)),ids);
  assert.deepEqual(await page.locator('#design-grid article img').evaluateAll(ns=>ns.slice(0,3).map(n=>getComputedStyle(n).objectFit)),['contain','contain','contain']);
  assert.equal(await page.locator('#design-grid img[fetchpriority="high"]').count(),1);
  await page.locator('#design-search').fill('Lavender Elegance');await page.waitForFunction(()=>document.querySelectorAll('#design-grid article').length===1);
  assert.equal(await page.locator('#design-grid article').getAttribute('data-id'),'MS-176');
  await page.locator('.show-filter-panel summary').click();
  await page.locator('#clear-filters').click();await page.waitForFunction(()=>document.querySelectorAll('#design-grid article').length>1);
  let shown=await page.locator('#design-grid article').count();
  assert.deepEqual(await page.locator('#design-grid article').evaluateAll(ns=>ns.map(n=>n.dataset.id)),allPublished.slice(0,shown),'Clear filters restores the first source-ordered All Designs page');
  let morePages=0;
  while(await page.locator('#load-more').isVisible()){
   assert(morePages++<allPublished.length,'Pagination must finish within the eligible source size');
   await page.locator('#load-more').click();await page.waitForFunction(previous=>document.querySelectorAll('#design-grid article').length>previous,shown);
   shown=await page.locator('#design-grid article').count();
   assert.deepEqual(await page.locator('#design-grid article').evaluateAll(ns=>ns.map(n=>n.dataset.id)),allPublished.slice(0,shown),'Publication sorting occurs before pagination');
  }
  assert.deepEqual(await page.locator('#design-grid article').evaluateAll(ns=>ns.map(n=>n.dataset.id)),allPublished,'All eligible designs remain available after loading each page');
  await page.screenshot({path:path.join(OUT,'showroom-'+width+'.png')});report.views.push({width,page:'Showroom',ordering:'PASS',containment:'PASS',searchReset:'PASS'});
  await page.goto(BASE+'/',{waitUntil:'load'});
  await restoredHome.structure(page);
  const latest=page.locator('[data-moving-gallery][data-gallery-title="Women\'s Suits"]');
  const photographs=latest.locator('.moving-gallery-card:not([aria-hidden="true"])');
  assert.deepEqual(await photographs.evaluateAll(ns=>ns.slice(0,3).map(n=>n.dataset.reference)),ids);
  assert((await page.locator('#suit-collections .reference-enquiry-prompt').innerText()).includes(prompt));
  assert.deepEqual(await photographs.evaluateAll(ns=>ns.slice(0,3).map(n=>decodeURI(n.dataset.photoSource))),records.map(d=>decodeURI(d.images[0].src)),'Original women photographs/backgrounds are retained, without replacements');
  assert.deepEqual(await photographs.locator('img').evaluateAll(ns=>ns.slice(0,3).map(n=>getComputedStyle(n).objectFit)),['contain','contain','contain'],'Approved full-photo framing from source metadata preserves original backgrounds');
  assert.equal(await page.locator('.hero-backdrop img[fetchpriority="high"]').count(),1,'Original Main eager high-priority hero photograph is preserved');
  const beforeEntry=await photographs.locator('img').evaluateAll(ns=>ns.map(n=>({lazy:n.loading==='lazy',pending:n.hasAttribute('data-image-pending'),placeholder:n.getAttribute('src').startsWith('data:'),top:n.closest('[data-moving-gallery]').getBoundingClientRect().top})));
  assert(beforeEntry.every(n=>n.lazy&&n.pending&&n.placeholder&&n.top>900+120),'Below-fold travelling photographs retain native-lazy originals and remain pending before actual entry');
  const nativeOriginals=await photographs.locator('noscript').evaluateAll(ns=>ns.map(n=>new DOMParser().parseFromString(n.textContent,'text/html').querySelector('img')).map(n=>({lazy:n.loading==='lazy',src:n.getAttribute('src'),pending:n.hasAttribute('data-image-pending')})));
  assert.equal(nativeOriginals.length,await photographs.count());assert(nativeOriginals.every(n=>n.lazy&&!n.pending&&!n.src.startsWith('data:')),'Original no-JS photographs preserve real native-lazy sources');
  await restoredHome.motion(page,true);
  for(const image of await photographs.locator('img').all())await viewedPhoto(image);
  await latest.scrollIntoViewIfNeeded();await page.screenshot({path:path.join(OUT,'home-women-'+width+'.png')});report.views.push({width,page:'Home original Women’s Suit Collections',ordering:'PASS',prompt:'PASS',originalPhotographs:'PASS',MainPhotoTreatment:'PASS',MainHeroAndGalleryLoading:'PASS'});
  await page.goto(BASE+'/womensuits/',{waitUntil:'load'});
  assert.deepEqual(await page.locator('.p2-design-card[data-design-id]').evaluateAll(ns=>ns.slice(0,3).map(n=>n.dataset.designId)),ids);
  assert((await page.locator('[data-phase-section="outfit-inspiration"]').innerText()).includes(prompt));
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  const featured=page.locator('#designs');
  for(const img of await featured.locator(ids.map(id=>'.p2-design-card[data-design-id="'+id+'"] img').join(',')).all()){await viewedPhoto(img);assert(await img.evaluate(n=>n.complete&&n.naturalWidth>0),'Every featured original loads when viewed');}
  await featured.evaluate(n=>{const bars=[...document.querySelectorAll('header,.announcement-bar')].map(e=>e.getBoundingClientRect().bottom).filter(v=>v>0&&v<innerHeight/2);const offset=Math.max(110,...bars);window.scrollTo(0,scrollY+n.getBoundingClientRect().top-offset-15);});
  await page.screenshot({path:path.join(OUT,'women-featured-'+width+'.png')});
  if(width<700){await featured.locator(ids.map(id=>'.p2-design-card[data-design-id="'+id+'"] img').join(',')).last().evaluate(n=>window.scrollTo(0,scrollY+n.getBoundingClientRect().top-220));await page.screenshot({path:path.join(OUT,'women-featured-lavender-'+width+'.png')});}
  report.views.push({width,page:'Women’s Suits featured references',ordering:'PASS',overflow:'PASS',allOriginalsDecoded:true});
  for(const d of records){
   const route='/collections/designs/'+d.slug+'/';await page.goto(BASE+route,{waitUntil:'load'});
   assert.equal(await page.locator('main h1').innerText(),d.name);assert.equal(await page.locator('.design-description').innerText(),d.description);
   assert.equal((await page.locator('.design-information .home-eyebrow').textContent()).trim(),'Design Inspiration');
   assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'),'https://mrsewingfashion.com'+route);
   const original=new URL(await page.locator('#open-photo').getAttribute('href'),BASE);assert.equal(decodeURIComponent(original.pathname),d.images[0].src);
   const imageResponse=await page.request.get(original.href);assert.equal(imageResponse.status(),200);assert.equal(crypto.createHash('sha256').update(await imageResponse.body()).digest('hex'),crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT,d.images[0].src.replace(/^\//,'')))).digest('hex'),'The delivered original matches its preserved source bytes');
   const selected=new URL(await page.locator('.design-enquiry').getAttribute('href'),BASE);assert.equal(selected.searchParams.get('design'),d.id);assert.equal(decodeURIComponent(new URL(selected.searchParams.get('photo')).pathname),d.images[0].src);
   await page.locator('#open-photo').click();await page.locator('#photo-viewer[open]').waitFor();assert.equal(decodeURIComponent(new URL(await page.locator('#photo-viewer img').getAttribute('src'),BASE).pathname),d.images[0].src);await page.locator('#close-photo').click();
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await page.screenshot({path:path.join(OUT,d.slug+'-'+width+'.png')});report.views.push({width,page:d.name,description:'EXACT',classification:'Design Inspiration',fullPhoto:'PASS',selectionContext:'PASS'});
  }
 }
 assert.deepEqual(report.errors,[]);assert.deepEqual(report.missing,[]);assert.deepEqual(report.outbound,[]);report.status='PASS';await context.close();
}catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;}finally{await browser.close();fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));}})();
