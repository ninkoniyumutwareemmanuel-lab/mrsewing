"""Deterministic page metadata and staging indexing protection, shared by builders."""
import json,re
from pathlib import Path
from html import escape,unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from project_catalog import projects as approved_projects
from shop_catalog import load as shop_products, route as shop_product_route, categories as shop_categories, category_route
ROOT=Path(__file__).resolve().parents[1]
DOMAIN='https://mrsewingfashion.com'
NOINDEX={'whatsapp.html','services/custom-tailoring/fabric.html','services/vip/subscription.html','request.html','services/custom-tailoring/design-choice.html','services/custom-tailoring/standard-order.html','services/custom-tailoring/special-order.html','booking.html','booking-adjustment.html','booking-housecall.html','booking-workplace.html','measurement-submission.html','reviews.html','w-doublebreasted.html','w-modernsuits.html','shop.html'}
# Public browsing destinations explicitly requested for sitemap discovery,7Nov2026.
# Use shared approved reference/category records; never include request or draft-product routes.
from suit_references import categories as _approved_reference_categories
_reference_categories=_approved_reference_categories()
_design_records=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']

def public_reference_relationships(records, categories):
    """Project SEO from the same reviewed placements used by galleries.

    The category resolver validates permissions/metadata/date evidence before
    this projection. An upload or proposed category is never a placement.
    """
    identifiers={ident for category in categories for ident in category['designIds']}
    references={'/collections/designs/'+record['slug']+'/' for record in records
                if record['published'] and record['id'] in identifiers}
    routes={category['route'] for category in categories if category['designIds']}
    return references,routes

_public_reference_routes,_public_reference_categories=public_reference_relationships(_design_records,_reference_categories)
from public_enquiries import approved as _approved_enquiries
_public_shop_categories={category_route(c) for c in sorted({p['category'] for p in _approved_enquiries()})}
INDEXABLE_ROUTES = {
    *_public_reference_routes,
    *_public_reference_categories,
    *_public_shop_categories,
    '/',
    '/services/custom-tailoring/',
    '/services/curtains/',
    '/services/',
    '/services/express-tailoring/',
    '/services/wedding-tailoring/',
    '/services/graduation-tailoring/',
    '/suits/',
    '/services/alterations/',
    '/services/garment-care/',
    '/services/mobile-fitting/',
    '/services/vip/',
    '/our-work/',
    *['/our-work/'+p['slug']+'/' for p in approved_projects()if p.get('indexingApproved',True)],
    '/about/',
    '/contact/',
    '/faq/',
    '/guides/fabrics/',
    *['/guides/fabrics/'+c['id']+'/' for c in json.loads((ROOT/'_data/fabric-collections.json').read_text())['collections']],
    '/customer-information/',
    '/payments/',
    '/benefits/',
    '/privacy-policy/',
    '/refund-policy/',
    '/delivery-and-collection/',
    '/mensuits/',
    '/womensuits/',
    '/measurements/',
    '/loyalty-program/', '/referral-program/', '/shop/',
    *[shop_product_route(p) for p in shop_products()],
    *[category_route(c) for c in shop_categories()],
}
# The completed Showroom exposes approved references as ordinary static links.
# A cleared catalogue, never unpublished records, controls its eligibility.
if _public_reference_routes:
    INDEXABLE_ROUTES.add('/collections/')
# Distinct, useful category information and own-design quotation destinations.
# Existing suit and advertising URLs retain their established identities.
_phase_two = ROOT / '_data/universal-service-configuration.json'
if _phase_two.is_file():
    INDEXABLE_ROUTES.update(c['route'] for c in json.loads(_phase_two.read_text())['categories'])
from v1_additional_services import ROUTES as _v1_service_routes
INDEXABLE_ROUTES.update(_v1_service_routes)
from shop_release_hold import public_indexing, public_page_navigation
if not public_indexing():
    INDEXABLE_ROUTES = {route for route in INDEXABLE_ROUTES if not route.startswith('/shop/')}
STAGING='<script data-staging-indexing>if(location.hostname.endsWith(".pages.dev")){const m=document.querySelector(\'meta[name="robots"]\');if(m)m.content="noindex, nofollow";}</script>'
def route_for(path):
    rel=Path(path).relative_to(ROOT)
    aliases=json.loads((ROOT/'_data/route-aliases.json').read_text())
    key=rel.parent.name+'.html' if rel.name=='index.html' and rel.parent!=Path('.') else str(rel)
    if key in aliases:return aliases[key]
    if str(rel)=='index.html':return '/'
    return '/'+(str(rel.parent) if rel.name=='index.html' else str(rel.with_suffix(''))) .strip('/')+'/'

