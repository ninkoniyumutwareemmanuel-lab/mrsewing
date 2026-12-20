/* Gallery/guide browser contracts; localhost fixtures or protected local build only. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const publishedIds=JSON.parse(execFileSync('python',['-c',"import json,sys;sys.path.insert(0,'scripts');from build_collections import load;print(json.dumps([item['id'] for item in load()[0]]))"],{cwd:path.resolve(__dirname,'..'),encoding:'utf8'}));
for(const id of ['MS-174','MS-175','MS-176','MS-177'])assert(publishedIds.includes(id),'Preserved approved publication '+id);
function library() {for (const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']) {try {return require(name)} catch(error) {if(error.code!=='MODULE_NOT_FOUND')throw error}}throw Error('Playwright is unavailable');}
const { chromium } = library();
const BASE = process.env.REVIEW_BASE_URL || 'http://127.0.0.1:8020';
const OUT = process.env.REVIEW_ARTIFACTS || path.resolve(__dirname, '../artifacts/rebuild-gallery-guides');
const results = {layer:'Local Chromium; all external traffic blocked', views:[], errors:[], missing:[], realRequests:false};
(async () => {
  fs.mkdirSync(OUT, {recursive:true});
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_BINARY || (fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined), args:['--no-sandbox']});
  try {
    const nojs = await browser.newContext({javaScriptEnabled:false, viewport:{width:390,height:900}});
    await nojs.route('**/*', route => new URL(route.request().url()).origin === BASE ? route.continue() : route.abort());
    const staticPage = await nojs.newPage();
    await staticPage.goto(BASE + '/collections/');
    const data = await staticPage.locator('#showroom-data').textContent().then(JSON.parse);
    assert.equal(data.designs.length,publishedIds.length,'All source-gated publications remain available');
    assert.deepEqual(data.designs.map(d=>d.id),publishedIds,'Full native gallery follows verified publication ordering');
    assert.deepEqual(await staticPage.locator('#design-grid article').evaluateAll(nodes => nodes.map(n => n.dataset.id)), data.designs.map(d => d.id));
    const nativePhotos=staticPage.locator('#design-grid img:visible');
    assert.equal(await nativePhotos.count(),publishedIds.length,'Every published article exposes exactly one real original/native fallback photograph without JavaScript');
    const nativeEvidence=[];
    for(const [index,article] of (await staticPage.locator('#design-grid article').all()).entries()){
      const design=data.designs[index],image=article.locator('img:visible');
      assert.equal(await image.count(),1,design.id+' one visible photograph');
      assert.equal(await article.locator('.show-card-copy').innerText(),design.name);
      assert.equal(await article.locator('a.design-preview').getAttribute('href'),design.url,'Native photograph preserves its design route');
      await image.scrollIntoViewIfNeeded();
      await staticPage.waitForFunction(n=>n.complete&&n.naturalWidth>0&&n.currentSrc&&!n.currentSrc.startsWith('data:'),await image.elementHandle());
      await image.evaluate(n=>n.decode());
      const photo=await image.evaluate(n=>({src:n.getAttribute('src'),currentSrc:n.currentSrc,pending:n.hasAttribute('data-image-pending'),alt:n.alt,width:n.getAttribute('width'),height:n.getAttribute('height'),candidates:[n.getAttribute('src'),...(n.getAttribute('srcset')||'').split(',').map(v=>v.trim().split(/\s+/)[0]),...[...(n.closest('picture')?.querySelectorAll('source')||[])].flatMap(s=>(s.getAttribute('srcset')||'').split(',').map(v=>v.trim().split(/\s+/)[0]))].filter(Boolean).map(v=>new URL(v,location.href).href)}));
      assert(!photo.pending&&!photo.src.startsWith('data:')&&photo.alt&&photo.width&&photo.height,design.id+' retains a real accessible source with reserved geometry');
      assert(photo.candidates.includes(photo.currentSrc),design.id+' browser selected a preserved native picture candidate');
      nativeEvidence.push({id:design.id,src:photo.src,currentSrc:photo.currentSrc});
    }
    assert.equal(await staticPage.locator('#design-grid img[data-image-pending]:visible').count(),0,'Enhanced placeholders do not replace visible no-JS photographs');
    assert(await staticPage.locator('.show-controls').isHidden());
    assert(!['fixed','sticky'].includes(await staticPage.locator('#site-header,.homepage-header').first().evaluate(n=>getComputedStyle(n).position)),'expanded no-JS navigation must not obstruct garment browsing, with or without its optional wrapper');
    await staticPage.locator('#design-grid article').first().locator('a').click();
    assert.equal(new URL(staticPage.url()).pathname,data.designs[0].url,'first static photograph remains directly clickable');
    for (const design of [data.designs[0], data.designs.at(-1)]) {
      await staticPage.goto(BASE + design.url);
      const target = new URL(await staticPage.locator('.design-enquiry').getAttribute('href'), BASE);
      assert.equal(target.pathname, '/services/custom-tailoring/fabric/');
      assert.equal(target.searchParams.get('design'), design.id);
      assert.equal(target.searchParams.get('photo'), new URL(design.images[0].src, 'https://mrsewingfashion.com').href);
      const original = await staticPage.locator('#open-photo').getAttribute('href');
      await staticPage.locator('#open-photo').click();
      assert.equal(new URL(staticPage.url()).pathname, new URL(original, BASE).pathname);
    }
    results.noJavaScript = {status:'PASS', allPublishedPhotographsAndNames:true,publishedDesignCount:publishedIds.length, visibleDecodedNativePhotographs:nativeEvidence, exactOriginalPhotoRequest:true, fullOriginalLink:true};
    await nojs.close();
    const context = await browser.newContext({reducedMotion:'reduce'});
    await context.route('**/*', route => new URL(route.request().url()).origin === BASE ? route.continue() : route.abort());
    const page = await context.newPage();
    page.on('pageerror', error => results.errors.push(error.message));
    page.on('response', response => {if(response.url().startsWith(BASE) && response.status()>=400)results.missing.push(response.url())});
    const categoryRoutes = ['/mensuits/', '/womensuits/', '/mensuits/single-breasted/', '/mensuits/double-breasted/', '/mensuits/tuxedos-formalwear/', '/mensuits/three-piece/', '/mensuits/kaunda/', '/womensuits/single-breasted/', '/womensuits/double-breasted/', '/womensuits/skirt-suits/', '/womensuits/three-piece/'];
    for (const width of [320,390,768,1440]) {
      await page.setViewportSize({width,height:900});
      for (const route of categoryRoutes) {
        await page.goto(BASE + route);
        assert.equal(await page.locator('main h1').count(), 1);
        const genderLanding=['/mensuits/','/womensuits/'].includes(route);
        if(genderLanding){
          assert.equal(await page.locator('.p2-category-hero [data-quotation-open="garment"]:visible').count(),1,'Category hero opens the approved shared in-page quotation');
          const designRequests=page.locator('main [data-quotation-design]:visible');
          assert(await designRequests.count()>0,'Published category designs retain explicit configuration actions');
          assert((await designRequests.allTextContents()).every(label=>label.trim()==='Request This Design'));
        }else assert.equal(await page.locator('main a[href="/request/custom-tailoring/?suit=1"]:visible').count(),1,'The existing subcategory compatibility quotation route remains available');
        if(genderLanding){
          const tools=page.locator('main [data-service-experience="custom-tailoring"]');assert.equal(await tools.count(),1);
          const originalURL=page.url();await tools.locator('[data-service-information-open]').click();
          const panel=page.locator('#mrServiceInformation[open]');await panel.waitFor();
          await panel.locator('[data-service-info-home] [data-service-topic="payments"]').click();
          await page.waitForFunction(()=>document.querySelector('#mrServiceInformation [data-service-info-status]')?.hidden===true&&document.querySelector('#mrServiceInformation [data-service-info-article]')?.textContent.includes('70%'));
          assert.equal(page.url(),originalURL,'Shared information is displayed without leaving the collection');
          await panel.locator('[data-service-info-close]').click();await panel.waitFor({state:'hidden'});
          await page.waitForFunction(()=>!history.state?.mrServiceInformation);
        }else assert(await page.locator('main a[href="/customer-information/"]').count());
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), route + ' at ' + width);
      }
      for (const route of ['/guides/fabrics/', '/guides/fabrics/wool/', '/measurements/', '/about/', '/services/express-tailoring/']) {
        await page.goto(BASE + route);
        assert.equal(await page.locator('main h1').count(), 1);
        assert(await page.locator('main a[href="/customer-information/"]').count());
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), route + ' at ' + width);
        if (route === '/guides/fabrics/wool/') {
          assert.equal(await page.locator('[name="fg-type"]').count(), 4);
          assert.equal(await page.locator('[name="fg-pattern"]').count(), 17);
          assert.equal(await page.locator('[name="fg-colour"]').count(), 50);
          assert.equal(await page.locator('.fg-showroom img').count(), 0);
        }
        if (route === '/measurements/') assert.equal(await page.locator('.measurement-photo').count(), 11);
      }
      await page.goto(BASE + '/mensuits/');
      for(const image of await page.locator('main img:visible').all()){await image.scrollIntoViewIfNeeded();await page.waitForFunction(n=>!n.hasAttribute('data-image-pending')&&n.complete&&n.naturalWidth>0&&n.currentSrc&&!n.currentSrc.startsWith('data:'),await image.elementHandle());await image.evaluate(n=>n.decode());}
      await page.screenshot({path:path.join(OUT, 'mensuits-' + width + '.png'), fullPage:true});
      results.views.push({width,status:'PASS',categoryRoutes:11,guidesAndSupport:5});
    }
    assert.deepEqual(results.errors, []);
    assert.deepEqual(results.missing, []);
    results.status='PASS';
  } catch (error) {
    results.status='FAIL';results.failure={message:error.message,stack:error.stack};process.exitCode=1;
  } finally {
    fs.writeFileSync(path.join(OUT,'results.json'),JSON.stringify(results,null,2));
    console.log(JSON.stringify(results,null,2));
    await browser.close();
  }
})();
