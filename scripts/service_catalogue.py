"""Illustrated service discovery over the existing quotation configuration.

Artwork is an original explanatory illustration, never evidence of completed
customer work or confirmed equipment. Selections open the same configurator;
there is no second service, pricing, order or payment engine.
"""
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

ALTERATION_COPY = {
    'shortening': ('Discuss the length of trousers, sleeves or another suitable garment.', 'hem'),
    'resizing': ('Explain the fit adjustment you need around the waist, body or sleeves.', 'fit'),
    'restyling': ('Discuss a new silhouette or a change to an existing garment.', 'jacket'),
    'seams': ('Request assessment of opened seams or damaged stitching.', 'seam'),
    'repairs': ('Show the damaged area so the team can assess a suitable repair.', 'patch'),
    'zip': ('Discuss a defective zip, its condition and replacement options.', 'zip'),
}
CARE_COPY = (
    ('washing', 'Washing & Cleaning', 'Discuss a suitable cleaning arrangement for the garment and its condition.', 'cleaning', 'wash', True),
    ('dry-cleaning', 'Dry Cleaning', 'Ask whether this specialist process is available and suitable for your garment.', 'assessment', 'jacket', True),
    ('pressing', 'Ironing & Pressing', 'Request assessment of the pressing or finishing your garment requires.', 'pressing', 'press', False),
    ('stain', 'Stain Assessment', 'Describe the mark and fabric so the team can discuss suitable treatment.', 'assessment', 'stain', True),
    ('special-fabric', 'Special Fabric Care', 'Discuss the material, care label and any special handling requirements.', 'assessment', 'fabric', False),
    ('combined', 'Care & Alteration Assessment', 'Ask for care and repair requirements to be assessed together.', 'assessment', 'seam', False),
)


def _config():
    return json.loads((ROOT / '_data/universal-service-configuration.json').read_text())


def _starting_price(service, code):
    """Only an explicit approved display row may become a public starting price."""
    from public_content import policy
    if not policy()['servicePricesVisible']:
        return None
    found = [row for row in _config()['rules'].get('prices', [])
             if row.get('kind') == service and row.get('serviceCode') == code
             and row.get('displayInServiceCatalogue') is True
             and row.get('approvalStatus') == 'approved'
             and str(row.get('approvalReference', '')).strip()
             and row.get('currency') == 'RWF'
             and type(row.get('startingPrice')) is int and row['startingPrice'] > 0]
    return found[0]['startingPrice'] if len(found) == 1 else None


def _photo(service, key, title):
    path = '/assets/service-illustrations/' + service + '-' + key + '.svg'
    return ('<img src="' + path + '" width="640" height="440" loading="lazy" decoding="async"'
            ' alt="Illustration explaining ' + escape(title.lower(), quote=True) + '">')


def service_catalogue(service):
    if service not in {'alterations', 'garment-care'}:
        raise ValueError('Illustrated catalogue belongs to an existing garment service')
    config = _config()
    if service == 'alterations':
        rows = [(row['id'], row['name'], *ALTERATION_COPY[row['id']])
                for row in config['alterationOptions'] if row['id'] in ALTERATION_COPY]
        rows = [(code, title, desc, code, art, False) for code, title, desc, art in rows]
        title, intro = 'Choose Your Alteration or Repair', 'Select the work you want to discuss. You can request several adjustments for the same garment.'
    else:
        rows = CARE_COPY
        title, intro = 'Explore Garment Care', 'Choose a care requirement to discuss. The team confirms the treatment, availability and quotation after assessing your garment.'
    cards = []
    for key, label, description, code, art, review in rows:
        price = _starting_price(service, code)
        price_label = 'From ' + format(price, ',') + ' RWF' if price is not None else 'Request a Quotation'
        preset = 'data-quotation-work' if service == 'alterations' else 'data-quotation-care'
        note = (' data-quotation-assessment-note="' + escape('Please assess ' + label.lower() + ' availability and suitability for my garment.', quote=True) + '"') if review else ''
        cards.append('<article class="mr-service-choice" data-service-option="' + key + '">'
                     + _photo(service, key, label) + '<div><h3>' + escape(label) + '</h3><p>' + escape(description) + '</p>'
                     + ('<span class="mr-service-assessment">Availability and suitability require assessment</span>' if review else '')
                     + '<p class="mr-service-starting-price">' + price_label + '</p>'
                     + '<button type="button" class="home-button home-button-outline" data-quotation-open="' + service + '" '
                     + preset + '="' + code + '"' + note + '>Choose ' + escape(label) + '</button></div></article>')
    return ('<section id="service-enquiry" class="mr-service-catalogue" data-service-catalogue="' + service + '" aria-labelledby="service-catalogue-title">'
            '<h2 id="service-catalogue-title">' + title + '</h2><p>' + intro + '</p><div class="mr-service-choice-grid">'
            + ''.join(cards) + '</div><p class="service-small">Explanatory illustrations. A selection requests assessment; it does not authorize work, confirm a treatment or add a payment.</p></section>')


