/* Local Home/About browser regression. External requests and submissions are blocked. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
// Resolve explicit sourceDesignId relationships through the existing authority;
// a linked project deliberately does not maintain a second photograph array.
const projects=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'scripts');from project_catalog import projects;print(json.dumps(projects()))"],{cwd:path.resolve(__dirname,'..'),encoding:'utf8'}));
assert.equal(new Set(projects.map(item=>item.slug)).size,projects.length);
const legacy=projects.find(item=>item.slug==='legacy-navy-graduation-suit');
assert.equal(legacy.sourceDesignId,'MS-177');assert.equal(legacy.images.length,8);
assert.equal(legacy.images[0].src,'/assets/images/legacy-graduation-03-full-suit.webp');
function browserLibrary(){for(const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']){try{return require(name)}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e}}throw Error('Install the existing Playwright dependency.');}
const {chromium}=browserLibrary();
const restoredHome=require('./homepage_restoration_assertions.cjs');
const BASE=(process.env.REVIEW_BASE_URL||'http://127.0.0.1:8020').replace(/\/$/,''),OUT=process.env.REVIEW_ARTIFACTS||path.join(__dirname,'../artifacts/home-about-customer-experience');
const widths=[320,390,768,1440],results={layer:'Local Chromium; all external traffic blocked',widths,views:[],axe:[],errors:[],missing:[],realSubmissions:false};
const axeCandidates=[process.env.AXE_PATH,'/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js'].filter(Boolean);let axePath=axeCandidates.find(p=>fs.existsSync(p));
if(!axePath){try{axePath=require.resolve('axe-core/axe.min.js')}catch{}}
(async()=>{fs.mkdirSync(OUT,{recursive:true});const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox']});try{
 const context=await browser.newContext({reducedMotion:'reduce'});
 await context.route('**/*',r=>new URL(r.request().url()).origin===BASE?r.continue():r.abort());
 const page=await context.newPage();page.on('pageerror',e=>results.errors.push(e.message));page.on('response',r=>{if(r.url().startsWith(BASE)&&r.status()>=400)results.missing.push({url:r.url(),status:r.status()})});
 for(const width of widths){
  await page.setViewportSize({width,height:900});await page.goto(BASE+'/',{waitUntil:'domcontentloaded'});
  await restoredHome.structure(page);await restoredHome.motion(page,true);
  // Main's restored acquisition layout links to the authoritative completed-work
  // destination; inspect the same permission-gated original project there.
  await page.goto(BASE+'/our-work/',{waitUntil:'domcontentloaded'});
  const feature=page.locator('.work-project>a').first();await feature.scrollIntoViewIfNeeded();await page.waitForFunction(()=>{const image=document.querySelector('.work-project>a img');return image?.complete&&image.naturalWidth>1&&image.currentSrc&&!/^data:/i.test(image.currentSrc)&&!image.hasAttribute('data-image-pending');});await feature.locator('img').evaluate(i=>i.decode());
  const href=await feature.getAttribute('href'),projectSlug=href.split('/').filter(Boolean).at(-1);
  const project=projects.find(item=>item.slug===projectSlug);
  assert.equal(projectSlug,projects[0].slug,'The newest eligible completed family leads Our Work');
  assert(project?.published&&project.completedWorkEvidence&&project.publicationPermission?.approved===true,'completed-work destination remains evidence/permission gated');
  assert.equal(href,'/our-work/'+projectSlug+'/');
  const photo=feature.locator('img'),originals=project.images.map(image=>image.src);
  const urls=await photo.evaluate(image=>[image.getAttribute('src'),image.getAttribute('srcset')||''].join(' '));
  assert(originals.some(src=>decodeURIComponent(urls).includes(src)),'original approved project photograph remains available');
  assert(await photo.getAttribute('alt'));assert.equal(await photo.evaluate(i=>getComputedStyle(i).objectFit),'contain');
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'home overflow '+width);
  if([390,1440].includes(width))await feature.screenshot({path:path.join(OUT,'verified-project-'+width+'.png')});
  await page.goto(BASE+'/',{waitUntil:'domcontentloaded'});
  if([390,1440].includes(width))await page.screenshot({path:path.join(OUT,'homepage-'+width+'.png'),fullPage:true});
  results.views.push({page:'Home',width,status:'PASS'});

  await page.goto(BASE+'/about/',{waitUntil:'domcontentloaded'});const text=await page.locator('main').innerText();
  assert.equal(await page.locator('h1').count(),1);for(const title of ['Our Story','Our Mission','Our Vision','What We Stand For','Our Services','Company Information'])assert(text.toLowerCase().includes(title.toLowerCase()),title);
  assert(text.includes('Mr Sewing Fashion')&&text.includes('NINKONIYUMUTWARE NEXUS LTD')&&text.includes('Kigali, Rwanda'));
  assert(!/CEO|Chief Executive|Founder|pending.owner|placeholder|test biography|2019|father/i.test(text),'no unsupported leadership/history/developer copy');
  assert.equal(await page.locator('.about-leadership').count(),0,'unapproved profile stays entirely absent');
  assert.equal(await page.locator('.about-values li').count(),5);assert.equal(await page.locator('.about-services article').count(),6);
  assert.deepEqual(await page.locator('.about-services a').evaluateAll(a=>a.map(x=>{const u=new URL(x.href);return u.pathname+u.hash;})),['/services/custom-tailoring/','/suits/','/services/alterations/','/services/garment-care/','/customer-information/#on-site','/customer-information/#vip']);
  assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'),'https://mrsewingfashion.com/about/');
  const schema=JSON.parse(await page.locator('script[type="application/ld+json"]').first().textContent());assert(!JSON.stringify(schema).match(/foundingDate|"founder"|aggregateRating/));
  const logo=page.locator('.about-company-mark img');await logo.scrollIntoViewIfNeeded();await page.waitForFunction(()=>{const image=document.querySelector('.about-company-mark img');return image?.complete&&image.naturalWidth>1&&image.currentSrc&&!/^data:/i.test(image.currentSrc)&&!image.hasAttribute('data-image-pending');});await logo.evaluate(i=>i.decode());assert((await logo.boundingBox()).width<=141,'operating-company logo is subordinate');
  const picker=page.locator('[data-service-picker]');assert.equal(await picker.count(),1);await picker.locator('summary').focus();await page.keyboard.press('Enter');assert(await picker.evaluate(e=>e.open));
  assert.equal(await picker.locator('a').count(),4);await page.keyboard.press('ArrowDown');assert(await picker.locator('a').first().evaluate(e=>e===document.activeElement));await page.keyboard.press('Escape');assert(!(await picker.evaluate(e=>e.open)));
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'About overflow '+width);
  if([390,1440].includes(width)){await page.screenshot({path:path.join(OUT,'about-'+width+'.png'),fullPage:true});if(axePath){await page.addScriptTag({path:axePath});const violations=await page.evaluate(async()=>{const r=await axe.run(document.querySelector('main'),{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}});return r.violations.map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)}))});results.axe.push({page:'About',width,violations});assert.equal(violations.length,0,JSON.stringify(violations));}}
  results.views.push({page:'About',width,status:'PASS'});
 }
 assert.deepEqual(results.errors,[]);assert.deepEqual(results.missing,[]);
 results.axeStatus=axePath?'PASS':'NOT TESTED — axe-core unavailable';results.status='PASS';
}finally{await browser.close();fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(results,null,2));}
console.log(JSON.stringify(results,null,2));})().catch(e=>{results.status='FAIL';results.failure=e.message;fs.mkdirSync(OUT,{recursive:true});fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(results,null,2));console.error(e);process.exitCode=1});
