"""Public quotation-rule projection over existing approved policy facts.

No editable tariffs live here. Browser guidance and server reconstruction consume
the same generated projection; accepted customer quotations are not rewritten.
"""
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def data(facts=None):
    source = facts if facts is not None else json.loads((ROOT / '_data/customer-policy-facts.json').read_text())
    result = {
        'version': 1,
        'mobile': {key: source['mobile'][key] for key in ('confirmedOrderMeasurementVisitRwf', 'consultationAndFittingRwf')},
        'delivery': {key: source['customTailoringDelivery'][key] for key in ('initialEligibleKigaliSuitDeliveryIncluded', 'outsideKigaliRwandaPerGarmentRwf')},
        'deadline': {key: source['ordinarySuitDeadlineScreening'][key] for key in ('planningAllowanceHours', 'standardMinimumPlanningDays')},
        'quotationTargets': {key: source['customTailoringQuotationTargets'][key] for key in ('expressHours', 'standardMinimumHours', 'standardMaximumHours')},
        'serviceTransport': {'kigaliCollectionReturnRwf': source['transport']['eligibleKigaliRoundTripRwf']},
    }
    for group, values in result.items():
        if not isinstance(values, dict):
            continue
        for key, value in values.items():
            if key == 'initialEligibleKigaliSuitDeliveryIncluded':
                if not isinstance(value, bool):
                    raise ValueError('Suit delivery inclusion must be explicitly boolean')
            elif not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError('Approved quotation rules need nonnegative whole values: ' + group + '.' + key)
    return result


def script():
    return '<script id="quotationPolicyFacts" type="application/json">' + json.dumps(data(), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') + '</script>'


def outputs():
    return {ROOT / 'functions/_lib/quotation-commercial-data.js':
            '// Generated from _data/customer-policy-facts.json; never edit approved values here.\nexport const commercial=' +
            json.dumps(data(), ensure_ascii=False, separators=(',', ':')) + ';\n'}
