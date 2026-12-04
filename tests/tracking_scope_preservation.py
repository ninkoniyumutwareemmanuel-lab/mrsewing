"""Protect existing authorities/event contracts during approved consent repair.

The controller itself must change for TS-CONSENT-001; identifiers, policy,
event definitions and unrelated privacy gates must not change with it.
Behavior is additionally exercised by the existing and cross-tab Node suites.
"""
from pathlib import Path
import json
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '6936bbad5dd8275cb19ee42154b3dc3e80c7d806'
AUTHORITIES = (
    '_data/advertising-measurement.json', '_data/meta-pixel.json',
    '_data/suit-package-prices.json', '_data/tuxedo-package-prices.json',
    '_data/policy-documents.json', '_data/customer-request-backend.json',
    '_data/public-api.json', '_data/shop-products.json',
    '_data/shop-public-enquiries.json', '_data/shop-release.json',
    '_data/public-content-policy.json',
    '_data/business.json', '_data/business-hours.json',
    '_templates/whatsapp-consent.js',
)


def original(path):
    return subprocess.check_output(['git', 'show', BASELINE + ':' + path], cwd=ROOT)


def block(source, start, end):
    first = source.index(start)
    return source[first:source.index(end, first)]


def assert_universal_measurement_extension(case):
    """Permit only the explicitly approved in-page adapters over Phase One."""
    baseline = '6425ad0efee8cff6e40f8d140c344c03634bea92'
    def prior(name):
        return subprocess.check_output(['git', 'show', baseline + ':' + name], cwd=ROOT, text=True)
    name = '_templates/enquiry-measurement.js'
    expected = prior(name)
    changes = [
        ('function providerAccepted(form,kind,service){', 'function providerAccepted(form,kind,service,options={}){'),
        ("  if(!form||form.id!=='customerRequestForm'||!kinds.has(kind)||!services.has(service))return false;",
         "  const universal=form?.matches?.('form[data-universal-quotation-form]')===true;\n  if(!form||(form.id!=='customerRequestForm'&&!universal)||!kinds.has(kind)||!services.has(service))return false;"),
        ("...(window.top!==window?{embedded:true}:{})}", "...(window.top!==window?{embedded:true}:{}),...(universal&&options.inline===true?{inline:true}:{})}"),
    ]
    for before, after in changes:
        case.assertEqual(expected.count(before), 1, before)
        expected = expected.replace(before, after)
    source = (ROOT / name).read_text()
    case.assertEqual(source, expected, name)
    # The event is a bounded acceptance signal, never customer/form content.
    detail = "{eventId,kind,service,outcome:'provider_accepted',...(window.top!==window?{embedded:true}:{}),...(universal&&options.inline===true?{inline:true}:{})}"
    case.assertIn("emit('mrsewing:enquiry-accepted'," + detail + ')', source)
    case.assertNotRegex(detail, r'address|phone|email|requirements|amount|reference|FormData')
    name = '_templates/customer-tracking.js'
    expected = prior(name)
    changes = [
        ('form[data-quotation-form]', 'form[data-quotation-form],[data-quotation-private]'),
        ('if(signal(value)&&!d.embedded)handoffAccepted(value);', 'if(signal(value)&&!d.embedded&&!d.inline)handoffAccepted(value);'),
        (' function receiptState(){',
         " // In-page quotations retain the same consented queue and private-document\n // transport guard. Closing a sensitive panel can retry delivery, but never\n // bypass URL/referrer, consent, withdrawal, event-ID or duplicate checks.\n window.addEventListener('mrsewing:quotation-safe-view',()=>{if(!privateDocument())flush();});\n function receiptState(){"),
    ]
    for before, after in changes:
        case.assertEqual(expected.count(before), 1, before)
        expected = expected.replace(before, after)
    case.assertEqual((ROOT / name).read_text(), expected, name)
    case.assertIn("()=>{if(!privateDocument())flush();}", expected)
    # New marked controls skip the old popup; every unmarked legacy path stays.
    name = '_templates/customer-interactions.js'
    expected = prior(name)
    before = "   let url;try{url=new URL(link.href,location.href);}catch{return;}"
    after = "   if(link.matches('[data-quotation-open],[data-quotation-design],[data-quotation-view]'))return;\n" + before
    case.assertEqual(expected.count(before), 1)
    case.assertEqual((ROOT / name).read_text(), expected.replace(before, after), name)
    # A new configurator action must not also acquire the old selection
    # handler or have its explicit Request This Design label overwritten.
    name = '_templates/design-selections.js'
    expected = prior(name)
    before = "document.querySelectorAll('[data-select-design]')"
    case.assertEqual(expected.count(before), 2)
    expected = expected.replace(before, "document.querySelectorAll('[data-select-design]:not([data-quotation-design])')")
    before = 'if(button){button.dataset.selectDesign=d.id;'
    case.assertEqual(expected.count(before), 1)
    expected = expected.replace(before, "if(button&&!button.hasAttribute('data-quotation-design')){button.dataset.selectDesign=d.id;")
    case.assertEqual((ROOT / name).read_text(), expected, name)


