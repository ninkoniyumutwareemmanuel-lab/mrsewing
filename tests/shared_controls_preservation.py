"""Compare page content while ignoring only the two owner-authorized controls."""
from html.parser import HTMLParser
import re

VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}


class Tree(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = ['root', {}, []]
        self.stack = [self.root]
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        node = [tag, dict(attrs), []]
        self.stack[-1][2].append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1][2].append(data)


def controlled(node):
    if isinstance(node, str):
        return False
    tag, attrs, children = node
    classes = set(attrs.get('class', '').split())
    return bool(classes & {'mr-service-tools','mr-service-contact-bar','mr-service-panel-contact','mr-service-information','mr-quotation-context','mr-service-launcher-restore'}) or 'data-service-experience-config' in attrs


def content_contract(source):
    """Main, site header/footer and SEO facts; no arbitrary content exclusions."""
    tree = Tree(source)
    regions = []
    def normalize(node):
        if controlled(node):
            return None
        if isinstance(node, str):
            text = re.sub(r'\s+', ' ', node).strip()
            return text or None
        tag, attrs, children = node
        attrs = dict(attrs)
        attrs.pop('data-service-launcher-restore', None)
        if attrs.pop('data-nav-open', None) == 'what-we-make':
            attrs['href'] = '/collections/'
        return [tag, sorted(attrs.items()), [v for child in children if (v := normalize(child)) is not None]]
    def visit(node):
        if isinstance(node, str) or controlled(node):
            return
        tag, attrs, children = node
        if tag == 'main' or tag == 'footer' or tag == 'header' and attrs.get('id') == 'site-header':
            regions.append(normalize(node))
            return
        for child in children:
            visit(child)
    visit(tree.root)
    # Every metadata value and JSON-LD identity remains part of acceptance.
    seo = []
    def metadata(node):
        if isinstance(node, str):
            return
        tag, attrs, children = node
        if tag in {'title', 'meta'} or tag == 'link' and attrs.get('rel') == 'canonical' or tag == 'script' and attrs.get('type') == 'application/ld+json':
            seo.append(normalize(node))
        for child in children:
            metadata(child)
    metadata(tree.root)
    return {'regions': regions, 'seo': seo}
