"""V1.03 bounded source/private projections; no commercial or legal activation."""
from pathlib import Path
from html import escape,unescape
from html.parser import HTMLParser
from urllib.parse import urlencode,urlsplit
from functools import lru_cache
import json,re
ROOT=Path(__file__).resolve().parents[1]
@lru_cache(None)
def public_metadata():return json.loads((ROOT/'_data/public-page-seo.json').read_text())
@lru_cache(None)
def intents():return json.loads((ROOT/'_data/v103-page-intents.json').read_text())

def decorate(s,path):
 from site_seo import route_for
 route=route_for(path)
 if route.startswith(('/terms-and-conditions/','/privacy-policy/','/refund-policy/','/staff/','/review/general-terms-proposed/')):return s
 entry=public_metadata().get(route)
 if entry and '<title' in s and re.search(r'<meta\b[^>]*name="description"',s):
  from sync_page_seo import apply
  s=apply(s,entry)
  from seo_review import graph
  def schema(m):
   value=graph(json.loads(m[2]),route,entry['title'],entry['description'])
   return m[1]+json.dumps(value,ensure_ascii=False).replace('<','\\u003c')+m[3]
  s=re.sub(r'(<script[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',schema,s,flags=re.S)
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
 from ordering_summary import SCOPE,faq_link
 if route in SCOPE:
  target=faq_link(route,SCOPE[route][0])
  s=re.sub(r'<main\b[^>]*>.*?</main>',lambda m:m[0].replace('href="/faq/"','href="'+escape(target,quote=True)+'"'),s,flags=re.S)
 if route.startswith('/clothing/'):
  s=s.replace('href="/faq/">Detailed service questions','href="'+route+'#service-faq">Detailed service questions')
 if route in {'/clothing/made-in-rwanda-shirts/','/clothing/womens-skirts/'}:
  for href,label in {'/clothing/mens-shirts/':'Men’s Shirts','/clothing/womens-shirts-blouses/':'Women’s Shirts & Blouses','/guides/fabrics/':'Fabric Guide'}.items():
   s=s.replace('>'+href+'</a>','>'+escape(label)+'</a>')
 # Preserve the existing support field contract while offering the approved service topics.
 def topics(m):
  # Canonical service aliases may already have been expanded by an earlier projection.
  # Keep the first actual intake option; never append an alias of the same service.
  block=m[0];seen=set()
  wedding={'Wedding Tailoring','Wedding & Civil Wedding Tailoring','Wedding & Ceremony Tailoring'}
  def option(o):
   label=unescape(re.sub('<[^>]+>','',o[2])).strip()
   key='Wedding & Ceremony Tailoring' if label in wedding else (o[1],label)
   if key in seen:return ''
   seen.add(key)
   return o[1]+('Wedding &amp; Ceremony Tailoring' if label in wedding else o[2])+'</option>'
  block=re.sub(r'(<option\b[^>]*>)(.*?)</option>',option,block,flags=re.S)
  for label in ['Custom Curtains &amp; Installation','Uniforms &amp; Group Orders','Event Textiles','Wedding &amp; Ceremony Tailoring','Graduation Tailoring','VIP Personalized Guidance','Express Service Assessment']:
   decoded=unescape(label)
   if not any(unescape(re.sub('<[^>]+>','',o)).strip()==decoded for o in re.findall(r'<option\b[^>]*>(.*?)</option>',block,re.S)):
    block=block.replace('</select>','<option>'+label+'</option></select>')
  return block
 s=re.sub(r'<select\b(?=[^>]*id="(?:supportTopic|quoteService)")[^>]*>.*?</select>',topics,s,flags=re.S)
 # Contextual existing launcher text only; ordinary customer-information headings remain.
 s=s.replace('aria-label="Close Service Information &amp; Options"','aria-label="Close Before You Order"')
 s=s.replace('href="/terms-and-conditions/"','href="/terms-and-conditions/current/"')
 # Spacing fixes restricted to the existing beginner help copy.
 s=s.replace('Standard Tier:cotton or polyester,Quality1,2 or3,subject to confirmation. Top Tier:wool,cashmere,linen and other confirmed premium fabrics,quoted individually. Exact composition,colour,availability and suitability are confirmed for the actual cloth.','Standard Tier: cotton or polyester, Quality 1, 2 or 3, subject to confirmation. Top Tier: wool, cashmere, linen and other confirmed premium fabrics, quoted individually. Exact composition, colour, availability and suitability are confirmed for the actual cloth.')
 # Stock imagery can never acquire a completed-work label through a copied card.
 def card(m):
  text=m[0]
  if 'Stock illustration, not a Mr Sewing installation' in text or 'stock-illustrations/curtain-' in text:
   text=text.replace('Made by Mr Sewing: ','Stock illustration: ').replace('>Made by Mr Sewing<','>Stock illustration<')
  return text
 s=re.sub(r'<a\b[^>]*\bhome-service-choice\b[^>]*>.*?</a>',card,s,flags=re.S)
 return readable_spacing(s)