def assert_finite_public_reporting_routes(case):
    """Only source-published category/FAQ identities extend the safe route set."""
    sys.path.insert(0, str(ROOT / 'scripts'))
    from tracking_reporting import public_referrer_paths, reporting_config
    advertising = json.loads((ROOT / '_data/advertising-measurement.json').read_text())
    # The stored authority, identifiers and original allowlist stay frozen;
    # generated configuration may only append the finite new public routes.
    original_paths = advertising['publicReferrerPaths']
    config = json.loads((ROOT / '_data/universal-service-configuration.json').read_text())
    categories = [row['route'] for row in config['categories']]
    faq = json.loads((ROOT / '_data/customer-faqs.json').read_text())
    topics = ['/faq/' + row['slug'] + '/' for row in faq['topics'] if row.get('published', True)]
    expected = list(dict.fromkeys([*original_paths, *categories, *topics]))
    case.assertEqual(public_referrer_paths(original_paths), expected)
    case.assertEqual(len(categories), 9)
    case.assertEqual(len(topics), 21)
    for route in set(expected) - set(original_paths):
        case.assertRegex(route, r'^/(?:clothing/[a-z-]+|uniforms-group-orders|faq/[a-z-]+)/$')
        case.assertNotRegex(route, r'\?|#|^/(?:request|booking|payment|staff|shop)(?:/|$)')
    reporting = reporting_config()
    case.assertEqual(reporting['services']['mobile-fitting'], 'On-site Service')
    for category in config['categories']:
        if category['route'].startswith('/clothing/'):
            case.assertEqual(reporting['pages'][category['route']]['id'], category['id'])
            case.assertEqual(reporting['pages'][category['route']]['service'], 'custom-tailoring')


def assert_tracking_authorities_preserved(case):
    for name in AUTHORITIES:
        case.assertEqual((ROOT / name).read_bytes(), original(name), name)
    assert_universal_measurement_extension(case)
    assert_finite_public_reporting_routes(case)
    # CONTENT004–007 moves recorded programme values into the existing facts
    # authority. All pre-existing facts and effective Terms stay identical;
    # only the new, shared programme placeholders may replace release prose.
    name = '_data/customer-policy-facts.json'
    current = json.loads((ROOT / name).read_text())
    current.pop('programmes', None)
    case.assertEqual(current, json.loads(original(name)), name)
    sys.path.insert(0, str(ROOT / 'scripts'))
    from customer_policies import facts
    texts = facts()['texts']
    def restore(value):
        if isinstance(value, dict):
            return {key: restore(row) for key, row in value.items()}
        if isinstance(value, list):
            return [restore(row) for row in value]
        if isinstance(value, str):
            return re.sub(r'{{(policyProgramme\w+)}}', lambda match: texts[match[1]], value)
        return value
    name = '_data/customer-release.json'
    current_release = restore(json.loads((ROOT / name).read_text()))
    old_release = json.loads(original(name))
    # Latest owner reorganizes only these two shared destinations. Their
    # commercial facts remain byte-frozen by the current scope guard.
    for value in (current_release, old_release):
        for route in ('/benefits/', '/delivery-and-collection/'):
            value['pages'].pop(route)
    case.assertEqual(current_release, old_release, name)
    from ia_scope_preservation import assert_information_scope
    assert_information_scope(case)
    source = (ROOT / '_templates/customer-tracking.js').read_text()
    before = original('_templates/customer-tracking.js').decode()
    for start, end in (
        (' const allowedServices=', ' const ttl='),
        (' function initialContextSafe(', ' const received='),
        (' function campaignValue(', ' function privateDocument('),
        (' function privateDocument(', ' // Only a bounded'),
        (' function googleDebugMarker(', ' function safeURL('),
        (' function safeURL(', ' function canTrack('),
    ):
        expected = block(before, start, end)
        if start == ' function privateDocument(':
            expected = expected.replace('form[data-quotation-form]', 'form[data-quotation-form],[data-quotation-private]')
        case.assertEqual(block(source, start, end), expected, start)
    case.assertEqual(block(source,' function minimal(',' const successEvents='),block(before,' function minimal(',' function deliver('),'unchanged minimal event sanitizer')
    validation="  const d=e.detail;if(d?.outcome!=='provider_accepted'||!['quotation','consultation','product'].includes(d.kind)||!allowedServices.has(d.service))return;"
    case.assertIn(validation,source)
    case.assertIn(validation,before)
    meta = (ROOT / '_templates/meta-event-adapter.js').read_text()
    old_meta = original('_templates/meta-event-adapter.js').decode()
    for prefix in (' const services=', ' const contactChannels=', ' const extendedMap=', ' const map='):
        line = lambda value: next(row for row in value.splitlines() if row.startswith(prefix))
        case.assertEqual(line(meta), line(old_meta), prefix)
    for fragment in (
        "ad_personalization:'denied'", "analytics_storage:'denied'",
        "command('set','allow_enhanced_conversions',false)",
        "command('set','allow_ad_personalization_signals',false)",
        "command('set','ads_data_redaction',true)",
    ):
        case.assertIn(fragment, source)


class TrackingScopePreservation(unittest.TestCase):
    def test_private_backend_infrastructure_and_host_readiness_stay_unchanged(self):
        name = 'scripts/edge/customer-requests.mjs'
        current, before = (ROOT / name).read_text(), original(name).decode()
        for prefix in ('export function ready(env)', 'function permittedHost('):
            line = lambda text: next(row for row in text.splitlines() if row.startswith(prefix))
            self.assertEqual(line(current), line(before), prefix)

    def test_identifiers_commercial_legal_metadata_and_event_privacy_contracts(self):
        assert_tracking_authorities_preserved(self)


if __name__ == '__main__':
    unittest.main()
