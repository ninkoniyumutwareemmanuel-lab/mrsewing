/* Integrated native protected-preview acceptance. No provider, customer or
 * advertising transport is permitted; the review verifier is synthetic. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { randomBytes, createHash } = require('node:crypto');
const ROOT = path.resolve(__dirname, '..');
const ORIGIN = 'https://mrsewing-staging.pages.dev';
const OUT = process.env.REVIEW_ARTIFACTS || path.join(ROOT, 'artifacts/final-corrections');
function dependency(names) {
  for (const name of names) {
    try { return require(name); } catch (error) { if (error.code !== 'MODULE_NOT_FOUND') throw error; }
  }
  throw Error('The existing local test dependency is unavailable.');
}
const { chromium } = dependency(['playwright', 'playwright-core', '/workspace/tools/phase1/node_modules/playwright-core']);
const { Miniflare, convertV4MiniflareOptions } = dependency(['miniflare', '/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare']);
const compiled = fs.readFileSync(path.join(ROOT, '_worker.js'), 'utf8');
const match = compiled.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);
assert(match, 'Build the authenticated staging preview before running acceptance.');
const config = JSON.parse(match[1]);
const syntheticKey = randomBytes(32).toString('base64url');
const script = compiled.replace(config.tokenSha256, createHash('sha256').update(syntheticKey).digest('hex'));
assert(!script.includes(syntheticKey), 'The authentication verifier must not contain the test key.');
const originals = require('../_data/collection-designs.json').designs;
const referenceIds = ['MS-174', 'MS-175', 'MS-176'];
const references = referenceIds.map(id => originals.find(row => row.id === id));
assert(references.every(Boolean));
const policy = require('../_data/policy-documents.json').documents['terms-and-conditions'];
const received = policy.receivedVersions.at(-1);
const manifest = require('../assets/policy-documents/terms-and-conditions/pages/manifest.json');
const results = {
  layer: 'Local native Workerd and intercepted Chromium over actual compiled protected outputs',
  actualCloudflareOrigin: 'NOT TESTED', providerInboxReceipt: 'NOT TESTED',
  realEnquiries: false, realAdvertisingEvents: false, authentication: {},
  terms: [], progress: [], shop: [], gallery: [], navigation: [], accessibility: [],
  errors: [], missing: [], externalAttempts: [], outboundWorkerCalls: 0,
};
let runtime, browser, context, page;
function protection(response) {
  const h = response.headers();
  assert.match(h['x-robots-tag'], /noindex/);
  assert.match(h['cache-control'], /no-store/);
  assert.equal(h['referrer-policy'], 'no-referrer');
  assert.match(h['content-security-policy'], /connect-src 'self'/);
  assert.match(h['content-security-policy'], /form-action 'none'/);
}
async function asset(request) {
  assert(['GET', 'HEAD'].includes(request.method));
  let relative = decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');
  if (!relative || relative.endsWith('/')) relative += 'index.html';
  const file = path.resolve(ROOT, relative);
  assert(file.startsWith(ROOT + path.sep));
  assert(Object.hasOwn(config.assets, relative), 'Unlisted source may not reach ASSETS.');
  return new Response(request.method === 'HEAD' ? null : fs.readFileSync(file), {
    headers: { 'Content-Type': config.assets[relative].type },
  });
}
async function visit(route) {
  const response = await page.goto(ORIGIN + route, { waitUntil: 'load' });
  assert.equal(response.status(), 200, route);
  protection(response);
  return response;
}
async function noOverflow(frame = page) {
  assert(await frame.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'Unintended horizontal overflow');
}
async function capture(name) {
  await page.screenshot({ path: path.join(OUT, name + '.png'), fullPage: false });
}
async function formSnapshot(frame = page) {
  return frame.evaluate(() => [...document.querySelectorAll('form input,form select,form textarea')]
    .filter(node => node.type !== 'hidden' && node.name !== 'botcheck')
    .map(node => ({ id: node.id, name: node.name, value: node.value, checked: node.checked,
      disabled: node.disabled, valid: node.validity.valid, typeMismatch: node.validity.typeMismatch,
      customError: node.validity.customError, validationMessage: node.validationMessage })));
}
async function checkNavigation(route, width) {
  await visit(route);
  const ordinary = await page.locator('header nav a,footer .footer-policy-list a').evaluateAll(nodes =>
    nodes.filter(node => /terms-and-conditions|terms\.html/.test(node.getAttribute('href') || '')).map(node => node.getAttribute('href')));
  assert.deepEqual(ordinary, [], 'Terms must not remain an ordinary navigation destination.');
  const policies = await page.locator('footer .footer-policy-list a').evaluateAll(nodes => nodes.map(node => node.getAttribute('href')));
  assert(policies.includes('/privacy-policy/'));
  assert(policies.includes('/refund-policy/'));
  await noOverflow();
  results.navigation.push({ route, width, ordinaryTermsLinks: 0, dedicatedPrivacyAndRefund: true, status: 'PASS' });
}
async function checkGalleries(width) {
  await visit('/collections/?gender=men');
  await page.waitForFunction(() => document.querySelectorAll('#design-grid article').length >= 3);
  const firstMen = await page.locator('#design-grid article').evaluateAll(nodes => nodes.slice(0, 3).map(node => node.dataset.id));
  await visit('/mensuits/');
  const featured = page.locator('.men-featured-designs');
  assert.deepEqual(await featured.locator('[data-design-id]').evaluateAll(nodes => nodes.map(node => node.dataset.designId)), firstMen);
  assert.equal(await page.locator('.suit-category-grid .suit-category-card').count(), 5, 'Existing men’s style navigation remains.');
  await noOverflow();
  if ([390, 1440].includes(width)) { await featured.scrollIntoViewIfNeeded(); await capture('mensuits-featured-' + width); }
  await visit('/collections/?gender=women');
  await page.waitForFunction(() => document.querySelector('#design-grid article')?.dataset.id === 'MS-174');
  assert.deepEqual(await page.locator('#design-grid article').evaluateAll(nodes => nodes.slice(0, 3).map(node => node.dataset.id)), referenceIds);
  await visit('/womensuits/');
  assert.deepEqual(await page.locator('.women-featured-designs [data-design-id]').evaluateAll(nodes => nodes.map(node => node.dataset.designId)), referenceIds);
  await visit('/');
  const women = page.locator('[data-moving-gallery]').filter({ has: page.locator('figure[data-reference="MS-174"]') });
  assert.deepEqual(await women.locator('.moving-gallery-group').first().locator('figure').evaluateAll(nodes => nodes.slice(0, 3).map(node => node.dataset.reference)), referenceIds);
  await noOverflow();
  results.gallery.push({ width, menFeaturedMatchesFirstShowroom: firstMen, womenAndHomeFirst: referenceIds, status: 'PASS' });
}
async function checkShop(width) {
  await visit('/shop/category/womens-suits/');
  const referenceCards = page.locator('[data-product-card][data-reference-design-id]');
  assert.deepEqual(await referenceCards.evaluateAll(nodes => nodes.slice(0, 3).map(node => node.dataset.referenceDesignId)), referenceIds);
  assert.match(await page.locator('meta[name="robots"]').getAttribute('content'), /noindex/);
  await noOverflow();
  if ([390, 1440].includes(width)) await capture('shop-womens-references-' + width);
  for (const design of references) {
    await visit('/shop/' + design.slug + '/');
    assert.equal((await page.locator('main h1').innerText()).trim(), design.name);
    const form = page.locator('[data-shop-whatsapp-form][data-enquiry-kind="tailoring-reference"][data-product-id="' + design.id + '"]');
    assert.equal(await form.count(), 1);
    assert.equal((await page.locator('[data-reference-availability]').innerText()).trim(), 'Available on Backorder');
    assert.equal(await page.locator('[data-reference-design-link]').getAttribute('href'), '/collections/designs/' + design.slug + '/');
    const text = await page.locator('main').innerText();
    assert(text.includes(design.description));
    assert.match(text, /custom tailoring/i);
    assert.match(text, /quotation|confirmation/i);
    assert(!/\bSKU\s*:|\bAvailable in Stock\b|\bMade by Mr Sewing\b/.test(text));
    assert.equal(await form.locator('button[type="submit"]').innerText(), 'Request a Quotation');
    await noOverflow();
    results.shop.push({ width, design: design.id, label: 'Available on Backorder', exactDescription: true, quotationAndDesignLinks: true, status: 'PASS' });
  }
}
async function checkDocumentBytes() {
  assert.equal(policy.currentVersion, null, 'Review document is not silently activated.');
  assert.equal(received.effectiveDate, null);
  const anonymous = await runtime.dispatchFetch(ORIGIN + received.publishedPath);
  assert.equal(anonymous.status, 401);
  const cookie = (await context.cookies(ORIGIN)).find(row => row.name === '__Host-ms-preview');
  const headers = { Cookie: cookie.name + '=' + cookie.value };
  const response = await runtime.dispatchFetch(ORIGIN + received.publishedPath, { headers });
  assert.equal(response.status, 200);
  assert.equal(response.headers.get('content-type'), 'application/pdf');
  assert.equal(createHash('sha256').update(Buffer.from(await response.arrayBuffer())).digest('hex'), received.sha256);
  for (const image of manifest.pages) {
    const r = await runtime.dispatchFetch(ORIGIN + image.path, { headers });
    assert.equal(r.status, 200);
    assert.equal(createHash('sha256').update(Buffer.from(await r.arrayBuffer())).digest('hex'), image.sha256);
  }
  results.terms.push({ check: 'Registered review-only PDF and every derived page', pages: manifest.pages.length,
    version: received.version, effectiveVersion: null, anonymous: 401, authenticated: 200, exactHashes: true, status: 'PASS' });
}
async function reviewReaderChecks() {
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await visit('/terms-and-conditions/');
    const modal = page.locator('#termsPdfDialog');
    await modal.waitFor({ state: 'visible' });
    const bounds = await modal.boundingBox();
    assert(Math.abs(bounds.width - width) <= 2 && Math.abs(bounds.height - 900) <= 3, 'Original reader fills the viewport.');
    assert.equal(await page.locator('.terms-popup-page').count(), manifest.pages.length);
    assert.equal(await page.locator('object[type="application/pdf"],embed[type="application/pdf"]').count(), 0);
    const open = page.getByRole('link', { name: 'Open the staging-review PDF in a new tab' });
    const download = page.getByRole('link', { name: 'Download the original staging-review PDF' });
    assert.equal(await open.getAttribute('href'), received.publishedPath);
    assert.equal(await download.getAttribute('href'), received.publishedPath);
    assert.match(await download.getAttribute('download'), /1\.2.*Staging_Review/);
    assert.match(await page.locator('.terms-popup-filename').innerText(), /1\.2.*Staging_Review/);
    const visitedPages = [];
    for (let index = 0; index < manifest.pages.length; index++) {
      const card = page.locator('.terms-popup-page').nth(index), image = card.locator('img');
      await card.scrollIntoViewIfNeeded();
      await image.evaluate(node => node.decode());
      assert.equal(await image.getAttribute('src'), manifest.pages[index].path);
      assert(await image.evaluate(node => node.complete && node.naturalWidth > 0 && node.naturalHeight > 0));
      visitedPages.push(index + 1);
    }
    await page.locator('[data-terms-scroll]').evaluate(node => { node.scrollTop = node.scrollHeight; });
    await page.waitForFunction(expected => document.querySelector('[data-terms-page-number]')?.textContent === String(expected), manifest.pages.length);
    const normalWidth = await page.locator('[data-terms-pages]').evaluate(node => node.clientWidth);
    await page.locator('[data-terms-zoom-in]').click();
    const zoomedWidth = await page.locator('[data-terms-pages]').evaluate(node => node.clientWidth);
    assert(zoomedWidth > normalWidth);
    await page.locator('[data-terms-zoom-out]').click();
    assert.equal(await page.locator('[data-terms-pages]').evaluate(node => node.clientWidth), normalWidth);
    await page.locator('[data-terms-scroll]').evaluate(node => { node.scrollTop = 0; });
    await page.waitForFunction(() => document.querySelector('[data-terms-page-number]')?.textContent === '1');
    if ([390, 1440].includes(width)) await capture('main-pdf-reader-' + width);
    const axe = process.env.AXE_SCRIPT || '/workspace/tools/homepage-qa/node_modules/axe-core/axe.min.js';
    if ([390, 1440].includes(width) && fs.existsSync(axe)) {
      await page.addScriptTag({ path: axe });
      const violations = await page.evaluate(async () => (await window.axe.run('#termsPdfDialog', {
        runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
      })).violations.map(row => ({ id: row.id, impact: row.impact, targets: row.nodes.map(node => node.target) })));
      assert.deepEqual(violations, []);
      results.accessibility.push({ route: '/terms-and-conditions/', width, scope: '#termsPdfDialog', violations, status: 'PASS' });
    }
    results.terms.push({ check: 'Main PDF interface', route: '/terms-and-conditions/', width,
      pagesScrolledAndDecoded: visitedPages, finalPageCounter: manifest.pages.length, zoom: true,
      sameDirectAndDownloadPdf: true, nativePdfPluginRequired: false, reviewOnly: true, status: 'PASS' });
    await page.locator('[data-terms-close]').click();
    await page.waitForURL(url => !url.pathname.startsWith('/terms-and-conditions/'));
  }
  // Explicit protected-review use of the same reusable shell exercises the
  // embedded reader's original close control, without touching a consent box.
  await visit('/services/custom-tailoring/');
  await page.evaluate(() => window.MrTermsReader.open({ kind: 'review', trigger: document.querySelector('main a') }));
  await page.locator('#mrTermsReader[open][data-document-kind="review"]').waitFor();
  const frame = page.frameLocator('#mrTermsReaderFrame');
  await frame.locator('#termsPdfDialog[open]').waitFor();
  await frame.locator('[data-terms-close]').click();
  await page.locator('#mrTermsReader').waitFor({ state: 'hidden' });
  assert.equal(new URL(page.url()).pathname, '/services/custom-tailoring/');
  results.terms.push({ check: 'Explicit review API embedded close handshake', existingServicePageRetained: true,
    acceptedVersionChanged: false, status: 'PASS' });
}
async function contextualTermsChecks() {
  const dialog = () => page.locator('#mrTermsReader');
  const currentFrame = () => page.frames().find(frame => frame.parentFrame() === page.mainFrame() && new URL(frame.url()).pathname === '/terms-and-conditions/current/');
  async function readerReady(kind = 'current') {
    await page.locator('#mrTermsReader[open][data-document-kind="' + kind + '"]').waitFor();
    await page.waitForFunction(() => {
      const frame = document.getElementById('mrTermsReaderFrame');
      try { return frame?.contentDocument?.readyState === 'complete' && !frame.hasAttribute('aria-busy'); } catch { return false; }
    });
    assert.equal(await page.locator('#mrTermsReader[data-document-kind="error"]').count(), 0);
  }
  async function readerClosed() {
    await dialog().waitFor({ state: 'hidden' });
    await page.waitForFunction(() => !history.state?.mrTermsReader);
  }
  async function closeWith(method) {
    if (method === 'back') await page.evaluate(() => history.back());
    else if (method === 'escape') await currentFrame().locator('body').press('Escape');
    else await page.getByRole('button', { name: 'Close Terms & Conditions', exact: true }).click();
    await readerClosed();
  }
  const forms = [
    ['/request/custom-tailoring/?suit=1', 'Direct suit'],
    ['/services/custom-tailoring/special-order/', 'Special custom tailoring'],
    ['/request/alterations/', 'Alterations'],
    ['/request/garment-care/', 'Garment Care'],
    ['/request/mobile-fitting/', 'Mobile assistance'],
    ['/request/vip/', 'VIP'],
    ['/booking.html', 'Appointment enquiry'],
  ];
  await page.setViewportSize({ width: 390, height: 900 });
  for (const [route, service] of forms) {
    await visit(route);
    await page.waitForFunction(() => !!window.MrTermsReader);
    const name = page.locator('#requestName');
    if (await name.isVisible()) await name.fill('Synthetic Terms QA');
    const message = page.locator('#requestMessage');
    if (await message.isVisible()) await message.fill('Synthetic in-memory request details retained while reading Terms.');
    const email = page.locator('#requestEmail');
    if (await email.isVisible()) await email.fill('invalid-email-for-validity-qa');
    const consent = page.locator('#requestConsent');
    assert.notEqual(await consent.getAttribute('required'), null);
    await consent.uncheck();
    const link = page.locator('.request-check a[href^="/terms-and-conditions/"]').first();
    assert.equal(await link.getAttribute('href'), '/terms-and-conditions/current/');
    await link.scrollIntoViewIfNeeded();
    const before = await formSnapshot(), url = page.url();
    await link.click(); await readerReady();
    assert.equal(page.url(), url, 'Opening Terms does not navigate the request.');
    assert.equal(new URL(currentFrame().url()).pathname, '/terms-and-conditions/current/');
    assert.equal(await currentFrame().locator('#termsPdfDialog').count(), 0, 'Review PDF is never represented as the current agreement.');
    assert((await currentFrame().locator('main').innerText()).includes('Identity and scope'));
    await currentFrame().evaluate(() => scrollTo(0, document.documentElement.scrollHeight));
    assert.equal(await consent.isChecked(), false, 'Opening and scrolling never accepts the agreement.');
    await closeWith('escape');
    assert.deepEqual(await formSnapshot(), before, service + ': form and validation state retained');
    assert.equal(page.url(), url);
    assert.equal(await consent.isChecked(), false);
    await page.waitForFunction(() => document.activeElement?.matches('.request-check a[href^="/terms-and-conditions/"]'));
    // A previously explicit choice is retained, never toggled by reader access.
    await consent.check();
    const checked = await formSnapshot();
    await link.click(); await readerReady(); await closeWith('button');
    assert.deepEqual(await formSnapshot(), checked);
    assert.equal(await consent.isChecked(), true);
    results.progress.push({ route, service, width: 390, closeMethods: ['Escape', 'Close'], valuesAndValidityRetained: true,
      uncheckedStayedUnchecked: true, explicitCheckedStayedChecked: true, openerFocusRestored: true, status: 'PASS' });
  }
  // Four-width compatibility shell, actual Back and exact scroll restoration.
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await visit('/request/alterations/');
    await page.locator('#requestName').fill('Synthetic Back Navigation QA');
    const link = page.locator('.request-check a[href="/terms-and-conditions/current/"]');
    await link.scrollIntoViewIfNeeded();
    const before = await formSnapshot(), position = await page.evaluate(() => ({ x: scrollX, y: scrollY }));
    await link.click(); await readerReady(); await noOverflow();
    const bounds = await dialog().boundingBox();
    assert(Math.abs(bounds.width - width) <= 2 && Math.abs(bounds.height - 900) <= 3, 'Contextual reader fills the viewport.');
    if ([390, 1440].includes(width)) await capture('current-terms-fallback-' + width);
    await closeWith('back');
    assert.deepEqual(await formSnapshot(), before);
    await page.waitForFunction(position => Math.abs(scrollX - position.x) < 3 && Math.abs(scrollY - position.y) < 3, position);
    results.progress.push({ route: '/request/alterations/', width, closeMethods: ['Browser Back'], formRetained: true,
      scrollRestored: true, viewportFilled: true, status: 'PASS' });
  }
  // One top-level Terms shell above the existing live guided request iframe.
  await visit('/collections/designs/ms-031/');
  await page.evaluate(() => { sessionStorage.clear(); localStorage.clear(); });
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-select-design]').click();
  const request = () => page.frameLocator('.tailoring-dialog-frame');
  const requestWindow = () => page.frames().find(frame => frame.parentFrame() === page.mainFrame() && !frame.url().includes('/terms-and-conditions/'));
  async function requestStage(expected) {
    await page.waitForFunction(expected => {
      const frame = document.querySelector('.tailoring-dialog-frame');
      try { return frame?.contentWindow.location.pathname === expected && frame.contentDocument.readyState === 'complete'; } catch { return false; }
    }, expected);
  }
  await requestStage('/services/custom-tailoring/selected-designs/');
  await request().locator('[aria-label^="Increase quantity"]').first().click();
  await request().locator('[data-selected-continue]').click();
  await requestStage('/services/custom-tailoring/fabric/');
  await request().locator('[value="own"]').check();
  await request().locator('#fabricChoiceForm button').click();
  await requestStage('/request/');
  const next = () => request().locator('[data-dialog-continue]').click();
  await request().locator('#requestMessage').fill('Synthetic selected-design and own-fabric draft.'); await next();
  for (const [id, value] of Object.entries({ requestName: 'Synthetic Guided Terms QA', requestPhone: '+250780000000',
    requestCountry: 'Rwanda', requestCity: 'Kigali', requestEmail: 'synthetic@example.invalid' })) await request().locator('#' + id).fill(value);
  await next();
  await request().locator('#requestDate').fill(new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10));
  await request().locator('#requestCompletionTime').fill('12:00'); await next();
  await request().locator('#requestMeasurementMethod').selectOption('online'); await next();
  await request().locator('#requestDeliveryMethod').selectOption('collection');
  await request().locator('#requestCollectionLocation').selectOption('workshop'); await next();
  const liveFrame = requestWindow(), identity = randomBytes(8).toString('hex');
  await liveFrame.evaluate(identity => { window.__termsQaLiveIdentity = identity; }, identity);
  const before = await formSnapshot(liveFrame), phase = await page.locator('.tailoring-dialog-progress').innerText();
  const storage = await page.evaluate(() => ({ selection: sessionStorage.getItem('mrsewing-quotation-selections-v1'), fabric: sessionStorage.getItem('mrsewing-design-session-v1') }));
  const embeddedLink = request().locator('.request-check a[href="/terms-and-conditions/current/"]');
  for (const method of ['escape', 'back', 'button']) {
    await embeddedLink.click(); await readerReady();
    assert.equal(await page.locator('.tailoring-request-dialog[open]').count(), 1, 'Existing guided request stays open behind Terms.');
    assert.equal(await page.locator('#mrTermsReader[open]').count(), 1);
    await closeWith(method);
    assert.equal(await page.locator('.tailoring-request-dialog[open]').count(), 1);
    assert.deepEqual(await formSnapshot(liveFrame), before);
    assert.equal(await liveFrame.evaluate(() => window.__termsQaLiveIdentity), identity, 'Request iframe was not reloaded.');
    assert.equal(await page.locator('.tailoring-dialog-progress').innerText(), phase);
    assert.deepEqual(await page.evaluate(() => ({ selection: sessionStorage.getItem('mrsewing-quotation-selections-v1'), fabric: sessionStorage.getItem('mrsewing-design-session-v1') })), storage);
  }
  await page.setViewportSize({ width: 390, height: 900 }); await capture('guided-progress-retained-390');
  results.progress.push({ service: 'Selected designs guided journey', closeMethods: ['Escape', 'Browser Back', 'Close'],
    sameLiveIframe: true, phaseRetained: phase, fieldsValidityDesignQuantityFabricRetained: true, explicitAgreementStillUnchecked: true, status: 'PASS' });
  await page.locator('.tailoring-dialog-close').click();
  // Existing Shop confirmation dialog is retained above its live enquiry form.
  await visit('/shop/elegant-white-power-suit/');
  const shopForm = page.locator('[data-shop-whatsapp-form]');
  await shopForm.locator('[name="quantity"]').fill('2');
  await shopForm.locator('[name="preferences"]').fill('Synthetic fabric and measurement discussion.');
  await shopForm.locator('[name="payment"]').selectOption({ index: 1 });
  await shopForm.locator('button[type="submit"]').click();
  const shopDialog = page.locator('#shopEnquiryTerms');
  await shopDialog.waitFor({ state: 'visible' });
  const shopConsent = shopDialog.locator('[data-shop-terms-accept]');
  assert.equal(await shopConsent.isChecked(), false);
  assert(await shopDialog.locator('[data-shop-terms-continue]').isDisabled());
  const shopBefore = await formSnapshot();
  await shopDialog.locator('a[href="/terms-and-conditions/current/"]').click(); await readerReady();
  await closeWith('button');
  assert(await shopDialog.isVisible()); assert.deepEqual(await formSnapshot(), shopBefore);
  assert.equal(await shopConsent.isChecked(), false);
  await shopConsent.check();
  await shopDialog.locator('a[href="/terms-and-conditions/current/"]').click(); await readerReady(); await closeWith('escape');
  assert(await shopDialog.isVisible()); assert.equal(await shopConsent.isChecked(), true);
  await shopDialog.locator('[data-shop-terms-close]').click();
  results.progress.push({ service: 'Protected Shop custom-tailoring enquiry', liveParentDialogRetained: true,
    quantityPreferencesPaymentRetained: true, uncheckedStayedUnchecked: true, explicitCheckedStayedChecked: true,
    whatsappOpened: false, realSubmission: false, status: 'PASS' });
  results.terms.push({ check: 'Effective-PDF acceptance availability', status: 'BLOCKED',
    reason: 'No officially effective PDF is registered. Exact effective HTML remains the compatibility/acceptance document; review Version1.2 is not activated.' });
}
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  try {
    runtime = new Miniflare(convertV4MiniflareOptions({ modules: true, script, compatibilityDate: '2026-11-01',
      host: '127.0.0.1', port: 0, serviceBindings: { ASSETS: asset },
      outboundService: async () => { results.outboundWorkerCalls++; return new Response('Blocked test transport', { status: 503 }); },
    }));
    await runtime.ready;
    browser = await chromium.launch({ executablePath: process.env.CHROMIUM_BINARY || '/usr/bin/chromium', args: ['--no-sandbox'] });
    context = await browser.newContext({ viewport: { width: 390, height: 900 }, reducedMotion: 'reduce', hasTouch: true, timezoneId: 'Africa/Kigali' });
    await context.route('**/*', async route => {
      const request = route.request(), url = new URL(request.url());
      if (url.origin !== ORIGIN) { results.externalAttempts.push({ origin: url.origin, path: url.pathname }); return route.abort(); }
      assert(['GET', 'HEAD'].includes(request.method()) || request.method() === 'POST' && url.pathname === '/__preview/session', 'Only synthetic preview authentication may write.');
      const r = await runtime.dispatchFetch(request.url(), { method: request.method(), headers: await request.allHeaders(),
        ...(request.method() === 'POST' ? { body: request.postDataBuffer() } : {}), redirect: 'manual' });
      const headers = Object.fromEntries(r.headers); delete headers['transfer-encoding']; delete headers.connection;
      await route.fulfill({ status: r.status, headers, body: Buffer.from(await r.arrayBuffer()) });
    });
    page = await context.newPage();
    page.on('pageerror', e => results.errors.push({ url: page.url(), message: e.message }));
    page.on('response', r => { const u = new URL(r.url()); if (u.origin === ORIGIN && r.status() >= 400 && !['/', '/rebuild-review/', '/__preview/session'].includes(u.pathname)) results.missing.push({ path: u.pathname, status: r.status() }); });
    assert.equal((await runtime.dispatchFetch(ORIGIN + '/terms-and-conditions/')).status, 401);
    try { await page.goto(ORIGIN + '/rebuild-review/#review=' + syntheticKey, { waitUntil: 'domcontentloaded' }); }
    catch (error) { if (!/ERR_ABORTED/.test(error.message)) throw error; }
    await page.waitForURL(u => u.pathname === '/' && !u.hash);
    await page.locator('#hero-title').waitFor();
    const cookie = (await context.cookies(ORIGIN)).find(row => row.name === '__Host-ms-preview');
    assert(cookie?.secure && cookie.httpOnly && cookie.sameSite === 'Strict');
    results.authentication = { anonymous: 401, syntheticVerifierOnly: true, secureHttpOnlyStrict: true, fragmentRemoved: true, status: 'PASS' };
    await checkDocumentBytes();
    await contextualTermsChecks();
    await reviewReaderChecks();
    for (const width of [320, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      await checkNavigation('/services/custom-tailoring/', width);
      await checkGalleries(width);
      await checkShop(width);
    }
    assert.deepEqual(results.errors, []);
    assert.deepEqual(results.missing, []);
    assert.deepEqual(results.externalAttempts, []);
    assert.equal(results.outboundWorkerCalls, 0);
    results.status = 'PASS';
  } catch (error) {
    results.status = 'FAIL'; results.failure = { message: error.message, stack: error.stack };
    process.exitCode = 1;
    if (page) try { await capture('failure'); } catch {}
  } finally {
    await browser?.close(); await runtime?.dispose();
    fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results, null, 2) + '\n');
    console.log(JSON.stringify({ status: results.status, authentication: results.authentication, terms: results.terms.length,
      progress: results.progress.length, shop: results.shop.length, gallery: results.gallery.length,
      navigation: results.navigation.length, externalAttempts: results.externalAttempts.length,
      failure: results.failure || null, evidence: path.join(OUT, 'results.json') }, null, 2));
  }
})();
