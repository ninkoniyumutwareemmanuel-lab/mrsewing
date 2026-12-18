#!/usr/bin/env python3
"""New photo publications receive shared SEO without replacing curated copy."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from publication_seo import entry,projected,source_models,managed


class PublicationSEO(unittest.TestCase):
    def setUp(self):
        self.metadata={'/existing/':{'title':'Curated existing title','description':'Approved existing description'}}
        self.intent={'scope':'Preserved scope','pages':[{'route':'/existing/','primaryTopic':'Existing approved topic'}]}
        self.keyword=[{'route':'/existing/','intent':'Existing approved intent'}]
        self.design='/collections/designs/isolated-garment/'
        self.project='/our-work/isolated-project/'
        self.models={self.design:entry(self.design,'Isolated Garment','design','MS-99999',8),
                     self.project:entry(self.project,'Isolated Garment','project','isolated-project',8)}

    def test_future_publication_populates_all_three_maps_without_page_lists(self):
        metadata,intent,keyword=projected(self.metadata,self.intent,self.keyword,self.models)
        self.assertEqual(set(metadata),{'/existing/',self.design,self.project})
        self.assertEqual({row['route'] for row in intent['pages']},set(metadata))
        self.assertEqual({row['route'] for row in keyword},set(metadata))
        self.assertEqual(metadata['/existing/'],self.metadata['/existing/'])
        self.assertEqual(intent['pages'][0],self.intent['pages'][0])
        self.assertEqual(keyword[0],self.keyword[0])
        self.assertEqual(intent['scope'],self.intent['scope'])
        self.assertEqual(self.metadata,{'/existing/':{'title':'Curated existing title','description':'Approved existing description'}})

    def test_design_and_project_have_distinct_metadata_and_search_intent(self):
        metadata,intent,keyword=projected(self.metadata,self.intent,self.keyword,self.models)
        self.assertNotEqual(metadata[self.design]['title'],metadata[self.project]['title'])
        self.assertNotEqual(metadata[self.design]['description'],metadata[self.project]['description'])
        new=[row for row in intent['pages'] if managed(row)]
        self.assertEqual(len({row['primaryTopic'] for row in new}),2)
        for row in new:
            self.assertTrue(row['secondaryTopics'])
            self.assertTrue(all(row['keywordCandidates'][key] for key in ('kigali','rwanda','global')))
            self.assertEqual(row['canonical'],'https://mrsewingfashion.com'+row['route'])
        self.assertIn('8 approved project photographs',metadata[self.project]['description'])

    def test_idempotent_and_later_canonical_edit_updates_only_managed_rows(self):
        first=projected(self.metadata,self.intent,self.keyword,self.models)
        self.assertEqual(projected(*first,self.models),first)
        changed=deepcopy(self.models)
        changed[self.project]=entry(self.project,'Revised Approved Caption','project','isolated-project',9)
        second=projected(*first,changed)
        self.assertEqual(second[0]['/existing/'],self.metadata['/existing/'])
        self.assertIn('Revised Approved Caption',second[0][self.project]['title'])
        self.assertIn('9 approved project photographs',second[0][self.project]['description'])

    def test_existing_curated_publication_rows_are_not_overwritten(self):
        curated={'title':'Owner curated garment title','description':'Owner curated copy'}
        self.metadata[self.design]=curated
        result=projected(self.metadata,self.intent,self.keyword,self.models)
        self.assertEqual(result[0][self.design],curated)

    def test_unapproved_unknown_and_shop_paths_cannot_be_generated(self):
        # Permission/category/index eligibility is supplied by the existing
        # effective loaders, not inferred from raw upload presence.
        with patch('build_collections.load',return_value=([{'id':'MS-99999','slug':'unknown-upload','name':'Unreviewed upload','images':[{}]}],{})), \
             patch('project_catalog.projects',return_value=[]):
            self.assertEqual(source_models(),{})
        with self.assertRaises(AssertionError):entry('/shop/isolated/','Not public','design','MS-99999',1)
        with self.assertRaises(AssertionError):projected(self.metadata,self.intent,self.keyword,{'/shop/':self.models[self.design]})

    def test_withdrawal_removes_only_managed_rows_not_historical_curated_content(self):
        first=projected(self.metadata,self.intent,self.keyword,self.models)
        result=projected(*first,{})
        self.assertEqual(result,(self.metadata,self.intent,self.keyword))

    def test_actual_legacy_publication_models_have_one_design_and_one_project(self):
        models=source_models()
        design='/collections/designs/legacy-navy-graduation-suit/'
        project='/our-work/legacy-navy-graduation-suit/'
        self.assertIn(design,models);self.assertIn(project,models)
        self.assertEqual(models[design]['metadata']['publicationSource']['id'],'MS-177')
        self.assertIn('8 approved project photographs',models[project]['metadata']['description'])
        self.assertFalse(any(route.startswith('/shop/') for route in models))

    def test_preservation_guard_validates_new_rows_in_all_three_maps(self):
        from ia_scope_preservation import assert_publication_seo_scope
        for field in ('metadata','intent','keyword'):
            old={'/existing/':{'approved':'Preserved curated row'}}
            current={**old,**{route:model[field] for route,model in self.models.items()}}
            self.assertEqual(assert_publication_seo_scope(self,old,current,self.models,field),
                             set(self.models))
            # A raw upload or forged marker is not a publication authority.
            unapproved={**current,'/collections/designs/unapproved/':self.models[self.design][field]}
            with self.assertRaises(AssertionError):
                assert_publication_seo_scope(self,old,unapproved,self.models,field)
            tampered=deepcopy(current);tampered[self.design]['unexpected']='Unapproved copy'
            with self.assertRaises(AssertionError):
                assert_publication_seo_scope(self,old,tampered,self.models,field)
            rewritten=deepcopy(current);rewritten['/existing/']=deepcopy(self.models[self.design][field])
            with self.assertRaises(AssertionError):
                assert_publication_seo_scope(self,old,rewritten,self.models,field)


if __name__=='__main__':unittest.main()
