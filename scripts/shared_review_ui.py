"""Owner-approved reusable review UI; commercial facts and request handlers stay owned elsewhere."""
from pathlib import Path
from html import escape
from urllib.parse import unquote,quote
from html.parser import HTMLParser
import json,re
ROOT=Path(__file__).resolve().parents[1]
MAIN={
 '/':'Home','/services/custom-tailoring/':'Custom Tailoring','/services/alterations/':'Alterations & Repairs',
 '/services/garment-care/':'Garment Care','/services/mobile-fitting/':'On-site Service','/services/vip/':'VIP Service',
 '/services/express-tailoring/':'Express Service','/services/wedding-tailoring/':'Wedding & Ceremony Tailoring',
 '/services/graduation-tailoring/':'Graduation Tailoring','/services/curtains/':'Curtains','/services/event-textiles/':'Event Textiles',
 '/suits/':'Suits','/mensuits/':"a Men’s Suit",'/womensuits/':"a Women’s Suit",
 '/clothing/mens-trousers/':"Men’s Trousers",'/clothing/womens-trousers/':"Women’s Trousers",
 '/clothing/mens-shirts/':"a Men’s Shirt",'/clothing/womens-shirts-blouses/':"Women’s Shirts & Blouses",
 '/clothing/complete-outfits/':'a Complete Outfit','/clothing/jackets-separates/':'a Jacket',
 '/uniforms-group-orders/':'Uniforms & Group Orders'}
# V1.03: relevant landing/style pages reuse the same practical guide controller.
MAIN.update({c['route']:c['name'] for c in json.loads((ROOT/'_data/universal-service-configuration.json').read_text())['categories']})
MAIN.update({'/services/':'Services','/collections/':'Gallery'})
for _gender in ('men','women'):
 for _style,_label in [('single-breasted','Single-Breasted Suits'),('double-breasted','Double-Breasted Suits'),('three-piece','Three-Piece Suits')]:
  MAIN['/'+_gender+'suits/'+_style+'/']=('Men’s ' if _gender=='men' else 'Women’s ')+_label
MAIN.update({'/mensuits/tuxedos-formalwear/':'Tuxedos & Formalwear','/mensuits/kaunda/':'Kaunda Suits','/womensuits/skirt-suits/':'Women’s Skirt Suits'})
OVERVIEWS={'/','/services/','/collections/'}
MAIN_SERVICES=[r for r in MAIN if r.startswith('/services/') and r not in OVERVIEWS]+['/suits/','/uniforms-group-orders/']
ASSETS=('shared-review-ui.css','shared-review-ui.js','photo-browser.js')

def eligible(source,route):
 return '<main' in source and '<footer' in source and not route.startswith(('/terms-and-conditions/','/staff/')) and not ('http-equiv="refresh"'in source and '<h1'not in source)

def heading(route):
 return 'Before You Order' if route in OVERVIEWS else 'Before You Order — '+MAIN[route]

class Sections(HTMLParser):
 """Read existing relevant service information, not a second commercial source."""
 def __init__(self,source):
  super().__init__(convert_charrefs=False);self.out=[];self.depth=0;self.skip=0;self.feed(source)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);void=tag in {'img','br','hr','input','source','meta','link','wbr'}
  if self.skip:
   if not void:self.skip+=1
   return
  if not self.depth:
   ident=a.get('id','');cl=a.get('class','');phase=a.get('data-phase-section','')
   if tag=='section'and('faq'in ident or 'faq'in a.get('aria-labelledby','')):return
   if tag!='section' or not (phase in {'how-it-works','garment-assessment','collection-dropoff','measurements-fittings','standard-express','pricing','fabrics','fabric-choices','ordering','timelines','garment-preparation','fabric-and-fit','order-process','completion-estimates','mensuits-faq','service-info-mobile','onsite-process'} or 'mr-onsite-package' in cl or ident in {'service-categories','service-assessment','service-requirements','service-quotation','service-info-timing','service-process','service-handover','event-faq'} or ident.startswith('curtain-') and ident!='curtain-enquiry' or 'service-review' in cl or 'service-information' in cl or 'mensuits-guidance' in cl):return
  if tag in {'script','style','form','button','img','picture','iframe','nav'}:
   if not void:self.skip=1
   return
  # Links remain contextual native destinations, but never import duplicate controls.
  if tag=='a' and ('button'in a.get('class','') or a.get('data-quotation-open')):self.skip=1;return
  if not void:self.depth+=1
  self.out.append(self.get_starttag_text())
 def handle_endtag(self,tag):
  if self.skip:self.skip-=1;return
  if self.depth:self.out.append('</'+tag+'>');self.depth-=1
 def handle_data(self,data):
  if self.depth and not self.skip:self.out.append(data)
 def handle_entityref(self,n):
  if self.depth and not self.skip:self.out.append('&'+n+';')
 def handle_charref(self,n):
  if self.depth and not self.skip:self.out.append('&#'+n+';')

