"""Source-backed projections and output parity, without running a site build."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from universal_quotation import catalogue, outputs, verified_design_aliases
from build_collections import load
from portfolio_requests import model as portfolio_model
from fabric_collections import catalogue as fabrics

data = catalogue()
assert data['schemaVersion'] == 1
assert len(data['categories']) == 9
assert len(data['designs']) == len(load()[0]) - len(data['designAliases'])
assert data['designAliases'] == {'MS-006': 'MS-005', 'MS-007': 'MS-005'}
assert {d['id'] for d in data['designs']} | set(data['designAliases']) == {d['id'] for d in load()[0]}
assert not ({d['id'] for d in data['designs']} & set(data['designAliases']))
assert list(d['id'] for d in data['designs']) == [d['id'] for d in load()[0] if d['id'] not in data['designAliases']], 'Canonical publication order is preserved'
assert len(data['fabrics']) == 34
assert len([f for f in data['fabrics'] if f['legacyTier'] is None]) == 26
assert len([f for f in data['fabrics'] if f['legacyTier'] is not None]) == 8
assert len(data['colours']) == 50 and len(data['educationalFabrics']) == 48
assert all(f['commercialTier'] is None and f['pricing'] is None for f in data['fabrics'])
assert all(d['pricing'] is None for d in data['designs'])
assert data['rules']['prices'] == []
assert len(data['onsite']['activities']) == 7
assert data['onsite']['rates'] == {'kigali': [100000, 110000, 120000, 130000, 140000, 150000], 'outside': [150000, 160000, 170000, 180000, 190000, 200000]}
assert not data['payment']['enabled'] and data['payment']['channels'] == []
assert not data['rules']['paymentEnabled'] and not data['rules']['bindingQuotationEnabled']
assert data['terms']['kind'] == 'preserved-effective-html'
assert [c['route'] for c in data['categories']] == ['/mensuits/', '/womensuits/', '/clothing/mens-trousers/', '/clothing/womens-trousers/', '/clothing/mens-shirts/', '/clothing/womens-shirts-blouses/', '/clothing/complete-outfits/', '/clothing/jackets-separates/', '/uniforms-group-orders/']
group = next(c for c in data['categories'] if c['id'] == 'uniforms-group-orders')
assert set(group['designIds']) == {d['id'] for d in data['designs']}
assert group['referenceStatus'] == 'group-assessment; capability confirmation required'
assert data['api']['backendOrigin'] == json.loads((ROOT / '_data/public-api.json').read_text())['backendOrigin']
assert {p['id'] for p in data['patterns']} == {p['id'] for p in fabrics()['patterns']}
assert all(not e['selectable'] for e in data['educationalFabrics'])
# Every image is an existing primary/reference image or an explicitly associated
# portfolio image. No guessed angles, unrelated uploads or public test prices.
source = {d['id']: d for d in load()[0]}
portfolios = portfolio_model()
from urllib.parse import unquote
from build_collections import design_route
for alias, canonical in data['designAliases'].items():
    proof = data['designAliasEvidence'][alias]
    project = portfolios[proof['projectId']]
    assert project['designRef'] == canonical == proof['canonicalDesignId']
    assert proof['legacyRoute'] == design_route(source[alias])
    assert proof['projectRoute'] == project['route']
    assert (ROOT / proof['legacyRoute'].lstrip('/') / 'index.html').is_file(), 'Existing photo-specific URL is retained'
    assert {unquote(i['src']) for i in source[alias]['images']} <= {unquote(i['src']) for i in project['images']}
    assert all(alias not in c['designIds'] and all(alias not in s.get('designIds', []) for s in c['styles']) for c in data['categories']), 'One photograph angle is not a separate quotation card'
graduation = next(d for d in data['designs'] if d['id'] == 'MS-005')
assert graduation['name'] == portfolios['off-white-graduation-suit']['name']
assert {unquote(i['src']) for i in graduation['images']} == {'/h1.jpeg', '/h2.jpeg', '/h3.jpeg'}
# Similar names and unrelated photographs cannot create an alias. Project
# association must account for every photograph in a candidate legacy record.
fake = {'id': 'SYNTHETIC-UNRELATED', 'images': [{'src': '/not-an-approved-project-photo.jpeg'}], 'slug': 'synthetic'}
assert verified_design_aliases([*source.values(), fake], portfolios)[0] == data['designAliases']
partial = {'id': 'SYNTHETIC-PARTIAL', 'images': [{'src': '/h2.jpeg'}, {'src': '/not-an-approved-project-photo.jpeg'}], 'slug': 'synthetic-partial'}
assert verified_design_aliases([*source.values(), partial], portfolios)[0] == data['designAliases']
for design in data['designs']:
    allowed = {unquote(i['src']) for i in source[design['id']]['images']}
    allowed |= {unquote(i['src']) for p in portfolios.values() if p['designRef'] == design['id'] for i in p['images']}
    assert {unquote(i['src']) for i in design['images']} <= allowed
    assert len(design['images']) == len({unquote(i['src']) for i in design['images']})
    assert all(design['id'] in next(c for c in data['categories'] if c['id'] == ident)['designIds'] for ident in design['categoryIds'])
assert any(len(d['images']) > 1 for d in data['designs'])
for path, content in outputs().items():
    assert path.read_text() == content, f'Projection differs: {path}'
assert (ROOT / 'assets/universal-quotation-engine.mjs').read_bytes() == (ROOT / 'scripts/edge/universal-quotation-engine.mjs').read_bytes()
assert 'approved-test' not in (ROOT / 'assets/universal-quotation-catalogue.json').read_text()
print(f'PASS universal catalogue: authority, {len(data["designs"])} unique designs +{len(data["designAliases"])} verified historical aliases, preserved routes/order, existing angles, 26+8 fabrics, 50 colours, 48 educational examples, exact projections')