def onsite_activity_grid():
    descriptions = (
        'Take the measurements agreed for your garment requirements.',
        'Collect or review the agreed fabric samples.',
        'Discuss material, colour and suitability for your intended garment.',
        'Review your design references and garment requirements.',
        'Assess fit and discuss the work your garment may need.',
        'Discuss group garment requirements and measurement planning.',
        'Review the scope and preparation needed for a garment order.',
    )
    activities = _config()['onsite']['activities']
    cards = ''.join('<li><span class="mr-activity-number" aria-hidden="true">' + str(index + 1).zfill(2)
                    + '</span><h3>' + escape(row['name']) + '</h3><p>' + descriptions[index] + '</p></li>'
                    for index, row in enumerate(activities))
    return ('<section class="mr-onsite-package" data-onsite-package aria-labelledby="onsite-package-title">'
            '<p class="home-eyebrow">One complete appointment</p><h2 id="onsite-package-title">Seven Included Activities</h2>'
            '<p>Use the activities relevant to your requirements within the agreed reserved time. There is no separate activity or personnel charge.</p>'
            '<ol class="mr-onsite-activity-grid">' + cards + '</ol>'
            '<p>The team confirms the feasible scope, participants and workload. Garment production, actual repairs, cleaning, extra hours and further visits are separate agreed work.</p>'
            '<button type="button" class="home-button home-button-outline" data-quotation-open="onsite">Prepare My On-site Request</button></section>')


def styletext():
    return '''
.mr-service-catalogue,.mr-onsite-package{margin:45px 0 65px}.mr-service-catalogue>h2,.mr-onsite-package>h2{font:500 clamp(26px,3vw,38px)/1.25 Georgia,serif;color:#ead4a5}.mr-service-catalogue>p,.mr-onsite-package>p{max-width:780px;line-height:1.8;color:#ded7ca}.mr-service-choice-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin:28px 0}.mr-service-choice{min-width:0;border:1px solid #51452f;border-radius:5px;overflow:hidden;background:#141310}.mr-service-choice>img{display:block;width:100%;height:auto;aspect-ratio:16/11;object-fit:contain;background:#191816}.mr-service-choice>div{padding:20px}.mr-service-choice h3{font:500 23px/1.3 Georgia,serif;color:#f0d8a4;margin:0 0 12px}.mr-service-choice p{line-height:1.7;color:#ded7ca;font-size:14px}.mr-service-choice .home-button{min-height:46px;width:100%;box-sizing:border-box;white-space:normal}.mr-service-assessment{font-size:12px;line-height:1.5;color:#d6c39e}.mr-service-starting-price{font-weight:600;color:#efd8a5!important}.mr-onsite-activity-grid{list-style:none;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 30px}.mr-onsite-activity-grid>li{padding:24px 0;border-top:1px solid #6b5834;min-width:0}.mr-activity-number{color:#e8c270;font-size:13px;letter-spacing:.12em}.mr-onsite-activity-grid h3{font:500 23px/1.35 Georgia,serif;color:#ead4a5}.mr-onsite-activity-grid p{font-size:14px;line-height:1.75;color:#ded7ca}@media(max-width:1000px){.mr-service-choice-grid,.mr-onsite-activity-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.mr-service-choice-grid,.mr-onsite-activity-grid{grid-template-columns:1fr}.mr-service-choice{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.25fr)}.mr-service-choice>img{height:100%;min-height:235px;aspect-ratio:auto}.mr-service-choice>div{padding:16px}.mr-service-choice h3{font-size:21px}.mr-service-choice .home-button{padding:10px 8px;font-size:13px}.mr-service-choice-grid{gap:16px}.mr-service-catalogue,.mr-onsite-package{margin:32px 0 45px}}@media(max-width:350px){.mr-service-choice{display:block}.mr-service-choice>img{height:auto;min-height:0;aspect-ratio:16/10}}
'''


