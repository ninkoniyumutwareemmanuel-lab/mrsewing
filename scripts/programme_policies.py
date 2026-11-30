"""Read-only programme wording from existing dated customer-policy facts.

This formats information for human review. It applies no discount, approves no
participation and issues no commission. Unsupported eligibility changes fail
instead of silently retaining wording from a different approved rule.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rules(source=None):
    if source is None:
        source = json.loads((ROOT / '_data/customer-policy-facts.json').read_text())
    value = source['programmes']
    required = {
        'scope': 'qualifying suits only',
        'customerDiscountCombination': 'single highest eligible discount; no stacking',
        'referralCommissionSeparate': True,
        'humanReviewRequired': True,
    }
    for key, expected in required.items():
        actual = value.get(key)
        if actual != expected or type(actual) is not type(expected):
            raise ValueError('Unsupported programme eligibility: ' + key)
    conditions = {
        'loyalty': {'multipleSuitsInFirstOrderAreSeparatePurchases': False,
                    'purchaseHistoryVerifiedByTeam': True},
        'referral': {'newCustomerOnly': True, 'firstQualifyingOrderOnly': True,
                     'nonCustomerReferrersEligible': True,
                     'attributionBeforeFirstDeposit': True, 'oneReferrerOnly': True,
                     'selfReferralsEligible': False,
                     'commissionRequiresCompletedOrder': True,
                     'commissionRequiresFullPayment': True,
                     'commissionRequiresHandover': True,
                     'repeatCommission': False, 'payoutDeadlineDays': None},
        'group': {'qualifyingOrdersPlacedTogether': True,
                  'requestConditionsConfirmedByTeam': True},
    }
    for group, checks in conditions.items():
        for key, expected in checks.items():
            actual = value[group].get(key)
            if actual != expected or type(actual) is not type(expected):
                raise ValueError('Unsupported programme eligibility: ' + group + '.' + key)
    for group, key in [('loyalty', 'discountPercent'), ('referral', 'customerDiscountPercent'),
                       ('referral', 'commissionPerQualifyingSuitRwf'), ('group', 'discountPercent'),
                       ('loyalty', 'minimumSeparatePurchases'), ('group', 'minimumCustomers')]:
        amount = value[group][key]
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError('Programme values must be positive whole numbers: ' + group + '.' + key)
        if 'Percent' in key and amount > 100:
            raise ValueError('Programme percentage exceeds 100: ' + group + '.' + key)
    return value


def wording(source=None):
    value = rules(source)
    loyalty, referral, group = (value[key] for key in ['loyalty', 'referral', 'group'])
    ordinals = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth'}
    cardinals = {1: 'one', 2: 'two', 3: 'three', 4: 'four'}
    try:
        purchase = ordinals[loyalty['minimumSeparatePurchases']]
        people = cardinals[group['minimumCustomers']]
    except KeyError as exc:
        raise ValueError('Programme threshold needs reviewed customer wording') from exc
    result = {
        'programmeLoyaltyPercent': str(loyalty['discountPercent']),
        'programmeLoyaltyPurchaseOrdinal': purchase,
        'programmeLoyaltyPurchaseOrdinalCapitalized': purchase.capitalize(),
        'programmeReferralCustomerPercent': str(referral['customerDiscountPercent']),
        'programmeReferralCommissionRwf': format(referral['commissionPerQualifyingSuitRwf'], ','),
        'programmeReferralOrderOrdinal': 'first',
    }
    result.update({
        'policyProgrammeLoyalty': 'A ' + result['programmeLoyaltyPercent'] + '% discount begins with the ' + purchase + ' separate qualifying suit purchase.',
        'policyProgrammeReferralCustomer': 'An eligible new referred customer receives ' + result['programmeReferralCustomerPercent'] + '% off qualifying suits in their first qualifying order. Referral attribution and edge-case procedures are not fully published; confirm participation and eligibility with the team before relying on a benefit.',
        'policyProgrammeReferrerCommission': 'The approved rate is ' + result['programmeReferralCommissionRwf'] + ' RWF per qualifying suit in the referred customer’s first qualifying order, subject to the approved commission conditions. Attribution, verification and payment procedures require confirmation; this page does not promise automatic eligibility or a payout date.',
        'policyProgrammeGroup': 'Group: ' + str(group['discountPercent']) + '% for qualifying suit orders placed together by at least ' + people + ' customers, subject to the documented request conditions. Ask the team to confirm those request conditions before ordering.',
        'policyProgrammeDiscountCombination': 'Customer discounts do not stack on the same suit. Use the single highest eligible customer discount. Referral commission is separate from the customer’s discount.',
    })
    return result


def expand(text, source=None):
    for key, value in wording(source).items():
        text = text.replace('{{' + key + '}}', value)
    if '{{programme' in text:
        raise ValueError('Unresolved programme wording token')
    return text
