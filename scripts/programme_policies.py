"""Read-only programme wording from existing dated customer-policy facts.

This formats information for human review. It applies no discount, approves no
participation and issues no commission. Unsupported eligibility changes fail
instead of silently retaining wording from a different approved rule.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def historical_rules(source=None):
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


def rules(source=None):
    from commercial_policy import model
    raw=source or json.loads((ROOT/'_data/customer-policy-facts.json').read_text())
    import copy
    result=copy.deepcopy(raw['programmes']);c=model()
    result['loyalty']['discountPercent']=c['discounts']['returning']['percent']
    result['referral'].update(customerDiscountPercent=None,commissionPerQualifyingSuitRwf=c['referral']['suitRwf'],commissionPerQualifyingShirtRwf=c['referral']['shirtRwf'])
    result['group'].update(discountPercent=c['discounts']['completeSuits']['percent'],minimumCustomers=None,minimumCompleteSuits=c['discounts']['completeSuits']['minimum'])
    result['implementationScope']='Human-verified eligibility only; no automatic separate-piece/combination scope or payment'
    return result

def wording(source=None):
    from commercial_policy import model,texts
    c=model();result=texts();result.update({'programmeLoyaltyPercent':str(c['discounts']['returning']['percent']),'programmeLoyaltyPurchaseOrdinal':'second','programmeLoyaltyPurchaseOrdinalCapitalized':'Second','programmeReferralCustomerPercent':'Individually assessed','programmeReferralCommissionRwf':format(c['referral']['suitRwf'],','),'programmeReferralShirtCommissionRwf':format(c['referral']['shirtRwf'],','),'programmeReferralOrderOrdinal':'first'})
    return result

def expand(text, source=None):
    for key, value in wording(source).items():
        text = text.replace('{{' + key + '}}', value)
    if '{{programme' in text:
        raise ValueError('Unresolved programme wording token')
    return text