SOCIAL_ICONS = {
 'Facebook': '<path d="M14 22v-9h3l.5-3.5H14V7.3c0-1 .3-1.8 1.8-1.8H18V2.4c-.4-.1-1.7-.2-3-.2-3 0-5 1.8-5 5.2v2.1H7V13h3v9z"/>',
 'Instagram': '<rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.5" cy="6.5" r="1.2"/>',
 'TikTok': '<path d="M16 2h-4v13.3a3 3 0 1 1-2.5-3v-4A7 7 0 1 0 16 15V8a10 10 0 0 0 6 2V6a6 6 0 0 1-6-4z"/>',
 'YouTube': '<rect x="2" y="5" width="20" height="14" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="m10 8 6 4-6 4z"/>',
}

def social_icon(label):
 return '<svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">'+SOCIAL_ICONS[label]+'</svg>'

def footer_icon(match):
 opening,label=match[1],match[2]
 if label=='Facebook':opening=re.sub(r'href="[^"]*"','href="https://www.facebook.com/mrsewingfashion/"',opening,count=1)
 return opening+social_icon(label)+'</a>'

def topic(route):
 key='ordering'+('home'if route=='/'else re.sub('[^a-z]','',route))
 return {'id':key,'label':heading(route),'route':route,'asset':'/assets/service-information/'+key+'.json','secondary':False}

