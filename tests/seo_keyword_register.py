"""Focused intent/mirror and real generated V1.03 110-route pre-release SEO contract."""
import csv,json,sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from keyword_register import project,synchronize
from site_seo import _Metadata,INDEXABLE_ROUTES

class SEORegister(unittest.TestCase):
 def test_full_authoritative_coverage_and_noninvented_triplets(self):
  d=json.loads((R/'_data/seo-search-intent.json').read_text());rows=d['pages'];routes={r['route'] for r in rows}
  self.assertEqual(len(rows),110);self.assertEqual(routes,INDEXABLE_ROUTES)
  import subprocess
  baseline={n.text.removeprefix('https://mrsewingfashion.com') for n in ET.fromstring(subprocess.check_output(['git','show','d2385f6c:sitemap.xml'],cwd=R)).findall('.//{*}loc')}
  self.assertEqual(routes-baseline,{'/clothing/womens-skirts/','/clothing/made-in-rwanda-shirts/'});self.assertTrue(baseline<=routes)
  self.assertEqual(len({r['primaryTopic'].casefold() for r in rows}),110)
  for row in rows:
   with self.subTest(route=row['route']):
    self.assertTrue(row['secondaryTopics']);self.assertTrue(all(row['keywordCandidates'].get(k) for k in ['kigali','rwanda','global']));self.assertEqual(row['canonical'],'https://mrsewingfashion.com'+row['route'])
  old=json.loads((R/'_data/seo-keyword-map.json').read_text());self.assertEqual(old,project(d,old));self.assertEqual(len(old),110);self.assertFalse(synchronize(check=True))
 def test_future_authoritative_edit_drives_compatibility_view(self):
  row={'route':'/fixture/','searchIntent':'assessed service enquiry','secondaryTopics':['fabric assessment'],'keywordCandidates':{'kigali':'fixture enquiry Kigali','rwanda':'fixture enquiry Rwanda','global':'fixture service assessment'}}
  self.assertEqual(project({'pages':[row]},[{'route':'/stale/','intent':'stale'}])[0]['global'],row['keywordCandidates']['global'])
  with self.assertRaises(AssertionError):project({'pages':[{**row,'keywordCandidates':{}}]},[])
 def test_actual_final_output_not_intermediate_builder_layout(self):
  meta=json.loads((R/'_data/public-page-seo.json').read_text());self.assertEqual(set(meta),INDEXABLE_ROUTES)
  titles=set();descriptions=set()
  for route in sorted(INDEXABLE_ROUTES):
   p=R/'index.html'if route=='/'else R/route.strip('/')/'index.html';s=p.read_text();d=_Metadata(s)
   with self.subTest(route=route):
    self.assertEqual(d.canonicals,['https://mrsewingfashion.com'+route]);self.assertEqual(d.meta['robots'],'index, follow')
    self.assertEqual(d.meta['description'],meta[route]['description']);self.assertEqual(d.meta['og:title'],meta[route]['title']);self.assertEqual(d.meta['twitter:title'],meta[route]['title'])
    self.assertNotIn(meta[route]['title'],titles);self.assertNotIn(meta[route]['description'],descriptions)
   titles.add(meta[route]['title']);descriptions.add(meta[route]['description'])
  urls={n.text for n in ET.parse(R/'sitemap.xml').findall('.//{*}loc')};self.assertEqual(urls,{'https://mrsewingfashion.com'+r for r in INDEXABLE_ROUTES})

if __name__=='__main__':unittest.main()
