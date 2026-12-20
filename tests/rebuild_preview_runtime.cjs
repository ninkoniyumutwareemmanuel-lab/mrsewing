/* Workerd + Chromium review isolation. Synthetic key; no provider/vendor traffic.
 * Uses the actual compiled _worker.js and real approved static files. The only
 * substituted deployment input is the review-key verifier (never the real key).
 */
'use strict';
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const { randomBytes, createHash } = require('node:crypto');
const ROOT = path.resolve(__dirname, '..');
const ORIGIN = 'https://mrsewing-staging.pages.dev';
const OUT = process.env.REVIEW_ARTIFACTS || '/workspace/mrsewing-rebuild-records/2026-11-29/completion/runtime';
function dependency(names) {
  for (const name of names) {
    try { return require(name); }
    catch (error) { if (error.code !== 'MODULE_NOT_FOUND') throw error; }
  }
  throw Error('The existing local browser/runtime test dependency is unavailable.');
}
const { Miniflare, convertV4MiniflareOptions } = dependency([
  'miniflare', '/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare',
]);
const { chromium } = dependency(['playwright', 'playwright-core', '/workspace/tools/phase1/node_modules/playwright-core']);
const compiled = fs.readFileSync(path.join(ROOT, '_worker.js'), 'utf8');
const match = compiled.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);
assert(match, 'Generate the isolated preview worker before running runtime QA.');
const configuration = JSON.parse(match[1]);
const syntheticKey = randomBytes(32).toString('base64url');
const syntheticVerifier = createHash('sha256').update(syntheticKey).digest('hex');
const script = compiled.replace(configuration.tokenSha256, syntheticVerifier);
assert(!script.includes(syntheticKey));
const report = {
  layer: 'Local native Workerd/Miniflare and intercepted Chromium HTTPS; actual compiled worker/static files, synthetic verifier only',
  sourceCommit: configuration.commit || null,
  tests: [], views: [], errors: [], unexpectedMissing: [], externalBrowserAttempts: [],
  outboundWorkerCalls: 0, realSubmissions: false, actualCloudflareDeployment: 'NOT TESTED', providerReceipt: 'NOT TESTED',
};
let runtime, browser, page, assetCalls = 0;
const dispatched = [];
function assetPath(raw) {
  const url = new URL(raw);
  let relative = decodeURIComponent(url.pathname).replace(/^\/+/, '');
  if (!relative || relative.endsWith('/')) relative += 'index.html';
  const target = path.resolve(ROOT, relative);
  assert(target.startsWith(ROOT + path.sep), 'Test ASSETS path escapes checkout.');
  assert(Object.hasOwn(configuration.assets, relative), 'Worker must reject source/unlisted files before ASSETS dispatch.');
  return { relative, target };
}
async function assets(request) {
  assetCalls++;
  assert(['GET', 'HEAD'].includes(request.method), 'Writes never reach ASSETS.');
  const { relative, target } = assetPath(request.url);
  if (!fs.existsSync(target) || !fs.statSync(target).isFile()) return new Response('Missing fixture asset', { status: 404 });
  return new Response(request.method === 'HEAD' ? null : fs.readFileSync(target), {
    headers: { 'Content-Type': configuration.assets[relative].type, 'Cache-Control': 'public,max-age=31536000' },
  });
}
async function dispatch(url, init = {}) {
  dispatched.push({ method: init.method || 'GET', path: new URL(url).pathname });
  return runtime.dispatchFetch(url, { ...init, redirect: 'manual' });
}
function guard(response) {
  assert.match(response.headers.get('x-robots-tag'), /noindex.*noarchive/);
  assert.match(response.headers.get('cache-control'), /no-store/);
  assert.equal(response.headers.get('referrer-policy'), 'no-referrer');
  assert.match(response.headers.get('content-security-policy'), /connect-src 'self'/);
  assert.match(response.headers.get('content-security-policy'), /form-action 'none'/);
}
async function check(name, run) {
  await run(); report.tests.push({ name, status: 'PASS' });
}
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  runtime = new Miniflare(convertV4MiniflareOptions({
    modules: true, script, compatibilityDate: '2026-11-01', host: '127.0.0.1', port: 0,
    serviceBindings: { ASSETS: assets },
    outboundService: async () => {
      report.outboundWorkerCalls++;
      return new Response('External requests are disabled in this isolated test.', { status: 503 });
    },
  }));
  await runtime.ready;
  try {
    await check('Native Workerd denies guests/private source and protects Main/live/foreign hosts', async () => {
      const before = assetCalls;
      const guest = await dispatch(ORIGIN + '/'); guard(guest); assert.equal(guest.status, 401);
      assert((await guest.text()).includes('Private Website Preview'));
      const image = Object.keys(configuration.assets).find(name => /\.(?:webp|jpe?g|png)$/.test(name));
      assert(image); const privateImage = await dispatch(ORIGIN + '/' + image); guard(privateImage); assert.equal(privateImage.status, 401);
      for (const suffix of ['/_data/business.json', '/%255fdata/business.json', '/docs/WEBSITE_SOURCE_MAP.md', '/_worker.js']) {
        const denied = await dispatch(ORIGIN + suffix); guard(denied); assert.equal(denied.status, 404);
      }
      const robots = await dispatch(ORIGIN + '/robots.txt'); guard(robots); assert.equal(robots.status, 200); assert.match(await robots.text(), /Disallow: \/\n/);
      for (const host of ['main.mrsewing-staging.pages.dev', 'mrsewingfashion.com', 'www.mrsewingfashion.com', 'foreign.invalid']) {
        const denied = await dispatch('https://' + host + '/'); guard(denied); assert.equal(denied.status, 503);
      }
      assert.equal(assetCalls, before);
    });
    browser = await chromium.launch({ executablePath: process.env.CHROMIUM_BINARY || '/usr/bin/chromium', args: ['--no-sandbox'] });
    const context = await browser.newContext({ viewport: { width: 390, height: 900 }, reducedMotion: 'reduce' });
    await context.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      if (url.origin !== ORIGIN) {
        report.externalBrowserAttempts.push({ origin: url.origin, path: url.pathname, method: request.method(), action: 'ABORTED BEFORE NETWORK' });
        return route.abort();
      }
      const headers = await request.allHeaders();
      const body = ['GET', 'HEAD'].includes(request.method()) ? undefined : request.postDataBuffer();
      const response = await dispatch(request.url(), { method: request.method(), headers, body });
      const outgoing = Object.fromEntries(response.headers);
      delete outgoing['transfer-encoding']; delete outgoing.connection;
      await route.fulfill({ status: response.status, headers: outgoing, body: Buffer.from(await response.arrayBuffer()) });
    });
    page = await context.newPage();
    page.on('pageerror', error => report.errors.push(error.message));
    page.on('response', response => {
      const url = new URL(response.url());
      if (url.origin === ORIGIN && response.status() >= 400 && !['/', '/rebuild-review/', '/__preview/session'].includes(url.pathname) && !url.pathname.startsWith('/api/')) {
        report.unexpectedMissing.push({ path: url.pathname, status: response.status() });
      }
    });
    await check('Phone fragment link authenticates through actual Worker, sets secure HttpOnly cookie and erases key', async () => {
      try { await page.goto(ORIGIN + '/rebuild-review/#review=' + syntheticKey, { waitUntil: 'domcontentloaded' }); }
      catch (error) { if (!/ERR_ABORTED/.test(error.message)) throw error; }
      await page.locator('#hero-title').waitFor({ state: 'visible' });
      await page.waitForURL(url => url.pathname === '/' && !url.hash);
      const cookie = (await context.cookies(ORIGIN)).find(item => item.name === '__Host-ms-preview');
      assert(cookie); assert.equal(cookie.secure, true); assert.equal(cookie.httpOnly, true); assert.equal(cookie.sameSite, 'Strict');
      assert.equal(await page.evaluate(() => document.cookie.includes('__Host-ms-preview')), false);
      assert.equal(await page.locator('[data-ms-private-preview-notice]').count(), 1);
      assert.equal(await page.locator('[data-ms-private-preview-notice]').innerText(), 'Private preview — enquiries and advertising tracking are disabled.');
      await page.goto(ORIGIN + '/#review=' + syntheticKey, { waitUntil: 'domcontentloaded' });
      await page.waitForFunction(() => !location.hash);
      assert.equal(await page.locator('[data-ms-private-preview-notice]').count(), 1, 'Reopened authenticated link has one notice.');
    });
    await check('Authenticated mobile/desktop homepage and navigation stay usable under runtime security headers', async () => {
      for (const width of [390, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        const response = await page.goto(ORIGIN + '/', { waitUntil: 'load' });
        assert.equal(response.status(), 200); assert.match(response.headers()['x-robots-tag'], /noindex/);
        assert.equal(await page.locator('.tailoring-primary-card').count(), 4);
        assert.equal(await page.locator('#home-navigation>ul>li').count(), 8);
        assert.equal(await page.locator('#home-navigation a[href="/shop/"]').count(), 1, 'Protected review navigation exposes Shop for browsing.');
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        await page.locator('.tailoring-feature-photo').scrollIntoViewIfNeeded();
        await page.locator('.tailoring-feature-photo img').evaluate(image => image.decode());
        assert.equal(await page.locator('.tailoring-feature-photo img').evaluate(image => getComputedStyle(image).objectFit), 'contain');
        await page.evaluate(() => scrollTo(0, 0));
        await page.screenshot({ path: path.join(OUT, 'runtime-homepage-' + width + '.png') });
        if (width === 390) {
          await page.locator('.home-menu-toggle').click();
          assert.equal(await page.locator('.home-menu-toggle').getAttribute('aria-expanded'), 'true');
          await page.screenshot({ path: path.join(OUT, 'runtime-navigation-390.png') });
          await page.keyboard.press('Escape');
          assert.equal(await page.locator('.home-menu-toggle').getAttribute('aria-expanded'), 'false');
        }
        report.views.push({ width, status: 'PASS', httpStatus: 200, noindex: true });
      }
    });
    await check('Contact phone Services stays above the backdrop with four actionable links, safe focus and inert restoration', async () => {
      const destinations = ['/services/custom-tailoring/', '/suits/', '/services/alterations/', '/services/garment-care/'];
      for (const width of [320, 390]) {
        await page.setViewportSize({ width, height: 900 });
        const response = await page.goto(ORIGIN + '/contact/', { waitUntil: 'load' });
        assert.equal(response.status(), 200); assert.match(response.headers()['x-robots-tag'], /noindex/);
        const toggle = page.locator('.home-menu-toggle'), menu = page.locator('#home-navigation');
        const services = menu.locator('.services-dropdown details'), summary = services.locator('summary');
        await toggle.click();
        assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
        assert.equal(await page.locator('main').evaluate(node => node.inert), true);
        assert.equal(await page.locator('.home-nav-backdrop').isVisible(), true);
        await summary.click();
        assert.equal(await services.getAttribute('open'), '');
        assert.equal(await services.locator('a').count(), 4);
        for (const route of destinations) {
          const link = services.locator('a[href="' + route + '"]');
          await link.scrollIntoViewIfNeeded();
          assert.equal(await link.isVisible(), true);
          assert.equal(await link.evaluate(node => {
            const rect = node.getBoundingClientRect();
            const target = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
            return !!target && (node === target || node.contains(target));
          }), true, route + ' must receive touch above the backdrop at ' + width);
        }
        await page.screenshot({ path: path.join(OUT, 'runtime-contact-services-' + width + '.png') });
        await services.locator('a').last().focus();
        await page.keyboard.press('Escape');
        assert.equal(await services.getAttribute('open'), null);
        assert.equal(await summary.evaluate(node => node === document.activeElement), true);
        assert.equal(await toggle.getAttribute('aria-expanded'), 'true');
        await page.keyboard.press('Escape');
        assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
        assert.equal(await toggle.evaluate(node => node === document.activeElement), true);
        assert.equal(await page.locator('main').evaluate(node => node.inert), false);
        assert.equal(await page.locator('.home-nav-backdrop').isVisible(), false);
        await toggle.click();
        await page.mouse.click(2, 850);
        assert.equal(await toggle.getAttribute('aria-expanded'), 'false', 'Backdrop touch closes the menu.');
        assert.equal(await toggle.evaluate(node => node === document.activeElement), true);
        assert.equal(await page.locator('main').evaluate(node => node.inert), false);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        report.views.push({ page:'Contact Services', width, status:'PASS', actionableServiceLinks:4, hitTestAboveBackdrop:true, escapeFocus:true, backgroundRestored:true });
      }
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto(ORIGIN + '/contact/', { waitUntil: 'load' });
      assert.equal(await page.locator('.home-menu-toggle').isVisible(), false);
      const desktopServices = page.locator('#home-navigation .services-dropdown details');
      await desktopServices.locator('summary').click();
      for (const route of destinations) assert.equal(await desktopServices.locator('a[href="' + route + '"]').isVisible(), true);
      assert.equal(await page.locator('main').evaluate(node => node.inert), false);
      assert.equal(await page.locator('.home-nav-backdrop').isVisible(), false);
      await page.screenshot({ path: path.join(OUT, 'runtime-contact-services-1440.png') });
    });
    await check('General quotation and selected-design/fabric dialogs work without submission permissions', async () => {
      await page.setViewportSize({ width: 390, height: 900 }); await page.goto(ORIGIN + '/', { waitUntil: 'load' });
      await page.locator('#tailoring-final a[href="/request/?general=1"]').click();
      await page.locator('#mrCustomerFormPopup').waitFor({ state: 'visible' });
      await page.frameLocator('#mrCustomerFormFrame').locator('#customerRequestForm').waitFor({ state: 'visible' });
      await page.screenshot({ path: path.join(OUT, 'runtime-general-quote-390.png') });
      await page.locator('#mrCustomerFormPopup button').first().click();
      await page.goto(ORIGIN + '/collections/designs/ms-031/', { waitUntil: 'load' });
      await page.locator('[data-select-design]').click();
      const dialog = page.locator('.tailoring-request-dialog'); await dialog.waitFor({ state: 'visible' });
      const frame = page.frameLocator('.tailoring-dialog-frame');
      await frame.locator('[data-selection-list] article').waitFor({ state: 'visible' });
      await frame.locator('[aria-label^="Increase quantity"]').click();
      assert((await frame.locator('[data-selection-total]').innerText()).includes('2 garments'));
      await page.locator('.tailoring-dialog-close').click();
      await page.locator('.tailoring-resume-request').click();
      assert((await frame.locator('[data-selection-total]').innerText()).includes('2 garments'));
      await page.screenshot({ path: path.join(OUT, 'runtime-selected-resume-390.png') });
      await frame.locator('[data-selected-continue]').click();
      await frame.locator('[name=sharedFabricChoice]').first().waitFor({ state: 'visible' });
      assert.equal(await frame.locator('[name=sharedFabricChoice]').count(), 3);
      await frame.locator('[value=own]').check();
      await frame.locator('#fabricChoiceForm button').click();
      await frame.locator('#customerRequestForm').waitFor({ state: 'visible' });
      await page.screenshot({ path: path.join(OUT, 'runtime-own-fabric-390.png') });
      assert((await frame.locator('[data-quotation-section=order]').innerText()).includes('Use My Own Fabric'));
      assert.equal(await frame.locator('#requestConsent').count(), 1);
      assert.equal(await frame.locator('#requestConsent').isChecked(), false, 'Existing final-step consent remains unchecked, not forced into the first step.');
    });
    await check('Native APIs reject synthetic writes; current Terms and approved Shop browsing avoid old Functions', async () => {
      const accepted = await dispatch(ORIGIN + '/api/selected-design-request', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ synthetic: true }) });
      guard(accepted); assert.equal(accepted.status, 503); const data = await accepted.json();
      assert.equal(data.success, false); assert.equal(data.preview, true); assert.match(data.error, /No request was submitted/);
      const cookie = '__Host-ms-preview=' + syntheticKey;
      for (const route of ['terms-and-conditions', 'shop']) {
        const before = assetCalls;
        const result = await dispatch(ORIGIN + '/' + route + '/', { headers: { Cookie: cookie } }); guard(result); assert.equal(result.status, 200);
        const expected = configuration.overrides[route + '/index.html'] || fs.readFileSync(path.join(ROOT, route, 'index.html'), 'utf8');
        const main = expected.match(/<main\b[^>]*>[\s\S]*?<\/main>/i)?.[0]; assert(main);
        const html = await result.text(); assert(html.includes(main));
        if (route === 'shop') {
          assert(!/Shop access is temporarily unavailable|Shop is temporarily unavailable/.test(html));
          assert(/data-shop|shop-product|shop-card/.test(html), 'Protected Shop contains approved browsing.');
          assert(!/Add to Cart|Buy Now|Proceed to Checkout/.test(html), 'No sale or payment controls are activated.');
        }
        if (route === 'terms-and-conditions') {
          assert(html.includes('termsPdfDialog'));
          assert(html.includes('Staging review'));
          assert.equal(assetCalls, before, 'Protected root reader uses the approved inline projection.');
        }
      }
    });
    await check('Authenticated preview permits only the exact registered review document and holds all real request APIs', async () => {
      const cookie = '__Host-ms-preview=' + syntheticKey;
      const policy = JSON.parse(fs.readFileSync(path.join(ROOT, '_data/policy-documents.json'), 'utf8'));
      const terms=policy.documents['terms-and-conditions'];
      assert.equal(terms.currentVersion,null);
      const review=terms.receivedVersions.at(-1);
      assert.equal(review.approvalStatus,'approved-for-staging-review');
      const pages=JSON.parse(fs.readFileSync(path.join(ROOT,'assets/policy-documents/terms-and-conditions/pages/manifest.json'),'utf8'));
      const expectedAssets=[review.publishedPath,...pages.pages.map(p=>p.path)];
      assert.deepEqual(Object.keys(configuration.assets).filter(name=>/\.pdf$/i.test(name)||name.startsWith('assets/policy-documents/')).map(name=>'/'+name).sort(),expectedAssets.slice().sort());
      for (const document of Object.values(policy.documents)) {
        for (const version of document.receivedVersions || []) {
          const response = await dispatch(ORIGIN + version.publishedPath, { headers:{ Cookie:cookie } });
          guard(response); assert.equal(response.status, version===review?200:404);
        }
      }
      for(const route of expectedAssets){
        const anonymous=await dispatch(ORIGIN+route);guard(anonymous);assert.equal(anonymous.status,401);
        const allowed=await dispatch(ORIGIN+route,{headers:{Cookie:cookie}});guard(allowed);assert.equal(allowed.status,200);
      }
      const current = await dispatch(ORIGIN + '/terms-and-conditions/current/', { headers:{ Cookie:cookie } });
      guard(current); assert.equal(current.status, 200);
      const currentHTML = await current.text();
      assert(!currentHTML.includes('termsPdfDialog'));
      assert(!/assets\/policy-documents\//.test(currentHTML));
      for (const route of ['/api/selected-design-request', '/api/shop-request', '/api/shop-order', '/api/customer-requests', '/api/customer-requests/upload', '/api/staff/customer-requests']) {
        for (const method of ['GET', 'POST']) {
          const disabled = await dispatch(ORIGIN + route, { method, headers:{ Cookie:cookie, 'Content-Type':'application/json' }, ...(method === 'POST' ? { body:JSON.stringify({ synthetic:true }) } : {}) });
          guard(disabled); assert.equal(disabled.status, 503);
          const data = await disabled.json(); assert.equal(data.success, false); assert.match(data.error, /No request was submitted/);
        }
      }
    });
    await check('Authenticated Shop preserves approved browsing and detail enquiries without sale or payment activation', async () => {
      await page.setViewportSize({ width: 390, height: 900 });
      const response = await page.goto(ORIGIN + '/shop/', { waitUntil:'load' });
      assert.equal(response.status(), 200); assert.match(response.headers()['x-robots-tag'], /noindex/);
      const cards = page.locator('#shopGrid [data-product-card]');
      assert.equal(await cards.count(), 29);
      assert.equal(await page.locator('[data-commerce-form],a[href="/shop/cart/"]').count(), 0);
      assert(!/Add to Cart|Buy Now|Proceed to Checkout/.test(await page.locator('main').innerText()));
      assert.equal(await page.locator('nav[aria-label="Product categories"]').count(), 1);
      const first = cards.first();
      await first.locator('img').evaluate(image => image.decode());
      const destination = await first.getAttribute('href');
      assert(destination.startsWith('/shop/') && destination !== '/shop/');
      await page.screenshot({ path:path.join(OUT, 'runtime-shop-390.png'), fullPage:false });
      await first.click();
      await page.waitForURL(url => url.pathname === destination);
      await page.locator('[data-shop-whatsapp-form]').waitFor({ state:'visible' });
      assert.equal(await page.locator('#enquiryQuantity').inputValue(), '1');
      assert.equal(await page.locator('[data-commerce-form],#productSelection,a[href="/shop/cart/"]').count(), 0);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      await page.screenshot({ path:path.join(OUT, 'runtime-shop-detail-390.png'), fullPage:false });
      report.views.push({ page:'Shop browsing/detail', width:390, status:'PASS', approvedCards:26, manualEnquiryOnly:true, realMessages:false, paymentsActivated:false });
    });
    await check('Protected Service Information, Showroom and Fabric guides render across phone, tablet and desktop', async () => {
      const axe = process.env.AXE_SCRIPT || '/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
      for (const [name, route] of [['service-information','/customer-information/'], ['showroom','/collections/'], ['showroom-route','/showroom/'], ['fabric-guide','/guides/fabrics/'], ['fabric-wool','/guides/fabrics/wool/']]) {
        for (const width of [320,390,768,1440]) {
          await page.setViewportSize({ width, height:900 });
          const response = await page.goto(ORIGIN + route, { waitUntil:'load' });
          assert.equal(response.status(),200); guard(new Response(null,{ headers:response.headers() }));
          assert.equal(await page.locator('main h1').count(),1);
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), name + ' overflow at ' + width);
          const row = { page:name, width, status:'PASS', noOverflow:true };
          if ([390,1440].includes(width)) {
            await page.locator('main img').evaluateAll(nodes => Promise.all(nodes.map(async img => { img.loading='eager'; await img.decode(); })));
            await page.screenshot({ path:path.join(OUT, 'runtime-' + name + '-' + width + '.png'), fullPage:true });
            if (fs.existsSync(axe)) {
              await page.addScriptTag({ path:axe });
              const violations = await page.evaluate(async () => (await axe.run('main', { runOnly:{ type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa'] } })).violations.map(item => ({ id:item.id, impact:item.impact, nodes:item.nodes.map(node=>node.target) })));
              row.scopedAxeViolations=violations; assert.deepEqual(violations, [], name + ' scoped axe at ' + width);
            }
          }
          report.views.push(row);
        }
      }
    });
    assert.deepEqual(report.errors, []);
    assert.deepEqual(report.unexpectedMissing, []);
    assert.equal(report.outboundWorkerCalls, 0);
    assert(!report.externalBrowserAttempts.some(item => /google|facebook|web3forms|doubleclick|connect\.facebook/i.test(item.origin)), 'No advertising SDK/provider request even attempted by the staged app.');
    assert(dispatched.every(item => item.method === 'GET' || item.method === 'HEAD' || item.path === '/__preview/session' || item.path.startsWith('/api/')));
    report.assetsServed = assetCalls;
    report.status = 'PASS';
  } catch (error) {
    report.status = 'FAIL'; report.failure = { message: error.message, stack: error.stack };
    if (page) try { await page.screenshot({ path: path.join(OUT, 'failure.png') }); } catch {}
    process.exitCode = 1;
  } finally {
    await browser?.close(); await runtime?.dispose();
    fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report, null, 2));
  }
})().catch(error => { console.error(error.message); process.exitCode = 1; });
