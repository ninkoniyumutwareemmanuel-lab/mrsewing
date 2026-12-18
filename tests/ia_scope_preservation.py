"""Narrow owner-authorized presentation deltas; business/security stay frozen."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
BASELINE = '732907ff5bd15429855ec7a55bc1922012928efa'
INFORMATION_ROUTES = {'/payments/', '/benefits/', '/delivery-and-collection/', '/customer-information/',
    '/collections/designs/elegant-white-power-suit/', '/collections/designs/classic-brown-executive-suit/',
    '/collections/designs/lavender-elegance-suit/', '/collections/', '/services/mobile-fitting/',
    '/clothing/mens-trousers/', '/clothing/womens-trousers/', '/clothing/mens-shirts/',
    '/clothing/womens-shirts-blouses/', '/clothing/complete-outfits/',
    '/clothing/jackets-separates/', '/uniforms-group-orders/'}


# Latest owner §§25–33 replaces only these public On-site records. Their exact
# approved snapshots include question, answer, provenance, date and source; all
# other historical records retain their original equality checks.
ONSITE_FAQ_REVISED = frozenset(('mobile-how', 'mobile-location', 'mobile-fees',
    'mobile-confirm', 'workplace-measurement', 'mobile-visit-cost', 'event-assistance-cost'))
ONSITE_FAQ_ADDITIONS = ('onsite-package', 'onsite-payment')
ONSITE_FAQ_HASHES = {'mobile-how': '46928aa0811c8e2eafa629f7008dcb578d57c7d92e964200c867630dc1b0db4d', 'mobile-location': 'e4d2cffd52fc953cc6a7a481b12927cd82a87adbf12394b632280e1a9d7d56e2', 'mobile-fees': '0a32a8c8c20da62901d135e1244b7cc6e544e25661de4f72a710efac66462920', 'mobile-confirm': 'aeffc844c59c653af5b2f03778dafe4d9da554a0ed61be90646fb3d421b3d74c', 'workplace-measurement': 'a030094049f2e4d82c9a359617491c9fd95c41612b191e3cbf192f56cf18d598', 'mobile-visit-cost': '9b65c2cc8a487af402798969c27982b990e3953c226db09e37612887d708380f', 'event-assistance-cost': '47e979a2b2289020059b04fdef99d0056f52dfa06657e969843c5fbcbfe1d255', 'onsite-package': 'a7480bd141b437fcc8a8a305d2aecc21a19b0d266cfba610259404e8aace1f9e', 'onsite-payment': '5cc52ea816710ef7ce7cefd62e71684dda8040858b4ace5488f36a057890769f'}
ONSITE_DESCRIPTION = 'Compare the complete independent appointment package, reserved time and fees, and request an individually confirmed visit.'
ONSITE_BASE_FEES = [100000, 150000, 110000, 160000, 120000, 170000,
                    130000, 180000, 140000, 190000, 150000, 200000]


def assert_onsite_faq_record(case, ident, record):
    canonical = json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    case.assertEqual(hashlib.sha256(canonical).hexdigest(), ONSITE_FAQ_HASHES[ident], ident)
    case.assertEqual(record['approvalDate'], '2026-12-02', ident)
    case.assertEqual(record['source'], '/services/mobile-fitting/#service-info-mobile', ident)
    case.assertNotRegex(record['answer'], r'35,000|50,000|policyMobile(?:Measurement|Consultation|Assistance)')


def assert_faq_records_preserved(case, old, current):
    for ident, question in old['questions'].items():
        if ident in ONSITE_FAQ_REVISED:
            assert_onsite_faq_record(case, ident, current['questions'].get(ident))
        else:
            case.assertEqual(current['questions'].get(ident), question, ident)
    for ident in ONSITE_FAQ_ADDITIONS:
        assert_onsite_faq_record(case, ident, current['questions'].get(ident))


def current_onsite_topic(topic):
    expected = dict(topic)
    if expected['slug'] == 'mobile-fitting':
        expected['description'] = ONSITE_DESCRIPTION
        expected['questions'] = topic['questions'] + list(ONSITE_FAQ_ADDITIONS)
    return expected


def assert_approved_onsite_tariffs_only(case, markup):
    """Only the twelve approved table cells may bypass R51's garment-price hold."""
    remainder = markup
    for table in re.findall(r'<table\b[^>]*>.*?</table>', markup, re.S):
        if 'Base appointment fee by region and reserved duration' not in table:
            continue
        amounts = [int(value.replace(',', '')) for value in re.findall(r'([\d,]+)\s+RWF\b', table)]
        case.assertEqual(amounts, ONSITE_BASE_FEES)
        case.assertEqual(len(re.findall(r'<td\b', table)), 12)
        remainder = remainder.replace(table, '', 1)
    case.assertNotRegex(remainder, r'\b[\d,]+\s+RWF\b', 'No garment tariff or unrelated fee is authorized')


