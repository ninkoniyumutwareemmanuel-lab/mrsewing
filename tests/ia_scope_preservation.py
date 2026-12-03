"""Narrow owner-authorized presentation deltas; business/security stay frozen."""
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '732907ff5bd15429855ec7a55bc1922012928efa'
INFORMATION_ROUTES = {'/payments/', '/benefits/', '/delivery-and-collection/', '/customer-information/',
    '/collections/designs/elegant-white-power-suit/', '/collections/designs/classic-brown-executive-suit/',
    '/collections/designs/lavender-elegance-suit/', '/collections/'}


def original(path):
    return subprocess.check_output(['git', 'show', BASELINE + ':' + path], cwd=ROOT)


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
    for ident, question in old_faq['questions'].items():
        case.assertEqual(current_faq['questions'].get(ident), question, ident)
    topics = {row['slug']: row for row in current_faq['topics']}
    for old_topic in old_faq['topics']:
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
    case.assertEqual({k:v for k,v in current.items() if k not in INFORMATION_ROUTES},
                     {k:v for k,v in old.items() if k not in INFORMATION_ROUTES})
    case.assertTrue(set(old) <= set(current), 'No established metadata route may be removed')
    for name in ('seo-search-intent', 'seo-keyword-map'):
        path = '_data/' + name + '.json'
        old, current = json.loads(original(path)), json.loads((ROOT / path).read_text())
        if name == 'seo-search-intent':
            for key in set(old) - {'pages', 'date'}:
                case.assertEqual(current[key], old[key], key)
            old, current = old['pages'], current['pages']
        case.assertEqual([v for v in current if v['route'] not in INFORMATION_ROUTES],
                         [v for v in old if v['route'] not in INFORMATION_ROUTES])
    for name in ('customer-tracking.js', 'enquiry-measurement.js', 'meta-event-adapter.js',
                 'whatsapp-consent.js', 'tailoring-request-dialog.js', 'technical-health.js'):
        path = '_templates/' + name
        case.assertEqual((ROOT / path).read_bytes(), original(path), path)
