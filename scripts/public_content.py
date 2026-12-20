"""Approved quotation-first service presentation; internal facts stay unchanged.

Fixed service tariffs are not a second editable price source. This small adapter
projects the approved source text for public information; quotation calculators,
Shop records and agreed customer prices do not call this adapter.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def policy():
    value = json.loads((ROOT / '_data/public-content-policy.json').read_text())
    assert value['approvalStatus'] == 'APPROVED FOR STAGING ONLY'
    assert value['paymentObligationsVisible'] and value['benefitEligibilityVisible']
    assert value['shopProductPricesVisible'] and value['existingIndividualQuotationsUnaffected']
    return value


def public_texts(source):
    result = dict(source)
    if policy()['servicePricesVisible']:
        return current_onsite_texts(result)
    for key in ['policyMobileMeasurement', 'policyMobileConsultation', 'policyMobileAssistance']:
        result[key] = re.sub(r':\s*[\d,]+\s+RWF\b', ' is individually quoted', source[key])
    result['policyTransport'] = re.sub(
        r'have a [\d,]+\s+RWF total collection-and-return charge',
        'have a separately quoted collection-and-return charge', source['policyTransport'])
    result['policyCustomDelivery'] = re.sub(
        r'For eligible Custom Tailoring orders delivered elsewhere in Rwanda,.*?RWF\.',
        'For eligible Custom Tailoring orders delivered elsewhere in Rwanda, delivery is individually quoted.',
        source['policyCustomDelivery'])
    result['policyOutsideKigaliDelivery'] = (
        'Delivery elsewhere in Rwanda for eligible Custom Tailoring orders is individually quoted. '
        + ' '.join(sentence for sentence in re.split(r'(?<=[.!?])\s+', source['policyOutsideKigaliDelivery'])
                   if 'RWF' not in sentence))
    result['policyChargeExample'] = 'Your quotation identifies applicable charges separately for your agreement.'
    for key in ['policyMobileMeasurement', 'policyMobileConsultation', 'policyMobileAssistance',
                'policyTransport', 'policyCustomDelivery', 'policyOutsideKigaliDelivery', 'policyChargeExample']:
        assert not re.search(r'\b[\d,]+\s*RWF\b', result[key]), 'Review public price projection: ' + key
    for key, label in [('policyMensStarting', 'Men’s'), ('policyWomensStarting', 'Women’s')]:
        result[key] = label + ' ordinary suits are individually quoted after review of the fabric, design and order requirements.'
    result['policySuitPrices'] = ('Ordinary suits are quoted by the applicable Tier / Quality and confirmed garment requirements. '
        'Men’s tuxedos retain their separate package conditions and quotation. These are complete garments, not fabric-only purchases.')
    return current_onsite_texts(result)


def current_onsite_texts(source):
    """Latest scoped On-site authority; historical/effective legal bytes stay.

    The approved independent package supersedes the three former public visit
    products. Pending order-linked eligibility never becomes a free entitlement
    or an activated transport tariff through this presentation adapter.
    """
    from universal_quotation import configuration
    info = configuration()['onsite']
    result = dict(source)
    result['policyMobileMeasurement'] = (
        'On-site assistance related to a Custom Tailoring order requires staff verification of the related order, '
        'payment, agreed scope and appointment. Complimentary eligibility and any additional charges require confirmation; '
        'a customer declaration alone does not qualify an appointment.')
    result['policyMobileConsultation'] = (
        'Independent On-site Service reserves one complete professional appointment package. All ' + str(len(info['activities'])) + ' included activities '
        'share the agreed region-and-duration fee; no separate task or personnel surcharge applies. '
        'See On-site Service for the approved base rate card. Availability, workload, tax treatment and the final payable amount require confirmation.')
    result['policyMobileAssistance'] = (
        'Standard independent On-site appointments reserve ' + str(min(info['durations'])) + ' to ' + str(max(info['durations'])) + ' hours within ' + info['startTime'] + '–' + info['endTime'] + ' ' + info['timezone'] + ' time, '
        'excluding travel. The team assesses participants and workload before confirmation. '
        'Additional hours, visits, garment work and other services require separate agreement; '
        'order-linked arrangements are assessed under their applicable service conditions.')
    return result