def original(path):
    return subprocess.check_output(['git', 'show', BASELINE + ':' + path], cwd=ROOT)


def assert_publication_seo_scope(case, old, current, models, field):
    """Allow only source-gated new publication rows; freeze prior curated rows.

    A generator marker alone is not authority. New routes and every field must
    match the existing permission/index-eligible garment/project projection.
    Existing metadata cannot escape preservation by acquiring that marker.
    """
    additions = set(models) - set(old) - INFORMATION_ROUTES
    case.assertEqual(set(current) - set(old) - INFORMATION_ROUTES, additions,
                     'Only eligible canonical publications may add SEO routes')
    for route in additions:
        case.assertEqual(current[route], models[route][field], route)
    excluded = INFORMATION_ROUTES | additions
    case.assertEqual({k:v for k,v in current.items() if k not in excluded},
                     {k:v for k,v in old.items() if k not in INFORMATION_ROUTES})
    return additions


def assert_information_scope(case):
    for name in ('customer-policy-facts', 'suit-package-prices', 'tuxedo-package-prices',
                 'policy-documents', 'customer-request-backend', 'public-api', 'shop-products',
                 'shop-public-enquiries', 'shop-release', 'public-content-policy', 'business',
                 'business-hours', 'advertising-measurement', 'meta-pixel', 'rebuild-preview'):
        path = '_data/' + name + '.json'
        case.assertEqual((ROOT / path).read_bytes(), original(path), path)
    # Phase One explicitly expands/reorganizes the FAQ information centre.
    # Every prior commercial answer/question identity and legacy route survives.
    path = '_data/customer-faqs.json'
    old_faq, current_faq = json.loads(original(path)), json.loads((ROOT / path).read_text())
    assert_faq_records_preserved(case, old_faq, current_faq)
    topics = {row['slug']: row for row in current_faq['topics']}
    for old_topic in old_faq['topics']:
        old_topic = current_onsite_topic(old_topic)
        topic = topics[old_topic['slug']]
        for key in ('slug', 'questions', 'description', 'destination', 'related'):
            case.assertEqual(topic[key], old_topic[key], old_topic['slug'] + ':' + key)
    case.assertEqual(current_faq['legacyFragments'], old_faq['legacyFragments'])
    for values in old_faq.get('synonyms', []):
        case.assertIn(values, current_faq['synonyms'])
    path = '_data/customer-release.json'
    old, current = json.loads(original(path)), json.loads((ROOT / path).read_text())
    for value in (old, current):
        for route in ('/benefits/', '/delivery-and-collection/'):
            value['pages'].pop(route)
    case.assertEqual(current, old, 'Only owner-authorized shared information page organization may change')
    path = '_data/public-page-seo.json'
    old, current = json.loads(original(path)), json.loads((ROOT / path).read_text())
    from publication_seo import source_models
    publication_models = source_models()
    assert_publication_seo_scope(case, old, current, publication_models, 'metadata')
    case.assertTrue(set(old) <= set(current), 'No established metadata route may be removed')
    for name in ('seo-search-intent', 'seo-keyword-map'):
        path = '_data/' + name + '.json'
        old, current = json.loads(original(path)), json.loads((ROOT / path).read_text())
        if name == 'seo-search-intent':
            for key in set(old) - {'pages', 'date'}:
                case.assertEqual(current[key], old[key], key)
            old, current = old['pages'], current['pages']
        additions = assert_publication_seo_scope(case,
            {v['route']:v for v in old}, {v['route']:v for v in current},
            publication_models, 'intent' if name == 'seo-search-intent' else 'keyword')
        case.assertEqual([v for v in current if v['route'] not in INFORMATION_ROUTES | additions],
                         [v for v in old if v['route'] not in INFORMATION_ROUTES])
    from tracking_scope_preservation import assert_universal_measurement_extension
    assert_universal_measurement_extension(case)
    for name in ('meta-event-adapter.js', 'whatsapp-consent.js',
                 'tailoring-request-dialog.js', 'technical-health.js'):
        path = '_templates/' + name
        if name == 'meta-event-adapter.js':
            from tracking_scope_preservation import restore_approved_meta_coverage
            case.assertEqual(restore_approved_meta_coverage(case, (ROOT / path).read_text()), original(path).decode(), path)
        else:
            case.assertEqual((ROOT / path).read_bytes(), original(path), path)
