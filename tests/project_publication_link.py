#!/usr/bin/env python3
"""Isolated five-view publication fixtures, never Legacy/customer photographs."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import project_catalog
import homepage_galleries
import build_journey
from universal_quotation import published_design_media
from media_sorting import newest_first


class LinkedPublication(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        (self.root/'_data').mkdir()
        # Existence-only contract fixtures. No real image or customer is used.
        self.images=[]
        for index in range(5):
            src='/fixture-view-'+str(index)+'.webp'
            (self.root/src.lstrip('/')).write_bytes(b'isolated non-photographic fixture')
            self.images.append({'src':src,'originalPath':src.lstrip('/'),
                'alt':'Isolated test view '+str(index+1),'width':400,'height':600,
                'position':'center','fit':'contain'})
        self.design={'id':'MS-99999','name':'Isolated five-view garment',
            'description':'Test-only data, not an actual customer project.',
            'images':self.images,'published':True,'rightsStatus':'approved',
            'publicationPermission':{'approved':True,'evidenceRef':'Isolated test approval'},
            'provenance':'made_by_mr_sewing','provenanceEvidence':'Isolated completion fixture',
            'metadataReviewStatus':'approved','publicationBlockers':[],
            'groupingEvidence':'Isolated same-garment fixture',
            'published_at':'2026-12-17T10:00:00Z','published_at_evidence':'Isolated timestamp fixture'}
        self.project={'slug':'isolated-five-view-project','sourceDesignId':self.design['id'],
            'published':True,'completedWorkEvidence':'Isolated fixture only',
            'publicationPermission':{'approved':True,'evidenceRef':'Isolated project permission'},
            'serviceRoutes':['/services/graduation-tailoring/']}
        self.patch=patch.object(project_catalog,'ROOT',self.root);self.patch.start()
        (self.root/'_data/journey-services.json').write_text(json.dumps([
            {'route':'/services/graduation-tailoring/'}, {'route':'/services/wedding-tailoring/'}]))
        self.save()

    def tearDown(self):
        self.patch.stop();self.temp.cleanup()

    def save(self,projects=None):
        (self.root/'_data/collection-designs.json').write_text(json.dumps({'designs':[self.design]}))
        (self.root/'_data/customer-projects.json').write_text(json.dumps({'projects':projects or [self.project]}))

    def test_one_authority_supplies_all_five_images_and_publication_metadata(self):
        result=project_catalog.projects()
        self.assertEqual(len(result),1)
        project=result[0]
        self.assertEqual([i['src'] for i in project['images']],[i['src'] for i in self.images])
        for key,source in [('title','name'),('context','description'),('published_at','published_at'),('published_at_evidence','published_at_evidence')]:
            self.assertEqual(project[key],self.design[source])
        self.assertNotIn('images',self.project)
        self.assertNotIn('published_at',self.project)

    def test_canonical_edit_propagates_without_republishing_or_copying_images(self):
        stamp=self.design['published_at']
        self.design['name']='Revised fixture caption'
        self.design['images'][2]['alt']='Revised fixture alt'
        self.save()
        project=project_catalog.projects()[0]
        self.assertEqual(project['title'],'Revised fixture caption')
        self.assertEqual(project['images'][2]['alt'],'Revised fixture alt')
        self.assertEqual(project['published_at'],stamp)

    def test_family_remains_one_project_and_one_quotable_identity(self):
        project=project_catalog.projects()[0]
        design=dict(self.design,slug='isolated-design')
        portfolio={project['slug']:dict(project,designRef=design['id'],route='/our-work/'+project['slug']+'/')}
        media,aliases,_=published_design_media([design],portfolio)
        self.assertEqual(list(media),[design['id']]);self.assertEqual(aliases,{})
        self.assertEqual(len(media[design['id']]),5)
        with patch.object(build_journey,'projects',return_value=[project]):
            items=homepage_galleries.project_items()
        self.assertEqual(len(items),5)
        self.assertEqual({i['id'] for i in items},{project['slug']})
        self.assertEqual([i['photoIndex'] for i in items],list(range(5)))

    def test_explicit_service_placement_is_relevant_and_uses_main_photo(self):
        self.assertEqual(project_catalog.for_service('/services/wedding-tailoring/'),[])
        markup=build_journey.service_projects('/services/graduation-tailoring/')
        self.assertIn('/our-work/'+self.project['slug']+'/',markup)
        self.assertIn(self.images[0]['src'],markup)
        self.assertNotIn(self.images[1]['src'],markup)
        self.assertEqual(build_journey.service_projects('/services/wedding-tailoring/'),'')

    def test_unapproved_or_inspiration_design_cannot_become_completed_work(self):
        mutations=[{'published':False},{'rightsStatus':'restricted'},
            {'publicationPermission':{'approved':False}},
            {'provenance':'design_inspiration'},{'provenanceEvidence':''},
            {'metadataReviewStatus':'pending'},{'publicationBlockers':['held']},
            {'groupingEvidence':''},{'published_at_evidence':''},
            {'published_at':'2026-12-17'}]
        original=deepcopy(self.design)
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.design=dict(deepcopy(original),**mutation);self.save()
                with self.assertRaises(AssertionError):project_catalog.projects()

    def test_project_has_independent_completion_and_permission_requirements(self):
        original=deepcopy(self.project)
        for mutation in [{'completedWorkEvidence':''},{'publicationPermission':{'approved':False}}]:
            with self.subTest(mutation=mutation):
                self.project=dict(original,**mutation);self.save()
                with self.assertRaises(AssertionError):project_catalog.projects()

    def test_conflicting_dates_captions_and_duplicate_photo_lists_fail(self):
        original=deepcopy(self.project)
        for mutation in [{'title':'Conflicting caption'},{'published_at':'2027-01-01T00:00:00Z'},{'images':self.images}]:
            with self.subTest(mutation=mutation):
                self.project=dict(original,**mutation);self.save()
                with self.assertRaises(AssertionError):project_catalog.projects()

    def test_missing_originals_and_wrong_service_route_fail_closed(self):
        self.project['serviceRoutes']=['/not-a-service/'];self.save()
        with self.assertRaises(AssertionError):project_catalog.projects()
        self.project.pop('serviceRoutes');self.save()
        (self.root/self.images[4]['src'].lstrip('/')).unlink()
        with self.assertRaises(AssertionError):project_catalog.projects()

    def test_one_canonical_garment_cannot_become_two_completed_projects(self):
        other=dict(self.project,slug='another-fixture-project')
        self.save([self.project,other])
        with self.assertRaisesRegex(AssertionError,'One completed project'):project_catalog.projects()

    def test_draft_does_not_publish_from_file_arrival_or_design_approval(self):
        self.project['published']=False;self.save()
        self.assertEqual(project_catalog.projects(),[])

    def test_new_approved_photo_promotes_whole_family_without_resetting_cover_or_first_date(self):
        first=self.design['published_at'];cover=self.design['images'][0]['src']
        other=dict(self.design,id='MS-99998',published_at='2026-12-18T10:00:00Z',images=[])
        self.design['images'][-1].update(published_at='2026-12-19T10:00:00Z',
            published_at_evidence='Isolated newly approved photo publication',
            publicationPermission={'approved':True,'evidenceRef':'Isolated photo permission'})
        self.save();linked=project_catalog.projects()[0]
        self.assertEqual(newest_first([other,self.design])[0]['id'],self.design['id'])
        self.assertEqual(newest_first([other,linked])[0]['slug'],linked['slug'])
        self.assertEqual(linked['images'][0]['src'],cover)
        self.assertEqual(linked['published_at'],first)

    def test_image_timestamp_without_approval_or_evidence_does_not_change_family_order(self):
        other=dict(self.design,id='MS-99998',published_at='2026-12-18T10:00:00Z',images=[])
        image=self.design['images'][-1]
        image.update(published_at='2099-01-01T00:00:00Z',published_at_evidence='Isolated fixture')
        self.assertEqual(newest_first([other,self.design])[0]['id'],other['id'])
        image['publicationPermission']={'approved':False,'evidenceRef':'Not approved'}
        self.assertEqual(newest_first([other,self.design])[0]['id'],other['id'])
        image['publicationPermission']={'approved':True,'evidenceRef':'Isolated approval'}
        image['published_at_evidence']=''
        self.assertEqual(newest_first([other,self.design])[0]['id'],other['id'])

    def test_explicitly_unverified_individual_photo_cannot_inherit_family_permission(self):
        image=self.design['images'][1]
        image['publicationPermission']={'approved':False,'evidenceRef':'Unverified fixture'}
        self.save()
        with self.assertRaisesRegex(AssertionError,'Unverified individual photograph'):
            project_catalog.projects()
        self.assertTrue((self.root/image['src'].lstrip('/')).is_file(),'Withheld source must remain preserved')

    def test_independent_legacy_project_also_respects_an_individual_withhold(self):
        legacy=project_catalog.projects()[0]
        legacy.pop('sourceDesignId')
        legacy['images'][1]['publicationPermission']={'approved':False,'evidenceRef':'Withheld fixture'}
        self.save([legacy])
        with self.assertRaisesRegex(AssertionError,'Unverified individual photograph'):
            project_catalog.projects()


if __name__=='__main__':unittest.main()
