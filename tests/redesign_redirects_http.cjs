/* REDESIGN-SEO-001: real loopback HTTP into native Workerd.
 * The bridge supplies a synthetic HTTPS staging identity and an in-process
 * ASSETS binding serving real approved files. No external origin is contacted.
 * Only a synthetic review verifier replaces the compiled deployment input.
 * Cloudflare edge routing/cache/TLS and GitHub Pages are not emulated here.
 */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { execFileSync } = require('node:child_process');
const { createHash, randomBytes } = require('node:crypto');

const ROOT = path.resolve(__dirname, '..');
const BASE = 'd7cc029ce32a9a0e8bbcc711c0461ea6aabc7852';
// The later owner-reviewed Home cleanup is explicitly authorized. Keep routing
// comparisons at the original checkpoint and pin only its changed Home sources
// to the new recoverable Home checkpoint, never exempt policy/access/catalogue.
const HOMEPAGE_BASE = '55f289340ca07766f03ec558b81d72773d3302d2';
const HOME_REVIEW_FILES = new Set(['index.html', '_data/homepage-content.json',
  '_templates/homepage.html', '_templates/homepage-tailoring.html', '_templates/homepage-photo-first.css',
  'scripts/homepage_content.py', 'scripts/homepage_galleries.py']);
const ORIGIN = 'https://mrsewing-staging.pages.dev';
const ALIASES = ['/collection.html', '/collection.htm'];
const QUERIES = ['', '?utm_source=local-test', '?tag=a%2fb&tag=&space=c%20d&plus=%2B', '?empty=&flag&encoded=%252F'];
const OUT = process.env.REDESIGN_REDIRECT_ARTIFACTS;
const hash = value => createHash('sha256').update(value).digest('hex');
function dependency(names) {
  for (const name of names) {
    try { return require(name); }
    catch (error) { if (error.code !== 'MODULE_NOT_FOUND') throw error; }
  }
  throw new Error('Existing local Workerd dependency is unavailable; no package download attempted.');
}
const { Miniflare, convertV4MiniflareOptions } = dependency([
  'miniflare', '/home/agent/.npm/_npx/32026684e21afda6/node_modules/miniflare',
]);
const compiled = fs.readFileSync(path.join(ROOT, '_worker.js'), 'utf8');
const configurationMatch = compiled.match(/const CONFIG = ([\s\S]+?);\nconst COOKIE =/);
assert(configurationMatch, 'Regenerate the protected preview Worker before running this test.');
const originalConfig = JSON.parse(configurationMatch[1]);
const syntheticKey = randomBytes(32).toString('base64url');
const syntheticConfig = { ...originalConfig, tokenSha256: hash(syntheticKey) };
const candidateScript = compiled.replace(configurationMatch[0],
  'const CONFIG = ' + JSON.stringify(syntheticConfig) + ';\nconst COOKIE =');
const baseTemplate = execFileSync('git', ['show', BASE + ':_templates/rebuild-preview-worker.js'], { cwd: ROOT, encoding: 'utf8' });
const baselineScript = baseTemplate.replace('/*REBUILD_PREVIEW_CONFIG*/ null', JSON.stringify(syntheticConfig));
assert(!candidateScript.includes(syntheticKey));

const report = {
  kind: 'Local TCP HTTP through loopback-only fixture bridge into native Workerd/Miniflare',
  scope: 'Actual compiled candidate Worker, synthetic review verifier only, real approved file ASSETS binding',
  baseline: BASE,
  candidateHeadAtTest: execFileSync('git', ['rev-parse', 'HEAD'], { cwd: ROOT, encoding: 'utf8' }).trim(),
  compiledWorkerSha256: hash(compiled), templateSha256: hash(fs.readFileSync(path.join(ROOT, '_templates/rebuild-preview-worker.js'))),
  tests: [], redirects: [], unrelatedRoutes: [], failures: [],
  externalOriginRequests: 0, outboundWorkerCalls: 0, realEnquiries: 0, advertisingEvents: 0,
  hostedCloudflareVerification: 'NOT TESTED', productionHostRequests: 'NOT SENT',
  limitations: [
    'HTTPS staging scheme/host and Secure cookie transmission are supplied by the loopback test bridge; actual hosted TLS/access edge is not verified.',
    'ASSETS is emulated from the real repository files; platform redirects, cache precedence and remote deployment are not independently verified.',
    'Current GitHub Pages production behavior is not emulated or modified; no claim that GitHub Pages executes Cloudflare _redirects.',
  ],
};
let candidate, baseline, server, cookie = '', assetCalls = 0;
const runtimes = {};

