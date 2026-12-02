"""Programme information parity and shared-source propagation; no build or send."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_commerce
import customer_information
import customer_policies
import programme_policies

BASE = '6936bbad5dd8275cb19ee42154b3dc3e80c7d806'


def baseline(path):
    return subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT, text=True)


def capture_page(url, title, description, body):
    return {'url': url, 'title': title, 'description': description, 'body': body}


source = json.loads((ROOT / '_data/customer-policy-facts.json').read_text())
old_facts = json.loads(baseline('_data/customer-policy-facts.json'))
assert {key: value for key, value in source.items() if key != 'programmes'} == old_facts
rules = programme_policies.rules(source)
assert (rules['loyalty']['discountPercent'], rules['referral']['customerDiscountPercent'],
        rules['referral']['commissionPerQualifyingSuitRwf'], rules['group']['discountPercent']) == (3, 2, 6000, 3)
assert rules['referral']['payoutDeadlineDays'] is None

# Compare the exact pre-refactor functions with today's functions, using the same
# unchanged page helpers. Capturing at page() isolates programme content from
# unrelated technical shell corrections and performs no generated-file writes.
tree = ast.parse(baseline('scripts/build_commerce.py'))
old_tree = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)
                           and node.name in ['loyalty', 'referral']], type_ignores=[])
old_namespace = dict(vars(build_commerce), page=capture_page)
exec(compile(old_tree, '<baseline programme functions>', 'exec'), old_namespace)
with patch.object(build_commerce, 'page', capture_page):
    current_pages = {name: getattr(build_commerce, name)() for name in ['loyalty', 'referral']}
old_pages = {name: old_namespace[name]() for name in ['loyalty', 'referral']}
assert current_pages == old_pages, 'Programme body, on-page FAQ or fallback metadata changed'

release_path = '_data/customer-release.json'
old_release = json.loads(baseline(release_path))
release = json.loads((ROOT / release_path).read_text())
page_map = release.get('pages', release)
old_page_map = old_release.get('pages', old_release)
for route, value in page_map.items():
    if 'terms-and-conditions' in route:
        assert value == old_page_map[route], 'Effective Terms source must remain frozen'

def expand_new_keys(value):
    if isinstance(value, dict):
        return {key: expand_new_keys(item) for key, item in value.items()}
    if isinstance(value, list):
        return [expand_new_keys(item) for item in value]
    if isinstance(value, str):
        for key, text in programme_policies.wording(source).items():
            if key.startswith('policyProgramme'):
                value = value.replace('{{' + key + '}}', text)
    return value

expanded_release = expand_new_keys(release)
# The latest owner explicitly reorganizes these shared information pages.
# Programme rates, programme pages, all other release pages and legal sources
# remain frozen; the current scope guard permits only the approved IA deltas.
for value in (expanded_release, old_release):
    for route in ('/benefits/', '/delivery-and-collection/'):
        value['pages'].pop(route)
assert expanded_release == old_release, 'Unrelated release policies changed'
import unittest
from ia_scope_preservation import assert_information_scope
assert_information_scope(unittest.TestCase())
summaries = [customer_information.expand(p) for section in page_map['/benefits/']['sections']
             for p in section['paragraphs'] if p.startswith('{{policyProgramme')]
assert len(summaries) == 5 and all('{{' not in text for text in summaries)

# A private source fixture changes all four numeric facts and the two supported
# thresholds; both existing programme surfaces and shared paragraph expansion
# must follow it. Nothing is written into the repository or sent to a provider.
fixture = copy.deepcopy(source)
fixture['programmes']['loyalty'].update(discountPercent=4, minimumSeparatePurchases=3)
fixture['programmes']['referral'].update(customerDiscountPercent=5, commissionPerQualifyingSuitRwf=7000)
fixture['programmes']['group'].update(discountPercent=6, minimumCustomers=3)
fixture_texts = programme_policies.wording(fixture)
assert '4% discount begins with the third' in fixture_texts['policyProgrammeLoyalty']
assert '5% off' in fixture_texts['policyProgrammeReferralCustomer']
assert '7,000 RWF' in fixture_texts['policyProgrammeReferrerCommission']
assert 'Group: 6%' in fixture_texts['policyProgrammeGroup'] and 'at least three customers' in fixture_texts['policyProgrammeGroup']
read_rules = programme_policies.rules
with patch.object(programme_policies, 'rules', side_effect=lambda value=None: read_rules(fixture if value is None else value)), patch.object(build_commerce, 'page', capture_page):
    changed_loyalty = build_commerce.loyalty()
    changed_referral = build_commerce.referral()
assert '4% discount beginning with their third' in changed_loyalty['body']
assert 'Your third separate' in changed_loyalty['body'] and '4% loyalty discount' in changed_loyalty['description']
assert '>7,000 RWF<' in changed_referral['body'] and '>5%<' in changed_referral['body']
fixture_facts = customer_policies.facts()
fixture_facts['texts'].update(fixture_texts)
with patch.object(customer_policies, 'facts', return_value=fixture_facts):
    assert customer_information.expand('{{policyProgrammeGroup}}') == fixture_texts['policyProgrammeGroup']
    assert customer_information.expand('{{policyProgrammeLoyalty}}') == fixture_texts['policyProgrammeLoyalty']

for group, key, invalid in [('referral', 'firstQualifyingOrderOnly', False),
                            ('referral', 'payoutDeadlineDays', 7),
                            ('loyalty', 'discountPercent', -1),
                            ('group', 'discountPercent', 101)]:
    bad = copy.deepcopy(source)
    bad['programmes'][group][key] = invalid
    try:
        programme_policies.wording(bad)
    except ValueError:
        pass
    else:
        raise AssertionError('Unreviewed programme rule accepted: ' + group + '.' + key)

# Existing approved metadata is a deliberately frozen editorial mirror. A future
# central-rate change must fail this guard and include explicit SEO-copy review;
# do not claim that one edit automatically rewrites this independent override.
seo = json.loads((ROOT / '_data/public-page-seo.json').read_text())['/loyalty-program/']['description']
assert seo == current_pages['loyalty']['description'], 'Review loyalty SEO metadata mirror against the programme source'
assert seo != changed_loyalty['description'], 'Fixture must prove the SEO mirror drift guard is meaningful'
# assert_information_scope above preserves every unrelated metadata record,
# including the exact programme SEO, while permitting the explicitly approved
# shared destinations and three new owner-uploaded reference pages.
print('PASS: exact programme body/FAQ/metadata parity; all prior facts and effective Terms frozen; shared 3/2/6000/group3 rules; source-fixture propagation; unsupported eligibility/payout rejection; SEO mirror drift guard.')
