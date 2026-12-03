"""Production projection of owner-review fabric content; no deployment."""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from prepare_release_candidate import public_review_projection, without_fabric_evaluation

START='<!-- staging-fabric-evaluation:start -->'
END='<!-- staging-fabric-evaluation:end -->'

class ReviewBoundary(unittest.TestCase):
    def test_only_evaluation_is_removed(self):
        source='<p>Approved Elegra definition</p>'+START+'<section>Unapproved material catalogue</section>'+END+'<p>Quotation</p>'
        self.assertEqual(without_fabric_evaluation(source),'<p>Approved Elegra definition</p><p>Quotation</p>')
        self.assertEqual(public_review_projection('guide.html',source.encode()),without_fabric_evaluation(source).encode())

    def test_nested_json_fragments_are_projected(self):
        source={'html':START+'Review only'+END,'topics':[{'html':'Approved '+START+'Evaluation'+END+' definition'}],'id':'fabric-guide'}
        result=json.loads(public_review_projection('fabric.json',json.dumps(source).encode()))
        self.assertEqual(result,{'html':'','topics':[{'html':'Approved  definition'}],'id':'fabric-guide'})

    def test_unrelated_assets_are_byte_identical(self):
        data=b'{ "id": "public", "prices": [] }\n'
        self.assertEqual(public_review_projection('public.json',data),data)
        self.assertEqual(public_review_projection('image.png',b'binary'),b'binary')

    def test_unmatched_and_nested_markers_fail_closed(self):
        for source in (START+'unterminated',END+'without start',START+START+'nested'+END+END,END+START+END):
            with self.subTest(source=source),self.assertRaises(ValueError):
                without_fabric_evaluation(source)

if __name__=='__main__':unittest.main()
