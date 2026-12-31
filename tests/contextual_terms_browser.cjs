/* Focused Chromium controller checks over intercepted fixture pages and the
 * actual immutable agreement / registered PDF renders. Not hosted-origin QA.
 * No customer submission, advertising event or external request is sent. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {chromium}=(()=>{for(const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']){try{return require(name);}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e;}}throw Error('Existing Playwright dependency unavailable');})();
const ROOT=path.resolve(__dirname,'..');
const OUT=process.env.TERMS_BROWSER_EVIDENCE||path.join(ROOT,'artifacts/contextual-terms');
const ORIGIN='https://terms-fixture.invalid';
const render=execFileSync('python',['-c',"import sys;sys.path.insert(0,'scripts');from terms_reader import render;print(render())"],{cwd:ROOT,encoding:'utf8'});
const agreement=require('../_data/effective-terms.json').current;
const current=fs.readFileSync(path.join(ROOT,'terms-and-conditions/current/index.html'));
const registry=require('../_data/policy-documents.json').documents['terms-and-conditions'];
const pdf=registry.receivedVersions.at(-1),manifest=require('../assets/policy-documents/terms-and-conditions/pages/manifest.json');
assert.equal(registry.currentVersion,null);
const report={layer:'Isolated Chromium controller fixtures plus actual preserved agreement/PDF bytes; not compiled-worker or hosted QA',
 realEnquiries:false,realAdvertisingEvents:false,effectivePdf:'BLOCKED: no effective PDF registered',checks:[],errors:[],deniedTransports:[]};
const aliases=['/terms-and-conditions/','/terms-and-conditions','/terms-and-conditions.html','/terms-and-conditions/index.html',
 '/terms-and-conditions/current/','/terms-and-conditions/current/index.html'];
function fixture(nested=false){return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Isolated Terms controller QA</title><style>body{margin:0;padding:16px;font:16px/1.5 Arial}input,textarea{display:block;max-width:90%;margin:8px 0}a,button{display:inline-flex;padding:12px;margin:4px}dialog{padding:8px}</style></head><body><h1>Isolated request fixture</h1><form id="request"><label>Name<input name="name" value="Synthetic Terms QA"></label><label>Email<input id="email" name="email" type="email" value="invalid-for-validity-check"></label><label>Details<textarea name="details">Synthetic in-memory garment and fitting preferences.</textarea></label><label><input id="consent" type="checkbox" name="consent" required>Explicit agreement</label><label><input id="privacy" type="checkbox" name="privacy" checked>Existing privacy choice</label><output id="progress">Step 4 of 6</output>'+aliases.map((href,i)=>'<a id="terms'+i+'" href="'+href+'#6" target="_blank">Read Terms '+i+'</a>').join('')+'<button id="send" type="submit">Do not submit</button></form>'+(nested?'':'<button id="openNested">Open existing request dialog</button><dialog id="requestDialog"><button id="closeNested">Close request</button><iframe title="Existing request" id="requestFrame" src="/request-fixture/" style="display:block;width:100%;height:65vh;border:0"></iframe></dialog>')+'<div style="height:1800px" aria-hidden="true"></div><script>window.syntheticSubmissions=0;document.querySelector("form").addEventListener("submit",e=>{e.preventDefault();window.syntheticSubmissions++});document.getElementById("email").setCustomValidity("Synthetic validation state");'+(nested?'':'document.getElementById("openNested").onclick=()=>document.getElementById("requestDialog").showModal();document.getElementById("closeNested").onclick=()=>document.getElementById("requestDialog").close();')+'</script><script id="mrTermsAgreement" type="application/json">'+JSON.stringify(agreement)+'</script><script src="/assets/contextual-terms.js" defer></script></body></html>';}
function bytes(file){return fs.readFileSync(path.join(ROOT,file));}
function type(file){return ({'.html':'text/html','.js':'application/javascript','.css':'text/css','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.jpeg':'image/jpeg','.svg':'image/svg+xml','.pdf':'application/pdf','.woff2':'font/woff2','.ico':'image/x-icon','.json':'application/json'})[path.extname(file)]||'application/octet-stream';}
async function snapshot(frame){return frame.evaluate(()=>({values:[...document.querySelectorAll('form input,form textarea,form select')].map(n=>({name:n.name,value:n.value,checked:n.checked??null,valid:n.validity.valid,message:n.validationMessage})),step:document.getElementById('progress').textContent,submissions:window.syntheticSubmissions}));}
(async()=>{
 fs.mkdirSync(OUT,{recursive:true});
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_BINARY||'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  for(const width of [320,390,768,1440]){
   const context=await browser.newContext({viewport:{width,height:900},isMobile:width<600,hasTouch:width<600,reducedMotion:'reduce'});
   await context.route('**/*',async route=>{
    const url=new URL(route.request().url());
    if(url.origin!==ORIGIN){report.deniedTransports.push({host:url.hostname,path:url.pathname});return route.abort();}
    if(url.pathname==='/form/')return route.fulfill({status:200,contentType:'text/html',body:fixture()});
    if(url.pathname==='/request-fixture/')return route.fulfill({status:200,contentType:'text/html',body:fixture(true)});
    if(url.pathname===agreement.immutableRoute||url.pathname==='/terms-and-conditions/current/')return route.fulfill({status:200,contentType:'text/html',body:current});
    if(url.pathname==='/terms-and-conditions/review/')return route.fulfill({status:200,contentType:'text/html',body:'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Actual preserved review reader</title><link rel="stylesheet" href="/assets/terms-reader.css"></head><body>'+render+'</body></html>'});
    const key=decodeURIComponent(url.pathname).replace(/^\/+/,''),candidate=path.resolve(ROOT,key);
    if(!candidate.startsWith(ROOT+path.sep)||key.split('/').some(part=>['.git','_data','functions','scripts','tests'].includes(part)))return route.fulfill({status:404,body:'Excluded fixture asset'});
    if(key==='assets/contextual-terms.js'||key==='assets/contextual-terms.css'||key==='assets/terms-reader.js'||key==='assets/terms-reader.css')return route.fulfill({status:200,contentType:type(key),body:bytes((key==='assets/contextual-terms.js'?'assets/':'_templates/')+path.basename(key))});
    if(fs.existsSync(candidate)&&fs.statSync(candidate).isFile())return route.fulfill({status:200,contentType:type(key),body:fs.readFileSync(candidate)});
    return route.fulfill({status:404,body:'Missing fixture asset'});
   });
   const page=await context.newPage();page.on('pageerror',error=>report.errors.push({width,message:error.message}));
   await page.goto(ORIGIN+'/form/',{waitUntil:'load'});
   await page.waitForFunction(()=>!!window.MrTermsReader);
   const reader=page.locator('#mrTermsReader');
   const ready=async(kind='current')=>{
    await page.locator('#mrTermsReader[open][data-document-kind="'+kind+'"]').waitFor();
    await page.waitForFunction(()=>!document.getElementById('mrTermsReaderFrame').hasAttribute('aria-busy'));
    assert.equal(await page.locator('#mrTermsReader[data-document-kind="error"]').count(),0);
   };
   const close=async(method='button')=>{
    if(method==='back')await page.evaluate(()=>history.back());
    else if(method==='escape')await page.frameLocator('#mrTermsReaderFrame').locator('body').press('Escape');
    else await page.getByRole('button',{name:'Close Terms & Conditions',exact:true}).click();
    await reader.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrTermsReader);
   };
   for(const[index,alias]of aliases.entries()){
    const trigger=page.locator('#terms'+index);await trigger.scrollIntoViewIfNeeded();
    const before=await snapshot(page),url=page.url(),scroll=await page.evaluate(()=>({x:scrollX,y:scrollY}));
    await trigger.click();await ready();
    assert.equal(page.url(),url);
    const bounds=await reader.boundingBox();assert(Math.abs(bounds.width-width)<3&&Math.abs(bounds.height-900)<3);
    assert.equal(await page.frameLocator('#mrTermsReaderFrame').locator('#termsPdfDialog').count(),0);
    assert.equal(await page.locator('#consent').isChecked(),false);
    await page.frameLocator('#mrTermsReaderFrame').locator('body').evaluate(()=>scrollTo(0,document.documentElement.scrollHeight));
    assert.equal(await page.locator('#consent').isChecked(),false);
    // Invalid or unrelated postMessages may not close the reader.
    await page.evaluate(()=>dispatchEvent(new MessageEvent('message',{origin:location.origin,source:window,data:{type:'mrsewing:terms-reader-close'}})));
    assert.equal(await reader.isVisible(),true);
    await close(['button','escape','back'][index%3]);
    assert.deepEqual(await snapshot(page),before);
    await page.waitForFunction(index=>document.activeElement?.id==='terms'+index,index);
    await page.waitForFunction(expected=>Math.abs(scrollX-expected.x)<3&&Math.abs(scrollY-expected.y)<3,scroll);
    report.checks.push({width,check:'Known alias retains state, validity, focus and scroll',alias,status:'PASS'});
   }
   await page.locator('#consent').check();const accepted=await snapshot(page);
   await page.locator('#terms0').click();await ready();await close();assert.deepEqual(await snapshot(page),accepted);
   report.checks.push({width,check:'Existing explicit checked agreement is unchanged',status:'PASS'});
   await page.locator('#openNested').click();
   const request=page.frameLocator('#requestFrame');await request.locator('#terms0').waitFor();
   const live=page.frames().find(frame=>new URL(frame.url()).pathname==='/request-fixture/');
   await live.evaluate(()=>window.syntheticIdentity='same-live-request');
   const saved=await snapshot(live);
   for(const method of ['button','escape','back']){
    await request.locator('#terms0').click();await ready();
    assert.equal(await page.locator('#requestDialog[open]').count(),1);
    await close(method);
    assert.deepEqual(await snapshot(live),saved);assert.equal(await live.evaluate(()=>window.syntheticIdentity),'same-live-request');
    assert.equal(await page.locator('#requestDialog[open]').count(),1);
   }
   await page.locator('#closeNested').click();
   report.checks.push({width,check:'Top-level Terms shell preserves live nested request iframe',status:'PASS'});
   await page.evaluate(()=>window.MrTermsReader.open({kind:'review',trigger:document.getElementById('terms0')}));await ready('review');
   const review=page.frameLocator('#mrTermsReaderFrame');await review.locator('#termsPdfDialog[open]').waitFor();
   assert.equal(await review.locator('.terms-popup-page').count(),manifest.pages.length);
   for(let index=0;index<manifest.pages.length;index++){
    const image=review.locator('.terms-popup-page img').nth(index);await image.scrollIntoViewIfNeeded();await image.evaluate(node=>node.decode());
   }
   await review.locator('[data-terms-scroll]').evaluate(node=>node.scrollTop=node.scrollHeight);
   await page.waitForFunction(expected=>document.querySelector('#mrTermsReaderFrame').contentDocument.querySelector('[data-terms-page-number]').textContent===String(expected),manifest.pages.length);
   const initial=await review.locator('[data-terms-pages]').evaluate(node=>node.clientWidth);
   await review.locator('[data-terms-zoom-in]').click();assert((await review.locator('[data-terms-pages]').evaluate(node=>node.clientWidth))>initial);
   await review.locator('[data-terms-zoom-out]').click();assert.equal(await review.locator('[data-terms-pages]').evaluate(node=>node.clientWidth),initial);
   const open=review.getByRole('link',{name:'Open the staging-review PDF in a new tab'}),download=review.getByRole('link',{name:'Download the original staging-review PDF'});
   assert.equal(await open.getAttribute('href'),pdf.publishedPath);assert.equal(await download.getAttribute('href'),pdf.publishedPath);
   const actualHash=await page.evaluate(async relative=>{const response=await fetch(relative);const bytes=await response.arrayBuffer();return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');},pdf.publishedPath);
   assert.equal(actualHash,pdf.sha256);
   if([390,1440].includes(width))await page.screenshot({path:path.join(OUT,'review-reader-'+width+'.png')});
   await review.locator('[data-terms-close]').click();await reader.waitFor({state:'hidden'});await page.waitForFunction(()=>!history.state?.mrTermsReader);
   assert.deepEqual(await snapshot(page),accepted);
   report.checks.push({width,check:'Actual PDF pages, final-page counter, zoom, original open/download bytes and embedded close',pages:manifest.pages.length,status:'PASS'});
   assert.equal(await page.evaluate(()=>window.syntheticSubmissions),0);
   await context.close();
  }
  assert.deepEqual(report.errors,[]);report.status='PASS';
 }catch(error){report.status='FAIL';report.failure=error.stack;throw error;}
 finally{fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(report,null,2)+'\n');await browser.close();}
 console.log('PASS: '+report.checks.length+' four-width Terms controller/state/PDF checks; no real enquiries or advertising events.');
})().catch(error=>{console.error(error);process.exitCode=1;});