class _Metadata(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=True)
        self.meta={};self.canonicals=[];self.images=[]
        self.feed(source)
    def handle_starttag(self,tag,attributes):
        attrs=dict(attributes)
        if tag=='meta':self.meta.setdefault((attrs.get('property') or attrs.get('name') or '').lower(),attrs.get('content',''))
        if tag=='link' and attrs.get('rel')=='canonical':self.canonicals.append(attrs.get('href',''))
        if tag=='img':self.images.append(attrs)

def _replace_meta(source,key,value,property=False):
    """Write exactly one escaped field, irrespective of attribute order/quotes."""
    tag='<meta '+('property' if property else 'name')+'="'+key+'" content="'+escape(value,quote=True)+'">'
    def replace(match):
        attrs=_Metadata(match[0]).meta
        if key not in attrs:return match[0]
        return ''
    source=re.sub(r'<meta\b[^>]*>',replace,source,flags=re.I)
    return source.replace('</head>',tag+'</head>',1)

def _page_schema(source,canonical,title,description):
    """Keep page schema aligned; leave Service/LocalBusiness/legal facts alone."""
    def replace(match):
        value=json.loads(match[2]);changed=False
        nodes=value.get('@graph',[value]) if isinstance(value,dict) else value if isinstance(value,list) else []
        for node in nodes:
            if not isinstance(node,dict):continue
            types=node.get('@type',[]);types=[types] if isinstance(types,str) else types
            if not set(types)&{'WebPage','CollectionPage','AboutPage','ContactPage'}:continue
            if node.get('url')!=canonical and node.get('@id')!=canonical+'#page':continue
            for key,new in [('name',title),('description',description)]:
                if node.get(key)!=new:node[key]=new;changed=True
        return match[1]+json.dumps(value,ensure_ascii=False).replace('<','\\u003c')+match[3] if changed else match[0]
    return re.sub(r'(<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>)(.*?)(</script>)',replace,source,flags=re.I|re.S)

def social_metadata(source,route,override=None):
    """Use the document's canonical identity, including intentional alias targets."""
    parsed=_Metadata(source)
    title=unescape(re.search(r'<title>(.*?)</title>',source,re.I|re.S)[1])
    description=parsed.meta.get('description','')
    canonical=parsed.canonicals[0] if len(parsed.canonicals)==1 else DOMAIN+route
    photo=parsed.meta.get('og:image') or DOMAIN+'/assets/images/mr-logo-480.webp'
    if photo.startswith('/'):photo=DOMAIN+photo
    photo_path=unquote(urlsplit(photo).path)
    alt=parsed.meta.get('og:image:alt')
    if not alt:
        def image_matches(image):
            candidates=[image.get(k,'') for k in ['src','data-original']]
            candidates.extend(candidate.strip().rsplit(' ',1)[0] for candidate in image.get('srcset','').split(',') if candidate.strip())
            return any(unquote(urlsplit(candidate).path)==photo_path for candidate in candidates)
        alt=next((i['alt'] for i in parsed.images if i.get('alt') and image_matches(i)),'Mr Sewing Fashion')
    fields={'og:type':parsed.meta.get('og:type','website'),'og:site_name':'Mr Sewing Fashion','og:title':title,'og:description':description,'og:url':canonical,'og:image':photo,'og:image:alt':alt,
            'twitter:card':parsed.meta.get('twitter:card','summary'),'twitter:title':title,'twitter:description':description,'twitter:image':photo,'twitter:image:alt':alt}
    for key,value in fields.items():source=_replace_meta(source,key,value,property=key.startswith('og:'))
    return _page_schema(source,canonical,title,description) if override else source