function staticAsset(request) {
  assetCalls++;
  assert(['GET', 'HEAD'].includes(request.method), 'A write reached the static asset fixture.');
  const url = new URL(request.url);
  let name = decodeURIComponent(url.pathname).replace(/^\/+/, '');
  if (!name || name.endsWith('/')) name += 'index.html';
  assert(Object.hasOwn(syntheticConfig.assets, name), 'Unlisted file reached ASSETS.');
  const filename = path.resolve(ROOT, name);
  assert(filename.startsWith(ROOT + path.sep), 'ASSETS path escaped the project.');
  assert(fs.statSync(filename).isFile(), 'Approved asset file is missing.');
  return new Response(request.method === 'HEAD' ? null : fs.readFileSync(filename), {
    headers: { 'Content-Type': syntheticConfig.assets[name].type, 'Cache-Control': 'public,max-age=9999' },
  });
}
function runtime(script) {
  return new Miniflare(convertV4MiniflareOptions({
    modules: true, script, compatibilityDate: '2026-11-01', host: '127.0.0.1', port: 0,
    serviceBindings: { ASSETS: staticAsset },
    outboundService: async () => {
      report.outboundWorkerCalls++;
      throw new Error('External transport denied in local redirect test.');
    },
  }));
}
function guarded(response) {
  assert.match(response.headers['x-robots-tag'], /noindex.*noarchive/);
  assert.match(response.headers['cache-control'], /private.*no-store/);
  assert.equal(response.headers['referrer-policy'], 'no-referrer');
  assert.match(response.headers['content-security-policy'], /connect-src 'self'/);
  assert.match(response.headers['content-security-policy'], /form-action 'none'/);
  assert.equal(response.headers['x-content-type-options'], 'nosniff');
}
async function check(name, run) {
  try {
    const detail = await run();
    report.tests.push({ name, status: 'PASS', ...(detail ? { detail } : {}) });
  } catch (error) {
    report.tests.push({ name, status: 'FAIL', error: error.message });
    report.failures.push({ name, error: error.message });
    throw error;
  }
}
function request(requestPath, { method = 'GET', authenticated = true, target = 'candidate', origin = ORIGIN, body, headers = {} } = {}) {
  return new Promise((resolve, reject) => {
    const outgoing = { 'x-test-worker': target, 'x-test-origin': origin, ...headers };
    if (authenticated && cookie) outgoing.Cookie = cookie;
    if (body !== undefined) outgoing['Content-Length'] = Buffer.byteLength(body);
    const req = http.request({ hostname: '127.0.0.1', port: server.address().port,
      path: requestPath, method, headers: outgoing, agent: false }, res => {
      const chunks = [];
      res.on('data', chunk => chunks.push(chunk));
      res.on('end', () => resolve({ status: res.statusCode, headers: res.headers, body: Buffer.concat(chunks).toString('utf8') }));
    });
    req.on('error', reject);
    if (body !== undefined) req.write(body);
    req.end();
  });
}
function signature(response) {
  const names = ['location', 'content-type', 'x-robots-tag', 'cache-control', 'content-security-policy',
    'referrer-policy', 'permissions-policy', 'x-content-type-options', 'vary'];
  return { status: response.status, bodySha256: hash(response.body),
    headers: Object.fromEntries(names.map(name => [name, response.headers[name] ?? null])) };
}

