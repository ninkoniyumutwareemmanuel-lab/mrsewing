#!/usr/bin/env python3
"""Approved Legacy photos: one completed project, one design, shared ordering.

Run with --rendered after the central build to check emitted pages/sitemap.
No request, advertising, payment or message transport is invoked.
"""
from html import unescape
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
RENDERED='--rendered' in sys.argv
if RENDERED:sys.argv.remove('--rendered')

from build_collections import load,render,render_design,design_route,workmanship_label
from build_journey import work_page,project_page,service_projects
from homepage_galleries import collection_items,project_items,recent_work
from media_sorting import verified_publication
from phase_one_presentation import latest_designs,our_work
from project_catalog import projects
from public_enquiries import approved,design_references
from shop_catalog import load as sale_products,ordered,route as shop_route
from build_commerce import outputs as commerce_outputs
from universal_quotation import catalogue

IDENT='MS-177'
SLUG='legacy-navy-graduation-suit'
TITLE='Legacy Navy Graduation Suit'
DESCRIPTION="A custom-tailored navy-blue double-breasted suit featuring structured lapels, coordinated buttons and matching trousers, crafted by Mr Sewing for our customer's graduation celebration."
UPLOAD='a9c3e598566825556a115ceab36ef50300c4dadf'
BASELINE='f3aa67a7178aa0a5a6522fde739d7b1c4313d934'
PHOTOS=[
 ('03-full-suit','3d2e30215a64b0c345a833ef9055c8f686fa93585ad28aa3354b7d1f542ce742',(1121,1403)),
 ('01-portrait','504195c63e424f0010be2d67be8765d77b19f3e8fafe7ae03a9ec5ab0b778257',(1025,1535)),
 ('02-duo','bc92a7b3c4aed9ba92cc1c0b299d82217bcbbd577f5956732d1e903beabc9e8f',(1121,1403)),
 ('04-academic-gown','be788ee2ef62601cc8eaafea51769468fb0d313b37f05887d0199c456ea30b27',(1121,1403)),
 ('05-angled-portrait','2b6111072cb2a0f87d553c53e157fadd736ee25dc35f2237412519cd693fead2',(1122,1402)),
]
ADDITIONAL_PHOTOS=[
 ('midnight-navy-01-cap-portrait','a5549f3a4c3c5d156078943fafb6d8afd4fba407eae18bf487cca79ec48c8d5f',(1121,1403)),
 ('midnight-navy-02-standing-portrait','39d7546863d7c8ebdef224991dee0e10834f935fb8667d326a9d33db795448ff',(1121,1403)),
 ('midnight-navy-03-seated-portrait','e6e3cb1f0fd52a4a879597466358a818b4d6e4ff6c01ea0501a3611daad01abb',(1121,1403)),
]
ALL_PHOTOS=[('legacy-graduation-'+name,digest,size) for name,digest,size in PHOTOS]+ADDITIONAL_PHOTOS
SOURCES=['/assets/images/'+name+'.webp' for name,_,_ in ALL_PHOTOS]


class Document(HTMLParser):
    def __init__(self,source):
        super().__init__();self.cards=[];self.links=[];self.meta={};self.images=[];self.feed(source)
    def handle_starttag(self,tag,attributes):
        attrs=dict(attributes)
        if tag=='article' and attrs.get('class')=='show-card':self.cards.append(attrs['data-id'])
        if tag=='a':self.links.append(attrs.get('href',''))
        if tag=='meta':self.meta[attrs.get('name') or attrs.get('property')]=attrs.get('content')
        if tag=='img':self.images.append(attrs)


def baseline(name):
    return json.loads(subprocess.check_output(['git','show',BASELINE+':_data/'+name+'.json'],cwd=ROOT,text=True))