def finalize(source,path):
    route=route_for(path)
    from service_review import decorate as service_review
    source=service_review(source,route)
    source=re.sub(r'<style data-shared-critical="[^"]+">.*?</style>','',source,flags=re.S)
    # Install the bounded local-only health observer before deferred controllers.
    # Repeated finalization must not duplicate it. No customer data is collected.
    source=re.sub(r'<script data-mr-technical-health>.*?</script>','',source,flags=re.S)
    health='<script data-mr-technical-health>'+(ROOT/'_templates/technical-health.js').read_text().strip()+'</script>'
    if re.search(r'<meta\b[^>]*\bcharset\s*=',source,re.I):
        source=re.sub(r'(<meta\b[^>]*\bcharset\s*=[^>]*>)',lambda match:match[1]+health,source,count=1,flags=re.I)
    else:
        source=source.replace('<head>','<head>'+health,1)
    # The authenticated rebuild may review Shop development. Production export
    # still applies its own explicit navigation hold regardless of this opt-in.
    from shop_release_hold import private_review_navigation
    if not private_review_navigation():
        source=public_page_navigation(source)
    # Use a square favicon while preserving the approved non-square logo asset.
    source=re.sub(r'<link\b[^>]*\brel=["\'](?:icon|shortcut icon)["\'][^>]*>',lambda m:re.sub(r'\btype=["\'][^"\']*["\']','type="image/png"',re.sub(r'\bhref=["\'][^"\']*["\']','href="/assets/images/favicon-192.png"',m[0])),source,flags=re.I)
    override=json.loads((ROOT/'_data/public-page-seo.json').read_text()).get(route)
    metadata_changed=False
    if override:
        previous=_Metadata(source)
        previous_title=unescape(re.search(r'<title>(.*?)</title>',source,re.I|re.S)[1])
        metadata_changed=previous_title!=override['title'] or previous.meta.get('description')!=override['description']
        from sync_page_seo import apply
        source=apply(source,override)
    name='index.html' if route=='/' else route.strip('/')+'.html'
    # These tags are regenerated, so repeated builds never duplicate them.
    source=re.sub(r'<script src="/assets/public-api[.]js[^"]*" defer></script>','',source)
    if 'customerRequestForm' in source or 'data-commerce-form' in source or 'shopData' in source:source=source.replace('</head>','<script src="/assets/public-api.js?v=staging-r32" defer></script></head>',1)
    source=source.replace('src="/assets/faq-help.js"','src="/assets/faq-help.js?v=staging-r32"').replace('src="/assets/faq-actions.js"','src="/assets/faq-actions.js?v=staging-r32"').replace('src="/assets/request-context.js"','src="/assets/request-context.js?v=staging-r32"').replace('src="/assets/customer-site.js"','src="/assets/customer-site.js?v=staging-r49"').replace('src="/assets/request-draft.js"','src="/assets/request-draft.js?v=staging-r49"').replace('src="/assets/commerce.js"','src="/assets/commerce.js?v=staging-r32"').replace('src="/assets/homepage.js"','src="/assets/homepage.js?v=mobile-motion-r24"')
    for asset in ['customer-site.js','request-draft.js','customer-refinements.js']:
        source=re.sub(r'src="/assets/'+re.escape(asset)+r'(?:\?v=[^"]*)?"','src="/assets/'+asset+'?v=staging-r49"',source)
    source=re.sub(r'<script id="designSelectionData".*?</script>|<script src="/assets/design-selections.js[^"]*" defer></script>|<link rel="stylesheet" href="/assets/design-selections.css[^\"]*">|<script data-mr-selection-module[^>]*></script>|<link data-mr-selection-style[^>]*>','',source,flags=re.S)
    if route in {'/collections/','/suits/'} or route.startswith(('/mensuits/','/womensuits/','/collections/designs/','/services/custom-tailoring/','/request/','/our-work/','/guides/fabrics/')):
        refs=json.loads((ROOT/'_data/request-reference-allowlist.json').read_text());slugs={d['id']:d['slug'] for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
        for id,d in refs.items():d['id']=id;d['route']='/collections/designs/'+slugs[id]+'/'
        from customer_policies import facts as _facts
        fabrics=__import__('customer_guides').request_fabrics()
        selection_data={'patterns':__import__('fabric_collections').patterns(),'designs':refs,'projects':json.loads((ROOT/'_data/portfolio-request-allowlist.json').read_text()),'fabrics':fabrics,'colours':{c['id']:c for c in json.loads((ROOT/'_data/fabric-colours.json').read_text())['colours']},'colourGroups':json.loads((ROOT/'_data/fabric-colours.json').read_text()).get('groups',[])}
        source=source.replace('</head>','<script id="designSelectionData" type="application/json">'+json.dumps(selection_data,ensure_ascii=False).replace('<','\\u003c')+'</script>'+__import__('legacy_selection_loading').tags(route,source)+'</head>',1)
    #26Nov presentation/controller release: refresh changed assets without
    #changing approved canonical URLs or environment-specific indexing rules.
    for asset in ['customer-site.js','request-draft.js','commerce.js','homepage.js','about-navigation.js','contact-navigation.js','collections-navigation.js','journey-navigation.js','collections-v3.js','fabric-showroom.js','fabric-showroom.css','service-landings.css']:
        source=re.sub(r'(?P<attribute>src|href)="/assets/'+re.escape(asset)+r'(?:\?[^"]*)?"',lambda m:m['attribute']+'="/assets/'+asset+'?v=experience-20261126"',source)
    source=re.sub(r'<script data-staging-indexing>.*?</script>','',source,flags=re.S)
    source=re.sub(r'<meta\b(?=[^>]*\bname=["\']robots["\'])[^>]*>','',source,flags=re.I)
    rel=Path(path).relative_to(ROOT);aliases=json.loads((ROOT/'_data/route-aliases.json').read_text())
    key=rel.parent.name+'.html' if rel.name=='index.html' and rel.parent!=Path('.') else str(rel)
    robots='index, follow' if route in INDEXABLE_ROUTES and key not in aliases and 'data-publication-hold' not in source else 'noindex, follow'
    source=social_metadata(source,route,metadata_changed)
    source=source.replace('</head>','<meta name="robots" content="'+robots+'">'+STAGING+'</head>',1)
    from whatsapp_consent import protect
    source=protect(source)
    source=re.sub(r'<script src="/assets/customer-interactions[.]js(?:\?[^"]*)?" defer></script>|<link rel="stylesheet" href="/assets/customer-interactions.css">','',source)
    source=re.sub(r'<script src="/assets/enquiry-measurement[.]js(?:\?[^"]*)?" defer></script>','',source)
    source=re.sub(r'<script src="/assets/(?:customer-tracking|meta-event-adapter)[.]js(?:\?[^"]*)?" defer></script>|<link rel="stylesheet" href="/assets/customer-tracking[.]css(?:\?[^"]*)?">','',source)
    source=source.replace('</head>','<link rel="stylesheet" href="/assets/customer-tracking.css?v=20261127"><script src="/assets/meta-event-adapter.js?v=20261127" defer></script><script src="/assets/customer-tracking.js?v=20261127" defer></script><script src="/assets/enquiry-measurement.js?v=release-20261126" defer></script><link rel="stylesheet" href="/assets/customer-interactions.css"><script src="/assets/customer-interactions.js?v=tracking-20261127" defer></script></head>',1)
    # The two primary visual landings need these small shared styles at first
    # paint. Inline the exact maintained CSS at its existing cascade position,
    # avoiding two cold critical-path requests without changing presentation.
    if route in {'/','/collections/'}:
        for asset in ['customer-tracking','customer-interactions']:
            css=(ROOT/'_templates'/(asset+'.css')).read_text()
            pattern=r'<link rel="stylesheet" href="/assets/'+asset+r'[.]css(?:\?[^"]*)?">'
            source=re.sub(pattern,lambda match:'<style data-shared-critical="'+asset+'">'+css+'</style>',source)
    # GitHub Pages serves legacy .html files without interpreting Cloudflare _redirects.
    # An instant HTML refresh is a crawler-readable canonical redirect fallback;
    # existing data-legacy-url JavaScript still preserves query strings and hashes.
    # Do not put a refresh on root index.html: it also serves the homepage at /.
    source=re.sub(r'<meta\s+data-legacy-canonical-redirect\b[^>]*>', '', source, flags=re.I)
    if rel.parent==Path('.') and rel.suffix=='.html' and rel.name!='index.html':
        redirect='<meta data-legacy-canonical-redirect http-equiv="refresh" content="0;url='+escape(route,quote=True)+'">'
        if source.count('</head>')!=1:raise ValueError('Expected one head on legacy page: '+rel.name)
        source=source.replace('</head>',redirect+'</head>',1)
    # One shared contextual mechanism, including dynamically opened request forms.
    # The legal source/acceptance document stays distinct from protected PDF review.
    from terms_reader import decorate_contextual_terms
    source=decorate_contextual_terms(source,path)
    from service_experience import decorate as service_experience
    source=service_experience(source,path)
    from universal_experience import decorate as quotation_experience
    source=quotation_experience(source,path)
    source=__import__('image_scheduling').finalize(source,route)
    source=__import__('shared_review_ui').decorate(source,path)
    source=__import__('seo_review').decorate(source,path)
    source=__import__('v101_customer_review').decorate(source,path)
    source=__import__('v103_corrections').decorate(source,path)
    return '\n'.join(line.rstrip() for line in source.splitlines())+'\n'
