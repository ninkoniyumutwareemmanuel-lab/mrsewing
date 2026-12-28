import sys,json,re,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from owner_review_corrections import ROOT,FAQ_IDS
from build_shared_review_ui import pages
from service_homepages import faq_section
B='ee4516b3853d52bee0238f35a64c5aa7e495dc5b'
def old(n):return subprocess.check_output(['git','show',B+':'+n],cwd=ROOT)
count=0
for p,s in pages():
 rel=p.relative_to(ROOT).as_posix();prior=old(rel).decode()
 if any(x in p.parts for x in ['terms-and-conditions','privacy-policy','refund-policy','staff']):assert s==prior;continue
 for pattern in [r'<img\b[^>]*>',r'<link\b[^>]*rel="canonical"[^>]*>',r'<meta\b[^>]*name="robots"[^>]*>']:
  assert re.findall(pattern,s)==re.findall(pattern,prior),(rel,'photo/route/indexing change')
 assert 'Explore Outfits'not in s and'Explore Our Outfits'not in s,rel
 if 'data-shared-review-ui'in s and '<footer'in s:assert 'data-copyright-year'in s,rel
 count+=1
s=(ROOT/'collections/index.html').read_text();assert '<h1 id="show-title">Gallery</h1>'in s and'<title>Gallery'in s
assert 'href="/collections/">Explore Gallery</a>'in(ROOT/'index.html').read_text()
assert 'Explore Gallery'in(ROOT/'services/garment-care/index.html').read_text()
assert '<h1'in(ROOT/'clothing/complete-outfits/index.html').read_text()and'Complete Outfits'in(ROOT/'clothing/complete-outfits/index.html').read_text()
fragment=json.loads((ROOT/'assets/service-information/orderingservicescustomtailoring.json').read_text())['html'];expected=faq_section(FAQ_IDS,'Custom Tailoring FAQs','custom-tailoring-faqs');assert expected in fragment
for n in ['_data/commercial-policy.json','_data/gallery-asset-staging-2026-12-26.json','_data/collection-designs.json','_data/customer-projects.json','_data/universal-service-configuration.json','_data/policy-documents.json','_redirects','_headers','sitemap.xml','assets/customer-tracking.js','assets/service-experience.js','_templates/service-experience.js','assets/policy-documents/terms-and-conditions/1.2.pdf']:
 assert(ROOT/n).read_bytes()==old(n),n
print(json.dumps({'status':'PASS','customerDocuments':count,'FAQOrder':FAQ_IDS,'frozenPricesMediaTermsRoutesTrackingPanel':'UNCHANGED','priority3':'DEFERRED to next bounded batch'},indent=2))
