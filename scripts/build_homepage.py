#!/usr/bin/env python3
"""Assemble index.html from reusable section markup, without runtime HTML fetches.

No third-party dependencies. Standalone source pages are never modified.
Run after editing the dedicated _templates/homepage* files or resource helpers.
"""
from site_seo import finalize
import argparse
from html import unescape
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
from pathlib import Path
import re
import struct
from homepage_resources import delivery, hero_preloads, CSS as RESOURCE_CSS
from build_clean_urls import DISCOVERY_LINKS
import shared_components as shared

ROOT = Path(__file__).resolve().parents[1]
# Owner requested a disconnected homepage while each page is rebuilt in sequence.
HOMEPAGE_VISUAL_REVIEW = False
# Source document, selected element, identifying attribute (if needed).
SECTIONS = {
    'header': ('_templates/homepage-header.html', 'header', None),
    'contact': ('_templates/homepage-sections.html', 'section', ('id', 'customer-support')),
    'footer': ('_templates/homepage-footer.html', 'footer', None),
}


class Section(HTMLParser):
    """Extract one balanced element verbatim; exclude its document's head/scripts."""
    def __init__(self, source, tag, identifier):
        super().__init__(convert_charrefs=False)
        self.source, self.tag, self.identifier = source, tag, identifier
        self.lines = source.splitlines(keepends=True)
        self.depth = 0
        self.start = None
        self.markup = None

    def char_offset(self):
        line, column = self.getpos()
        return sum(map(len, self.lines[:line - 1])) + column

    def handle_starttag(self, tag, attrs):
        if tag != self.tag or self.markup is not None:
            return
        if self.depth:
            self.depth += 1
        elif self.identifier is None or dict(attrs).get(self.identifier[0]) == self.identifier[1]:
            self.start = self.char_offset()
            self.depth = 1

    def handle_endtag(self, tag):
        if tag == self.tag and self.depth:
            self.depth -= 1
            if not self.depth:
                end = self.source.index('>', self.char_offset()) + 1
                self.markup = self.source[self.start:end]


