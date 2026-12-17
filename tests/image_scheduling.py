"""Source invariants for the final, priority-aware below-fold photo boundary."""
from pathlib import Path
from html.parser import HTMLParser
import hashlib
import re
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import image_scheduling as scheduling


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.rows = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        if tag in {'img', 'source'}:
            self.rows.append((tag, dict(attrs)))


class SchedulingTests(unittest.TestCase):
    def test_onsite_keeps_native_responsive_photos_eager_priority_and_no_js_discovery(self):
        hero = '<img src="/hero-mobile-tailoring.webp" width="1365" height="768" loading="eager" fetchpriority="high" alt="On-site consultation">'
        photo = ('<picture><source type="image/avif" srcset="/detail-480.avif 480w, /detail-960.avif 960w" sizes="46vw">'
                 '<img src="/detail.webp" srcset="/detail-480.webp 480w, /detail.webp 960w" sizes="46vw" width="960" height="1200" loading="lazy" decoding="async" alt="Approved detail" style="object-fit:contain"></picture>')
        source = '<html><head></head><body>' + hero + photo + '</body></html>'
        result = scheduling.finalize(source, '/services/mobile-fitting/')
        # Direct native src/srcset remain discoverable when scripting is off;
        # no enhanced duplicate, placeholder or loader is needed on this route.
        self.assertEqual(result, source)
        self.assertEqual(scheduling.finalize(result, '/services/mobile-fitting/'), source)
        self.assertNotIn('data-image-', result)
        self.assertNotIn('<noscript', result)
        self.assertNotIn('/assets/image-scheduling.js', result)
        self.assertEqual(Tags(result).rows, Tags(source).rows)

    def test_native_policy_is_exact_and_other_routes_keep_the_scheduler(self):
        photo = '<img src="/photo.webp" width="600" height="900" loading="lazy" alt="Approved garment">'
        source = '<head></head>' + photo
        for route in [None, '/', '/mensuits/', '/services/custom-tailoring/',
                      '/services/mobile-fitting/related/', '/services/mobile-fitting']:
            with self.subTest(route=route):
                result = scheduling.finalize(source, route)
                self.assertEqual(result.count('data-image-pending'), 1)
                self.assertIn('<noscript>' + photo + '</noscript>', result)
                self.assertIn('/assets/image-scheduling.js?', result)

    def test_real_onsite_renderer_retains_each_native_photo_and_hero_priority(self):
        from phase_two_pages import render_onsite
        from site_seo import finalize
        source = render_onsite()
        originals = [attrs for _, _, attrs in scheduling._Images(source).images
                     if attrs.get('loading') == 'lazy']
        self.assertTrue(originals)
        result = finalize(source, ROOT / 'services/mobile-fitting/index.html')
        active = [attrs for _, _, attrs in scheduling._Images(result).images]
        self.assertEqual([attrs for attrs in active if attrs.get('loading') == 'lazy'], originals)
        hero = next(attrs for attrs in active if attrs.get('src') == '/hero-mobile-tailoring.webp')
        self.assertEqual((hero['loading'], hero['fetchpriority']), ('eager', 'high'))
        self.assertNotIn('data-image-pending', result)
        self.assertNotIn('/assets/image-scheduling.js?', result)

    def test_seo_finalizer_passes_normalized_route_for_clean_and_alias_paths(self):
        import site_seo
        source = '<html><head><title>On-site Service</title><meta name="description" content="On-site Service"></head><body><main></main></body></html>'
        with patch.dict(sys.modules, {'image_scheduling': types.SimpleNamespace(
                finalize=lambda markup, route=None: calls.append(route) or markup)}):
            for name in ['services/mobile-fitting/index.html', 'service-housecall.html', 'service-workplace.html']:
                calls = []
                site_seo.finalize(source, ROOT / name)
                self.assertEqual(calls, ['/services/mobile-fitting/'])

    def test_only_real_lazy_noncritical_markup_is_scheduled_and_pass_is_idempotent(self):
        eager = '<picture><source type="image/avif" srcset="/hero.avif 1200w"><img src="/hero.jpg" width="1200" height="1500" loading="eager" fetchpriority="high" alt="Hero"></picture>'
        high = '<img src="/critical.webp" loading="lazy" fetchpriority="high" width="600" height="700" alt="Visible critical card">'
        lazy = '<img src="/below.webp" loading="lazy" width="600" height="700" alt="Below the fold">'
        inert = ('<script>const picture=\'<img src="/script.webp" loading="lazy">\';</script>'
                 '<style>/* <img src="/style.webp" loading="lazy"> */</style>'
                 '<template><img src="/template.webp" loading="lazy"></template>'
                 '<noscript><img src="/fallback.webp" loading="lazy"></noscript>')
        source = '<html><head></head><body>' + eager + high + inert + lazy + '</body></html>'
        result = scheduling.finalize(source)
        self.assertIn(eager, result)
        self.assertIn(high, result)
        self.assertIn(inert, result)
        self.assertEqual(result.count('data-image-pending'), 1)
        self.assertEqual(result.count('src="/assets/image-scheduling.js?'), 1)
        self.assertIn('<noscript>' + lazy + '</noscript>', result)
        self.assertEqual(scheduling.finalize(result), result)

    def test_future_picture_candidates_and_all_presentation_attributes_survive(self):
        original = ('<picture class="future-photo"><source media="(min-width:900px)" type="image/avif" srcset="/future-900.avif 900w, /future-1600.avif 1600w" sizes="45vw">'
                    '<source type="image/webp" srcset="/future-480.webp 480w, /future-960.webp 960w" sizes="(max-width:600px) 174px,260px">'
                    '<img src="/future-original.png" srcset="/future-480.jpg 480w, /future-1200.jpg 1200w" sizes="(max-width:600px) 174px,260px" width="1600" height="2133" alt="Future approved > detail &amp; lining" style="object-fit:contain;object-position:30% 5%" loading="lazy" fetchpriority="low" decoding="async" data-public-design-id="FUTURE-1" data-public-photo-index="2"></picture>')
        result = scheduling.finalize('<head></head><main>' + original + '</main>')
        fallback = re.search(r'<noscript>(.*?)</noscript>', result, re.S)[1]
        self.assertEqual(fallback, original)
        original_tags = Tags(original).rows
        active = result.split('<main>', 1)[1].split('<noscript>', 1)[0]
        scheduled_tags = Tags(active).rows
        self.assertEqual(len(scheduled_tags), len(original_tags))
        for (tag, before), (after_tag, after) in zip(original_tags, scheduled_tags):
            self.assertEqual(tag, after_tag)
            for name, value in before.items():
                scheduled_name = 'data-image-' + name if name == 'srcset' or (tag == 'img' and name == 'src') else name
                self.assertEqual(after[scheduled_name], value, (tag, name))
            self.assertNotIn('srcset', after)
        self.assertEqual(scheduled_tags[-1][1]['src'], scheduling.PLACEHOLDER)

    def test_original_single_and_double_quotes_and_self_closing_tags_are_preserved(self):
        original = "<img src='/photo.webp' srcset='/photo.webp 900w' alt='Source photo' width='900' height='1100' loading='lazy' />"
        result = scheduling.finalize('<head></head>' + original)
        self.assertIn('<noscript>' + original + '</noscript>', result)
        self.assertIn("data-image-src='/photo.webp'", result)
        self.assertIn("data-image-srcset='/photo.webp 900w'", result)

    def test_real_collection_first_visible_row_and_source_records_do_not_change(self):
        from build_collections import load, render
        record = ROOT / '_data/collection-designs.json'
        record_hash = hashlib.sha256(record.read_bytes()).hexdigest()
        designs = load()[0]
        source = render('collections.html', 'all', 'Showroom', designs)
        result = scheduling.finalize(source)
        grid = result.split('<div id="design-grid" class="show-grid">', 1)[1].split('</div>', 1)[0]
        photos = [attrs for _, _, attrs in scheduling._Images(grid).images]
        self.assertEqual(len(photos), len(designs))
        self.assertEqual([p['loading'] for p in photos[:4]], ['eager'] * 4)
        self.assertTrue(all(p.get('src') != scheduling.PLACEHOLDER for p in photos[:4]))
        self.assertEqual([p.get('fetchpriority') for p in photos].count('high'), 1)
        self.assertTrue(all(p['src'] == scheduling.PLACEHOLDER for p in photos[4:]))
        self.assertEqual(hashlib.sha256(record.read_bytes()).hexdigest(), record_hash)

    def test_home_gallery_photo_indexes_follow_each_designs_own_images(self):
        from homepage_galleries import collection_items, gallery
        from build_collections import load
        designs = {d['id']: d for d in load()[0]}
        for gender in ['men', 'women']:
            items = collection_items(gender)
            for item in items:
                self.assertEqual(designs[item['id']]['images'][item['photoIndex']]['src'], item['photo']['src'])
            markup = gallery(items, gender)
            self.assertIn('data-public-photo-index="0"', markup)
            self.assertEqual(markup.count('data-photo-source='), markup.count('data-public-photo-index='))

    def test_document_reader_keeps_exact_native_page_images_and_reserved_geometry(self):
        # The exact Main document reader owns its paper dimensions and lazy
        # loading. A square garment placeholder changes its scroll geometry.
        page = '<li class="terms-popup-page" data-page="2"><img src="/assets/policy-documents/terms-and-conditions/pages/1.2-02.png" width="1360" height="1924" loading="lazy" decoding="async" alt="Terms and Conditions PDF, page 2 of 6"></li>'
        source = '<html><head></head><body>' + page + '</body></html>'
        self.assertEqual(scheduling.finalize(source), source)
        mixed = '<head></head>' + page + '<img src="/garment.webp" width="600" height="900" loading="lazy">'
        result = scheduling.finalize(mixed)
        self.assertIn(page, result)
        self.assertEqual(result.count('data-image-pending'), 1)
        self.assertIn('data-image-src="/garment.webp"', result)

    def test_below_fold_latest_designs_preserves_photos_without_initial_eager_work(self):
        from phase_one_presentation import latest_designs
        source = latest_designs()
        result = scheduling.finalize('<head></head><main>' + source + '</main>')
        active = [attrs for _, _, attrs in scheduling._Images(result).images]
        self.assertEqual(len(active), 12)
        self.assertTrue(all(row['src'] == scheduling.PLACEHOLDER for row in active))
        originals = [attrs for _, _, attrs in scheduling._Images(source).images]
        self.assertEqual([row['data-image-src'] for row in active], [row['src'] for row in originals])
        fallbacks = re.findall(r'<noscript>(.*?)</noscript>', result, re.S)
        self.assertEqual(fallbacks, [source[start:end] for start, end, _ in scheduling._Images(source).images])
        self.assertIn('data-phase-gallery', result)


if __name__ == '__main__':
    unittest.main()
