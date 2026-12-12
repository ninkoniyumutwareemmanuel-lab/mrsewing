"""Finite reporting labels from the existing approved public website sources.

No additional destination, identifier, tracking action or commercial registry.
Private forms, unpublished designs and customer-provided labels are excluded.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def public_referrer_paths(existing):
    """Extend only approved finite public category/topic identities, never forms."""
    config=json.loads((ROOT/'_data/universal-service-configuration.json').read_text())
    routes=[c['route'] for c in config['categories']]
    for route in routes:
        if route not in {'/mensuits/','/womensuits/','/uniforms-group-orders/'} and not re.fullmatch(r'/clothing/[a-z-]+/',route):
            raise ValueError('Unreviewed public category measurement route')
    topics=json.loads((ROOT/'_data/customer-faqs.json').read_text())['topics']
    routes += ['/faq/'+topic['slug']+'/' for topic in topics if topic.get('published',True) and re.fullmatch(r'[a-z-]+',topic['slug'])]
    return list(dict.fromkeys([*existing,*routes]))


def reporting_config():
    metadata = json.loads((ROOT / '_data/public-page-seo.json').read_text())
    release = json.loads((ROOT / '_data/customer-release.json').read_text())
    services = {row['id']: row['title'] for row in release['services']}
    services['mobile-fitting'] = 'On-site Service'
    pages = {}
    private = re.compile(r'^/(?:request|booking|privacy-policy|terms-and-conditions|refund-policy|customer-support|measurement-submission|referral-program|staff|whatsapp|shop)(?:/|$)|/(?:selected-designs|fabric|measurements)(?:/|$)')
    for route, record in metadata.items():
        if private.search(route):
            continue
        parts = route.strip('/').split('/')
        title = record['title'].split(' | ', 1)[0]
        item = {'id': route.strip('/') or 'home', 'label': title,
                'section': parts[0] or 'home'}
        if len(parts) > 1 and parts[0] == 'services' and parts[1] in services:
            item['service'] = parts[1]
        pages[route] = item
    for category in json.loads((ROOT/'_data/universal-service-configuration.json').read_text())['categories']:
        if category['route'] in pages and category['route'].startswith('/clothing/'):
            pages[category['route']].update(id=category['id'],service='custom-tailoring')
    # The FAQ catalogue already excludes unpublished topics/questions. Only
    # public topic identities/titles are read; answer and search text never is.
    faq = json.loads((ROOT / '_data/customer-faqs.json').read_text())
    for topic in faq['topics']:
        if topic.get('published', True):
            route = '/faq/' + topic['slug'] + '/'
            pages[route] = {'id': 'faq/' + topic['slug'], 'label': topic['title'],
                            'section': 'faq', 'faq_topic': topic['slug']}
    from build_collections import load, design_route, design_name
    designs = {}
    for design in load()[0]:
        route = design_route(design)
        # The publication-gated loader is the same authority used by the
        # catalogue. No handwritten tracking allowlist, image URLs or options.
        designs[design['id']] = {'name': design_name(design), 'route': route,
                                 'photoCount': len(design['images'])}
        if route in pages:
            pages[route].update(garment_id=design['id'], garment_name=design_name(design))
    # This technical acknowledgement has no submitted data or order status.
    pages['/enquiry-received/'] = {'id': 'enquiry-received', 'label': 'Request Status',
                                  'section': 'enquiry-status'}
    return {'pages': pages, 'services': services, 'designs': designs}