def image_size(path):
    """Read intrinsic PNG/JPEG/WebP dimensions without altering originals."""
    data = path.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        kind = data[12:16]
        if kind == b'VP8X' and len(data) >= 30:
            return 1 + int.from_bytes(data[24:27], 'little'), 1 + int.from_bytes(data[27:30], 'little')
        if kind == b'VP8L' and len(data) >= 25 and data[20] == 0x2f:
            bits = int.from_bytes(data[21:25], 'little')
            return (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
        if kind == b'VP8 ' and len(data) >= 30 and data[23:26] == b'\x9d\x01\x2a':
            return int.from_bytes(data[26:28], 'little') & 0x3fff, int.from_bytes(data[28:30], 'little') & 0x3fff
        raise ValueError(f'Unsupported WebP dimensions: {path.name}')
    if data[:2] != b'\xff\xd8':
        raise ValueError(f'Expected PNG or JPEG: {path.name}')
    pos = 2
    sof = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos < len(data):
        if data[pos] != 0xFF:
            raise ValueError(f'Invalid JPEG marker: {path.name}')
        while data[pos] == 0xFF:
            pos += 1
        marker = data[pos]
        pos += 1
        length = struct.unpack('>H', data[pos:pos + 2])[0]
        if marker in sof:
            height, width = struct.unpack('>HH', data[pos + 3:pos + 7])
            return width, height
        pos += length
    raise ValueError(f'JPEG dimensions unavailable: {path.name}')


def reserve_image_space(match):
    tag = match.group(0)
    src = re.search(r'\bsrc="([^"]+)"', tag)
    if not src:
        raise ValueError('Homepage image needs an explicit src')
    image_url = urlsplit(unescape(src[1]))
    if image_url.scheme or image_url.netloc:
        raise ValueError('Homepage image must use a local asset URL')
    path = ROOT / unquote(image_url.path).lstrip('/')
    if not path.resolve().is_relative_to(ROOT):
        raise ValueError('Image must belong to this repository')
    if not path.is_file():
        raise ValueError('Homepage image is missing: ' + src[1])
    if not re.search(r'\bwidth=', tag):
        width, height = image_size(path)
        tag = tag[:-1] + f' width="{width}" height="{height}">'
    if not re.search(r'\bdecoding=', tag):
        tag = tag[:-1] + ' decoding="async">'
    return tag


def render():
    template = (ROOT / '_templates/homepage.html').read_text().replace('{{agent_discovery}}', DISCOVERY_LINKS)
    from homepage_content import render_sections
    from homepage_metadata import render_head
    from custom_tailoring import component
    sections = render_sections()
    template = template.replace('{{head_metadata}}', render_head())
    for key,markup in sections.items():
        # The initial photography stays server rendered; enhancement never
        # reconstructs it or demotes loading priority.
        markup = re.sub(r'<img\b[^>]*>', reserve_image_space, markup)
        template = template.replace('{{'+key+'}}', delivery(markup,key))
    for key in ('header','footer'):
        markup=component(key,'/' if key=='header' else None)
        markup=re.sub(r'<img\b[^>]*>',reserve_image_space,markup)
        template=template.replace('{{'+key+'}}',delivery(markup,key))
    # Main's homepage is one established visual system. Its final phase1
    # cascade owns hero typography, spacing and responsive composition; the
    # later service-page sheet must not override that homepage appearance.
    styles = re.findall(r'<style[^>]*>(.*?)</style>', (ROOT/'_templates/homepage-sections.html').read_text(), re.S)
    styles.extend([(ROOT/'_templates/payment-methods.css').read_text(),
                   (ROOT/'_templates/homepage-galleries.css').read_text(),
                   (ROOT/'_templates/homepage-tailoring.css').read_text(),
                   RESOURCE_CSS, shared.site_css(),
                   (ROOT/'_templates/homepage-motion.css').read_text(),
                   (ROOT/'_templates/homepage-phase1.css').read_text(),
                   (ROOT/'_templates/homepage-restoration.css').read_text(),
                   (ROOT/'_templates/homepage-photo-first.css').read_text()])
    template=template.replace('{{hero_preloads}}',hero_preloads(sections['hero']))
    template=template.replace('{{section_styles}}','\n'.join(styles))
    if re.search(r'{{\w+}}',template):raise ValueError('Unexpanded homepage placeholder')
    if HOMEPAGE_VISUAL_REVIEW:
        from homepage_preview import disconnect
        template=disconnect(template)
    return '<!-- Generated by scripts/build_homepage.py; edit maintained homepage content, templates and shared authorities. -->\n'+'\n'.join(line.rstrip() for line in template.splitlines())+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the generated homepage is out of date')
    args = parser.parse_args()
    output = finalize(render(), ROOT/'index.html')
    destination = ROOT / 'index.html'
    navigation = (shared.menu_script() + (ROOT/'_templates/homepage-preview.js').read_text() if HOMEPAGE_VISUAL_REVIEW else (ROOT/'_templates/enquiry-submission-guard.js').read_text() + shared.menu_script() + (ROOT/'_templates/homepage-corrective.js').read_text() + (ROOT/'_templates/order-carousel.js').read_text() + (ROOT/'_templates/homepage-galleries.js').read_text() + (ROOT/'_templates/phase-one-pages.js').read_text())
    navigation += (ROOT/'_templates/homepage-photo-first.js').read_text()
    navigation_path = ROOT / 'assets/homepage.js'
    if args.check:
        if navigation_path.read_text() != navigation:
            raise SystemExit('Homepage navigation out of date; run build_homepage.py')
    else:
        navigation_path.write_text(navigation)
    if args.check:
        if destination.read_text() != output:
            raise SystemExit('Homepage is out of date. Run python3 scripts/build_homepage.py')
        print('PASS: generated homepage matches its template and section sources.')
    else:
        destination.write_text(output)
        print('Generated index.html; standalone section source pages are unchanged.')


if __name__ == '__main__':
    main()
