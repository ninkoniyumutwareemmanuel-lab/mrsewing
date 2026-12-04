"""Service messages, policy source reuse, compatibility and unpublished offers."""
import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from customer_site import hero, service_map, service_page
from service_landings import combined_card, configuration, contact_actions, whatsapp_url
from service_information import destination
from customer_policies import facts, sections
from public_content import public_texts
import unittest
from ia_scope_preservation import assert_approved_onsite_tariffs_only

business = json.loads((ROOT / '_data/business.json').read_text())
phone = ''.join(c for c in business['telephone'] if c.isdigit())
actions = contact_actions()
for ident in ['alterations', 'garment-care', 'vip']:
    url = urlsplit(whatsapp_url(ident))
    assert url.scheme == 'https' and url.netloc == 'wa.me'
    assert url.path == '/' + phone
    assert parse_qs(url.query)['text'] == [actions['messages'][ident]]
    header = hero(ident)
    assert actions['label'] in header
    assert unescape(whatsapp_url(ident)) in unescape(header)
    page = service_page(ident)
    assert '<h1>' + service_map()[ident]['title'].replace('&', '&amp;') + '</h1>' in page
    assert '/request/' + ident + '/' in page, 'existing service form route must remain'
    assert 'id="customerRequestForm"' not in page, 'landing must not duplicate the form'
    assert 'service-landings.css' in page
    assert 'VIP Subscription' not in page and 'being developed' not in page
    assert 'data-service-topic="policies"' in page
    assert '/terms-and-conditions/current/' in __import__('service_experience').topic_content('policies'), 'lazy policy topic must retain contextual effective Terms access'
    assert 'Submit Request' not in header, 'a conversation is not a submission'
    assert_approved_onsite_tariffs_only(unittest.TestCase(), page)
    rendered_hero = re.search(r'<div class="service-hero-actions">(.*?)</div>', page, re.S)[1]
    assert rendered_hero.count('<a ') == 2
    assert 'href="/request/' + ident + '/"' in rendered_hero
    assert 'Request a Quotation' in rendered_hero and actions['label'] in rendered_hero
    assert ('class="p1-options-grid"' if ident in {'alterations', 'garment-care'} else 'class="service-comparison service-category-grid"') in page
    assert 'service-assessment' in page and 'service-requirements' in page
    assert 'service-quotation' in page and 'service-process' in page
    assert 'href="' + destination('payments') + '"' in page
    assert page.count('data-service-experience="' + ident + '"') == 1
    assert 'Everything you need to know before ordering.' in page
    assert ('data-service-card=' if ident in {'alterations', 'garment-care'} else 'class="related-service"') in page
    assert '/services/repair-and-care/' not in page
    main = re.search(r'<main\b[^>]*>(.*?)</main>', page, re.S)[1]
    assert len(re.findall(r'\b(?:35|25|60)%', main)) <= 3, 'Only source-backed optional Pricing may disclose approved surcharge rates'
    for key in ['policyMobileMeasurement', 'policyMobileConsultation', 'policyMobileAssistance', 'policyVIP', 'policyCharges', 'policyTransport']:
        if ident == 'mobile-fitting' and key in {'policyMobileMeasurement', 'policyMobileConsultation', 'policyMobileAssistance'}:
            assert public_texts(facts()['texts'])[key] in unescape(page), key + ' service-specific visit conditions must be direct'
        elif ident in {'alterations','garment-care'} and key in {'policyMobileMeasurement','policyMobileConsultation','policyMobileAssistance','policyVIP','policyCharges'}:
            assert unescape(page).count(public_texts(facts()['texts'])[key]) <= 1, key + ' optional source-backed On-site/Pricing must not duplicate rules'
        else:
            assert public_texts(facts()['texts'])[key] not in unescape(page), key + ' shared rules must not be repeated in full'
    for anchor, title, text in sections(ident):
        assert 'id="service-info-' + anchor + '"' in page
    if ident in {'alterations', 'garment-care'}:
        assert '70% advance' not in page and '30% before release or delivery' not in page
        assert parse_qs(urlsplit(whatsapp_url('combined')).query)['text'] == [actions['messages']['combined']]
        assert 'Combined Repair &amp; Care' in page
        assert '/request/' + ident + '/?combined=1' in page
        assert len(re.findall(r'class="service-option"', page)) == 0, 'old repeated bottom cards replaced by one prominent scoped panel'
        assert 'id="service-garment-receipt"' in page and 'id="service-handover"' in page
        assert 'id="service-faqs-' + ident + '"' in page
        assert public_texts(facts()['texts'])[facts()['services'][ident]['timingTextKey']] in unescape(page)
    if ident == 'alterations':
        for title in ['Suit Alterations', 'Shirt Alterations', 'Trouser Alterations', 'Jacket Alterations', 'Dress Alterations', 'Garment Resizing', 'Clothing Repairs']:
            assert '<h3>' + title + '</h3>' in page
    if ident == 'garment-care':
        for title in ['Suit Cleaning &amp; Care', 'Clothing Cleaning', 'Pressing &amp; Finishing', 'Special Garment Care']:
            assert '<h3>' + title + '</h3>' in page
        assert 'About dry cleaning' in page
        assert 'A dry-cleaning service is not confirmed by this guide.' in page
        assert json.loads((ROOT / '_data/care-information.json').read_text())['dryCleaningConfirmed'] is False
        assert 'An included initial standard cleaning is not charged twice.' in page

