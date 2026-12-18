"""No-JS photo discovery and scoped gallery first-paint priority."""
from html.parser import HTMLParser
import re
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_collections import load, render


class Images(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.images = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.images.append(dict(attrs))


class GalleryLoadingTests(unittest.TestCase):
    def test_homepage_form_code_and_approved_media_sources_are_unchanged(self):
        name = '_templates/homepage-corrective.js'
        before = subprocess.check_output(['git', 'show', '9cb4a07b:' + name], cwd=ROOT, text=True)
        current = (ROOT / name).read_text()
        # The latest instruction authorizes the isolated enquiry retry guard;
        # retain all other homepage interaction bytes and approved media records.
        def outside_enquiry(text):
            unchanged, count = re.subn(r'function setupEnquiry\(prefix,formId\)\{[\s\S]*?\nsetupEnquiry\([^\n]+\);', '/* authorized enquiry retry controller */', text.split('/* R64:')[0])
            self.assertEqual(count, 1)
            return unchanged
        self.assertEqual(outside_enquiry(current), outside_enquiry(before))
        for name in ['_data/media-video-records.json', '_data/media-library-settings.json']:
            self.assertEqual((ROOT / name).read_bytes(), subprocess.check_output(['git', 'show', '9cb4a07b:' + name], cwd=ROOT))

        old=json.loads(subprocess.check_output(['git','show','732907ff:_data/collection-designs.json'],cwd=ROOT))
        current=json.loads((ROOT/'_data/collection-designs.json').read_text())
        current_by_id={record['id']:record for record in current['designs']}
        self.assertEqual([current_by_id[record['id']] for record in old['designs']],old['designs'])
        self.assertTrue({'MS-174','MS-175','MS-176'} <= set(current_by_id))

    def test_source_keeps_all_photographs_and_only_one_high_priority(self):
        designs = load()[0]
        html = render('collections.html', 'all', 'Showroom', designs)
        grid = html.split('<div id="design-grid" class="show-grid">', 1)[1].split('</div>', 1)[0]
        photos = Images(grid).images
        self.assertEqual(len(photos), len(designs))
        self.assertEqual([p['loading'] for p in photos[:4]], ['eager'] * 4)
        self.assertTrue(all(p['loading'] == 'lazy' for p in photos[4:]))
        self.assertEqual([p.get('fetchpriority') for p in photos].count('high'), 1)
        self.assertEqual(photos[0]['fetchpriority'], 'high')
        self.assertTrue(all(p.get('src') and p.get('srcset') and p.get('alt') for p in photos))
        self.assertIn('data-gallery-priority', html)
        self.assertIn('html.js .show-controls[hidden]', html)
        self.assertIn('<noscript><style>.show-controls{display:none}', html)


if __name__ == '__main__':
    unittest.main()