def readable_spacing(source):
 # Edit visible text nodes only; never script, attributes, JSON, prices or URLs.
 edits=[]
 class Text(HTMLParser):
  def __init__(self):
   super().__init__(convert_charrefs=False);self.lines=[0]+[m.end() for m in re.finditer('\n',source)];self.skip=0;self.feed(source)
  def handle_starttag(self,t,a):
   if t in {'script','style','pre','code'}:self.skip+=1
  def handle_endtag(self,t):
   if t in {'script','style','pre','code'}:self.skip=max(0,self.skip-1)
  def handle_data(self,text):
   if self.skip or 'http://' in text or 'https://' in text:return
   value=re.sub(r'(?<=[A-Za-z]),(?=[A-Za-z])',', ',text)
   value=re.sub(r';(?=[A-Za-z])','; ',value)
   if value!=text:
    line,col=self.getpos();at=self.lines[line-1]+col;edits.append((at,at+len(text),value))
 Text()
 for a,b,v in reversed(edits):source=source[:a]+v+source[b:]
 return source

def enrich_groups(groups):
 """Rank from verified metadata/category associations, never from appearance."""
 from universal_quotation import catalogue
 model=catalogue();designs={d['id']:d for d in model['designs']};cats={c['id']:c for c in model['categories']}
 for g in groups:
  rows=[designs[i] for i in set([g['id'],g.get('designId'),*g.get('designIds',[])]) if i in designs]
  garments={v for d in rows for v in d.get('garmentTypes',[d.get('garment')]) if v}
  audiences={v for d in rows for v in d.get('audiences',[d.get('gender')]) if v}
  styles={v for d in rows for v in d.get('styles',[]) if v}
  if not garments or not audiences:
   for ident in g.get('categoryIds',[]):
    c=cats.get(ident)
    if c and c['garment']!='group':garments.add(c['garment']);audiences.add(c['gender'])
  garments={ {'tuxedo':'suit','blazer':'jacket'}.get(v,v) for v in garments };audiences={ {'male':'men','female':'women'}.get(v,v) for v in audiences }
  # Style labels come from approved textual metadata, never photo resemblance.
  for style in ['single-breasted','double-breasted','three-piece','two-piece','tuxedo','kaunda','agbada','bubu','senator']:
   if style in (g.get('name','')+' '+g.get('description','')).lower():styles.add(style)
  for c in model['categories']:
   if c.get('projectAssociationFromDesign') and any(c['id'] in d['categoryIds'] for d in rows) and c['id'] not in g.get('categoryIds',[]):g.setdefault('categoryIds',[]).append(c['id'])
  # Unknown mixed-audience records do not become filler for men/women.
  audiences-= {'unclassified','unknown','unspecified','mixed','all'}
  g['relatedMetadata']={'garments':sorted(garments),'audiences':sorted(audiences),'styles':sorted(styles)}
  if 'stock-illustrations/curtain-' in str(g.get('images',[])):
   g['stockIllustration']=True;g['provenanceLabel']='Stock illustration — not a completed Mr Sewing installation'
  if g['id']=='v102-26f1e51ee1e5a817':
   g['name']='Event table-cover and skirting context'
   g['description']='Owner-private event context photograph for table-cover and skirting discussion. The attendee’s jacket, other people, furniture and equipment are not claimed as supplied work. Exact textile attribution and public permission remain pending.'
   for p in g['images']:
    p['alt']='Owner-private event context photograph, with table textiles visible; exact textile-work attribution and public permission pending.'
    p['title']=g['name'];p['viewLabel']=p['alt']
 return groups
