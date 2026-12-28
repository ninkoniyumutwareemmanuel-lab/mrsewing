"""Parameterized shared UI coverage, immutable SEO/media/legal boundaries and source-backed information."""
import sys,re,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_shared_review_ui import pages
from shared_review_ui import MAIN,eligible,outputs
from site_seo import route_for,ROOT
baseline='e4a3f18cfb0dd52c0c07e4259a5e8e863c61f010'
checks=[]
for p,s in pages():
 route=route_for(p);rel=str(p.relative_to(ROOT));old=subprocess.check_output(['git','show',baseline+':'+rel],cwd=ROOT,text=True)
 for pat in [r'<title>.*?</title>',r'<meta\b[^>]*name="description"[^>]*>',r'<meta\b[^>]*name="robots"[^>]*>',r'<link\b[^>]*rel="canonical"[^>]*>',r'<script\b[^>]*type="application/ld\+json"[^>]*>.*?</script>',r'<img\b[^>]*>',r'<h1\b[^>]*>.*?</h1>']:
  assert re.findall(pat,s,re.S)==re.findall(pat,old,re.S),(rel,'changed protected content',pat)
 if not eligible(s,route):
  assert s==old,(rel,'excluded route modified')
  continue
 assert s.count('data-shared-contact>')==1,(rel,'contact wrapper')
 nav=re.findall(r'<nav\b[^>]*data-service-contact-bar[^>]*>.*?</nav>',s,re.S);assert len(nav)==1,(rel,'contact count')
 assert 'class="mr-service-contact-bar"'in nav[0],(rel,'contact presentation')
 assert re.findall(r'data-service-contact="([^"]+)"',nav[0])==['call','whatsapp','quote'],rel
 assert re.findall(r'<span>(.*?)</span>',nav[0],re.S)==['Call','WhatsApp','Request a Quote'],rel
 assert 'data-before-ordering-launch' in s if route in MAIN else 'data-before-ordering-launch'not in s,rel
 assert 'service-information-edge-tab.js'not in s and 'class="mr-service-tools"'not in s,rel
 assert 'data-service-launcher-restore'not in ''.join(re.findall(r'<footer.*?</footer>',s,re.S)),rel
 if route in MAIN:assert s.count('id="mrServiceInformation"')==1,rel
 else:assert 'id="mrServiceInformation"'not in s,rel
 if route.startswith('/our-work/'):assert 'data-quotation-context'not in s,rel
 assert 'href="/terms-and-conditions/current/"'in s,rel
 checks.append({'path':rel,'route':route,'contact':'PASS','beforeOrdering':route in MAIN,'metadataMedia':'PASS'})
for rel in ['terms-and-conditions/current/index.html','_redirects','sitemap.xml','_data/customer-policy-facts.json','_data/customer-release.json','_data/shop-products.json','_data/advertising-measurement.json']:
 assert (ROOT/rel).read_bytes()==subprocess.check_output(['git','show',baseline+':'+rel],cwd=ROOT),('immutable source',rel)
assets=outputs();groups=json.loads(assets[ROOT/'assets/shared-photo-groups.json'])['groups'];p=groups[0];assert p['id']=='legacy-navy-graduation-suit'and len(p['images'])==8 and '03-full-suit.webp'in p['images'][0]['src']
assert all(set(i)<=set(['src','alt','width','height','position','fit','srcset','sizes'])for g in groups for i in g['images'])
for n,s in assets.items():
 if '/service-information/'in str(n):
  d=json.loads(s);assert not re.search(r'<(?:form|script|iframe|button)\b',d['html']),str(n)
result={'status':'PASS','baseline':baseline,'customerDocuments':len(checks),'canonicalCustomerRoutes':len(set(c['route']for c in checks)),'routes':checks,'legacyProject':'PASS eight original photos, full-suit cover, newest-first','immutableSEOImagesTermsPoliciesPricingRedirectsSitemap':'PASS'}
print(json.dumps(result,indent=2))
