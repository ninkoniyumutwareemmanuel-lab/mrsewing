/* Actual first-party adapter and controller in a synthetic private/public DOM.
 * SDK scripts are inert nodes; all network and external storage are forbidden.
 * Queue assertions prove website behavior, never advertising-platform receipt.
 */
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const config = JSON.parse(fs.readFileSync('_data/advertising-measurement.json', 'utf8'));
const adapter = fs.readFileSync('_templates/enquiry-measurement.js', 'utf8');
const controller = fs.readFileSync('_templates/customer-tracking.js', 'utf8')
  .replace('/*customer-tracking-config*/null', JSON.stringify(config));
const CONSENT = 'mrsewing:measurement-consent:v2';
const PENDING = 'mrsewing:measurement-pending:v1';
const RECEIPT = 'mrsewing:measurement-receipt:v1';
const DELIVERED = 'mrsewing:measurement-delivered:v1';
const privateMarker = 'PRIVATE-QA-FIELD-DO-NOT-TRANSMIT';
const checks = [];

function scenario(options = {}) {
  const base = new URL('https://' + (options.host || 'mrsewingfashion.com') +
    (options.path || '/services/custom-tailoring/') + (options.query || ''));
  const local = new Map();
  if (options.choice !== false) local.set(CONSENT, JSON.stringify({version: 2,
    choice: options.choice || 'accepted', scope: 'public-activity-v2', revision: 'phase-two-initial'}));
  const session = new Map(), nodes = [], listeners = {}, docListeners = {};
  const signals = [], meta = [], timers = [], navigations = [];
  let privateOpen = options.private !== false, sequence = 0;
  const storage = map => ({getItem: key => map.get(key) ?? null,
    setItem: (key, value) => map.set(key, value), removeItem: key => map.delete(key)});
  function node(tag) {
    const value = {tag, children: [], listeners: {}, style: {},
      setAttribute(key, item) { this[key] = item; },
      addEventListener(key, fn) { this.listeners[key] = fn; },
      append(...items) { this.children.push(...items); },
      appendChild(item) { this.children.push(item); return item; },
      remove() { this.removed = true; }};
    if (tag === 'a') value.click = () => navigations.push(value.href);
    nodes.push(value); return value;
  }
  const location = {href: base.href, origin: base.origin, hostname: base.hostname,
    pathname: base.pathname, search: base.search, hash: base.hash,
    reload() { throw Error('Tracking must not reload an in-page quotation.'); }};
  const document = {readyState: 'loading', referrer: options.referrer || '',
    head: node('head'), body: node('body'), createElement: node,
    getElementById: () => null,
    querySelector(selector) {
      return privateOpen && selector.includes('[data-quotation-private]') ? {privateMarker} : null;
    },
    addEventListener(key, fn) { (docListeners[key] ||= []).push(fn); }};
  class Event { constructor(type, value = {}) { this.type = type; Object.assign(this, value); } }
  const window = {localStorage: storage(local), sessionStorage: storage(session), location,
    CustomEvent: Event, setTimeout: fn => timers.push(fn),
    addEventListener(key, fn) { (listeners[key] ||= []).push(fn); },
    dispatchEvent(event) {
      if (event.type === 'mrsewing:enquiry-accepted') signals.push(event.detail);
      if (event.type === 'mrsewing:customer-event') meta.push(event.detail);
      for (const fn of listeners[event.type] || []) fn(event);
    }};
  window.top = window;
  const forbidden = () => { throw Error('External transport is forbidden in this isolated tracking test.'); };
  const context = {window, document, location, URL, URLSearchParams, CustomEvent: Event,
    Date, fetch: forbidden, XMLHttpRequest: forbidden,
    crypto: {randomUUID: () => 'synthetic-phase-two-' + (++sequence)},
    history: {replaceState(_state, _title, value) {
      const url = new URL(value, location.href);
      Object.assign(location, {href: url.href, pathname: url.pathname, search: url.search, hash: url.hash});
    }}, performance: {getEntriesByType: () => [{name: base.href}]}};
  vm.runInNewContext(controller, context); vm.runInNewContext(adapter, context);
  for (const fn of docListeners.DOMContentLoaded || []) fn();
  return {window, document, local, session, signals, meta, nodes, timers, navigations,
    form() { return {id: 'mrUniversalQuoteForm', privateMarker,
      value: {name: privateMarker, email: privateMarker, address: privateMarker},
      matches: selector => selector === 'form[data-universal-quotation-form]'}; },
    accepted(form, service = 'custom-tailoring', extra = {}) {
      return window.MrEnquiryMeasurement.providerAccepted(form, 'quotation', service,
        {inline: true, name: privateMarker, ...extra});
    },
    emit(type, detail) { window.dispatchEvent(new Event(type, {detail})); },
    private(value) { privateOpen = value; },
    safe() { window.dispatchEvent(new Event('mrsewing:quotation-safe-view')); },
    events: () => window.dataLayer.filter(value => value?.event),
    choose(label) {
      nodes.find(value => value.textContent === 'Cookie preferences').listeners.click();
      nodes.filter(value => value.textContent === label && !value.removed).at(-1).listeners.click();
    },
    storage(value) {
      if (value === null) local.delete(CONSENT); else local.set(CONSENT, value);
      window.dispatchEvent(new Event('storage', {key: CONSENT, newValue: value, storageArea: window.localStorage}));
    },
    runTimers() { for (const fn of timers.splice(0)) fn(); }};
}