class LegacyGraduationPublication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads((ROOT/'_data/collection-designs.json').read_text())
        cls.record=next(d for d in cls.raw['designs'] if d['id']==IDENT)
        cls.designs=load()[0]
        cls.design=next(d for d in cls.designs if d['id']==IDENT)
        cls.projects=projects()
        cls.project=next(p for p in cls.projects if p['slug']==SLUG)
        cls.universal=catalogue()

    def test_exact_originals_and_single_canonical_record(self):
        self.assertEqual(sum(d['id']==IDENT for d in self.raw['designs']),1)
        self.assertEqual(self.record['name'],TITLE)
        self.assertEqual(self.record['description'],DESCRIPTION)
        self.assertEqual(self.record['provenance'],'made_by_mr_sewing')
        self.assertEqual([i['src'] for i in self.record['images']],SOURCES)
        self.assertEqual(self.record['uploadCommit'],UPLOAD)
        for image,(name,digest,dimensions) in zip(self.record['images'],ALL_PHOTOS):
            with self.subTest(photo=name):
                path=ROOT/image['src'].lstrip('/')
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
                self.assertEqual((image['width'],image['height']),dimensions)
                self.assertTrue(image['alt'].strip())
                self.assertEqual(image.get('fit'),'contain')
                self.assertEqual(image['originalPath'],image['src'].lstrip('/'))
        self.assertTrue(self.record['publicationPermission']['approved'])
        self.assertTrue(self.record['metadataReviewStatus']=='approved')
        self.assertFalse(self.record['publicationBlockers'])
        self.assertIsNotNone(verified_publication(self.record))

    def test_completed_project_inherits_the_same_eight_photos_and_date_once(self):
        source=json.loads((ROOT/'_data/customer-projects.json').read_text())
        raw=next(p for p in source['projects'] if p['slug']==SLUG)
        self.assertEqual(raw['sourceDesignId'],IDENT)
        self.assertNotIn('images',raw)
        self.assertNotIn('published_at',raw)
        self.assertEqual(sum(p['slug']==SLUG for p in self.projects),1)
        self.assertEqual(self.project['title'],TITLE)
        self.assertEqual(self.project['context'],DESCRIPTION)
        self.assertEqual([i['src'] for i in self.project['images']],SOURCES)
        self.assertEqual(self.project['published_at'],self.record['published_at'])
        self.assertTrue(self.project['completedWorkEvidence'])
        self.assertTrue(self.project['publicationPermission']['approved'])
        self.assertTrue(all(i['permissionEvidenceRef'] and i['projectAssociationEvidenceRef'] for i in self.project['images']))

    def test_newest_first_reaches_existing_home_components(self):
        men=collection_items('men')
        self.assertEqual(men[0]['id'],IDENT)
        self.assertEqual(men[0]['photo']['src'],SOURCES[0])
        self.assertEqual([i['photo']['src'] for i in men if i['id']==IDENT],SOURCES)
        work=project_items()
        self.assertEqual([i['photo']['src'] for i in work[:len(SOURCES)]],SOURCES)
        self.assertEqual({i['id'] for i in work[:len(SOURCES)]},{SLUG})
        self.assertEqual(re.findall(r'href="(/our-work/[^"]+)"',recent_work())[0],'/our-work/'+SLUG+'/')
        # This actual completed men's garment never becomes a women's style card.
        self.assertNotIn(IDENT,{i['id'] for i in collection_items('women')})

    def test_showroom_mens_style_and_custom_tailoring_project_from_shared_sources(self):
        from suit_references import audience_designs,assignment,references
        self.assertEqual(self.designs[0]['id'],IDENT)
        self.assertEqual(Document(render('collections.html','all','Showroom',self.designs)).cards[0],IDENT)
        self.assertEqual(audience_designs('men',self.designs)[0]['id'],IDENT)
        category=assignment(IDENT)
        self.assertEqual(category['id'],'men-double-breasted')
        self.assertEqual(references(category,self.designs)[0]['id'],IDENT)
        self.assertEqual(re.findall(r'data-design-id="([^"]+)"',latest_designs())[0],IDENT)
        self.assertEqual(re.findall(r'data-project-id="([^"]+)"',our_work())[0],SLUG)
        self.assertEqual(workmanship_label(self.design),'Made by Mr Sewing')

    def test_one_quotation_design_preserves_all_angles_and_genuine_work_identity(self):
        matches=[d for d in self.universal['designs'] if d['id']==IDENT]
        self.assertEqual(len(matches),1)
        design=matches[0]
        self.assertEqual([i['src'] for i in design['images']],SOURCES)
        self.assertEqual(design['workmanshipLabel'],'Made by Mr Sewing')
        self.assertEqual(design['provenance'],'made_by_mr_sewing')
        self.assertEqual(design['pricing'],None)
        self.assertTrue(design['madeToOrder'])
        self.assertEqual([p['id'] for p in design['projects']],[SLUG])
        self.assertNotIn(IDENT,self.universal['designAliases'])
        self.assertNotIn(IDENT,self.universal['designAliases'].values())

    def test_one_backorder_shop_reference_preserves_all_photos_without_stock_or_price(self):
        refs=design_references()
        self.assertEqual(refs[0]['id'],IDENT)
        self.assertEqual(sum(p['id']==IDENT for p in refs),1)
        item=next(p for p in refs if p['id']==IDENT)
        self.assertEqual(item['availability'],'Available on Backorder')
        self.assertEqual([i['src'] for i in item['images']],SOURCES)
        self.assertEqual(ordered(approved()+refs)[0]['id'],IDENT)
        self.assertEqual(sale_products(),[])
        for key in ('priceRwf','stockQuantity','variations','sku'):
            self.assertNotIn(key,item)
        generated=commerce_outputs()
        detail=generated[ROOT/shop_route(item).strip('/')/'index.html']
        self.assertIn('Available on Backorder',detail)
        self.assertIn('data-quotation-design="'+IDENT+'"',detail)
        for src in SOURCES:self.assertIn(src,detail)
        self.assertNotRegex(detail,r'"@type"\s*:\s*"(?:Product|Offer)"')
        self.assertNotIn('Available in Stock',detail)
        self.assertIn('noindex',Document(detail).meta['robots'])
        for rendered in [detail]+([(ROOT/shop_route(item).strip('/')/'index.html').read_text()] if RENDERED else []):
            social=Document(rendered).meta
            self.assertEqual(social['og:image'],'https://mrsewingfashion.com'+SOURCES[0])
            self.assertEqual(social['twitter:image'],'https://mrsewingfashion.com'+SOURCES[0])
            self.assertEqual(social['og:image:alt'],self.record['images'][0]['alt'])
            self.assertEqual(social['og:image:width'],str(self.record['images'][0]['width']))

    def test_project_detail_uses_cover_exact_description_metadata_and_all_eight_views(self):
        source=project_page(self.project);doc=Document(source)
        self.assertIn(TITLE,source)
        self.assertEqual(unescape(doc.meta['description']),DESCRIPTION)
        self.assertEqual(doc.meta['twitter:image'],'https://mrsewingfashion.com'+SOURCES[0])
        self.assertIn('rel="canonical" href="https://mrsewingfashion.com/our-work/'+SLUG+'/"',source)
        self.assertIn('Request Something Similar',source)
        self.assertIn('data-quotation-design="'+IDENT+'"',source)
        payload=json.loads(re.search(r'<script id="project-photos" type="application/json">(.*?)</script>',source,re.S)[1])
        self.assertEqual([i['src'] for i in payload],SOURCES)
        self.assertEqual(len(payload),len(SOURCES))
        self.assertEqual(re.findall(r'<article class="work-project"><a href="(/our-work/[^"]+)"',work_page(self.projects))[0],'/our-work/'+SLUG+'/')

    def test_relevant_graduation_service_has_completed_project_without_irrelevant_placement(self):
        relevant=service_projects('/services/graduation-tailoring/')
        self.assertIn('/our-work/'+SLUG+'/',relevant)
        self.assertIn(SOURCES[0],relevant)
        self.assertNotIn(SLUG,service_projects('/services/alterations/'))
        self.assertNotIn(SLUG,service_projects('/services/garment-care/'))

    def test_older_designs_projects_and_original_womens_records_are_preserved_exactly(self):
        old=baseline('collection-designs')
        by_id={d['id']:d for d in self.raw['designs']}
        for record in old['designs']:
            self.assertEqual(by_id[record['id']],record,record['id'])
        self.assertEqual(self.raw['retiredIds'],old['retiredIds'])
        current_projects=json.loads((ROOT/'_data/customer-projects.json').read_text())['projects']
        by_slug={p['slug']:p for p in current_projects}
        for project in baseline('customer-projects')['projects']:
            self.assertEqual(by_slug[project['slug']],project,project['slug'])
        existing_ids={d['id'] for d in self.designs}
        self.assertTrue({'MS-174','MS-175','MS-176'}<=existing_ids)

    @unittest.skipUnless(RENDERED,'Central generated verification requested with --rendered')
    def test_actual_generated_routes_sitemap_and_shop_restrictions(self):
        for relative in ['index.html','collections/index.html','mensuits/index.html','services/custom-tailoring/index.html','our-work/index.html','services/graduation-tailoring/index.html',
                         'our-work/'+SLUG+'/index.html',design_route(self.design).strip('/')+'/index.html','shop/'+SLUG+'/index.html']:
            with self.subTest(path=relative):
                path=ROOT/relative
                self.assertTrue(path.is_file(),relative)
                source=path.read_text()
                self.assertIn(TITLE,source)
                self.assertIn(SOURCES[0],source)
                self.assertNotIn('data-quotation-design="MS-178"',source)
        sitemap=(ROOT/'sitemap.xml').read_text()
        self.assertIn('https://mrsewingfashion.com/our-work/'+SLUG+'/',sitemap)
        self.assertIn('https://mrsewingfashion.com'+design_route(self.design),sitemap)
        self.assertNotIn('https://mrsewingfashion.com/shop/'+SLUG+'/',sitemap)
        settings=json.loads((ROOT/'_data/shop-release.json').read_text())
        self.assertFalse(settings['publicNavigation'])


if __name__=='__main__':unittest.main()