(async () => {
  try {
    candidate = runtime(candidateScript); baseline = runtime(baselineScript);
    runtimes.candidate = candidate; runtimes.baseline = baseline;
    await Promise.all([candidate.ready, baseline.ready]);
    const allowedOrigins = new Set([ORIGIN, 'https://main.mrsewing-staging.pages.dev',
      'https://mrsewingfashion.com', 'https://www.mrsewingfashion.com', 'https://foreign.invalid']);
    server = http.createServer(async (incoming, outgoing) => {
      try {
        const origin = incoming.headers['x-test-origin'];
        const selected = runtimes[incoming.headers['x-test-worker']];
        assert(allowedOrigins.has(origin) && selected, 'Unknown fixture identity.');
        const chunks = []; let count = 0;
        for await (const chunk of incoming) { count += chunk.length; assert(count < 2048); chunks.push(chunk); }
        const headers = new Headers();
        for (const [name, value] of Object.entries(incoming.headers)) {
          if (!name.startsWith('x-test-') && !['host', 'connection', 'content-length'].includes(name) && value !== undefined) {
            headers.set(name, Array.isArray(value) ? value.join(', ') : value);
          }
        }
        const body = Buffer.concat(chunks);
        if (body.length) headers.set('Content-Length', String(body.length));
        const response = await selected.dispatchFetch(origin + incoming.url, {
          method: incoming.method, headers,
          ...(!['GET', 'HEAD'].includes(incoming.method) && body.length ? { body } : {}), redirect: 'manual',
        });
        outgoing.writeHead(response.status, Object.fromEntries(response.headers));
        outgoing.end(incoming.method === 'HEAD' ? undefined : Buffer.from(await response.arrayBuffer()));
      } catch (error) { outgoing.writeHead(500); outgoing.end('Local fixture bridge failed.'); }
    });
    await new Promise((resolve, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', resolve); });

    await check('Guests remain private; authentication uses the real Worker session route and synthetic credentials', async () => {
      const before = assetCalls;
      for (const alias of ALIASES) {
        const guest = await request(alias, { authenticated: false }); guarded(guest);
        assert.equal(guest.status, 401); assert.equal(guest.headers.location, undefined);
      }
      assert.equal(assetCalls, before);
      const session = await request('/__preview/session', { method: 'POST', authenticated: false,
        headers: { Origin: ORIGIN, 'Content-Type': 'application/json' }, body: JSON.stringify({ review: syntheticKey }) });
      guarded(session); assert.equal(session.status, 200); assert.equal(JSON.parse(session.body).authenticated, true);
      const setCookie = session.headers['set-cookie'][0];
      assert.match(setCookie, /Secure; HttpOnly; SameSite=Strict/);
      cookie = setCookie.split(';', 1)[0];
      return { guestAliasResponses: [401, 401], sessionStatus: 200, syntheticOnly: true };
    });

    await check('Both exact aliases are permanent one-hop redirects with byte-preserved query strings and final Outfits200', async () => {
      for (const alias of ALIASES) for (const query of QUERIES) for (const method of ['GET', 'HEAD']) {
        const before = assetCalls;
        const response = await request(alias + query, { method }); guarded(response);
        assert.equal(response.status, 301, alias + query);
        assert.equal(response.headers.location, '/collections/' + query);
        assert.equal(assetCalls, before, 'A redirect unnecessarily fetched an asset.');
        if (method === 'HEAD') assert.equal(response.body, '');
        const target = await request(response.headers.location, { method }); guarded(target);
        assert.equal(target.status, 200); assert.equal(target.headers.location, undefined);
        if (method === 'GET') {
          assert.match(target.body, /<title>Outfits/);
          assert(target.body.includes('href="https://mrsewingfashion.com/collections/"'));
          assert(target.body.includes('data-ms-private-preview-notice'));
        } else assert.equal(target.body, '');
        report.redirects.push({ path: alias, query, method, status: response.status,
          location: response.headers.location, hops: 1, finalStatus: target.status,
          noindex: response.headers['x-robots-tag'], targetNoindex: target.headers['x-robots-tag'] });
      }
      return { cases: report.redirects.length, methods: ['GET', 'HEAD'], aliases: ALIASES, queryForms: QUERIES.length };
    });

    await check('Unrelated routing and security responses match the d7cc baseline Worker over local HTTP', async () => {
      const paths = ['/', '/suits/', '/collections/', '/collections?keep=a%2fb&keep=', '/collections.html',
        '/collection.html/', '/collection.htm/', '/Collection.html', '/COLLECTION.HTM',
        '/%63ollection.html', '/collec%74ion.htm', '//collection.html', '/collection.html/other',
        '/unknown-route-for-local-test/', '/_data/business.json', '/_worker.js', '/api/enquiry', '/robots.txt'];
      for (const requestPath of paths) for (const method of ['GET', 'HEAD']) {
        const before = await request(requestPath, { method, target: 'baseline' });
        const after = await request(requestPath, { method });
        assert.deepEqual(signature(after), signature(before), method + ' ' + requestPath);
        guarded(after);
        report.unrelatedRoutes.push({ path: requestPath, method, status: after.status,
          location: after.headers.location || null, unchanged: true });
      }
      return { cases: report.unrelatedRoutes.length };
    });

    await check('Production/Main hosts stay denied and write requests stay disabled without enquiries', async () => {
      for (const origin of ['https://main.mrsewing-staging.pages.dev', 'https://mrsewingfashion.com',
        'https://www.mrsewingfashion.com', 'https://foreign.invalid']) {
        const response = await request('/collection.html?x=local', { origin }); guarded(response);
        assert.equal(response.status, 503); assert.equal(response.headers.location, undefined);
      }
      for (const alias of ALIASES) {
        const response = await request(alias, { method: 'POST', body: '{}' }); guarded(response);
        assert.equal(response.status, 503); assert.equal(response.headers.location, undefined);
        assert.equal(JSON.parse(response.body).code, 'SUBMISSION_NOT_SENT');
      }
      const robots = await request('/robots.txt', { authenticated: false }); guarded(robots);
      assert.equal(robots.status, 200); assert.match(robots.body, /Disallow: \/\n/);
      assert.equal(report.outboundWorkerCalls, 0);
      return { realEnquiries: 0, externalRequests: 0 };
    });

    await check('Canonical pages remain direct200 with production indexable source while staging responses are noindex', async () => {
      for (const route of ['/suits/', '/collections/']) {
        const source = fs.readFileSync(path.join(ROOT, route, 'index.html'), 'utf8');
        assert(source.includes('href="https://mrsewingfashion.com' + route + '"'));
        assert(source.includes('<meta name="robots" content="index, follow">'));
        const response = await request(route); guarded(response); assert.equal(response.status, 200);
        assert.equal(response.headers.location, undefined);
      }
    });

    await check('Reviewed homepage checkpoint and original navigation, catalogue, policy and access source files are preserved', async () => {
      const files = ['index.html', 'assets/homepage.js', '_data/homepage-content.json', '_data/homepage-hero-delivery.json',
        '_data/site-shell.json', '_data/rebuild-preview.json', '_data/customer-projects.json', '_data/collection-designs.json',
        '_data/business.json', '_data/customer-policy-facts.json', '_data/public-page-seo.json', 'sitemap.xml', 'robots.txt', '_headers',
        '_templates/homepage.html', '_templates/homepage-tailoring.html', '_templates/homepage-photo-first.css',
        '_templates/homepage-photo-first.js', '_templates/shared/navigation.css', 'scripts/site_shell.py',
        'scripts/build_homepage.py', 'scripts/homepage_content.py', 'scripts/homepage_galleries.py', 'scripts/homepage_resources.py'];
      for (const filename of files) {
        const prior = execFileSync('git', ['show', (HOME_REVIEW_FILES.has(filename) ? HOMEPAGE_BASE : BASE) + ':' + filename], { cwd: ROOT });
        assert.equal(hash(fs.readFileSync(path.join(ROOT, filename))), hash(prior), filename + ' changed outside redirect scope.');
      }
      return { preservedFiles: files.length, homepageCheckpoint: HOMEPAGE_BASE, routingCheckpoint: BASE };
    });
    assert.equal(report.outboundWorkerCalls, 0);
    report.status = 'PASS';
  } catch (error) {
    report.status = 'FAIL';
    if (!report.failures.length) report.failures.push({ name: 'Local test startup or cleanup', error: error.message });
    process.exitCode = 1;
  } finally {
    if (server?.listening) await new Promise(resolve => server.close(resolve));
    await Promise.all([candidate?.dispose(), baseline?.dispose()]);
    if (OUT) {
      fs.mkdirSync(OUT, { recursive: true });
      fs.writeFileSync(path.join(OUT, 'LOCAL_HTTP_RESULTS.json'), JSON.stringify(report, null, 2) + '\n');
    }
    console.log(JSON.stringify({ status: report.status, groups: report.tests.length,
      redirectCases: report.redirects.length, unrelatedRouteComparisons: report.unrelatedRoutes.length,
      outboundWorkerCalls: report.outboundWorkerCalls, realEnquiries: 0,
      hostedVerification: 'NOT TESTED', ...(report.failures.length ? { failures: report.failures } : {}) }, null, 2));
  }
})();