const inline = scenario(), form = inline.form();
assert.equal(inline.events().length, 0, 'No public transport while the private configuration is present.');
assert.equal(inline.document.head.children.filter(value => value.src).length, 0);
assert(inline.accepted(form));
assert.equal(inline.accepted(form), false, 'One accepted signal per form instance.');
assert.equal(inline.signals.length, 1);
assert.deepEqual(Object.keys(inline.signals[0]).sort(), ['eventId', 'inline', 'kind', 'outcome', 'service']);
assert.equal(inline.signals[0].inline, true);
assert.equal(inline.signals[0].outcome, 'provider_accepted');
assert.equal(inline.events().length, 0);
const pending = JSON.parse(inline.session.get(PENDING));
assert.equal(pending.length, 1);
assert.deepEqual(Object.keys(pending[0].value).sort(), ['eventId', 'eventName', 'kind', 'service']);
assert.equal(pending[0].value.eventName, 'quote_request_success');
assert.equal(pending[0].value.eventId, inline.signals[0].eventId);
assert(!JSON.stringify(pending).includes(privateMarker));
inline.safe(); assert.equal(inline.events().length, 0, 'A premature safe-view event cannot bypass the DOM guard.');
inline.runTimers(); assert.deepEqual(inline.navigations, []);
assert(!inline.session.has(RECEIPT), 'Inline acceptance never redirects to the legacy receipt route.');
inline.private(false); inline.safe();
assert.equal(inline.events().filter(value => value.event === 'quote_request_success').length, 1);
assert.equal(inline.events().filter(value => value.event === 'lead_form_success').length, 0);
assert.equal(inline.meta.filter(value => value.eventName === 'quote_request_success').length, 1);
assert(!inline.session.has(PENDING)); assert(inline.session.has(DELIVERED));
inline.safe(); inline.emit('mrsewing:enquiry-accepted', inline.signals[0]);
assert.equal(inline.events().filter(value => value.event === 'quote_request_success').length, 1);
assert(!JSON.stringify(inline.events()).includes(privateMarker));
checks.push('Private in-page acceptance queues bounded non-PII data, stays on the page and flushes once only after the private DOM is gone.');

