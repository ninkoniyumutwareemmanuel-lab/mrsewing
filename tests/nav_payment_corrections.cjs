/* NAV-001/PAY-001–003: actual compiled protected Worker + Chromium.
 * Synthetic fragment authentication only; every browser request is intercepted,
 * external transport is blocked, and no customer submission/payment is sent.
 */
'use strict';
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const { randomBytes, createHash } = require('node:crypto');
const ROOT = path.resolve(__dirname, '..');
const ORIGIN = 'https://mrsewing-staging.pages.dev';
const OUT = process.env.REVIEW_ARTIFACTS || '/workspace/mrsewing-rebuild-records/controlled-corrections-6936bbad/nav-pay/browser';
function dependency(names) {
  for (const name of names) {
    try { return require(name); }
    catch (error) { if (error.code !== 'MODULE_NOT_FOUND') throw error; }
  }
  throw Error('Existing local native-browser dependency unavailable.');
}
const { Miniflare, convertV4MiniflareOptions } = dependency([
  'miniflare', '/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare',
]);
const { chromium } = dependency(['playwright', 'playwright-core', '/workspace/tools/phase1/node_modules/playwright-core']);
const compiled = fs.readFileSync(path.join(ROOT, '_worker.js'), 'utf8');
const match = compiled.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);
assert(match, 'Generate the protected preview Worker before browser verification.');
const configuration = JSON.parse(match[1]);
const syntheticKey = randomBytes(32).toString('base64url');
const syntheticVerifier = createHash('sha256').update(syntheticKey).digest('hex');
const script = compiled.replace(configuration.tokenSha256, syntheticVerifier);
assert(!script.includes(syntheticKey));
const hub = JSON.parse(fs.readFileSync(path.join(ROOT, '_data/service-information-hub.json'), 'utf8'));
const policy = JSON.parse(fs.readFileSync(path.join(ROOT, '_data/customer-policy-facts.json'), 'utf8'));
const report = {
  layer: 'Local native Workerd/Miniflare + intercepted Chromium; actual compiled Worker and assets, synthetic verifier',
  sourceCommit: configuration.commit || null, widths: [], authentication: null, errors: [],
  externalBrowserAttempts: [], outboundWorkerCalls: 0, realSubmissions: false,
  actualCloudflareDeployment: 'NOT TESTED', providerReceipt: 'NOT TESTED',
};
let runtime, browser, assetCalls = 0;
function guard(response) {
  const headers = response.headers();
  assert.match(headers['x-robots-tag'], /noindex.*noarchive/);
  assert.match(headers['cache-control'], /no-store/);
  assert.equal(headers['referrer-policy'], 'no-referrer');
  assert.match(headers['content-security-policy'], /connect-src 'self'/);
  assert.match(headers['content-security-policy'], /form-action 'none'/);
}
async function assets(request) {
  assetCalls++;
  assert(['GET', 'HEAD'].includes(request.method));
  let relative = decodeURIComponent(new URL(request.url).pathname).replace(/^\/+/, '');
  if (!relative || relative.endsWith('/')) relative += 'index.html';
  const target = path.resolve(ROOT, relative);
  assert(target.startsWith(ROOT + path.sep));
  assert(Object.hasOwn(configuration.assets, relative), 'Unlisted files must not reach ASSETS.');
  return new Response(request.method === 'HEAD' ? null : fs.readFileSync(target), {
    headers: { 'Content-Type': configuration.assets[relative].type },
  });
}
const essential = [
  '70% advance', '30% at completion, before release', 'Eligible domestic Standard custom tailoring',
  'individually approved advance below 70%', 'operational and financial feasibility',
  'three calendar days of the initial payment', 'Express is excluded',
];
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  try {
    runtime = new Miniflare(convertV4MiniflareOptions({
      modules: true, script, compatibilityDate: '2026-11-01', host: '127.0.0.1', port: 0,
      serviceBindings: { ASSETS: assets },
      outboundService: async () => {
        report.outboundWorkerCalls++;
        return new Response('External requests disabled in this isolated test.', { status: 503 });
      },
    }));
    await runtime.ready;
    const executablePath = process.env.CHROMIUM_BINARY || (fs.existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined);
    browser = await chromium.launch({ executablePath, args: ['--no-sandbox'] });
    for (const width of [390, 1440]) {
      const mobile = width < 768;
      const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce', hasTouch: mobile, isMobile: mobile });
      const activate = locator => mobile ? locator.tap() : locator.click();
      await context.route('**/*', async route => {
        const request = route.request(), url = new URL(request.url());
        if (url.origin !== ORIGIN) {
          report.externalBrowserAttempts.push({ origin: url.origin, path: url.pathname, action: 'ABORTED BEFORE NETWORK' });
          return route.abort();
        }
        assert(request.method() === 'GET' || (request.method() === 'POST' && url.pathname === '/__preview/session'), 'Only synthetic preview authentication may write.');
        const response = await runtime.dispatchFetch(request.url(), {
          method: request.method(), headers: await request.allHeaders(),
          body: request.method() === 'POST' ? request.postDataBuffer() : undefined, redirect: 'manual',
        });
        const headers = Object.fromEntries(response.headers);
        delete headers['transfer-encoding']; delete headers.connection;
        await route.fulfill({ status: response.status, headers, body: Buffer.from(await response.arrayBuffer()) });
      });
      const page = await context.newPage();
      page.on('pageerror', error => report.errors.push({ width, message: error.message }));
      try { await page.goto(ORIGIN + '/rebuild-review/#review=' + syntheticKey, { waitUntil: 'domcontentloaded' }); }
      catch (error) { if (!/ERR_ABORTED/.test(error.message)) throw error; }
      await page.waitForURL(url => url.pathname === '/' && !url.hash);
      await page.locator('#hero-title').waitFor({ state: 'visible' });
      const cookie = (await context.cookies(ORIGIN)).find(item => item.name === '__Host-ms-preview');
      assert(cookie?.httpOnly && cookie.secure && cookie.sameSite === 'Strict');
      assert.equal(await page.evaluate(() => document.cookie.includes('__Host-ms-preview')), false);
      report.authentication = 'PASS: synthetic fragment exchanged by actual Worker for secure HttpOnly Strict cookie; fragment erased';
      const view = { width, interaction: mobile ? 'touch tap' : 'mouse click', topics: [], notices: [], completeConditions: null };
      let response = await page.goto(ORIGIN + hub.route, { waitUntil: 'load' });
      assert.equal(response.status(), 200); guard(response);
      assert.equal(await page.locator('base').getAttribute('href'), '/');
      assert.equal(await page.locator('.service-hub-topics a').count(), 13);
      for (const topic of hub.sections) {
        response = await page.goto(ORIGIN + hub.route, { waitUntil: 'load' });
        assert.equal(response.status(), 200); guard(response);
        const expected = new URL(topic.destination, ORIGIN);
        const link = page.locator('.service-hub-topics a[href="' + topic.destination + '"]');
        assert.equal(await link.count(), 1);
        await activate(link);
        await page.waitForURL(url => url.pathname === expected.pathname && url.hash === expected.hash);
        await page.waitForLoadState('load');
        assert.notEqual(new URL(page.url()).pathname, '/', 'A topic must never resolve against the root base to Home.');
        assert.equal(await page.locator('main h1').count(), 1);
        if (expected.hash) {
          const target = page.locator('[id="' + expected.hash.slice(1) + '"]');
          assert.equal(await target.count(), 1);
          const bounds = await target.boundingBox();
          assert(bounds && bounds.y >= -1 && bounds.y < 900, topic.id + ' intended target must be in viewport after actual click');
        }
        view.topics.push({ id: topic.id, actualPath: new URL(page.url()).pathname + new URL(page.url()).hash, status: 'PASS' });
      }
      // Every original directory fragment remains a genuine compatibility
      // target, with a relevant destination instead of a Home redirect.
      response = await page.goto(ORIGIN + hub.route, { waitUntil: 'load' });
      for (const topic of hub.sections) {
        assert.equal(await page.locator('h2[id="' + topic.id + '"]').count(), 1);
        for (const old of topic.legacyAnchors || []) assert.equal(await page.locator('[id="' + old + '"]').count(), 1);
      }
      for (const route of ['/services/custom-tailoring/', '/mensuits/', '/womensuits/']) {
        response = await page.goto(ORIGIN + route, { waitUntil: 'load' });
        assert.equal(response.status(), 200); guard(response);
        const notice = page.locator('main .tailoring-payment-notice');
        assert.equal(await notice.count(), 1);
        assert.equal(await notice.isVisible(), true);
        assert.equal(await notice.locator('details').count(), 0);
        const text = await notice.innerText();
        for (const phrase of essential) assert(text.includes(phrase), route + ' visible notice lacks ' + phrase);
        assert.equal(await notice.locator('a').getAttribute('href'), '/payments/#advance');
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        await notice.screenshot({ path: path.join(OUT, route.split('/').filter(Boolean).join('-') + '-' + width + '.png') });
        await activate(notice.locator('a'));
        await page.waitForURL(ORIGIN + '/payments/#advance');
        assert.equal(await page.locator('main h1').innerText(), 'Payments & Express Service');
        view.notices.push({ route, visibleText: text, linkedFullConditions: 'PASS', status: 'PASS' });
      }
      const payment = page.locator('main .shared-information-page');
      assert.equal(await page.locator('main h1').innerText(), 'Payments & Express Service');
      const complete = await payment.innerText();
      for (const key of ['policyFlexibleAdvance', 'policyOverdueAdvance', 'policyOverdueCancellation']) {
        assert(complete.includes(policy.texts[key]), 'Full unchanged authority must remain accessible: ' + key);
      }
      assert(complete.includes('after tailoring completion and before final cleaning and delivery'));
      await page.locator('#advance').scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(OUT, 'full-conditions-' + width + '.png') });
      view.completeConditions = { status: 'PASS', destination: '/payments/#advance', fullSourcePolicies: 3 };
      report.widths.push(view);
      await context.close();
    }
    assert.equal(report.outboundWorkerCalls, 0);
    assert.deepEqual(report.errors, []);
    report.status = 'PASS';
  } catch (error) {
    report.status = 'FAIL'; report.failure = { message: error.message, stack: error.stack }; process.exitCode = 1;
  } finally {
    await browser?.close(); await runtime?.dispose();
    report.assetsServed = assetCalls;
    fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify({ status: report.status, widths: report.widths.map(view => ({ width: view.width, topicClicks: view.topics.length, notices: view.notices.length })), outboundWorkerCalls: report.outboundWorkerCalls, errors: report.errors, failure: report.failure || null, report: path.join(OUT, 'results.json') }, null, 2));
  }
})();
