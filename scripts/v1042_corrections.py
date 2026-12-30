"""V1.04.2 bounded shared control labels and owner-confirmed uniform guidance."""
from pathlib import Path
from html import escape,unescape
from urllib.parse import urlsplit
import re
ROOT=Path(__file__).resolve().parents[1]
LABEL='<span class="mr-ordering-label"><span>Before</span> <span>You Order</span></span>'
UNIFORMS='<p data-v1042-uniform-sectors>Discuss school, corporate/workplace, choir, medical or security uniform requirements. The team assesses the actual garment specification, suitability and agreed scope.</p>'
def control_labels(source):
 def label(m):
  opening=m[1]
  if 'aria-label='not in opening:opening=opening[:-1]+' aria-label="Before You Order">'
  return opening+LABEL+'</button>'
 return re.sub(r'(<button\b(?=[^>]*data-before-ordering-launch)[^>]*>).*?</button>',label,source,flags=re.S)
def decorate(source,path):
 from site_seo import route_for
 route=route_for(path);source=control_labels(source)
 if route=='/uniforms-group-orders/'and'data-v1042-uniform-sectors'not in source:
  source=re.sub(r'(<section\b(?=[^>]*id="requirements")[^>]*>.*?</h2></div>)',lambda m:m[1]+UNIFORMS,source,count=1,flags=re.S)
 if route=='/services/wedding-tailoring/'and'data-v1042-wedding-contact'not in source:
  contact=re.search(r'<a\b[^>]*href="([^"]*)"[^>]*data-service-contact="whatsapp"',source)
  if not contact:contact=re.search(r'<a\b[^>]*data-service-contact="whatsapp"[^>]*href="([^"]*)"',source)
  if not contact:raise ValueError('Existing verified contextual wedding WhatsApp destination missing')
  href=unescape(contact[1]);assert urlsplit(href).path=='/whatsapp/'
  text='<p class="service-context-contact" data-v1042-wedding-contact><a href="'+escape(href,quote=True)+'">Discuss your wedding tailoring on WhatsApp</a></p>'
  source=re.sub(r'(<section\b[^>]*class="release-intro"[^>]*>.*?</p>)',lambda m:m[1]+text,source,count=1,flags=re.S)
 return source