for (const service of ['alterations', 'garment-care', 'mobile-fitting']) {
  const request = scenario(); assert(request.accepted(request.form(), service));
  request.private(false); request.safe();
  assert.equal(request.events().filter(value => value.event === 'lead_form_success').length, 1, service);
  assert.equal(request.events().filter(value => value.event === 'quote_request_success').length, 0, service);
  assert.equal(request.events().filter(value => value.event === 'appointment_confirmed').length, 0, service);
}
checks.push('Each service acceptance has one mutually exclusive lead event; an appointment enquiry never becomes a confirmed appointment.');

const failed = scenario();
const ordinaryVisit = scenario({private: false});
assert(ordinaryVisit.events().some(value => value.event === 'page_view'));
assert.equal(ordinaryVisit.events().filter(value => /request_success|lead_form_success/.test(value.event)).length, 0,
  'A public page visit or service view is never a successful enquiry.');
for (const outcome of ['failed', 'validation_error', 'started', undefined])
  failed.emit('mrsewing:enquiry-accepted', {eventId: 'synthetic-' + outcome, kind: 'quotation', service: 'custom-tailoring', outcome, inline: true});
assert.equal(failed.events().length, 0); assert(!failed.session.has(PENDING)); assert.equal(failed.timers.length, 0);
for (const id of ['randomForm', 'supportForm'])
  assert.equal(failed.window.MrEnquiryMeasurement.providerAccepted({id}, 'quotation', 'custom-tailoring', {inline: true}), false);
const legacy = scenario({path: '/request/'});
assert(legacy.window.MrEnquiryMeasurement.providerAccepted({id: 'customerRequestForm'}, 'quotation', 'custom-tailoring', {inline: true}));
assert.equal(legacy.signals[0].inline, undefined, 'The inline option does not change legacy form behavior.');
legacy.runTimers(); assert.deepEqual(legacy.navigations, ['/enquiry-received/']);
checks.push('Failed/unaccepted events create no conversion; the inline option is restricted to the marked universal form and leaves legacy receipt behavior intact.');

const withdrawn = scenario(); withdrawn.accepted(withdrawn.form());
assert(withdrawn.session.has(PENDING)); withdrawn.choose('Reject');
assert(!withdrawn.session.has(PENDING));
withdrawn.private(false); withdrawn.safe();
assert.equal(withdrawn.events().filter(value => /request_success|lead_form_success/.test(value.event)).length, 0);
withdrawn.choose('Accept'); withdrawn.safe();
assert.equal(withdrawn.events().filter(value => /request_success|lead_form_success/.test(value.event)).length, 0, 'Reacceptance cannot revive the cleared old enquiry.');
withdrawn.private(true); withdrawn.accepted(withdrawn.form(), 'alterations');
withdrawn.private(false); withdrawn.safe();
assert.equal(withdrawn.events().filter(value => value.event === 'lead_form_success').length, 1);
const crossTab = scenario(); crossTab.accepted(crossTab.form());
crossTab.storage(JSON.stringify({version: 2, choice: 'declined', scope: 'public-activity-v2', revision: 'other-tab-withdrawal'}));
crossTab.private(false); crossTab.safe(); assert(!crossTab.session.has(PENDING));
assert.equal(crossTab.events().filter(value => /request_success|lead_form_success/.test(value.event)).length, 0);
checks.push('Single-tab and cross-tab withdrawal clear pending success; reacceptance permits new actions without reviving old conversions.');

for (const options of [{choice: false}, {choice: 'declined'}, {host: 'phase-two-qa.mrsewing-staging.pages.dev'},
  {query: '?email=private%40example.invalid'}, {referrer: 'https://mrsewingfashion.com/request/'}]) {
  const guarded = scenario(options); guarded.accepted(guarded.form());
  guarded.private(false); guarded.safe(); guarded.runTimers();
  assert.equal(guarded.events().filter(value => /request_success|lead_form_success/.test(value.event)).length, 0, JSON.stringify(options));
  assert.equal(guarded.meta.length, 0, JSON.stringify(options));
  assert.equal(guarded.document.head.children.filter(value => value.src).length, 0, JSON.stringify(options));
  assert.equal(guarded.navigations.length, 0);
}
checks.push('Safe-view cannot bypass absent or declined consent, protected staging, unsafe query parameters or a private referrer.');

