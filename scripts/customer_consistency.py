"""Small shared editorial helpers; no prices, policies, photos or quote state."""
from html import escape,unescape
import re
GENERIC_DESIGN_NOTE='Design inspiration for a personalised tailoring enquiry. Fabric, suitability and quotation require confirmation before production.'

def card_description(value):
    # Keep each truthful short provenance label and all unique descriptions.
    # The unchanged full reference description remains in its design viewer.
    if value.strip()==GENERIC_DESIGN_NOTE:return ''
    return '<p class="p2-short-description">'+escape(value,quote=True)+'</p>'

def concise_card_notes(source):
    def keep(match):
        text=unescape(re.sub('<[^>]*>','',match[0])).strip()
        return '' if text==GENERIC_DESIGN_NOTE else match[0]
    return re.sub(r'<p\b[^>]*class="p2-short-description"[^>]*>.*?</p>',keep,source,flags=re.S)

def unique_texts(values):
    return list(dict.fromkeys(values))