def illustration(service, key, art):
    """Original vector artwork: fabric and construction, no text or logo."""
    scenes = {
        'hem': '<path d="M220 110h190l-18 230h-65l-14-115-12 115h-70Z" fill="url(#cloth)" stroke="#a7a197" stroke-width="3"/><path d="M235 304h64m30 0h64" stroke="#e9c875" stroke-width="5" stroke-dasharray="9 7"/><path d="m172 310 35 20m-35-20 35-20" stroke="#d5b16e" stroke-width="5"/>',
        'fit': '<path d="m235 105 75-25 78 25 48 95-45 23-22-48 17 177H235l14-177-22 48-45-23Z" fill="url(#cloth)" stroke="#aca79d" stroke-width="3"/><path d="M251 183c-19 57-17 90-8 130m123-130c19 57 17 90 8 130" stroke="#e9c875" stroke-width="5" stroke-dasharray="9 7"/><path d="M265 250h91m-91 0 12-10m-12 10 12 10m79-10-12-10m12 10-12 10" stroke="#d5b16e" stroke-width="3"/>',
        'jacket': '<path d="m231 122 60-34h43l65 34 49 176-47 14-26-111 9 150H242l9-150-26 111-47-14Z" fill="url(#cloth)" stroke="#aaa395" stroke-width="3"/><path d="m291 88-18 75 37 75 39-75-15-75m-24 150v113" fill="none" stroke="#e6d6b5" stroke-width="4"/><path d="m270 179 40 37 40-37" stroke="#d9b66b" stroke-width="3" fill="none"/><circle cx="325" cy="259" r="5" fill="#d9b66b"/><circle cx="325" cy="288" r="5" fill="#d9b66b"/>',
        'seam': '<path d="m168 124 300-29 18 242-300 27Z" fill="url(#cloth)" stroke="#aaa395" stroke-width="3"/><path d="m326 109 11 116 6 124" stroke="#e6d6b5" stroke-width="3"/><path d="m310 111 11 116 6 124m19-242 11 116 6 121" stroke="#d9b66b" stroke-width="3" stroke-dasharray="8 8"/><path d="m312 220 62-27m-6 4 10-3" stroke="#f0dfba" stroke-width="3"/><path d="M374 193c66-60 94 57 14 56" fill="none" stroke="#d9b66b" stroke-width="3"/>',
        'patch': '<path d="m172 109 303 16-14 239-303-16Z" fill="url(#cloth)" stroke="#aaa395" stroke-width="3"/><path d="m271 169 127 7-8 127-127-8Z" fill="#6a6357" stroke="#e6d6b5" stroke-width="3"/><path d="m282 181 104 6-6 103-105-6Z" fill="none" stroke="#d9b66b" stroke-width="3" stroke-dasharray="8 8"/>',
        'zip': '<path d="m177 111 143 7-4 239-143-7Zm157 7 143-7 4 239-143 7Z" fill="url(#cloth)" stroke="#aaa395" stroke-width="3"/><path d="M326 125v219" stroke="#d9b66b" stroke-width="16" stroke-dasharray="5 5"/><rect x="314" y="162" width="25" height="40" rx="5" fill="#d9b66b"/><path d="m326 198 13 35-22 4Z" fill="none" stroke="#e8cf9e" stroke-width="5"/>',
        'wash': '<path d="m180 232 22 111h246l25-111Z" fill="#363834" stroke="#b6ac98" stroke-width="4"/><path d="M192 260q24-22 49 0t49 0t49 0t49 0t49 0t24 0" fill="none" stroke="#d9b66b" stroke-width="4"/><path d="m242 98 67-17 71 17 33 84-44 17-16-40 8 81H257l8-81-16 40-44-17Z" fill="url(#cloth)" stroke="#b6ac98" stroke-width="3"/><circle cx="192" cy="154" r="13" fill="none" stroke="#d9b66b" stroke-width="3"/><circle cx="433" cy="119" r="19" fill="none" stroke="#d9b66b" stroke-width="3"/>',
        'press': '<path d="m167 275 309 15-6 46-309-14Z" fill="url(#cloth)" stroke="#aaa395" stroke-width="3"/><path d="M213 251h227l-47-96H275l-42 28Z" fill="#44453f" stroke="#d9b66b" stroke-width="4"/><path d="M285 152v-27h74v29m-91 41h105" fill="none" stroke="#d9b66b" stroke-width="5"/><path d="M307 98q-19-15 0-30m35 30q-19-15 0-30" stroke="#d3cbb8" stroke-width="3" fill="none"/>',
        'stain': '<path d="m166 115 300 12-10 237-300-12Z" fill="url(#cloth)" stroke="#aaa395" stroke-width="3"/><path d="M293 173q35-22 50 10 35-8 32 24 25 24-8 44-7 29-38 14-29 14-41-15-35-10-13-36-16-27 18-41Z" fill="#7e6c4c" opacity=".75"/><circle cx="338" cy="217" r="69" fill="none" stroke="#d9b66b" stroke-width="4"/><path d="m389 264 60 63" stroke="#d9b66b" stroke-width="12" stroke-linecap="round"/>',
        'fabric': '<path d="m152 153 206-44 54 212-206 44Z" fill="#77746a" stroke="#b4ad9e" stroke-width="3"/><path d="m217 136 205 18-19 221-205-18Z" fill="url(#cloth)" stroke="#d8c49a" stroke-width="3"/><path d="m249 178 117 11m-120 27 117 11m-120 27 117 11m-120 27 117 11" stroke="#aaa18d" stroke-width="2"/><path d="M436 212q-30 33 0 64 30-31 0-64Z" fill="none" stroke="#d9b66b" stroke-width="3"/>',
    }
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="440" viewBox="0 0 640 440"><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#292925"/><stop offset="1" stop-color="#10110f"/></linearGradient><linearGradient id="cloth" x2="1" y2="1"><stop stop-color="#d3cebf"/><stop offset=".55" stop-color="#98988d"/><stop offset="1" stop-color="#686e65"/></linearGradient><pattern id="weave" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 1h7M1 0v7" stroke="#c8c0a6" stroke-opacity=".05"/></pattern></defs><rect width="640" height="440" fill="url(#bg)"/><rect width="640" height="440" fill="url(#weave)"/><ellipse cx="325" cy="380" rx="200" ry="18" fill="#000" opacity=".25"/>' + scenes[art] + '</svg>\n')


def illustration_assets():
    out = {}
    for code, (_desc, art) in ALTERATION_COPY.items():
        out[ROOT / ('assets/service-illustrations/alterations-' + code + '.svg')] = illustration('alterations', code, art)
    for key, _label, _desc, _code, art, _review in CARE_COPY:
        out[ROOT / ('assets/service-illustrations/garment-care-' + key + '.svg')] = illustration('garment-care', key, art)
    return out


def assets():
    """Generate the original service illustrations from the shared card sources."""
    out = {ROOT / 'assets/service-illustrations' / ('alterations-' + key + '.svg'): illustration('alterations', key, art)
           for key, (_, art) in ALTERATION_COPY.items()}
    out.update({ROOT / 'assets/service-illustrations' / ('garment-care-' + key + '.svg'): illustration('garment-care', key, art)
                for key, _, _, _, art, _ in CARE_COPY})
    return out