const ui = fs.readFileSync('_templates/universal-quotation.js', 'utf8');
const acceptanceGuard = ui.indexOf("if (!response.ok || result.success !== true || typeof result.reference !== 'string' || !result.reference.trim())");
const acceptedSignal = ui.indexOf("providerAccepted(form, 'quotation', service, { inline: true })");
assert(acceptanceGuard >= 0 && acceptanceGuard < acceptedSignal);
assert.equal((ui.match(/providerAccepted\(/g) || []).length, 1);
assert(ui.includes("form.dataset.universalQuotationForm = ''"));
assert.equal(config.googleAds.conversionId, '18587874562');
assert.equal(config.gtm.containerId, 'GTM-WHR49M4D');
assert.equal(config.googleAds.enhancedConversions, false);
checks.push('The UI invokes its single acceptance signal only after HTTP success, provider success and a request reference; existing Google identifiers and disabled enhanced conversions are preserved.');

const supportCode = ui.slice(ui.indexOf('  function supportEvent('), ui.indexOf('  function quotationService('));
assert(supportCode.includes("window.dispatchEvent(new CustomEvent('mrsewing:measurement-input'"));
const supportState = scenario(), supportDetails = [];
supportState.window.addEventListener('mrsewing:measurement-input', event => supportDetails.push(event.detail));
const support = vm.runInNewContext(supportCode + '\nsupportEvent;', {
  window: supportState.window, CustomEvent: supportState.window.CustomEvent, uid: () => 'synthetic-ui-support-12345'
});
const beforePrivate = supportState.events().length;
support('request_started', {service: 'custom-tailoring', name: privateMarker, address: privateMarker});
support('request_submission_failed', {service: 'garment-care', message: privateMarker});
assert.equal(supportState.events().length, beforePrivate, 'Private supporting events cannot start vendor transport');
supportState.private(false);
for (const eventName of ['design_view', 'design_selection', 'fabric_selection']) {
  support(eventName, {service: 'custom-tailoring', fabricPreference: 'own', step: 1, name: privateMarker});
}
const allowedSupportCount = supportDetails.length;
support('lead_form_success', {service: 'custom-tailoring'});
assert.equal(supportDetails.length, allowedSupportCount, 'Supporting helper cannot invent a successful enquiry');
assert(supportDetails.every(detail => Object.keys(detail).every(key => ['eventName','eventId','service','fabricPreference','step'].includes(key))));
assert(!JSON.stringify(supportDetails).includes(privateMarker));
assert.equal(supportState.events().filter(row => /request_success|lead_form_success/.test(row.event)).length, 0);
checks.push('Actual universal UI supporting-event helper preserves existing view/selection/progress names, strips arbitrary fields and cannot bypass private transport guards or create lead conversions.');

const result = {status: 'PASS', checks: checks.map(name => ({name, status: 'PASS'})),
  scope: 'Actual first-party adapter/controller in an isolated synthetic VM; SDK queue intent only',
  realNetworkRequests: 0, realAdvertisingEvents: false, realSubmissions: false,
  platformReceipt: 'NOT TESTED', providerInboxReceipt: 'NOT TESTED'};
if (process.env.REVIEW_ARTIFACTS) {
  fs.mkdirSync(process.env.REVIEW_ARTIFACTS, {recursive: true});
  fs.writeFileSync(process.env.REVIEW_ARTIFACTS + '/universal-tracking-vm-results.json', JSON.stringify(result, null, 2) + '\n');
}
console.log(JSON.stringify(result, null, 2));