def decorate(source,path):
 from site_seo import route_for
 from service_experience import contact_actions
 from shared_service_controls import service_scope
 from site_shell import minimal_footer
 route=route_for(path)
 source=__import__('commercial_policy').decorate(source,path)
 source=__import__('owner_review_corrections').decorate(source,path)
 if not eligible(source,route):return source
 for ident in ('service-info-mobile','curtain-enquiry'):
  if 'id="'+ident+'"'in source:source=source.replace('href="#'+ident+'"','href="'+route+'#'+ident+'"')
 source=source.replace('Add to My Quotation','Save selection').replace('My Quotation','quotation').replace('>Available on Backorder<','>Made to order / subject to assessment<')
 if route=='/':source=source.replace('Share your design or tailoring requirements with Mr Sewing Fashion in Kigali. We will review your request before confirming a quotation or appointment.','Discuss custom clothing with your tailor in Kigali, Rwanda, locally or from abroad. Remote ordering, fittings and <a href="/delivery-and-collection/">international delivery</a> are individually assessed and agreed.')
 source=re.sub(r'<link\b[^>]*href="/assets/shared-review-ui.css[^\"]*"[^>]*>|<script\b[^>]*src="/assets/(?:shared-review-ui|photo-browser).js[^\"]*"[^>]*>\s*</script>','',source)
 source=re.sub(r'<link\b[^>]*href="/assets/service-information-edge-tab.css[^\"]*"[^>]*>|<script\b[^>]*src="/assets/service-information-edge-tab.js[^\"]*"[^>]*>\s*</script>','',source)
 existing_contact=re.search(r'<nav\b[^>]*data-service-contact-bar[^>]*>.*?</nav>',source,re.S)
 contact_markup=existing_contact[0] if existing_contact else None
 source=re.sub(r'<div\b[^>]*\bdata-shared-contact(?:="[^"]*")?[^>]*>.*?</div>(?:<!--shared-contact-->)?','',source,flags=re.S)
 source=re.sub(r'<aside\b[^>]*class="mr-service-tools".*?</aside>','',source,flags=re.S)
 source=re.sub(r'<button\b[^>]*data-before-ordering-launch[^>]*>.*?</button>','',source,flags=re.S)
 source=re.sub(r'<nav\b[^>]*data-service-contact-bar[^>]*>.*?</nav>','',source,flags=re.S)
 source=re.sub(r'<div\b[^>]*class="mr-service-position-action".*?</div>','',source,flags=re.S)
 source=re.sub(r'<p\b[^>]*class="mr-service-position-action".*?</p>','',source,flags=re.S)
 source=re.sub(r'<button\b[^>]*data-service-launcher-restore[^>]*>.*?</button>','',source,flags=re.S)
 # Keep saved choices in catalogue/Shop only, not completed-work or informational contexts.
 if route.startswith('/our-work/') or route not in MAIN and not route.startswith(('/clothing/','/collections/','/shop/','/mensuits/','/womensuits/')):
  source=re.sub(r'\sdata-quotation-context(?:="[^"]*")?','',source)
 if route in MAIN:
  if 'id="mrServiceInformation"'not in source:
   from service_experience import service_tools
   source=source.replace('</body>',service_tools(service_scope(route)or'custom-tailoring',contacts=False)+'</body>')
   source=re.sub(r'<aside\b[^>]*class="mr-service-tools".*?</aside>','',source,flags=re.S)
  # Newly registered main services can obtain the panel here rather than from
  # the historical service decorator. Install its existing controller too.
  required=''
  if not re.search(r'<link\b[^>]*href="/assets/service-experience.css(?:\?|\")',source):required+='<link rel="stylesheet" href="/assets/service-experience.css?v=20261202">'
  if not re.search(r'<script\b[^>]*src="/assets/service-experience.js(?:\?|\")',source):required+='<script src="/assets/service-experience.js?v=20261202" defer></script>'
  if required:source=source.replace('</head>',required+'</head>',1)
  if 'data-service-info-size' not in source:
   source=source.replace('<button type="button" data-service-info-close', '<button type="button" data-service-info-size aria-expanded="false" aria-label="Expand information panel to full screen">Expand</button><button type="button" data-service-info-close')
  rows=[topic(r) for r in (MAIN_SERVICES if route!='/collections/' else [r for r in MAIN if r.startswith(('/clothing/','/mensuits','/womensuits')) or r=='/uniforms-group-orders/'])] if route in OVERVIEWS else [topic(route)]
  nav='<nav class="mr-service-topic-menu" aria-label="Ordering information"><ul>'+''.join('<li><a href="'+r['route']+'" data-service-topic="'+r['id']+'">'+escape(MAIN.get(r['route'],r['label']))+'</a></li>'for r in rows)+'</ul></nav>'
  source=re.sub(r'<div data-service-info-home>.*?(?=<div data-service-info-view)',lambda m:'<div data-service-info-home>'+nav+'</div>',source,flags=re.S)
  config={'service':service_scope(route)or'custom-tailoring','heading':heading(route),'topics':rows,'directTopic':route not in OVERVIEWS}
  source=re.sub(r'(<script\b[^>]*data-service-experience-config[^>]*>).*?</script>',lambda m:m[1]+json.dumps(config,ensure_ascii=False).replace('<','\\u003c')+'</script>',source,flags=re.S)
  source=re.sub(r'(<h2 id="mrServiceInfoTitle">).*?</h2>',lambda m:m[1]+escape(heading(route))+'</h2>',source)
  source=re.sub(r'<nav\b[^>]*data-service-panel-contact[^>]*>.*?</nav>','',source,flags=re.S)
  source=source.replace('</body>','<button type="button" data-before-ordering-launch data-service-information-open aria-controls="mrServiceInformation" aria-expanded="false" aria-haspopup="dialog">'+'Before You Order</button></body>')
 else:
  source=re.sub(r'<dialog\b[^>]*id="mrServiceInformation".*?</dialog>','',source,flags=re.S)
  source=re.sub(r'<script\b[^>]*data-service-experience-config[^>]*>.*?</script>','',source,flags=re.S)
 # Reuse existing contact destinations, including per-route native fallbacks.
 scope=service_scope(route)or'custom-tailoring'
 actions=contact_markup or contact_actions(scope)
 actions=re.sub(r'\s(?:id="mrContactActions"|hidden|data-service-panel-contact)','',actions)
 actions=re.sub(r'class="[^"]*"','class="mr-service-contact-bar"',actions,count=1)
 source=source.replace('</body>','<div data-shared-contact><button type="button" data-contact-toggle aria-expanded="false" aria-controls="mrContactActions">Contact</button>'+actions.replace('data-service-contact-bar','id="mrContactActions" data-service-contact-bar hidden',1)+'</div><!--shared-contact--></body>')
 # Shared compact legal/social footer; no stranded Info restoration or order directory.
 footer=minimal_footer().replace('. All Rights Reserved.','').replace('<div class="home-shell footer-bottom">','<div class="home-shell footer-bottom"><nav aria-label="Customer policies"><a href="/privacy-policy/">Privacy</a><a href="/refund-policy/">Refunds &amp; Cancellation</a><a href="/terms-and-conditions/current/">Terms &amp; Conditions</a></nav>')
 footer=re.sub(r'(<a\b[^>]*aria-label="([^"]+)"[^>]*>)<i\b[^>]*></i></a>',footer_icon,footer)
 source=re.sub(r'<footer\b[^>]*class="[^"]*(?:homepage-footer|support-footer|standalone-footer)[^"]*"[^>]*>.*?</footer>',lambda m:footer,source,flags=re.S)
 source=re.sub(r'\sdata-service-launcher-restore(?:="[^"]*")?', '', source)
 source=re.sub(r'\sdata-information-tab="[^"]*"','',source)
 source=source.replace('Close Service Information &amp; Options','Close Before You Order').replace('>Service Information &amp; Options</button>','>Before You Order</button>')
 source=re.sub(r'(<(?:button|a)\b(?=[^>]*data-service-information-open)[^>]*>).*?(</(?:button|a)>)',lambda m:m[1]+'Before You Order'+m[2],source,flags=re.S)
 source=re.sub(r'<body\b', '<body data-shared-review-ui',source,count=1)if 'data-shared-review-ui'not in source else source
 viewer_script=''if route.startswith(('/privacy-policy/','/refund-policy/','/terms-and-conditions/','/staff/'))else'<script src="/assets/photo-browser.js" defer></script>'
 from v1042_corrections import control_labels
 source=control_labels(source)
 return source.replace('</head>','<link rel="stylesheet" href="/assets/shared-review-ui.css"><script src="/assets/shared-review-ui.js" defer></script>'+viewer_script+'</head>',1)

