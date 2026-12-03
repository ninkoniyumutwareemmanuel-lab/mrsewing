"""One quotation-price presentation over existing commercial authorities.

Editorial row labels do not constitute a tariff database. R51 still withholds
public service schedules; a newer component request is not permission to infer
category starting prices or republish older internal tariff schedules.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pricing_model(service):
    data = json.loads((ROOT / '_data/service-pricing.json').read_text())
    if data.get('schemaVersion') != 1 or service not in data['services']:
        raise ValueError('Unknown approved pricing presentation')
    from public_content import policy, public_texts
    from customer_policies import facts
    from fabric_classifications import public_summary
    visibility, approved = policy(), facts()
    if service not in approved['services']:
        raise ValueError('Pricing requires an existing approved service')
    config = data['services'][service]
    ids = [row['id'] for row in config['rows']]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError('Pricing rows must have unique identities')
    # Current category-level source amounts are null; tier schedules cannot be
    # relabelled as universal starting prices. An explicit future source migration
    # is needed before this projection can expose numeric category tariffs.
    rows = [{'id': row['id'], 'label': row['label'],
             'display': 'Request a Quotation', 'status': 'quotation-required',
             'source': 'Existing approved service quotation requirements'}
            for row in config['rows']]
    notes = ['Your quotation reflects the garment, requested work, complexity and confirmed requirements.']
    if service == 'custom-tailoring':
        notes.extend([public_summary('pricing'),
                      'Customer-supplied fabric is assessed for suitability, quantity and condition before a quotation is confirmed.'])
    elif service in {'alterations', 'garment-care'}:
        notes.append('The garment and requested alterations or care are assessed before the final quotation. Combined services are assessed and priced individually.')
    else:
        notes.append('Location, service scope, eligibility and appointment arrangements require individual confirmation.')
    notes.append('Standard, Express, On-site Service and any applicable additional charges are confirmed in your quotation; a request is not a confirmed booking or order.')
    if service in {'custom-tailoring', 'alterations', 'garment-care'} and visibility['serviceSurchargeRatesVisible']:
        notes.append(public_texts(approved['texts'])['policyCharges'])
    return {'heading': 'Pricing', 'supportingText': 'Explore our prices and quotation options.',
            'rows': rows, 'notes': notes, 'quotationRoute': config['quotationRoute'],
            'numericServiceSchedulesVisible': visibility['servicePricesVisible']}
