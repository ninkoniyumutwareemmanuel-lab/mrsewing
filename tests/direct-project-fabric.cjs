/* Direct portfolio link regression: local pages only, no enquiry or provider calls. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = process.env.REVIEW_BASE_URL || 'http://127.0.0.1:8721';
const baseURL = new URL(base);
const projects = [
 ['legacy-navy-graduation-suit', 'MS-177', 'Legacy Navy Graduation Suit'],
 ['off-white-graduation-suit', 'MS-005', 'Off-White Graduation Suit'],
];
(async () => {
 const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || (require('node:fs').existsSync('/usr/lib/chromium/chromium') ? '/usr/bin/chromium' : undefined), args: ['--no-sandbox'] });
 let cases = 0;
 const errors = [];
 async function newContext(width) {
  const cx = await browser.newContext({ viewport: { width, height: 900 }, hasTouch: width < 700, reducedMotion: 'reduce' });
  await cx.route('**/*', r => {
   const url = new URL(r.request().url());
   return url.origin === baseURL.origin && !url.pathname.startsWith('/api/') && r.request().method() === 'GET' ? r.continue() : r.abort();
  });
  return cx;
 }
 const watch = p => p.on('pageerror', e => errors.push(e.message));
 const rows = p => p.evaluate(() => window.MrDesignSelections.read());
 async function stageLink(p, slug) {
  await p.goto(base + '/our-work/' + slug + '/');
  const link = p.getByRole('link', { name: 'Request Something Similar' });
  assert.equal(await link.count(), 1, slug);
  return new URL(await link.getAttribute('href'), base);
 }
 async function checkFabric(p, link, ref, name) {
  await p.goto(link.href);
  await p.locator('#fabricChoiceForm').waitFor({ timeout: 2200 });
  const r = await rows(p);
  assert.equal(r.length, 1);
  assert.equal(r[0].design, ref);
  assert.equal(r[0].project, link.searchParams.get('project'));
  assert.equal(r[0].photo, link.searchParams.get('photo'));
  assert.equal(r[0].quantity, 1);
  assert((await p.locator('[data-shared-design-summary]').textContent()).includes(name));
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
 }
 try {
  for (const width of [390, 1440]) {
   for (const [slug, ref, name] of projects) {
    const source = await newContext(width);
    const p1 = await source.newPage(); watch(p1);
    const link = await stageLink(p1, slug);
    await source.close();
    const cx = await newContext(width);
    const p = await cx.newPage(); watch(p);
    await checkFabric(p, link, ref, name);
    await p.locator('#fabricChoiceForm input[value="advice"]').check();
    const flow = new URL(p.url()).searchParams.get('selectionFlow');
    assert.ok(flow, 'direct entry keeps an isolated quote flow');
    await p.reload();
    assert.equal(new URL(p.url()).searchParams.get('selectionFlow'), flow);
    assert(await p.locator('#fabricChoiceForm input[value="advice"]').isChecked());
    await p.locator('#fabricChoiceForm button[type="submit"]').click();
    await p.waitForURL(u => u.pathname === '/request/');
    assert.equal((await rows(p))[0].design, ref);
    assert.equal(new URL(p.url()).searchParams.get('project'), slug);
    await cx.close();
    cases++;
   }
  }
  const cx = await newContext(390);
  const p = await cx.newPage(); watch(p);
  const legacy = await stageLink(p, projects[0][0]);
  const off = await stageLink(p, projects[1][0]);
  for (const [field, value] of [['design','MS-005'],['project','unknown-project'],['photo','https://example.invalid/not-in-catalogue.jpg']]) {
   const bad = new URL(legacy);
   bad.searchParams.set(field,value);
   await p.goto(bad.href);
   assert(await p.locator('#fabricChoiceForm').isHidden());
   assert.equal(await p.getByText('No designs selected.', { exact: false }).count(), 1);
   cases++;
  }
  await checkFabric(p, legacy, projects[0][1], projects[0][2]);
  const firstFlow=new URL(p.url()).searchParams.get('selectionFlow');
  await checkFabric(p, off, projects[1][1], projects[1][2]);
  const secondFlow=new URL(p.url()).searchParams.get('selectionFlow');
  assert.notEqual(secondFlow, firstFlow);
  await p.goBack();
  assert.equal((await rows(p))[0].design, projects[0][1]);
  cases++;
  await cx.close();
  assert.deepEqual(errors, []);
  console.log(`PASS ${cases} direct Fabric cases; no form submitted or external network used.`);
 } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
