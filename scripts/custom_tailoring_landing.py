"""S01 editorial projection; business rules, media and form contracts stay shared.

Custom clothing owns this page. Suits information belongs to the independent
I01 hub; old heading anchors remain compatible with shared links.
"""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def content_data(root=ROOT):
    data = json.loads((Path(root) / '_data/custom-tailoring-content.json').read_text())
    if data.get('schemaVersion') != 1 or data.get('pageId') != 'S01':
        raise ValueError('Unsupported Custom Tailoring content')
    return data


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Custom Tailoring copy must be non-empty text')
    return escape(value, quote=True)


def page_link(url, label, css='home-text-link'):
    # Editorial data cannot introduce an external host, script or private URL.
    if not isinstance(url, str) or not url.startswith('/') or url.startswith('//') or '\\' in url or any(ord(c) < 32 for c in url):
        raise ValueError('Custom Tailoring destinations must be local routes')
    return '<a class="' + text(css) + '" href="' + text(url) + '">' + text(label) + '</a>'


def paragraph(value):
    return '<p>' + text(value) + '</p>'


def section(ident, record, body):
    aliases = {
        'fabric-and-fitting': ['tailoring-hub-fabric-title'],
        'tailoring-process': ['tailoring-hub-intro'],
        'tailoring-conditions': ['tailoring-hub-essentials-title'],
        'tailoring-guidance': ['tailoring-hub-faq-title'],
        'tailoring-enquiry': ['tailoring-hub-final-title', 'tailoring-hub-additional'],
    }
    anchors = ''.join('<span class="s01-legacy-anchor" id="' + old + '" aria-hidden="true"></span>' for old in aliases.get(ident, []))
    return '<section class="release-section s01-section" aria-labelledby="' + ident + '">' + anchors + '<h2 id="' + ident + '">' + text(record['title']) + '</h2>' + (paragraph(record['description']) if record.get('description') else '') + body + '</section>'


def actions():
    return __import__('service_homepages').actions('custom-tailoring')


def render(service, hero):
    from customer_policies import facts
    from public_content import public_texts
    from service_options import related_cards
    from service_homepages import hero as service_hero, faq_section
    from service_information import destination, service_layout, tailoring_payment_notice

    data = content_data()
    policy = facts()
    texts = public_texts(policy['texts'])
    cover = service_hero('custom-tailoring', data['hero'])

    scope = '<div class="s01-columns">' + ''.join('<article><h3>' + text(item['title']) + '</h3>' + paragraph(item['description']) + '</article>' for item in data['scope']['items']) + '</div>'
    combinations = data['combinations']
    combinations_body = '<ul class="s01-combinations">' + ''.join(
        '<li data-tailoring-combination="' + text(item['id']) + '"><strong>' + text(item['fabric'])
        + '</strong><span>' + text(item['design']) + '</span></li>' for item in combinations['items']) + '</ul>'
    combinations_body += '<p>' + page_link('/collections/', 'Browse Designs') + '</p>'
    prep = data['preparation']
    preparation = '<div class="s01-columns"><article><h3>' + text(prep['fabricTitle']) + '</h3>' + paragraph(prep['fabricDescription']) + page_link('/guides/fabrics/', 'Explore the Fabric Guide') + '</article><article><h3>' + text(prep['measurementsTitle']) + '</h3>' + paragraph(prep['measurementsDescription']) + page_link('/measurements/', 'Read the Measurements Guide') + '</article></div><details class="s01-detail"><summary>' + text(prep['ownFabricSummary']) + '</summary>' + paragraph(texts[prep['ownFabricPolicyKey']]) + '</details>'
    process = '<ol class="s01-steps">' + ''.join('<li><span aria-hidden="true">' + f'{i:02}' + '</span><div><h3>' + text(step['title']) + '</h3>' + paragraph(step['description']) + '</div></li>' for i, step in enumerate(data['process']['steps'], 1)) + '</ol>'

    tailoring = policy['services']['custom-tailoring']
    facts_rows = [
        ('Standard tailoring estimate', tailoring['standardTurnaround'], 'Actual timing depends on the assessed garment and accepted order.'),
        ('Express tailoring estimate', tailoring['expressTurnaround'], 'Feasibility, capacity and the agreed surcharge apply.')
    ]
    conditions = '<div class="tailoring-hub-fact-grid">' + ''.join('<article class="tailoring-hub-fact"><h3>' + text(title) + '</h3><strong>' + text(value) + '</strong>' + paragraph(description) + '</article>' for title, value, description in facts_rows) + '</div>'
    conditions += paragraph(texts['policyProductionStart'])
    conditions += tailoring_payment_notice(policy)
    # Keep established section links useful while full shared rules have one home.
    targets = {'service-info-timing':'standard', 'payment-arrangements':'payments',
               'service-info-charges':'after-hours', 'service-info-international':'payments',
               'service-info-exception':'payments', 'service-info-transport':'delivery'}
    conditions += '<div class="s01-conditions">' + ''.join('<div id="' + text(item['id']) + '">' + page_link(destination(targets[item['id']]), item['title']) + '</div>' for item in data['conditions']['details']) + '</div>'
    conditions += paragraph('Full payment must be verified before garment release. Read the shared service information and applicable Terms before confirming your order.')
    conditions += page_link('/customer-information/', 'Read Service Information & Options')

    related = related_cards(data['related'], 'Related Services', 'tailoring-hub-categories')
    support = '<ul class="s01-guidance-links">' + ''.join('<li>' + page_link(item['href'], item['label']) + '</li>' for item in data['support']['links']) + '</ul>'
    final = '<div class="service-hero-actions">' + actions() + '</div><p class="s01-related">Need work on an existing garment? ' + page_link('/services/alterations/', 'Alterations & Repairs') + ' · ' + page_link('/services/garment-care/', 'Garment Care') + '</p>'
    body = '<div class="s01-content">' + section('custom-clothing', data['scope'], scope)
    body += section('tailoring-fabric-design-options', combinations, combinations_body)
    body += section('fabric-and-fitting', prep, preparation)
    body += section('tailoring-pricing', data['pricing'], page_link('/services/custom-tailoring/special-order/', 'Request a Quotation', 'home-button home-button-gold'))
    body += section('tailoring-process', data['process'], process) + section('tailoring-conditions', data['conditions'], conditions)
    body += '<span class="s01-legacy-anchor" id="service-options-custom-tailoring" aria-hidden="true"></span>'
    body += related + section('tailoring-guidance', data['support'], support)
    body += faq_section(data['faqIds'], 'Custom Tailoring FAQs', 'custom-tailoring-faqs') + section('tailoring-enquiry', data['final'], final) + '</div>'
    return cover + service_layout('custom-tailoring', body)
