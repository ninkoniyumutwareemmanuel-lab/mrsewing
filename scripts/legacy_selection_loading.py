"""Load the retained selection journey at the routes and intent that use it.

Session restoration and URL normalization remain in the initial controller.
Forms retain ordered deferred scripts; only the browsing dialog is asynchronous.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'selection-loading-20261212'
CORE = ('selection-session', 'shared-fabric', 'design-selections', 'design-selection-loader')
STYLES = ('design-selections', 'selected-suit-quote', 'fabric-journey', 'fabric-guide',
          'quotation-arrangements', 'tailoring-request-dialog')
MODULES = ('fabric-journey', 'selected-suit-quote', 'quotation-arrangements',
           'express-enquiry', 'tailoring-request-dialog')


def assets():
    templates = ROOT / '_templates'
    out = {ROOT / 'assets/design-selections.js': '\n'.join(
        (templates / (name + '.js')).read_text() for name in CORE)}
    out[ROOT / 'assets/design-selections.css'] = '\n'.join(
        (templates / (name + '.css')).read_text() for name in STYLES)
    out[ROOT / 'assets/design-selections-shell.css'] = (templates / 'design-selections-shell.css').read_text()
    for name in MODULES:
        out[ROOT / ('assets/' + name + '.js')] = (templates / (name + '.js')).read_text()
    out[ROOT / 'assets/tailoring-request-dialog.css'] = (templates / 'tailoring-request-dialog.css').read_text()
    return out


def tags(route, source):
    """Keep dependency order before DOMContentLoaded on every receiving page."""
    def script(name):
        suffix = '-direct-project' if name == 'design-selections' and route == '/services/custom-tailoring/fabric/' else ''
        return '<script data-mr-selection-module src="/assets/' + name + '.js?v=' + VERSION + suffix + '" defer></script>'
    form = 'id="customerRequestForm"' in source
    fabric = 'id="fabricChoiceForm"' in source or route.startswith('/guides/fabrics/')
    review = route == '/services/custom-tailoring/selected-designs/'
    modules = []
    if fabric:
        modules += ['fabric-journey']
    if form or fabric:
        modules += ['selected-suit-quote']
    if form:
        modules += ['quotation-arrangements']
    # Express recovery hydrates synchronously before the form's DOMContentLoaded
    # listeners. Its saved-enquiry list also belongs to the service landing.
    if form or route == '/services/custom-tailoring/':
        modules += ['express-enquiry']
    style = 'design-selections' if form or fabric or review else 'design-selections-shell'
    return (script('design-selections') + ''.join(script(name) for name in modules) +
            '<link data-mr-selection-style rel="stylesheet" href="/assets/' + style + '.css?v=' + VERSION + '">')
