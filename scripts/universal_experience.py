"""One progressive quotation entry point; public URLs remain native fallbacks.

No customer data or independent catalogue is generated here. Existing design
records supply only publication-gated reference/link relationships.
"""
from pathlib import Path
from html import unescape, escape
import json
import re
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[1]


def scoped(route):
    if route in {'/', '/services/', '/suits/', '/mensuits/', '/womensuits/',
                 '/services/custom-tailoring/', '/services/alterations/',
                 '/services/garment-care/', '/services/mobile-fitting/'}:
        return True
    return route.startswith(('/clothing/', '/uniforms-group-orders/', '/collections/',
                             '/mensuits/', '/womensuits/', '/our-work/', '/shop/'))


def decorate(source, path):
    from site_seo import route_for
    route = route_for(path)
    if not scoped(route) or '<body' not in source:
        return source
    cfg = json.loads((ROOT / '_data/universal-service-configuration.json').read_text())
    category = next((c['id'] for c in cfg['categories'] if c['route'] == route), None)
    default = ('onsite' if route == '/services/mobile-fitting/' else
               'alterations' if route == '/services/alterations/' else
               'garment-care' if route == '/services/garment-care/' else 'garment')
    def body_scope(match):
        tag = re.sub(r'\sdata-(?:universal-quotation|quotation-category)(?:="[^"]*")?', '', match[0])
        return tag[:-1] + ' data-universal-quotation' + (' data-quotation-category="' + category + '"' if category else '') + '>'
    source = re.sub(r'<body\b[^>]*>', body_scope, source, count=1)
    # One in-flow saved-quotation entry inside existing catalogue/design pages.
    # No badge is appended to the fixed contact rail on any page or viewport.
    contextual = route.startswith(('/clothing/', '/uniforms-group-orders/', '/collections/', '/mensuits/', '/womensuits/', '/our-work/', '/shop/'))
    # A later approved visibility projection can remove the data attribute
    # while retaining its harmless empty container. Do not duplicate that node
    # on each build; saved-quote/context eligibility is otherwise unchanged.
    has_context = 'data-quotation-context' in source or bool(re.search(r'<div\b[^>]*class=[\"\'][^\"\']*\bmr-quotation-context\b', source))
    if contextual and not has_context:
        source = re.sub(r'</h1>', '</h1><div class="mr-quotation-context" data-quotation-context></div>', source, count=1)
    approved = json.loads((ROOT / '_data/request-reference-allowlist.json').read_text())
    records = json.loads((ROOT / '_data/collection-designs.json').read_text())['designs']
    routes = {'/collections/designs/' + d['slug'] + '/': d['id'] for d in records if d['id'] in approved}
    routes.update({'/shop/' + d['slug'] + '/': d['id'] for d in records
                   if d['id'] in approved and d.get('shopEnquiry', {}).get('enabled') is True})

    def anchor(match):
        tag = match[0]
        if 'data-quotation-' in tag:
            return tag
        href = re.search(r'\bhref="([^"]+)"', tag)
        if not href:
            return tag
        url = urlsplit(unescape(href[1]))
        if url.netloc and url.netloc != 'mrsewingfashion.com':
            return tag
        if url.fragment or re.search(r'\bclass="[^"]*\bskip-link\b',tag):
            return tag
        ident = routes.get(url.path)
        if ident:
            return tag[:-1] + ' data-quotation-view="' + ident + '">'
        if url.path == '/services/custom-tailoring/fabric/':
            selected = parse_qs(url.query).get('design', [None])[0]
            if selected in approved:
                return tag[:-1] + ' data-quotation-design="' + selected + '">'
        if url.path.startswith('/request/') or url.path == '/services/custom-tailoring/special-order/':
            kind = 'onsite' if url.path.startswith('/request/mobile-fitting/') else default
            return tag[:-1] + ' data-quotation-open="' + kind + '">'
        return tag

    source = re.sub(r'<a\b[^>]*>', anchor, source)
    source = re.sub(r'<script\b[^>]*data-universal-quotation-script[^>]*>.*?</script>', '', source, flags=re.S)
    source = re.sub(r'<link\b[^>]*data-universal-quotation-style[^>]*>', '', source)
    css = '<link data-universal-quotation-style rel="stylesheet" href="/assets/quotation-shell.css">'
    js = '<script data-universal-quotation-script type="module" src="/assets/quotation-bootstrap.js"></script>'
    source = source.replace('</head>', css + '</head>', 1)
    return source.replace('</body>', js + '</body>', 1)


def outputs():
    out = {ROOT / ('assets/universal-quotation.' + ext):
            (ROOT / ('_templates/universal-quotation.' + ext)).read_text()
            for ext in ('js', 'css')}
    out[ROOT/'assets/quotation-bootstrap.js'] = (ROOT/'_templates/quotation-bootstrap.js').read_text()
    out[ROOT/'assets/quotation-shell.css'] = (ROOT/'_templates/quotation-shell.css').read_text() + '\n' + (ROOT/'_templates/quotation-integration.css').read_text()
    return out