for ident in ['alterations', 'garment-care']:
    card = combined_card(ident)
    assert 'no automatic combined-service discount' in card
    assert 'Each service is assessed separately' in card and 'itemized quotation' in card
    assert 'Additional paid work needs your approval' in card
    assert 'not charged twice' in card
    assert '/request/' + ident + '/?combined=1' in card
    assert unescape(whatsapp_url('combined')) in unescape(card)
try:
    combined_card('vip')
    raise AssertionError('Combined option must retain an Alterations/Care origin')
except ValueError:
    pass
assert parse_qs(urlsplit(whatsapp_url('combined')).query)['text'] == [
    'Hello Mr Sewing Fashion, I need both garment repairs and professional cleaning.']
facts = json.loads((ROOT / '_data/customer-policy-facts.json').read_text())
assert '35,000 RWF' in facts['texts']['policyMobileConsultation']
assert '10,000 RWF' in facts['texts']['policyMobileMeasurement']
assert '50,000 RWF' in facts['texts']['policyMobileAssistance']
# The existing Mobile build destination now delegates to the one independently
# bookable On-site renderer; the old service-landings helper is historical.
from phase_two_pages import render_onsite
from universal_quotation import configuration as universal_configuration
onsite = render_onsite()
assert onsite.count('<h1>On-site Service</h1>') == 1
assert 'data-service-experience="mobile-fitting"' in onsite
assert 'data-quotation-open="onsite"' in onsite
assert 'service-info-mobile' in onsite
assert len(universal_configuration()['onsite']['activities']) == 7
assert '100% of the agreed appointment fee' in onsite
assert 'payment claim or screenshot does not establish eligibility' in onsite
assert 'remain under review and are not automatically applied' in onsite
assert 'payment is not active' in onsite
assert 'not treated as zero' in onsite
assert not re.search(r'(?<![\d,])(?:35,000|50,000)(?![\d,])|Independent Tailoring Assistance|up to five people and three hours', onsite)
assert_approved_onsite_tariffs_only(unittest.TestCase(), onsite)
assert '25,000 RWF' not in facts['texts']['policyMobileConsultation']
print('PASS scoped service landings: preserved forms/media/Combined rules; independent shared On-site package with seven activities, twelve approved base fees and pending payment/eligibility/tax safeguards; garment tariff hold retained')
