"""V1.03 owner-approved scope, source facts and stable route regression."""
from pathlib import Path
import json,sys,subprocess,re,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from shared_review_ui import MAIN,OVERVIEWS,MAIN_SERVICES,heading
from ordering_summary import SCOPE,body
from universal_quotation import catalogue
from v103_corrections import enrich_groups
assert len(MAIN)==46 and set(MAIN)-OVERVIEWS==set(SCOPE)
assert set(MAIN_SERVICES)<=set(SCOPE) and '/suits/'in MAIN_SERVICES and '/uniforms-group-orders/'in MAIN_SERVICES
for route in MAIN:assert heading(route).startswith('Before You Order')
for route in SCOPE:
 s=body(route);assert all(x in s for x in ['<h2>Price</h2>','<h2>Timing</h2>','<h2>What to provide</h2>']);assert 'href="/faq/"'not in s and '/terms-and-conditions/current/'in s
 if route.startswith('/clothing/')and route not in ['/clothing/mens-trousers/','/clothing/womens-trousers/','/clothing/mens-shirts/','/clothing/womens-shirts-blouses/','/clothing/jackets-separates/']:
  assert '150,000'not in s
for n in ['_data/commercial-policy.json','_data/customer-policy-facts.json','_data/business.json']:
 assert(R/n).read_bytes()==subprocess.check_output(['git','show','d2385f6c:'+n],cwd=R),n
m=catalogue();ids={c['id']for c in m['categories']};assert {'womens-skirts','made-in-rwanda-shirts'}<=ids
for ident in ['womens-skirts','made-in-rwanda-shirts']:
 c=next(c for c in m['categories']if c['id']==ident);assert not any('/assets/owner-private-'in image['src'] for design in m['designs'] if ident in design['categoryIds'] for image in design['images']),'Private-only media must not be silently made public';assert c['metadataAssociation']=='explicit-only'
styles=[{'id':'test','name':'Double-breasted reference','kind':'design','categoryIds':['mens-suits'],'images':[]}];enrich_groups(styles);assert styles[0]['relatedMetadata']['garments']==['suit'];assert 'double-breasted'in styles[0]['relatedMetadata']['styles']
assert hashlib.sha256((R/'assets/social/gallery-design-references-v1.jpg').read_bytes()).hexdigest()=='f9e9859239dd204065e180ffba0b7a233bfb3d4561e0513d01f2b11e38b7cd2e'
print('PASS46landing/style controls;43concise guides;specificFAQ/effectiveTerms links;newcategories;private-media separation;unchanged commercial/business authorities;exactGallerysocial')

from shared_review_ui import decorate
original=(R/'index.html').read_text();commentless=re.sub(r'<!--.*?-->','',original,flags=re.S)
projected=decorate(commentless,R/'index.html');twice=decorate(re.sub(r'<!--.*?-->','',projected,flags=re.S),R/'index.html')
assert twice.count('data-contact-toggle')==1 and twice.count('id="mrContactActions"')==1,'Commentless safe export must not duplicate Contact'
print('PASS comment-independent shared Contact projection after repeat safe export')
controller=(R/'_templates/service-experience.js').read_text()
assert controller==(R/'assets/service-experience.js').read_text()
assert 'body.scrollHeight <= body.clientHeight + 1 ? halfReading : body.scrollTop'in controller
assert 'if (expanded && !full) halfReading = body.scrollTop;'in controller
print('PASS generated/source guide controller parity; compact reading survives non-scrollable desktop full view')
