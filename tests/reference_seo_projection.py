"""SEO follows the shared reviewed publication relationship, not legacy arrays."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from site_seo import public_reference_relationships
from suit_references import categories


class ReferenceSeoProjection(unittest.TestCase):
    def test_new_reviewed_placement_is_discoverable(self):
        records=[{'id':'MS-999','slug':'synthetic-new-reference','published':True}]
        resolved=[{'route':'/womensuits/synthetic-style/','designIds':['MS-999']}]
        designs,routes=public_reference_relationships(records,resolved)
        self.assertEqual(designs,{'/collections/designs/synthetic-new-reference/'})
        self.assertEqual(routes,{'/womensuits/synthetic-style/'})

    def test_raw_upload_or_unpublished_record_is_not_discoverable(self):
        records=[{'id':'MS-999','slug':'raw-upload','published':True},
                 {'id':'MS-998','slug':'held-reference','published':False}]
        designs,routes=public_reference_relationships(records,[{'route':'/style/','designIds':['MS-998']}])
        self.assertEqual(designs,set())
        designs,routes=public_reference_relationships(records,[{'route':'/empty/','designIds':[]}])
        self.assertEqual((designs,routes),(set(),set()))

    def test_current_three_remain_in_reviewed_relationship(self):
        ids={ident for row in categories() for ident in row['designIds']}
        self.assertTrue({'MS-174','MS-175','MS-176'} <= ids)

if __name__=='__main__':unittest.main()
