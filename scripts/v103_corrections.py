"""V1.03 bounded source/private projections; no commercial or legal activation."""
from pathlib import Path
from html import escape,unescape
from urllib.parse import urlencode,urlsplit
from functools import lru_cache
import json,re
ROOT=Path(__file__).resolve().parents[1]
@lru_cache(None)
def intents():return json.loads((ROOT/'_data/v103-page-intents.json').read_text())

def decorate(s,path):
 from site_seo import route_for
 route=route_for(path)
 if route.startswith(('/terms-and-conditions/','/staff/','/review/general-terms-proposed/')):return s
 if route in intents():
  intro=escape(intents()[route]['intro'])
  # Replace the existing short category introduction, not the approved details.
  s=re.sub(r'(</h1>\s*)<p\b[^>]*>.*?</p>',lambda m:m[1]+'<p data-v103-category-intro>'+intro+'</p>',s,count=1,flags=re.S)
 if 'data-shared-review-ui'in s:
  h=re.search(r'<h1\b[^>]*>(.*?)</h1>',s,re.S)
  name=unescape(re.sub('<[^>]+>','',h[1])).strip() if h else 'this service'
  name=re.sub(r',(?=\S)',', ',name)
  message='Hello Mr Sewing. I would like to discuss '+name+'. '
  if route=='/uniforms-group-orders/':message+='Please advise on quantity, specifications, individual sizes, logo, fabric, sample and preferred date. '
  message+='https://mrsewingfashion.com'+route
  s=re.sub(r'(<a\b(?=[^>]*data-service-contact="whatsapp")[^>]*href=")[^"]*',lambda m:m[1]+escape('/whatsapp/?'+urlencode({'text':message}),quote=True),s)
 # Preserve native detailed FAQ authorities; remove only the stale generic target.
 if route.startswith('/clothing/'):
  s=s.replace('href="/faq/">Detailed service questions','href="'+route+'#service-faq">Detailed service questions')
 # Preserve the existing support field contract while offering the approved service topics.
 def topics(m):
  block=m[0]
  for label in ['Custom Curtains &amp; Installation','Uniforms &amp; Group Orders','Event Textiles','Wedding Tailoring','Graduation Tailoring','VIP Personalized Guidance','Express Service Assessment']:
   if '<option>'+label+'</option>' not in block:block=block.replace('</select>','<option>'+label+'</option></select>')
  return block
 s=re.sub(r'<select\b(?=[^>]*id="(?:supportTopic|quoteService)")[^>]*>.*?</select>',topics,s,flags=re.S)
 # Contextual existing launcher text only; ordinary customer-information headings remain.
 s=s.replace('aria-label="Close Service Information &amp; Options"','aria-label="Close Before You Order"')
 # Spacing fixes restricted to the existing beginner help copy.
 s=s.replace('Standard Tier:cotton or polyester,Quality1,2 or3,subject to confirmation. Top Tier:wool,cashmere,linen and other confirmed premium fabrics,quoted individually. Exact composition,colour,availability and suitability are confirmed for the actual cloth.','Standard Tier: cotton or polyester, Quality 1, 2 or 3, subject to confirmation. Top Tier: wool, cashmere, linen and other confirmed premium fabrics, quoted individually. Exact composition, colour, availability and suitability are confirmed for the actual cloth.')
 # Stock imagery can never acquire a completed-work label through a copied card.
 def card(m):
  text=m[0]
  if 'Stock illustration, not a Mr Sewing installation' in text or 'stock-illustrations/curtain-' in text:
   text=text.replace('Made by Mr Sewing: ','Stock illustration: ').replace('>Made by Mr Sewing<','>Stock illustration<')
  return text
 s=re.sub(r'<a\b[^>]*\bhome-service-choice\b[^>]*>.*?</a>',card,s,flags=re.S)
 return s

def enrich_groups(groups):
 """Rank from verified metadata/category associations, never from appearance."""
 from universal_quotation import catalogue
 model=catalogue();designs={d['id']:d for d in model['designs']};cats={c['id']:c for c in model['categories']}
 for g in groups:
  rows=[designs[i] for i in set([g['id'],g.get('designId'),*g.get('designIds',[])]) if i in designs]
  garments={v for d in rows for v in d.get('garmentTypes',[d.get('garment')]) if v}
  audiences={v for d in rows for v in d.get('audiences',[d.get('gender')]) if v}
  styles={v for d in rows for v in d.get('styles',[]) if v}
  if not rows:
   for ident in g.get('categoryIds',[]):
    c=cats.get(ident)
    if c and c['garment']!='group':garments.add(c['garment']);audiences.add(c['gender'])
  # Unknown mixed-audience records do not become filler for men/women.
  g['relatedMetadata']={'garments':sorted(garments),'audiences':sorted(audiences),'styles':sorted(styles)}
  if 'stock-illustrations/curtain-' in str(g.get('images',[])):
   g['stockIllustration']=True;g['provenanceLabel']='Stock illustration — not a completed Mr Sewing installation'
  if g['id']=='v102-26f1e51ee1e5a817':
   g['name']='Event table-cover and skirting context'
   g['description']='Owner-private event context photograph for table-cover and skirting discussion. The attendee’s jacket, other people, furniture and equipment are not claimed as supplied work. Exact textile attribution and public permission remain pending.'
   for p in g['images']:p['alt']='Owner-private event context photograph, with table textiles visible; exact textile-work attribution and public permission pending.'
 return groups
