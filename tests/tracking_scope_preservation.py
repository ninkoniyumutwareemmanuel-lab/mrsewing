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


def assert_tracking_authorities_preserved(case):
    for name in AUTHORITIES:
        case.assertEqual((ROOT / name).read_bytes(), original(name), name)
    # The only integration-signal addition identifies embedded same-origin
    # journeys, preventing the new standalone acknowledgement navigation there.
    name='_templates/enquiry-measurement.js'
    old=original(name).decode()
    expected=old.replace("{eventId,kind,service,outcome:'provider_accepted'}", "{eventId,kind,service,outcome:'provider_accepted',...(window.top!==window?{embedded:true}:{})}")
    case.assertNotEqual(expected,old)
    case.assertEqual((ROOT/name).read_text(),expected,name)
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
        case.assertEqual(block(source, start, end), block(before, start, end), start)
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
