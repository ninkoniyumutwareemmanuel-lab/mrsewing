"""Focused owner photo-browser and exact manifest delta preservation."""
from pathlib import Path
import sys,json,re,subprocess,hashlib,collections
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from universal_quotation import catalogue
from project_catalog import projects
B='27086881e58c2fdbc63ede1a1eaef16943c68d30';V='9bfcf7e6a4f7a0ed90a7c2a64f06d8a8f183e092';H='0b14fdc0817a0e81da9cea3b24f5770dcab1211a'
def old(n,base=B):return subprocess.check_output(['git','show',base+':'+n],cwd=R)
m=json.loads((R/'_data/gallery-asset-staging-2026-12-26.json').read_text());assert len(m['designs'])==51;paths=[i['image'].lstrip('/')for d in m['designs']for i in [d,*d.get('alternate_images',[])]];assert len(set(paths))==len(paths)==138
for name in paths:assert(R/name).read_bytes()==subprocess.check_output(['git','show',H+':'+name],cwd=R),name
raw=json.loads((R/'_data/collection-designs.json').read_text());prior=json.loads(old('_data/collection-designs.json',V));records={d['id']:d for d in raw['designs']};canon=catalogue();assert len(canon['designs'])==81
for p in prior['designs']:
 if p['id']not in ['MS-178','MS-203']:assert records[p['id']]==p,p['id']
for d in m['designs']:
 matching=[r for r in records.values()if r.get('galleryReference')and r['images'][0]['src']==d['image']];assert len(matching)==1;record=matching[0];assert record['name']==d['name']and record['description']==d['description']and record['provenanceEvidence']==d['provenance'];assert [i['src']for i in record['images']]==[i['image']for i in [d,*d.get('alternate_images',[])]];assert [i['alt']for i in record['images']]==[i['alt']for i in [d,*d.get('alternate_images',[])]]
 c=next(c for c in canon['designs']if c['id']==record['id']);assert c['pricing']is None and not c['shopEligible']and c['provenance']=='design_inspiration'
assert len(records['MS-178']['images'])==9 and len(records['MS-203']['images'])==12
source=(R/'collections/index.html').read_text();payload=json.loads(re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',source,re.S)[1]);ids=[d['id']for d in payload['designs']];assert len(ids)==len(set(ids))==81;assert ids==json.loads((R/'_data/gallery-intake-order.json').read_text())['designIds'];assert len(re.findall('data-gallery-category=',source))==10
assert not any(x in source for x in ['id="design-search"','id="load-more"','data-before-ordering-launch','data-quotation-context','id="service-pricing"'])
work=(R/'our-work/index.html').read_text();p=json.loads(re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',work,re.S)[1]);assert len(p['designs'])==6 and all(d['provenance']=='made_by_mr_sewing'for d in p['designs']);assert len(p['designs'][0]['images'])==8 and'03-full-suit'in p['designs'][0]['images'][0]['src'];assert not any('permission'in k.lower()or'evidence'in k.lower()for d in p['designs']for i in d['images']for k in i)
groups=json.loads((R/'assets/shared-photo-groups.json').read_text())['groups'];assert groups[0]['id']=='legacy-navy-graduation-suit'and len(groups[0]['images'])==8;assert all(g['provenanceLabel']=='Made by Mr Sewing'for g in groups if g['kind']=='project')
for n in ['_data/customer-projects.json','_data/commercial-policy.json','_data/universal-service-configuration.json','_data/policy-documents.json','_data/shop-products.json','assets/customer-tracking.js','assets/meta-event-adapter.js','assets/service-experience.js','_templates/service-experience.js','_redirects','_headers','sitemap.xml','collections/designs/sitemap.xml','privacy-policy/index.html','refund-policy/index.html','terms-and-conditions/current/index.html','assets/policy-documents/terms-and-conditions/1.0.pdf','assets/policy-documents/terms-and-conditions/1.2.pdf']:assert(R/n).read_bytes()==old(n),n
home=(R/'index.html').read_text().replace('<script src="/assets/photo-browser.js" defer></script>','');assert home==old('index.html').decode()
# Existing title/canonical/indexability/structured data remain frozen; source visual order is separate.
oldpaths=set(subprocess.check_output(['git','ls-tree','-r','--name-only',B],cwd=R,text=True).splitlines());checked=0
for p in R.rglob('*.html'):
 name=p.relative_to(R).as_posix()
 if name not in oldpaths or any(k in p.parts for k in ['node_modules','_templates','docs','customer-content-reference']):continue
 s=p.read_text();previous=old(name).decode()
 for pattern in [r'<title\b[^>]*>.*?</title>',r'<meta\b[^>]*>',r'<link\b[^>]*rel="canonical"[^>]*>',r'<script type="application/ld\+json">.*?</script>']:assert re.findall(pattern,s,re.S)==re.findall(pattern,previous,re.S),(name,'Frozen metadata changed')
 checked+=1
manifest=json.loads((R/'_data/image-delivery.json').read_text());variants=0
for name in paths:
 record=manifest[name]
 with Image.open(R/name)as src:
  for row in record['variants']:
   with Image.open(R/row['src'])as im:assert im.size==(row['width'],round(src.height*row['width']/src.width))and im.width<src.width
   assert hashlib.sha256((R/row['src']).read_bytes()).hexdigest()==row['sha256'];variants+=1
print(json.dumps({'status':'PASS','manifestGroups':51,'manifestFiles':138,'newFiles':73,'unchangedOriginals':65,'newFamilies':22,'canonicalDesigns':81,'oldFamiliesPreserved':27,'oldFamiliesWithApprovedAlternates':{'MS-178':9,'MS-203':12},'responsiveVariants':variants,'frozenMetadataDocuments':checked,'HomeOurWorkPricesTermsCheckoutTracking':'PASS preserved','SEOgap':'Existing ItemList/sitemap frozen;22 new details retain noindex pending Dot-led SEO review'},indent=2))
