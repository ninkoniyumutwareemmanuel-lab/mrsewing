"""GET-only monitoring contracts use injected responses; no real HTTP checks."""
from pathlib import Path
import sys
import unittest
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_release_health import PAGES, SameOriginRedirect, allowed_base, check
from urllib.request import Request


class ReleaseHealthTests(unittest.TestCase):
    def test_no_arbitrary_origin_credential_query_fragment_or_insecure_destination(self):
        for url in ['https://unknown.invalid', 'http://mrsewingfashion.com',
                    'https://user:secret@mrsewingfashion.com', 'https://mrsewingfashion.com/?review=secret',
                    'https://mrsewing-staging.pages.dev/#review=secret', 'http://127.0.0.1:8000']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                allowed_base(url)
        self.assertEqual(allowed_base('http://127.0.0.1:8000', True), 'http://127.0.0.1:8000')

    def test_redirect_does_not_follow_an_external_host_or_send_unapproved_query(self):
        request = Request('https://mrsewingfashion.com/contact/')
        for target in ['https://foreign.invalid/', 'https://mrsewingfashion.com/?customer=private']:
            with self.assertRaises(URLError):
                SameOriginRedirect().redirect_request(request, None, 301, '', {}, target)

    def test_protected_profile_checks_denial_without_receiving_any_credential(self):
        calls = []
        def fixture(url):
            calls.append(url)
            return (200, {}, 'User-agent: *\nDisallow: /\n') if url.endswith('/robots.txt') else (401, {'X-Robots-Tag': 'noindex, nofollow'}, '<h1>Private preview</h1>')
        report = check('https://mrsewing-staging.pages.dev', fetcher=fixture)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(len(calls), 8)
        self.assertFalse(report['submissions'])

    def test_public_profile_rejects_wrong_canonical_accidental_noindex_and_private_sitemap(self):
        def fixture(url):
            route = url.removeprefix('https://mrsewingfashion.com')
            if route == '/robots.txt':
                return 200, {}, 'User-agent: *\nAllow: /'
            if route == '/sitemap.xml':
                return 200, {}, '<urlset>' + ''.join('<url><loc>https://mrsewingfashion.com' + p + '</loc></url>' for p in PAGES) + '</urlset>'
            return 200, {}, '<meta name="robots" content="index, follow"><link rel="canonical" href="https://mrsewingfashion.com' + route + '">'
        self.assertEqual(check('https://mrsewingfashion.com', 'public', fixture)['status'], 'PASS')
        def bad(url):
            status, headers, text = fixture(url)
            return status, {**headers, 'X-Robots-Tag': 'noindex'}, text
        self.assertEqual(check('https://mrsewingfashion.com', 'public', bad)['checks'][0]['status'], 'FAIL')
        def wrong(url):
            status, headers, text = fixture(url)
            return status, headers, text.replace('/contact/"', '/unrelated/"')
        self.assertEqual(check('https://mrsewingfashion.com', 'public', wrong)['checks'][5]['status'], 'FAIL')
        for extra in ['https://mrsewingfashion.com/shop/', 'https://mrsewing-staging.pages.dev/contact/']:
            def private_sitemap(url):
                status, headers, text = fixture(url)
                if url.endswith('/sitemap.xml'):
                    text = text.replace('</urlset>', '<url><loc>' + extra + '</loc></url></urlset>')
                return status, headers, text
            self.assertEqual(check('https://mrsewingfashion.com', 'public', private_sitemap)['checks'][-1]['status'], 'FAIL')

    def test_network_errors_produce_redacted_blocked_results_not_false_pass(self):
        def denied(url):
            raise URLError('Synthetic sensitive message must not appear')
        result = check('https://mrsewingfashion.com', 'public', denied)
        self.assertEqual(result['status'], 'INCOMPLETE')
        self.assertTrue(all(row['status'] == 'BLOCKED' for row in result['checks']))
        self.assertNotIn('sensitive', str(result))


if __name__ == '__main__':
    unittest.main()
