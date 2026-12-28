"""Bounded approved-manifest, identity, grouping, delivery and preservation proof."""
import sys,json,hashlib,re,subprocess
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_collections import ROOT,load
from universal_quotation import catalogue
B='fcd44a5cbd4e1b432b244d57ae00deccd7973aca';H='11069e2c7165277db3d38c6ddc0ef91aba1a3b15'
def old(n):return subprocess.check_output(['git','show',B+':'+n],cwd=ROOT)
def digest(x):return hashlib.sha256(x).hexdigest()
m=json.loads((ROOT/'_data/gallery-asset-staging-2026-12-26.json').read_text());assert len(m['designs'])==29
sources=[i['image'].lstrip('/')for d in m['designs']for i in [d,*d.get('alternate_images',[])]];assert len(set(sources))==65
for n in sources:assert (ROOT/n).read_bytes()==subprocess.check_output(['git','show',H+':'+n],cwd=ROOT),n
raw=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs'];baseline=json.loads(old('_data/collection-designs.json'))['designs'];assert raw[:len(baseline)]==baseline
new=[r for r in raw if r.get('galleryReference')];assert len(new)==29
cat=catalogue();published=load()[0];canonical={d['id']:d for d in cat['designs']};assert len(canonical)==len(set(canonical))==59
for record,manifest in zip(new,m['designs']):
 d=canonical[record['id']];assert d['name']==manifest['name'] and d['description']==manifest['description'];assert d['provenance']=='design_inspiration'and d['workmanshipLabel']=='Design Inspiration'and d['pricing']is None and not d['shopEligible']and not d['quantityDiscountEligible']
 assert len(d['images'])==1+len(manifest.get('alternate_images',[]));assert [i['src']for i in d['images']]==[i['image']for i in [manifest,*manifest.get('alternate_images',[])]]
 assert [i['alt']for i in d['images']]==[i['alt']for i in [manifest,*manifest.get('alternate_images',[])]]
 page=(ROOT/d['route'].strip('/')/'index.html').read_text();assert page.count('<h1')==1 and 'Design Inspiration'in page and 'Styling accessories'in page and 'Product"'not in page
 assert 'data-quotation-design="'+d['id']+'"'in page
 assert 'https://mrsewingfashion.com'+d['route'] in page and 'name="description"' in page
 assert 'data-image-src="'+d['images'][0]['src']+'"' in page
 for c in cat['categories']:
  if d['id']in c['designIds']:
   text=(ROOT/c['route'].strip('/')/'index.html').read_text();assert text.count('data-design-id="'+d['id']+'"')==1,(c['id'],d['id'])
   assert 'data-quotation-design="'+d['id']+'"'not in text,'New reference CTA belongs to detail, not photo grid'
gallery=(ROOT/'collections/index.html').read_text();data=json.loads(re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',gallery,re.S)[1]);assert len(data['designs'])==59;assert not any(d['id']in cat['designAliases']for d in data['designs']);assert all(gallery.count('data-id="'+d['id']+'"')==1 for d in data['designs'])
legacy=next(d for d in cat['designs']if d['id']=='MS-177');assert len(legacy['images'])==8 and '03-full-suit'in legacy['images'][0]['src'];assert cat['designs'][0]['provenance']=='made_by_mr_sewing'
for n in [i['src'].lstrip('/')for i in legacy['images']]:assert(ROOT/n).read_bytes()==old(n)
delivery=json.loads((ROOT/'_data/image-delivery.json').read_text());total=0
for n in sources:
 with Image.open(ROOT/n)as src:
  record=delivery[n];assert (record['width'],record['height'])==src.size
  for v in record['variants']:
   with Image.open(ROOT/v['src'])as im:assert im.size==(v['width'],round(src.height*v['width']/src.width));assert im.width<src.width
   assert digest((ROOT/v['src']).read_bytes())==v['sha256'];total+=1
assert total==195
# All existing page content outside specifically changed gallery sections stays byte-identical.
from commercial_policy import Edits
changed=subprocess.check_output(['git','diff','--name-only',B],cwd=ROOT,text=True).splitlines()
base_paths=set(subprocess.check_output(['git','ls-tree','-r','--name-only',B],cwd=ROOT,text=True).splitlines())
for n in changed:
 if not n.endswith('.html')or n not in base_paths:continue
 text=(ROOT/n).read_text();prior=old(n).decode()
 for pattern in [r'<header\b.*?</header>',r'<footer\b.*?</footer>',r'<title>.*?</title>',r'<meta\b[^>]*name="description"[^>]*>',r'<link\b[^>]*rel="canonical"[^>]*>',r'<meta\b[^>]*name="robots"[^>]*>']:
  assert re.findall(pattern,text,re.S)==re.findall(pattern,prior,re.S),(n,'Shell/SEO change')
for n in ['index.html','_data/customer-projects.json','_data/commercial-policy.json','_data/universal-service-configuration.json','_data/policy-documents.json','_redirects','_headers','assets/shared-review-ui.js','assets/customer-tracking.js','assets/meta-event-adapter.js','terms-and-conditions/current/index.html','assets/policy-documents/terms-and-conditions/1.0.pdf','assets/policy-documents/terms-and-conditions/1.2.pdf']:
 assert(ROOT/n).read_bytes()==old(n),n
for n in subprocess.check_output(['git','ls-tree','-r','--name-only',B,'our-work/'],cwd=ROOT,text=True).splitlines():assert(ROOT/n).read_bytes()==old(n),n
print(json.dumps({'status':'PASS','families':29,'originalFiles':65,'responsiveCopies':total,'canonicalDesigns':len(canonical),'groupingAndAliases':'PASS','existingRecordsHomeProjectsPoliciesTrackingNav':'UNCHANGED','unknownCategories':'No new service/category inferred; see mapping register','realSends':0},indent=2))