def outputs():
 from build_journey import projects
 from universal_quotation import catalogue
 from media_sorting import newest_first
 result={ROOT/'assets'/n:(ROOT/'_templates'/n).read_text()for n in ASSETS}
 groups=[]
 model=catalogue()
 rawDesigns={d['id']:d for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
 delivery=json.loads((ROOT/'_data/image-delivery.json').read_text())
 def photos(images):
  result=[]
  for image in images:
   item={k:image[k]for k in ('src','alt','width','height','position','fit','srcset','sizes','viewLabel','editingDisclosure')if k in image}
   variants=delivery.get(unquote(item['src'].lstrip('/')),{}).get('variants',[])
   candidates=[{'src':'/'+quote(v['src'].lstrip('/'),safe='/'),'width':v['width']}for v in variants if v['src'].endswith('.webp')]
   candidates.append({'src':item['src'],'width':item['width']})
   item['preview']=next((v['src']for v in reversed(candidates[:-1])if v['width']<=768),item['src']);item['thumb']=candidates[0]['src'];item['srcset']=', '.join(v['src']+' '+str(v['width'])+'w'for v in candidates);item['sizes']='(max-width:699px) 48vw, (max-width:1099px) 31vw, 24vw'
   result.append(item)
  return result
 for p in newest_first(projects()):groups.append({'id':p['slug'],'route':'/our-work/'+p['slug']+'/','name':p['title'],'description':p['context'],'provenanceLabel':'Made by Mr Sewing','images':photos(p['images']),'kind':'project','designId':p.get('sourceDesignId'),'categoryIds':p.get('categoryIds',[]),'intakeAt':p.get('intake_at')})
 project_photos={i['src']for p in groups for i in p['images']}
 for g in groups:
  matches=[d for d in model['designs']if any(i['src']in {p['src']for p in g['images']}for i in d['images'])]
  g['designIds']=[d['id']for d in matches];g['designRoutes']=[d['route']for d in matches];g['categoryIds']=g['categoryIds'] or sorted({c for d in matches for c in d['categoryIds']if c!='uniforms-group-orders'})
 for d in model['designs']:
  if not any(i['src']in project_photos for i in d['images']):groups.append({'id':d['id'],'route':d['route'],'name':d['name'],'description':d['description'],'provenanceLabel':d['workmanshipLabel'],'photoInformation':'Design reference, not verified completed Mr Sewing work or ready-made stock. Styling accessories are not included unless agreed.','designIds':[d['id']],'categoryIds':d['categoryIds'],'images':photos(d['images']),'kind':'design'})
 # Stock credits remain explicit, and curtains are service illustrations rather than garment products.
 for g in groups:
  stock=rawDesigns.get(g.get('id'),{}).get('stockIllustration')
  if stock:g['stockIllustration']=True;g['provenanceLabel']='Stock Illustration';g['photoCredit']={'photographer':stock['photographer'],'source':stock['sourceURL'],'license':stock['licenseURL']};g['photoInformation']='Stock illustration, not completed Mr Sewing work or ready-made stock. No endorsement or exact replica availability implied.'
  if 'uniforms-group-orders'in g.get('categoryIds',[]) and not any(rawDesigns.get(i,{}).get('catalogueMetadata',{}).get('groupDisplayApproved')for i in g.get('designIds',[])):g['categoryIds'].remove('uniforms-group-orders')
 from stock_illustrations import records as stock_records
 for p in stock_records():
  if p['category']!='Curtains & Installation':continue
  w,h=p['web_dimensions'];groups.append({'id':'stock-'+Path(p['path']).stem,'route':'/services/curtains/','name':p['title'],'description':p['description'],'provenanceLabel':'Stock Illustration','photoCredit':{'photographer':p['photographer'],'source':p['source_url'],'license':p['license']},'photoInformation':'Stock illustration, not a completed Mr Sewing installation. No endorsement implied.','categoryIds':[],'kind':'reference','stockIllustration':True,'images':photos([{'src':'/'+p['path'],'width':w,'height':h,'alt':p['alt']+' Stock illustration, not a Mr Sewing installation.'}])})
 intake=json.loads((ROOT/'_data/gallery-intake-order.json').read_text())['designIds'];ranks={ident:i for i,ident in enumerate(intake)}
 for g in groups:g['galleryRank']=min([ranks.get(ident,1000000)for ident in g.get('designIds',[])],default=1000000)
 # Source-backed full intake chronology for the combined design/project browser.
 from datetime import datetime
 orderRecords=json.loads((ROOT/'_data/gallery-intake-order.json').read_text())['records']
 stamps={r['id']:datetime.fromisoformat(r['firstIntake'].replace('Z','+00:00')).timestamp()for r in orderRecords}
 def stamp(g):return max([stamps.get(i,0)for i in g.get('designIds',[])]+([datetime.fromisoformat(g['intakeAt']).timestamp()]if g.get('intakeAt')else[0]))
 ranked=sorted(groups,key=lambda g:(-stamp(g),g.get('galleryRank',1000000)))
 for rank,g in enumerate(ranked):
  g['galleryRank']=rank
  if stamp(g):g['intakeAt']=datetime.fromtimestamp(stamp(g),__import__('datetime').timezone.utc).isoformat()
 groups=__import__('v103_corrections').enrich_groups(groups)
 result[ROOT/'assets/shared-photo-groups.json']=json.dumps({'groups':groups},ensure_ascii=False)+'\n'
 for route in MAIN:
  if route in OVERVIEWS:continue
  p=ROOT/route.strip('/')/'index.html'
  if not p.exists():continue
  from ordering_summary import body as ordering_body
  row=topic(route);html=ordering_body(route)
  # A guide is inserted into its service page:namespace its own IDs so the
  # practical table/anchors never collide with main-page compatibility anchors.
  ids=set(re.findall(r'(?<![-\w])id="([^"]+)"',html));prefix='ordering-'+row['id']+'-'
  html=re.sub(r'(?<![-\w])id="([^"]+)"',lambda m:'id="'+prefix+m[1]+'"',html)
  html=re.sub(r'href="#([^"]+)"',lambda m:'href="#'+(prefix+m[1]if m[1]in ids else m[1])+'"',html)
  html=re.sub(r'(aria-labelledby|aria-describedby|aria-controls|for)="([^"]+)"',lambda m:m[1]+'="'+' '.join(prefix+x if x in ids else x for x in m[2].split())+'"',html)
  html=re.sub(r'url\(#([^)]*)\)',lambda m:'url(#'+(prefix+m[1]if m[1]in ids else m[1])+')',html)
  result[ROOT/row['asset'].lstrip('/')]=json.dumps({'schemaVersion':1,'id':row['id'],'route':route,'title':row['label'],'html':html},ensure_ascii=False)+'\n'

 # Legacy guide data stays available for native fallback links.
 from ordering_summary import body as ordering_body
 result[ROOT/'assets/service-information/orderingcollections.json']=json.dumps({'schemaVersion':1,'id':'orderingcollections','route':'/collections/','title':'Before You Order — Complete Outfits','html':ordering_body('/clothing/complete-outfits/')},ensure_ascii=False)+'\n'
 return result
