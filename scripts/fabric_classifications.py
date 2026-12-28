"""Shared owner terminology and protected textile-catalogue evaluation.

This editorial catalogue is independent of selectable commercial fabrics. Fibre,
construction and pattern names never grant stock, composition or price approval.
"""
import hashlib
import json
from functools import lru_cache
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- staging-fabric-evaluation:start -->'
END = '<!-- staging-fabric-evaluation:end -->'


@lru_cache(maxsize=1)
def catalogue():
    data = json.loads((ROOT / '_data/fabric-classifications.json').read_text())
    if data.get('schemaVersion') != 1 or data.get('publication') != 'protected-staging-evaluation':
        raise ValueError('Fabric evaluation requires its explicit publication scope')
    identities = set()
    for group in ('fibres', 'constructions', 'patterns'):
        for item in data[group]:
            identity = group + ':' + item['id']
            if not re.fullmatch(r'[a-z0-9-]+', item['id']) or identity in identities:
                raise ValueError('Invalid fabric classification identity')
            identities.add(identity)
            if not all(item.get(key) for key in ('name', 'kind', 'description', 'uses')):
                raise ValueError('Incomplete general textile description')
            if any(key in item for key in ('price', 'stock', 'fibrePercentage', 'tier')):
                raise ValueError('Evaluation entries cannot imply commercial approval')
    for item in data['illustrations']:
        if not item['src'].startswith('/assets/customer-guides/') or '..' in item['src']:
            raise ValueError('Only registered local guide illustrations are permitted')
        if hashlib.sha256((ROOT / item['src'].lstrip('/')).read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Illustration changed; review its identity and rights record')
    return data


def public_summary(key):
    if key in {'pricing','classification'}:return __import__('commercial_policy').fabrics()
    return catalogue()['summaries'][key]


def definitions(compact=False):
    data = {key:public_summary(key)for key in catalogue()['summaries']}
    keys = ('elegra', 'patterned-special') if compact else ('elegra', 'patterned-special', 'classification', 'pricing', 'availability')
    out = '<section class="fabric-classification fabric-classification-intro" aria-label="Fabric classifications">'
    for key in keys:
        title = {'elegra': 'Elegra Fabrics', 'patterned-special': 'Patterned & Special Fabrics',
                 'classification': 'Fibre, construction and pattern', 'pricing': 'Fabric and quotation',
                 'availability': 'Confirm the actual material'}[key]
        out += '<h3>' + escape(title) + '</h3><p>' + escape(data[key]) + '</p>'
    return out + '</section>'


def _examples(items, group):
    out = '<div class="fabric-classification-list">'
    for item in items:
        out += '<details id="fabric-evaluation-' + group + '-' + item['id'] + '"><summary>' + escape(item['name']) + '</summary><div><p class="fabric-classification-kind">' + escape(item['kind']) + '</p><p>' + escape(item['description']) + '</p><dl><dt>Possible uses</dt><dd>' + escape(item['uses']) + '</dd>'
        for key, label in [('climate', 'Climate and comfort'), ('care', 'Care considerations')]:
            if item.get(key):
                out += '<dt>' + label + '</dt><dd>' + escape(item[key]) + '</dd>'
        out += '</dl></div></details>'
    return out + '</div>'


def evaluation():
    data = catalogue()
    out = START + '<section class="fabric-classification fabric-evaluation" data-fabric-evaluation aria-labelledby="fabric-evaluation-heading"><h2 id="fabric-evaluation-heading">Explore textile possibilities</h2><p>Protected staging catalogue for review. These general textile examples are discussion options, not confirmed stock or approved commercial fabric selections. The existing selectable collections remain unchanged.</p>'
    out += '<div class="fabric-classification-photos">'
    for item in data['illustrations']:
        out += '<figure><img src="' + escape(item['src'], quote=True) + '" alt="' + escape(item['alt'], quote=True) + '" width="480" height="320" loading="lazy" decoding="async"><figcaption>' + escape(item['caption']) + '</figcaption></figure>'
    out += '</div><div class="fabric-classification-swatches" aria-label="Illustrative colour preferences">'
    colours = json.loads((ROOT / '_data/fabric-colours.json').read_text())['colours']
    for colour in colours[:8]:
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}', colour['hex']):
            raise ValueError('Invalid approved colour preference')
        out += '<span><i aria-hidden="true" style="background:' + colour['hex'] + '"></i>' + escape(colour['name']) + '</span>'
    out += '</div><p>Colour swatches are screen illustrations; the actual shade, texture and material must be confirmed.</p>'
    out += '<section id="elegra-fabrics"><h3>Elegra Fabrics — plain and solid-colour options</h3><p>Fibre families and constructions below can be discussed in plain or solid-colour versions. They are not automatically one price tier, in stock, or suitable for every garment.</p><h4>Fibres and blends</h4>' + _examples(data['fibres'], 'fibre') + '<h4>Weaves, constructions and surfaces</h4>' + _examples(data['constructions'], 'construction') + '</section>'
    out += '<section id="patterned-special-fabrics"><h3>Patterned &amp; Special Fabrics</h3><p>Visible patterns and decorative surfaces are different from fibre composition. Pattern matching, sourcing, suitability and any effect on completion are assessed individually.</p>' + _examples(data['patterns'], 'pattern') + '</section>'
    out += '<p>Compare these general material descriptions with the actual cloth, care label and supplier sample. Suitability, composition, availability and any technical certification require confirmation for your chosen fabric.</p></section>' + END
    return out


def information_fragment():
    """Full static source fragment for the shared in-page information panel.

    Contains no website header, footer, script, consent controller or form.
    Native details remain usable without an independent application.
    """
    return definitions() + evaluation()


def guide():
    intro = definitions(compact=True).replace('<h3>Elegra Fabrics</h3>', '<h3 id="elegra-fabrics">Elegra Fabrics</h3>', 1).replace('<h3>Patterned &amp; Special Fabrics</h3>', '<h3 id="patterned-special-fabrics">Patterned &amp; Special Fabrics</h3>', 1)
    extra = definitions()
    import re
    extra = re.sub(r'<h3>(?:Elegra Fabrics|Patterned &amp; Special Fabrics)</h3><p>.*?</p>', '', extra, flags=re.S)
    examples = evaluation().replace('id="elegra-fabrics"','id="elegra-examples"').replace('id="patterned-special-fabrics"','id="patterned-special-examples"')
    return '<link rel="stylesheet" href="/assets/fabric-classifications.css?v=20261202">'+intro+'<details class="fg-technical-guidance"><summary>Technical fabric guidance and pricing</summary>'+extra+examples+'</details>'


def assets():
    return {ROOT / 'assets/fabric-classifications.css': (ROOT / '_templates/fabric-classifications.css').read_text()}
