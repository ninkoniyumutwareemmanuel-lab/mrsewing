"""Focused V1 authority/publication/category/SEO/price/host regression, no network."""
import json,hashlib,subprocess,re,sys,unittest,csv,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
BASE='53a08136ea5a68cfc978bc864857521e5f80ff9c'
def load(n):return json.loads((ROOT/'_data'/n).read_text())
class V1Catalogue(unittest.TestCase):
 def test_cleared_manifest_and_group_integrity(self):
  m=load('post-launch-v1-asset-staging-2026-12-27.json');photos=[p for d in m['designs']for p in [d,*d.get('alternate_images',[])]];self.assertEqual(len(photos),111)
  for p in photos:
   b=(ROOT/p['image'].lstrip('/')).read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),p['sha256']);self.assertEqual(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),p['git_blob_sha'])
  source=[r for r in load('collection-designs.json')['designs']if r.get('v1ManifestCommit')]
  self.assertEqual(len(source),45);self.assertEqual(sum(len(r['images'])for r in source),109);self.assertEqual(len({i['src']for r in source for i in r['images']}),109)
  for r in source:self.assertEqual(r['provenance'],'design_inspiration');self.assertEqual(r['rightsStatus'],'approved');self.assertFalse(r['catalogueMetadata']['quantityDiscountEligible']);self.assertNotIn('approvedStartingPrice',r)
 def test_responsive_original_immutability(self):
  from phase_one_image_delivery import image_dimensions
  delivery=load('image-delivery.json')
  for r in load('collection-designs.json')['designs']:
   if not r.get('v1ManifestCommit'):continue
   for i in r['images']:
    d=delivery[i['originalPath']];self.assertEqual([v['width']for v in d['variants']],[320,480,768]);self.assertEqual(hashlib.sha256((ROOT/i['originalPath']).read_bytes()).hexdigest(),d['sourceSha256'])
    for v in d['variants']:
     b=(ROOT/v['src']).read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),v['sha256']);self.assertEqual(image_dimensions(b),(v['width'],v['height']));self.assertEqual(v['height'],round(i['height']*v['width']/i['width']))
 def test_typed_category_and_photo_gaps(self):
  from universal_quotation import catalogue
  c=catalogue();cat={x['id']:x for x in c['categories']};self.assertEqual(len(cat),15)
  self.assertFalse(cat['ankara']['designIds']);self.assertEqual(set(cat['clergy-wear']['designIds']),{'MS-258','MS-259'});self.assertEqual(cat['graduation-gowns-caps']['designIds'],['MS-199']);self.assertIn('MS-275',cat['childrens-occasionwear']['designIds'])
  self.assertTrue(cat['african-menswear']['designIds']);self.assertTrue(cat['womens-dresses']['designIds']);self.assertNotIn('MS-199',cat['uniforms-group-orders']['displayDesignIds']);self.assertNotIn('MS-258',cat['uniforms-group-orders']['displayDesignIds'])
 def test_no_project_or_terms_activation_changes(self):
  for n in ['_data/customer-projects.json','terms-and-conditions/current/index.html','_data/legal-documents.json']:
   p=ROOT/n
   if p.exists():self.assertEqual(p.read_bytes(),subprocess.check_output(['git','show',BASE+':'+n],cwd=ROOT),n)
  for n in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],cwd=ROOT,text=True).splitlines():
   if n.lower().endswith('.pdf'):self.assertEqual((ROOT/n).read_bytes(),subprocess.check_output(['git','show',BASE+':'+n],cwd=ROOT),n)
 def test_existing94_and_new_meaningful_intent(self):
  old={x.text for x in ET.fromstring(subprocess.check_output(['git','show',BASE+':sitemap.xml'],cwd=ROOT)).findall('.//{*}loc')};new={x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')};self.assertEqual(len(old),94);self.assertTrue(old<=new);self.assertEqual(len(new),100)
  intents=load('seo-search-intent.json')['pages'];self.assertEqual({'https://mrsewingfashion.com'+r['route']for r in intents},new)
  for c in load('v1-service-journeys.json')['pages'].values():
   s=(ROOT/c['route'].strip('/')/'index.html').read_text();self.assertIn('href="https://mrsewingfashion.com'+c['route']+'"',s);self.assertEqual(len(re.findall(r'<h1\b',s)),1);self.assertNotIn('"@type": "Tailor"',s)
 def test_central_approved_prices_unchanged(self):
  current=load('commercial-policy.json');old=json.loads(subprocess.check_output(['git','show',BASE+':_data/commercial-policy.json'],cwd=ROOT));self.assertEqual(current,old);self.assertEqual(current['timing']['expressPercent'],35);self.assertEqual(current['combinedCleaningPercent'],20)
 def test_legacy_host_behaviour_explicit(self):
  from legacy_gallery_redirects import outputs,http_rules
  for n,s in outputs().items():self.assertEqual(n.read_text(),s);self.assertIn("location.search + location.hash",s.replace('location.search+location.hash','location.search + location.hash'));self.assertIn('noindex, follow',s);self.assertIn('url=/collections/',s)
  for n in ['collection.html','collection.htm']:self.assertIn('/'+n+' /collections/ 301',http_rules());self.assertIn('/'+n+' /collections/ 301',(ROOT/'_redirects').read_text())
if __name__=='__main__':unittest.main()
