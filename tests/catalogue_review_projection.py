"""Meaningful metadata/publication/fixture boundaries; no site generation.

--source-only leaves generated drawing parity to the root's later generation
step; it still checks current files exist and all source/model boundaries.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from universal_quotation import catalogue, configuration, classify_categories, approved_starting_price
from catalogue_review_fixtures import projection, assets, illustration
from fabric_collections import verified_projection
from phase_two_pages import render_category
from prepare_release_candidate import public_review_projection, without_fabric_evaluation, projection as release_projection

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source-only', action='store_true', help='Check source projections before regenerating drawing assets')
args = parser.parse_args()

model = catalogue()
real_ids = {d['id'] for d in model['designs']}
review = model['reviewFixtures']
from build_collections import load as published_designs
assert len(real_ids) == len(published_designs()[0]) - len(model['designAliases'])
assert len(review['designs']) == 29
assert review['enabled'] and review['stagingOnly'] and not review['submissionEnabled']
assert not real_ids & {d['id'] for d in review['designs']}
for d in review['designs']:
    assert d['id'].startswith('REVIEW-') and d['reviewOnly']
    assert d['pricing'] is None and not d['quantityDiscountEligible'] and not d['shopEligible']
    assert d['provenance'] == 'original_staging_illustration'
    assert 'not a photograph' in d['availability']
    assert (ROOT / d['images'][0]['src'].lstrip('/')).is_file()
if args.source_only:
    print('NOT TESTED generated drawing parity (--source-only; source drawing changed, root generation pending)')
else:
    assert all(path.read_text() == value for path, value in assets().items())
formal_shirt = illustration('mens-shirts', 'Formal', 0)
assert 'long sleeves and defined cuffs' in formal_shirt

# A group category is an allowed request context, not a change to each approved
# garment's classification, manufacture evidence or image identity. Shared
# references must not leak into capability/style lists such as Companies.
group = next(c for c in model['categories'] if c['id'] == 'uniforms-group-orders')
assert set(group['designIds']) == set(group['sharedReferenceIds']) == real_ids
assert group['referenceStatus'] == 'group-assessment; capability confirmation required'
for d in model['designs']:
    assert d['garment'] not in ('uniform', 'group') and not {'uniform', 'group'} & set(d['garmentTypes'])
    assert group['id'] in d['categoryIds']
    assert any(c['id'] in d['categoryIds'] and d['id'] in c['designIds'] for c in model['categories'] if c['garment'] == 'suit')
assert all(not s['designIds'] for s in group['styles'] if s['id'] != 'all')
group_html = render_category(group, model)
assert 'data-quotation-category="uniforms-group-orders"' in group_html
assert 'Shared tailoring references for group assessment' in group_html
assert 'They do not establish a uniform design or confirmed uniform-manufacturing capability.' in group_html
assert 'ordinary quantity discounts are not automatically applied to a group quotation' in group_html

# Future metadata can place a published reference in several relevant views and
# introduce a new style without changing a renderer or inventing a photograph.
cfg = configuration()
design = {'id': 'UNIT-ONLY', 'gender': 'men', 'garmentType': 'shirt'}
record = {**design, 'published': True, 'catalogueMetadata': {
    'approvalStatus': 'approved', 'approvalReference': 'Private unit fixture only',
    'garmentTypes': ['shirt'], 'audiences': ['men'],
    'categoryIds': ['complete-outfits'],
    'styleTags': [{'id': 'future-collar', 'name': 'Future reviewed collar'}]}}
categories, tags = classify_categories(cfg, [design], {'UNIT-ONLY': record}, [])
assert next(c for c in categories if c['id'] == 'mens-shirts')['designIds'] == ['UNIT-ONLY']
assert next(c for c in categories if c['id'] == 'complete-outfits')['designIds'] == ['UNIT-ONLY']
assert not next(c for c in categories if c['id'] == 'womens-shirts-blouses')['designIds']
assert tags['UNIT-ONLY'][0]['id'] == 'future-collar'
held = deepcopy(record)
held['catalogueMetadata']['approvalStatus'] = 'review-required'
held_categories, _ = classify_categories(cfg, [design], {'UNIT-ONLY': held}, [])
assert not next(c for c in held_categories if c['id'] == 'mens-shirts')['designIds']
held['catalogueMetadata']['approvalStatus'] = 'approved'
held['published'] = False
held_categories, _ = classify_categories(cfg, [design], {'UNIT-ONLY': held}, [])
assert not next(c for c in held_categories if c['id'] == 'mens-shirts')['designIds']

# A real approved style replaces its review slot while other illustrations stay
# visibly under review; the real record is never cloned into fixture data.
record['catalogueMetadata']['styleTags'] = [{'id': 'formal', 'name': 'Formal'}]
replacement, _ = classify_categories(cfg, [design], {'UNIT-ONLY': record}, [])
projection(replacement, cfg['reviewFixtures'])
shirt = next(c for c in replacement if c['id'] == 'mens-shirts')
assert 'REVIEW-mens-shirts-formal' not in shirt['reviewFixtureIds']
assert 'REVIEW-mens-shirts-business' in shirt['reviewFixtureIds']

# Numeric starting prices have independent record approval and global visibility.
price_record = {**record, 'approvedStartingPrice': {'amount': 12345, 'currency': 'RWF', 'approvalStatus': 'approved', 'approvalReference': 'Private unit fixture only'}}
with patch('public_content.policy', return_value={'servicePricesVisible': False}):
    assert approved_starting_price(price_record) is None
with patch('public_content.policy', return_value={'servicePricesVisible': True}):
    assert approved_starting_price(price_record)['startingPrice'] == 12345
    invalid = deepcopy(price_record)
    invalid['approvedStartingPrice']['approvalStatus'] = 'proposed'
    assert approved_starting_price(invalid) is None

# Detailed prices obey the same global publication hold, not only card labels.
from universal_quotation import published_pricing_rules
rate_config = deepcopy(cfg)
rate_config['rules']['prices'] = [{'kind':'garment','unitPrice':12345,'approvalStatus':'approved','approvalReference':'public-test-reference','internalEditorNote':'PRIVATE-UNIT-NOTE'}, {'kind':'alterations','unitPrice':6789,'approvalStatus':'pending','approvalReference':'public-test-reference'}]
with patch('public_content.policy', return_value={'servicePricesVisible': False}):
    assert published_pricing_rules(rate_config)['prices'] == []
with patch('public_content.policy', return_value={'servicePricesVisible': True}):
    visible = published_pricing_rules(rate_config)['prices']
    assert len(visible) == 1 and visible[0]['unitPrice'] == 12345
    assert 'PRIVATE-UNIT-NOTE' not in json.dumps(visible)
assert rate_config['rules']['prices'][0]['internalEditorNote'] == 'PRIVATE-UNIT-NOTE'

# Model a later approved publication in every new non-suit category, using only
# temporary source files and the publication loader's isolated return value.
# This tests the actual catalogue projection and renderer together, including
# future styles and associated alternate views, without publishing fake records.
future_cases = [
    ('mens-trousers', 'men', 'trousers', 'classic', 'Classic'),
    ('womens-trousers', 'women', 'trousers', 'classic', 'Classic'),
    ('mens-shirts', 'men', 'shirt', 'formal', 'Formal'),
    ('womens-shirts-blouses', 'women', 'blouse', 'formal', 'Formal'),
    ('complete-outfits', 'all', 'outfit', 'coordinated-outfits', 'Coordinated outfits'),
    ('jackets-separates', 'all', 'jacket', 'blazers', 'Blazers'),
]
future_sources, future_projects = [], {}
for index, (category_id, audience, garment, slot, slot_name) in enumerate(future_cases):
    ident = 'UNIT-FUTURE-' + str(index)
    images = [{'src': '/unit-only/' + category_id + '-' + view + '.jpg',
               'alt': 'Isolated approved ' + category_id + ' ' + view + ' view',
               'width': 720, 'height': 900} for view in ('front', 'back', 'side')]
    future_sources.append({
        'id': ident, 'slug': 'unit-only-' + category_id,
        'name': 'Isolated future ' + category_id, 'gender': audience,
        'garmentType': garment, 'styles': [], 'occasions': [],
        'description': 'Isolated future publication; never written to the repository catalogue.',
        'provenance': 'design_inspiration', 'published': True, 'images': images[:2],
        'catalogueMetadata': {
            'approvalStatus': 'approved', 'approvalReference': 'Private unit fixture only',
            'garmentTypes': [garment], 'audiences': [audience],
            'styleTags': [
                {'id': slot, 'name': slot_name, 'categoryIds': [category_id]},
                {'id': 'future-' + category_id, 'name': 'Future reviewed ' + category_id, 'categoryIds': [category_id]},
            ],
            'startingPrice': {'amount': 13579 + index, 'currency': 'RWF',
                              'approvalStatus': 'approved', 'approvalReference': 'Private unit fixture only'},
        },
    })
    # Each side view is attached only through its own already verified project;
    # other fixtures' photographs must never become angles of this design.
    future_projects['unit-project-' + str(index)] = {
        'designRef': ident, 'name': 'Isolated future project',
        'route': '/our-work/unit-only-' + str(index) + '/', 'images': images,
    }

with tempfile.TemporaryDirectory() as folder:
    isolated = Path(folder)
    (isolated / '_data').mkdir()
    for name in ('universal-service-configuration', 'fabric-reference-catalogue',
                 'fabric-classifications', 'business', 'public-api', 'fabric-colours'):
        (isolated / '_data' / (name + '.json')).write_bytes((ROOT / '_data' / (name + '.json')).read_bytes())
    (isolated / '_data/collection-designs.json').write_text(json.dumps({'designs': future_sources}))
    with patch('universal_quotation.ROOT', isolated), \
         patch('build_collections.load', return_value=(future_sources, {})), \
         patch('suit_references.categories', return_value=[]), \
         patch('portfolio_requests.model', return_value=future_projects):
        with patch('public_content.policy', return_value={'servicePricesVisible': False}):
            future_held = catalogue()
        with patch('public_content.policy', return_value={'servicePricesVisible': True}):
            future_visible = catalogue()

assert len(future_held['designs']) == len(future_cases)
assert all(d['pricing'] is None for d in future_held['designs'])
for index, (category_id, _, garment, slot, _) in enumerate(future_cases):
    ident = 'UNIT-FUTURE-' + str(index)
    category = next(c for c in future_held['categories'] if c['id'] == category_id)
    design = next(d for d in future_held['designs'] if d['id'] == ident)
    visible_design = next(d for d in future_visible['designs'] if d['id'] == ident)
    assert category['designIds'] == [ident], category_id
    assert set(design['categoryIds']) == {category_id, 'uniforms-group-orders'}
    assert design['garmentTypes'] == [garment]
    assert design['provenance'] == 'design_inspiration' and design['workmanshipLabel'] == 'Design Inspiration'
    assert [i['src'] for i in design['images']] == [i['src'] for i in future_projects['unit-project-' + str(index)]['images']]
    assert next(s for s in category['styles'] if s['id'] == 'future-' + category_id)['designIds'] == [ident]
    assert next(s for s in category['styles'] if s['id'] == slot)['designIds'] == [ident]
    assert 'REVIEW-' + category_id + '-' + slot not in category['reviewFixtureIds']
    assert all(f['id'] != 'REVIEW-' + category_id + '-' + slot for f in future_held['reviewFixtures']['designs'])
    assert category['reviewFixtureIds'], 'Other review styles remain independently gated'
    html = render_category(category, future_held)
    assert 'data-design-id="' + ident + '"' in html
    assert 'data-quotation-filter="future-' + category_id + '"' in html
    assert 'data-quotation-category="' + category_id + '"' in html
    assert 'data-quotation-design="' + ident + '"' in html
    assert design['images'][0]['src'] in html
    amount = 13579 + index
    assert 'From ' + format(amount, ',') + ' RWF' not in html
    assert visible_design['pricing']['startingPrice'] == amount
    visible_category = next(c for c in future_visible['categories'] if c['id'] == category_id)
    assert 'From ' + format(amount, ',') + ' RWF' in render_category(visible_category, future_visible)
    public = public_review_projection(category['route'] + 'index.html', html.encode()).decode()
    assert 'data-design-id="' + ident + '"' in public
    assert 'data-quotation-filter="future-' + category_id + '"' in public
    assert '/assets/review-fixtures/' not in public and 'REVIEW-' not in public
    for mutation in ('metadata-held', 'approval-missing', 'unpublished', 'publication-blocked'):
        held = deepcopy(future_sources[index])
        if mutation == 'metadata-held':
            held['catalogueMetadata']['approvalStatus'] = 'review-required'
        elif mutation == 'approval-missing':
            held['catalogueMetadata']['approvalReference'] = ''
        elif mutation == 'unpublished':
            held['published'] = False
        else:
            held['publicationBlockers'] = ['Private fixture hold']
        held_categories, held_tags = classify_categories(cfg, [held], {ident: held}, [])
        assert not next(c for c in held_categories if c['id'] == category_id)['designIds'], (category_id, mutation)
        assert not held_tags[ident]
    invalid_price = deepcopy(future_sources[index])
    invalid_price['catalogueMetadata']['startingPrice']['approvalStatus'] = 'proposed'
    with patch('public_content.policy', return_value={'servicePricesVisible': True}):
        assert approved_starting_price(invalid_price) is None

future_group = next(c for c in future_held['categories'] if c['id'] == 'uniforms-group-orders')
assert set(future_group['sharedReferenceIds']) == {d['id'] for d in future_held['designs']}
assert all(not s['designIds'] for s in future_group['styles'] if s['id'] != 'all')
assert 'These approved tailoring references can be discussed for an individual or a group.' in render_category(future_group, future_held)
assert 'UNIT-FUTURE-' not in (ROOT / 'assets/universal-quotation-catalogue.json').read_text()

# Supplier fields survive one verified metadata object; names do not confer them.
details = {'approvalStatus': 'approved', 'approvalReference': 'Private unit fixture only',
           'family': 'Unit fibre', 'composition': 'Unit composition', 'construction': 'Unit weave',
           'appearance': 'plain-solid', 'regularPlain': True, 'commercialTier': 'Unit tier',
           'colourIds': ['black'], 'suitableCategories': ['mens-shirts'],
           'availability': 'Unit availability', 'images': [{'src': '/unit-only.jpg'}]}
projected = verified_projection({'name': 'Unit label', 'verifiedCommercialMetadata': details})
assert all(projected[k] == v for k, v in details.items() if k not in {'approvalStatus', 'approvalReference'})
assert not verified_projection({'name': 'Silk Super Premium Plain Top Tier'})

for category in model['categories']:
    html = render_category(category, model)
    assert 'p2-visual-hero' in html and 'p2-category-visual' in html
    assert 'data-quotation-filter="all"' in html
    public = public_review_projection(category['route'] + 'index.html', html.encode()).decode()
    assert 'REVIEW-' not in public and '/assets/review-fixtures/' not in public
    assert 'data-review-fixture' not in public and 'staging-catalogue-review' not in public
    assert 'data-quotation-open="garment"' in public
    for ident in category['designIds']:
        assert 'data-design-id="' + ident + '"' in public
public_model = json.loads(public_review_projection('assets/universal-quotation-catalogue.json', json.dumps(model).encode()))
assert 'reviewFixtures' not in public_model
assert public_model['designs'] == model['designs']
assert 'REVIEW-' not in json.dumps(public_model)
assert all('reviewFixtureIds' not in c and all('reviewFixtureIds' not in s for s in c['styles']) for c in public_model['categories'])
# Exercise actual asset dependency closure in an isolated in-memory projection;
# no repository pages or generated build output are written.
with tempfile.TemporaryDirectory() as folder:
    isolated = Path(folder)
    (isolated / '_data').mkdir()
    (isolated / '_data/shop-release.json').write_bytes((ROOT / '_data/shop-release.json').read_bytes())
    (isolated / 'assets/review-fixtures').mkdir(parents=True)
    (isolated / 'assets/universal-quotation-catalogue.json').write_text(json.dumps(model))
    fixture_image = review['designs'][0]['images'][0]['src']
    (isolated / fixture_image.lstrip('/')).write_bytes((ROOT / fixture_image.lstrip('/')).read_bytes())
    (isolated / 'index.html').write_text('<main>Quotation</main><!-- staging-catalogue-review:start --><img src="' + fixture_image + '" alt="Review"><!-- staging-catalogue-review:end --><script>fetch("/assets/universal-quotation-catalogue.json")</script>')
    stage, _ = release_projection(isolated, 'staging')
    public, _ = release_projection(isolated, 'production')
    assert fixture_image.lstrip('/') in stage
    assert not any(name.startswith('assets/review-fixtures/') for name in public)
    assert not any(b'REVIEW-' in value for value in public.values())
    assert b'<main>Quotation</main>' in public['index.html']
try:
    without_fabric_evaluation('<!-- staging-catalogue-review:start -->unclosed')
except ValueError:
    pass
else:
    raise AssertionError('Malformed production review boundary must fail closed')
print(f'PASS catalogue metadata, {len(real_ids)} shared group references, all six future garment publications/styles/prices/angles, isolated illustrations, nine visual pages and production exclusion')
