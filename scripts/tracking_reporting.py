"""Finite reporting labels from the existing approved public website sources.

No additional destination, identifier, tracking action or commercial registry.
Private forms, unpublished designs and customer-provided labels are excluded.
"""
import json
import re
from pathlib import Path
from urllib.parse import unquote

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
    from portfolio_requests import model as portfolio_model
    from universal_quotation import published_design_media
    published=load()[0]
    portfolios=portfolio_model()
    media,aliases,_=published_design_media(published,portfolios)
    pool={design['id']:design for design in published}
    designs = {}
    for design in published:
        route = design_route(design)
        # The publication-gated loader is the same authority used by the
        # catalogue. No handwritten tracking allowlist, image URLs or options.
        canonical=aliases.get(design['id'],design['id'])
        canonical_images=media[canonical]
        indexes=(list(range(len(canonical_images))) if canonical==design['id'] else
                 [next(n for n,image in enumerate(canonical_images) if unquote(image['src'])==unquote(photo['src'])) for photo in design['images']])
        family=[item for item in published if aliases.get(item['id'],item['id'])==canonical]
        project_name=next((project['name'] for project in portfolios.values() if project['designRef']==canonical),None) if len(family)>1 else None
        designs[design['id']] = {'name': project_name or design_name(pool[canonical]), 'route': route,
                                 'photoCount': len(indexes), 'canonicalId': canonical,
                                 'photoIndexes': indexes}
        if route in pages:
            pages[route].update(garment_id=canonical, garment_name=designs[design['id']]['name'])
    # These are fixed public navigation choices, never search text or arbitrary
    # user hashes. Google keeps its existing URL policy; only expanded-consent
    # Meta measurement may use these exact route/value combinations.
    queries={'/collections/':{
        'style':['',*sorted({value for design in published for value in design['styles']})],
        'occasion':['',*sorted({value for design in published for value in design['occasions']}|{'graduation','wedding','civil-wedding'})]}}
    from clothing_categories import active
    garments=sorted({row['filterValue'] for row in active(published) if row['filterField']=='garment'})
    if garments:queries['/collections/']['garment']=['',*garments]
    for values in queries['/collections/'].values():
        if any(value and not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',value) for value in values):
            raise ValueError('Public tracking navigation requires fixed bounded identifiers')
    anchors={}
    for topic in faq['topics']:
        if not topic.get('published',True):continue
        ids=[ident for ident in topic['questions'] if faq['questions'][ident].get('published',True)]
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',topic['slug']) or any(not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',ident) for ident in ids):
            raise ValueError('Public FAQ anchors require published fixed identifiers')
        anchors['/faq/'+topic['slug']+'/']=ids
    # This technical acknowledgement has no submitted data or order status.
    pages['/enquiry-received/'] = {'id': 'enquiry-received', 'label': 'Request Status',
                                  'section': 'enquiry-status'}
    return {'pages': pages, 'services': services, 'designs': designs,
            'navigation':{'queries':queries,'anchors':anchors}}
