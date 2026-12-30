"""Focused card projection invariants;no approved media,network or real sends."""
from pathlib import Path
from html.parser import HTMLParser
import sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from private_service_card_photos import overlay_page
from service_catalogue import ALTERATION_COPY,CARE_COPY
class Read(HTMLParser):
 def __init__(self,s):super().__init__();self.buttons=[];self.images=[];self.meta=[];self.feed(s)
 def handle_starttag(self,t,a):
  a=dict(a)
  if t=='button'and'data-quotation-open'in a:self.buttons.append(a)
  if t=='img':self.images.append(a)
  if t in['title','meta','link']:self.meta.append((t,a))
rows=[dict(service=service,option_key=key,preview=service+'-'+key+'-480.webp',full=service+'-'+key+'-864.webp',alt_text='AI-assisted illustration: Technical test reference.')for service,keys in [('alterations',ALTERATION_COPY),('garment-care',[r[0]for r in CARE_COPY])]for key in keys]
for service in['alterations','garment-care']:
 source=(R/'services'/service/'index.html').read_text();source=source.replace('</main>','<section class="private-service-illustrations"><h2>Old example strip</h2></section></main>',1);after=overlay_page(source,service,rows);a=Read(source);b=Read(after)
 assert a.buttons==b.buttons,'Every original selection preset/assessment attribute stays exact'
 assert a.meta==b.meta,'Page SEO/stylesheets/canonicals stay exact;new inline photo CSS only'
 assert after.count('data-photo-card')>=6 and after.count('AI-assisted illustration · not actual Mr Sewing staff, workshop or customer work.')==6
 assert 'private-service-illustrations'not in after,'No redundant strip'
 assert len([x for x in b.images if x.get('data-photo-source','').startswith('/assets/owner-private-service-cards/')])==6
 assert not any(x['src'].startswith('/assets/service-illustrations/'+service)for x in b.images)
 assert 'aspect-ratio:3/4'in after and'object-fit:contain'in after
print('PASS twelve card projection identities/presets,assessment wording,metadata,responsive ratio,visible AI disclosure and no duplicate strip;synthetic paths only,not media clearance or browser delivery')
