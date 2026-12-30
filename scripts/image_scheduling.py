"""Bound native-lazy photographs after final page priorities are known.

The exact original picture is retained for no-JavaScript discovery. Only the
network attributes of the enhanced image are deferred; dimensions, alt text,
responsive candidates, presentation, and the existing DOM selectors survive.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'image-scheduling-20261228-gallery-owner'
PLACEHOLDER = 'data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs='
_SKIP = {'script', 'style', 'template', 'noscript'}
_NATIVE_LAZY_ROUTES = {'/services/mobile-fitting/'}


class _Images(HTMLParser):
    """Locate real markup without interpreting script/template image strings."""
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer('\n', source)]
        self.skip = []
        self.picture = None
        self.images = []
        self.tags = []
        self.feed(source)

    def absolute_offset(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP:
            self.skip.append(tag)
            return
        if self.skip:
            return
        start = self.absolute_offset()
        if tag in {'img', 'source'}:
            self.tags.append((start, start + len(self.get_starttag_text()), tag))
        if tag == 'picture':
            self.picture = [start, []]
        elif tag == 'img':
            image = (start, start + len(self.get_starttag_text()), dict(attrs))
            if self.picture is not None:
                self.picture[1].append(image)
            else:
                self.images.append(image)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in _SKIP:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag == 'picture' and self.picture is not None:
            start, images = self.picture
            if len(images) == 1:
                self.images.append((start, self.source.find('>', self.absolute_offset()) + 1, images[0][2]))
            self.picture = None


_ATTRIBUTE = re.compile(r'''(?P<space>\s+)(?P<name>[^\s=/>]+)(?P<value>\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?''')
def _defer(original):
    def rewrite(markup, tag):
        def attribute(attr):
            name = attr['name'].lower()
            if name == 'srcset' or (tag == 'img' and name == 'src'):
                return attr['space'] + 'data-image-' + name + (attr['value'] or '')
            return attr[0]
        markup = _ATTRIBUTE.sub(attribute, markup)
        if tag == 'img':
            ending = '/>' if markup.endswith('/>') else '>'
            markup = markup[:-len(ending)] + ' data-image-scheduled data-image-pending src="' + PLACEHOLDER + '"' + ending
        return markup
    deferred = original
    for start, end, tag in reversed(_Images(original).tags):
        deferred = deferred[:start] + rewrite(deferred[start:end], tag) + deferred[end:]
    return deferred + '<noscript>' + original + '</noscript>'


def assets():
    return {ROOT / 'assets/image-scheduling.js': (ROOT / '_templates/image-scheduling.js').read_text()}


def finalize(source, route=None):
    """Apply once after image constructors have promoted visible eager images."""
    # On-site's small, below-fold photo set already stays outside the initial
    # viewport with native lazy loading. Paired measurements found that adding
    # the custom scheduler costs work here without reducing initial images.
    if route in _NATIVE_LAZY_ROUTES:
        return source
    for start, end, attrs in reversed(_Images(source).images):
        # Rendered legal-document pages retain the exact Main reader's native
        # lazy loading and paper geometry. They are not garment photographs;
        # a square transparent image changes its scroll height/page indicator.
        document_page = urlsplit(attrs.get('src', '')).path.lstrip('/').removeprefix('./').startswith('assets/policy-documents/')
        if (document_page or attrs.get('loading', '').lower() != 'lazy'
                or attrs.get('fetchpriority', '').lower() == 'high'
                or 'data-image-scheduled' in attrs
                or not (attrs.get('src') or attrs.get('srcset'))):
            continue
        source = source[:start] + _defer(source[start:end]) + source[end:]
    # Idempotent even when the rest of the shared SEO pass is repeated.
    source = re.sub(r'<noscript data-mr-image-scheduling>.*?</noscript>|<script data-mr-image-scheduling\b[^>]*></script>', '', source, flags=re.S)
    if not any('data-image-scheduled' in attrs for _, _, attrs in _Images(source).images):
        return source
    tags = ('<noscript data-mr-image-scheduling><style>img[data-image-scheduled]{display:none!important}</style></noscript>'
            '<script data-mr-image-scheduling src="/assets/image-scheduling.js?v=' + VERSION + '" defer></script>')
    match = re.search(r'</head\s*>', source, re.I)
    return source[:match.start()] + tags + source[match.start():] if match else source + tags
