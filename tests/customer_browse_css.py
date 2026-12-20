"""Preserve source CSS, dynamic components and route boundaries when slimming browse pages."""
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import shared_components as shared
from customer_site import BASE, frame, service_page
from phase_two_pages import render_category
from service_experience import TOPICS, topic_content
from universal_quotation import configuration


def rules(css, media=()):
    """Read original simple CSS as ordered atomic selector/declaration records."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    position = 0
    while position < len(css):
        opening = css.find('{', position)
        if opening < 0:
            assert not css[position:].strip()
            return
        selector = css[position:opening].strip()
        depth, closing, quote = 1, opening + 1, None
        while depth:
            character = css[closing]
            if quote:
                if character == quote and css[closing - 1] != '\\':
                    quote = None
            elif character in "\"'":
                quote = character
            elif character == '{':
                depth += 1
            elif character == '}':
                depth -= 1
            closing += 1
        body = css[opening + 1:closing - 1]
        if selector.startswith('@media'):
            yield from rules(body, media + (selector,))
        else:
            assert not selector.startswith('@'), selector
            for item in selector.split(','):
                yield media, item.strip(), body
        position = closing


class Tokens(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.classes, self.ids, self.attributes = set(), set(), set()
        self.feed(markup)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        self.classes.update(attrs.get('class', '').split())
        self.ids.add(attrs.get('id'))
        self.attributes.update(attrs)


def run():
    original = shared.site_css() + '\n' + (ROOT / '_templates/homepage-phase1.css').read_text()
    browse = shared.browse_component_css()
    before, after = list(rules(original)), list(rules(browse))
    # Every emitted declaration and media condition comes from its original
    # source, and the complete cascade remains a subsequence of that source.
    index = 0
    for record in after:
        while index < len(before) and before[index] != record:
            index += 1
        assert index < len(before), ('Changed/reordered source CSS', record[:2])
        index += 1
    navigation = (ROOT / '_templates/shared/navigation.css').read_text()
    assert navigation in browse, 'Keep backdrop, open-navigation and minimal-footer CSS verbatim'
    required = ('.services-dropdown', '#home-navigation', '.home-info-bar',
                '.quotation-', '.quote-', '.honey-field', '#quoteSuccess', '#supportSuccess',
                '.modal-', '.terms-check', '.terms-hint', '.whatsapp-btn', '.support-footer')
    for record in before:
        if record[1].startswith(required):
            assert record in after, ('Missing shared interaction state', record[:2])

    category_routes = {row['route'] for row in configuration()['categories']}
    rendered = [service_page('custom-tailoring')]
    rendered += [render_category(row['id']) for row in configuration()['categories']]
    # Also audit all lazy informational panels; initial-page coverage alone
    # misses measurement guides, policy clauses and payment/support content.
    rendered += [topic_content(key) for key, _, _ in TOPICS]
    tokens = Tokens(''.join(rendered))
    excluded = set(before) - set(after)
    for _, selector, _ in excluded:
        classes = set(re.findall(r'\.([a-zA-Z_][\w-]*)', selector)) - {'js'}
        ids = set(re.findall(r'#([a-zA-Z_][\w-]*)', selector))
        attrs = set(re.findall(r'\[([a-zA-Z_][\w-]*)', selector))
        assert ((classes and not classes <= tokens.classes)
                or (ids and not ids <= tokens.ids)
                or (attrs and not attrs <= tokens.attributes)), ('Dropped rule may affect browse or lazy content', selector)

    def style(source):
        return re.search(r'<style>(.*?)</style>', source, re.S)[1]

    # Route ownership is explicit and source-driven, with receiving/policy and
    # other templates retaining their entire original shared stylesheet.
    for route in {BASE} | category_routes:
        source = frame(route, 'CSS preservation', 'CSS preservation', '<h1>Preserved content</h1>')
        with patch.object(shared, 'browse_component_css', return_value=original):
            baseline = frame(route, 'CSS preservation', 'CSS preservation', '<h1>Preserved content</h1>')
        assert source.replace(style(source), '', 1) == baseline.replace(style(baseline), '', 1)
        assert '/assets/customer-site.css' in source, 'Lazy information panels retain their complete stylesheet'
        assert style(source).startswith(browse)
    for route in ['/request/', '/request/alterations/', BASE + 'special-order/', BASE + 'fabric/',
                  '/terms-and-conditions/', '/privacy-policy/', '/refund-policy/', '/services/garment-care/']:
        assert style(frame(route, 'Preservation', 'Preservation', '<h1>Preserved</h1>')).startswith(original), route
    # An additional category declared by the owning configuration receives the
    # same delivery without changing a hardcoded list of clothing URLs.
    config = configuration()
    config['categories'].append({'route': '/clothing/future-approved-category/'})
    with patch('universal_quotation.configuration', return_value=config):
        assert style(frame('/clothing/future-approved-category/', 'Future', 'Future', '<h1>Future</h1>')).startswith(browse)
    print(f'PASS browse CSS: {len(original.encode())} -> {len(browse.encode())} bytes; original cascade/media, all category routes, receiving/policy CSS, lazy panel dependencies and markup preserved')


if __name__ == '__main__':
    run()
