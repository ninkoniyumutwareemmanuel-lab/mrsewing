"""Shared, service-aware Alterations and Garment Care request fields.

The existing request form owns consent, review and submission. These fields do
not activate uploads, select extra work, calculate a quotation or take payment.
"""
from html import escape


GARMENTS = {'suit': 'Suit', 'shirt': 'Shirt', 'trousers': 'Trousers',
            'jacket': 'Jacket', 'dress': 'Dress', 'other': 'Other garment'}


def _input(id_, label, name, type_='text', required=False, extra=''):
    return (f'<div><label for="{id_}">{label} '
            f'<small>({"required" if required else "optional"})</small></label>'
            f'<input id="{id_}" name="{name}" type="{type_}"'
            f'{" required" if required else ""} {extra}></div>')


def _item(service, prefix='serviceItem1'):
    care = service == 'garment-care'
    def control(key, label, element, required=False):
        id_ = prefix + key.title()
        return (f'<div><label for="{id_}">{label} '
                f'<small>({"required" if required else "optional"})</small></label>'
                + element.replace('@ID@', id_).replace('@FIELD@', key) + '</div>')
    body = '<fieldset data-service-item><legend>Garment group 1</legend><div class="request-fields">'
    body += control('garment', 'Garment type', '<select id="@ID@" data-service-field="@FIELD@" required><option value="">Choose a garment</option>' + ''.join(f'<option value="{k}">{escape(v)}</option>' for k, v in GARMENTS.items()) + '</select>', True)
    body += control('quantity', 'Number of these garments', '<input id="@ID@" data-service-field="@FIELD@" type="number" value="1" min="1" max="9999" step="1" required>', True)
    body += '<div data-service-other hidden>' + control('other', 'Describe the other garment', '<input id="@ID@" data-service-field="@FIELD@" maxlength="160" disabled>', True) + '</div>'
    if not care:
        body += control('work', 'Adjustments or repairs needed', '<textarea id="@ID@" data-service-field="@FIELD@" rows="3" maxlength="1000" required></textarea>', True)
    body += control('condition', 'Current condition and concerns', '<textarea id="@ID@" data-service-field="@FIELD@" rows="3" maxlength="1000" required></textarea>', True)
    body += '<fieldset data-service-care><legend>' + ('Requested care' if care else 'Optional cleaning or pressing assessment') + '</legend><p class="request-note">' + ('Choose at least one care request. Treatment and suitability require assessment.' if care else 'Select only the extra care you want assessed. Nothing is added automatically.') + '</p>'
    for key, label in [('cleaning', 'Cleaning assessment'), ('pressing', 'Pressing / finishing assessment')] + ([('assessment', 'Special garment care / suitability assessment')] if care else []):
        body += f'<label class="request-check"><input id="{prefix}Care{key.title()}" data-service-care-choice="{key}" type="checkbox"><span>{label}</span></label>'
    body += '</fieldset>'
    if care:
        body += control('repairs', 'Optional alterations or repairs to assess with this care request', '<textarea id="@ID@" data-service-field="@FIELD@" rows="3" maxlength="1000"></textarea>')
    body += '<div data-service-fitting' + (' hidden' if care else '') + '>' + control('fitting', 'Fitting or professional assessment preference', '<select id="@ID@" data-service-field="@FIELD@"' + (' disabled' if care else ' required') + '><option value="assessment">Ask the team what is needed</option><option value="workshop">I can visit Mr Sewing for assessment / fitting</option><option value="on-site">Request an On-Site assessment / fitting</option><option value="none">No fitting requested at this stage</option></select>', not care) + '</div>'
    return body + '</div><button type="button" class="home-button" data-remove-service-item hidden>Remove this garment group</button></fieldset>'


def render_fields(service):
    if service not in ('alterations', 'garment-care'):
        raise ValueError('Unsupported service request fields')
    care = service == 'garment-care'
    item = _item(service)
    body = (f'<section id="serviceRequestFields" data-service-request="{service}" aria-labelledby="service-garments-title">'
            '<h2 id="service-garments-title">Your Garments</h2>'
            '<p class="request-note">Use one group for garments with the same requirements. Add a separate group when the garment, condition or requested work differs. Inspection determines suitability and the itemized quotation.</p>'
            '<p id="combinedRequestNote" class="request-note" hidden>Combined Repair &amp; Care uses one coordinated request. Choose the care and repair work you want assessed below. No extra service, discount or duplicate applicable round-trip charge is added automatically.</p>'
            '<div id="serviceRequestItems">' + item + '</div><template id="serviceRequestItemTemplate">' + item + '</template>'
            '<button type="button" id="addServiceItem" class="home-button">Add Another Garment Group</button>'
            '<p id="serviceQuantitySummary" class="request-note" aria-live="polite"></p>'
            '<input id="requestQuantity" name="Quantity" type="hidden" value="1">'
            '<fieldset><legend>Collection or Handover</legend><div class="request-fields">'
            '<div><label for="requestHandover">Preferred arrangement (required)</label><select id="requestHandover" required><option value="discuss">Discuss the arrangements with me</option><option value="drop-off">I will drop off and collect</option><option value="collection-return">Request collection and return assessment</option></select></div>'
            '<div id="requestHandoverAddressField" hidden><label for="requestHandoverAddress">Collection and return address (required)</label><textarea id="requestHandoverAddress" maxlength="500" rows="3" disabled></textarea></div></div>'
            '<p class="request-note">Collection and return, professional visits and customer drop-off have different conditions. The team confirms location eligibility, arrangements and applicable charges. A combined order is not charged the same eligible round trip twice. <a href="/customer-information/#delivery">Collection and delivery information</a> · <a href="/customer-information/#on-site">On-Site Services</a></p></fieldset>'
            '<fieldset><legend>Preferred Timing</legend>'
            + _input('requestDate', 'Preferred completion date', 'Preferred Date', 'date')
            + '<p class="request-note">Inspection, operating hours, fittings and capacity determine the agreed completion date. Your preference does not confirm a deadline. Standard and Express requests can be submitted on this website or prepared for WhatsApp. Availability, final pricing and completion require staff confirmation before acceptance or payment. <a href="/customer-information/#standard">Standard service</a> · <a href="/customer-information/#express">Express service</a></p></fieldset>'
            '<fieldset><legend>Your Information</legend><div class="request-fields">'
            + _input('requestName', 'Full name', 'Full Name', required=True, extra='autocomplete="name" maxlength="160"')
            + _input('requestPhone', 'Phone / WhatsApp', 'Phone Number', 'tel', True, 'autocomplete="tel" inputmode="tel" maxlength="40"')
            + _input('requestEmail', 'Email address', 'Email Address', 'email', extra='autocomplete="email" maxlength="254"')
            + _input('requestLocation', 'Country and city / location', 'Location', required=True, extra='maxlength="160" autocomplete="address-level2"')
            + '</div><div><label for="requestMessage">Additional information <small>(optional)</small></label><textarea id="requestMessage" name="Customer Message" rows="3" maxlength="4000"></textarea></div></fieldset>'
            '<p class="request-note">Reference photographs are not uploaded by this form. The team may ask for more information after assessment. <a href="/customer-information/#payments">Payment conditions</a> apply only after the quotation and relevant arrangements are agreed.</p></section>')
    return body
