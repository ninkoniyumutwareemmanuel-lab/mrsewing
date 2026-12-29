"""Small shared V1.01 customer-entry projection; commercial/legal owners stay intact."""
from pathlib import Path
from functools import lru_cache
from html import escape,unescape
from urllib.parse import urlencode
import json,re
from html.parser import HTMLParser
from commercial_policy import Edits
ROOT=Path(__file__).resolve().parents[1]
WA='<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="currentColor" d="M20.5 3.5A11.8 11.8 0 0 0 2 17.8L.5 23.5l5.8-1.5A11.8 11.8 0 0 0 20.5 3.5ZM12 21a9.7 9.7 0 0 1-4.9-1.3l-.4-.2-3.4.9.9-3.3-.2-.4A9.7 9.7 0 1 1 12 21Zm5.3-7.2c-.3-.1-1.7-.8-1.9-.9-.3-.1-.4-.1-.6.1l-.9 1c-.2.2-.3.2-.6.1a8 8 0 0 1-3.8-3.3c-.3-.4.3-.4.8-1.5.1-.2 0-.4 0-.6l-.9-2c-.2-.5-.5-.4-.6-.4H8c-.2 0-.5.1-.7.3-1.9 2.1-.4 4.6.1 5.3.3.4 2.6 4 6.3 5.6 2.3 1 3.2.9 4.3.7.7-.1 1.7-.8 1.9-1.6.2-.7.2-1.3.1-1.5-.1-.1-.4-.2-.7-.3Z"/></svg>'
SHARE='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.5 6.8-4M8.6 13.5l6.8 4"/></svg>'
def shares(route='',ident=''):
 attrs=' data-design-url="'+escape(route,quote=True)+'" data-design-id="'+escape(ident,quote=True)+'"'
 return '<span class="mr-design-sharing"'+attrs+'><button type="button" data-design-share-mr aria-label="Share with Mr Sewing on WhatsApp" title="Share with Mr Sewing on WhatsApp">'+WA+'</button><button type="button" data-design-share-any aria-label="Share anywhere or copy link" title="Share anywhere or copy link">'+SHARE+'</button><span class="mr-design-share-status" role="status" aria-live="polite"></span></span>'
@lru_cache(maxsize=1)
def design_routes():return {d['id']:'/collections/designs/'+d['slug']+'/'for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
def faq_links(source):
 """Move only exact already-published policy questions to their real FAQ home.
 Unique short service questions stay intact;no answers are discarded by guess.
 """
 from faq_help import catalogue,plain
 data,topics,questions,owners=catalogue();labels={t['slug']:t['title']for t in topics}
 lookup={plain(q['question']).lower().strip():owners[k]for k,q in questions.items()if k in owners}
 class Read(HTMLParser):
  def __init__(self,s):super().__init__(convert_charrefs=False);self.s=s;self.starts=[0]+[m.end()for m in re.finditer('\n',s)];self.stack=[];self.records=[];self.feed(s)
  def pos(self):l,c=self.getpos();return self.starts[l-1]+c
  def handle_starttag(self,t,a):
   if t=='section':self.stack.append((self.pos(),dict(a)))
  def handle_endtag(self,t):
   if t=='section'and self.stack:
    start,a=self.stack.pop();key=a.get('id')or a.get('aria-labelledby')
    if key and'faq'in key:
     raw=self.s[start:self.pos()+10];qs=[plain(q).lower().strip()for q in re.findall(r'<summary\b[^>]*>(.*?)</summary>',raw,re.S)]
     if qs and all(q in lookup for q in qs):self.records.append((key,{'slugs':sorted({lookup[q]for q in qs}),'ids':re.findall(r'\bid="([^"]+)"',raw)}))
 records=dict(Read(source).records)
 def choose(t,a):
  key=a.get('id')or a.get('aria-labelledby')
  if t=='section'and key in records:return '<nav class="home-shell service-policy-faq-links" aria-label="Detailed service questions">'+''.join('<span id="'+escape(i,quote=True)+'" tabindex="-1"></span>'for i in records[key]['ids'])+' · '.join('<a href="/faq/'+slug+'/">'+escape(labels[slug])+'</a>'for slug in records[key]['slugs'])+'</nav>'
 return Edits(source,choose).result()
def decorate(s,path):
 path=Path(path);rel=path.relative_to(ROOT).as_posix()if path.is_relative_to(ROOT)else path.as_posix()
 if any(t in rel for t in ['terms-and-conditions','refund-policy','privacy-policy','staff/']):return s
 if 'data-shared-review-ui'not in s:return s
 # Repair legacy generated attribute-prefix damage;bounded owners no longer
 # strip the prefix from data-universal-quotation-script.
 s=s.replace('<script-script ','<script data-universal-quotation-script ').replace('</script-script>','</script>')
 from site_seo import route_for
 route=route_for(ROOT/rel)
 from shared_review_ui import MAIN
 main_service=route in MAIN and route!='/'
 if main_service:s=faq_links(s)
 from v1_journeys import pages
 new_category=route in {p['route']for p in pages().values()}
 seen_combined=[False]
 card_context={'id':None,'review':False}
 def choose(t,a):
  if t=='article'and'data-design-id'in a:card_context.update(id=a['data-design-id'],review=a.get('data-review-fixture')=='true')
  if t=='div'and'p2-design-caption'in a.get('class','').split()and card_context['id']and not card_context['review']:return shares(design_routes().get(card_context['id'],''),card_context['id'])
  if t=='span'and any(c in a.get('class','').split()for c in ['show-card-copy','show-workmanship','photo-hint']):return ''
  if t in['button','a']and'data-quotation-design'in a:
   ident=a['data-quotation-design'];return shares(design_routes().get(ident,''),ident)
  if t=='div'and'design-actions'in a.get('class','').split():return '<div class="design-actions">'+shares(route)+'</div>'
  if t=='a'and'design-enquiry'in a.get('class','').split():return shares(route)
  # Detailed practical conditions have one home in the existing contextual
  # ordering guide;dedicated policy/FAQ authorities are never rewritten here.
  if main_service and t=='section'and a.get('id')=='standard-express':return '<span id="standard-express" tabindex="-1"></span>'
  if main_service and t=='section'and a.get('id')=='service-pricing':return '<details id="service-pricing" class="home-shell" data-commercial-guide="contextual-source" tabindex="-1"><summary>Prices,timing and ordering requirements</summary><p>Use the contextual Before You Order guide for this service’s current practical conditions. <a href="/payments/">Payments &amp; Express</a> · <a href="/faq/">Detailed questions and exceptions</a>.</p></details>'
  if route in {'/services/alterations/','/services/garment-care/'}and t=='section'and a.get('id')=='combined-arrangements':
   if seen_combined[0]:return ''
   seen_combined[0]=True
   return '<section id="combined-arrangements" class="home-shell"><h2>Combined repair and care</h2><p>Ask for both services for the same garment when needed. Each scope and the applicable combined charge are assessed and confirmed before work;selecting care does not authorize unpriced repairs. Practical charges are in Before You Order.</p></section>'
  if route=='/services/vip/'and t=='section'and a.get('id')in{'service-assessment','service-quotation','service-info-timing','service-handover'}:return '<span id="'+a['id']+'" tabindex="-1"></span><span id="'+a['id']+'-heading" tabindex="-1"></span>'
  if new_category and t=='section'and a.get('id')=='process':return '<span id="process" tabindex="-1"></span>'
  if new_category and t=='section'and a.get('id')=='fabric-and-fit':return '<section id="fabric-and-fit" class="home-shell"><h2>Fabric and fit</h2><p>Discuss comfort,appearance and the actual garment with the team before choosing cloth. <a href="/guides/fabrics/">Fabric advice</a> · <a href="/measurements/">Measurements and fitting help</a>. You can enquire before completing measurements.</p></section>'
  if new_category and t=='section'and a.get('id')=='pricing':return '<details id="pricing" class="home-shell"><summary>Quotation and completion</summary><p>This garment requires assessment and an individual quotation;ordinary suit,shirt or trouser prices are not automatically assigned. Discuss the preferred date and any special requirements with the team. <a href="/services/custom-tailoring/">Custom Tailoring ordering guide</a> · <a href="/faq/">Detailed service questions</a>.</p></details>'
 s=Edits(s,choose).result()
 if route in {'/collections/','/our-work/'}:
  # The finite grid reads only id/categoryIds. Full angle/detail metadata stays
  # in the on-demand shared viewer registry,not a second inline copy.
  def compact(match):
   data=json.loads(match[2]);minimal={'designs':[{'id':d['id'],'categoryIds':d.get('categoryIds',[])}for d in data['designs']]}
   return match[1]+json.dumps(minimal,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+match[3]
  s=re.sub(r'(<script id="showroom-data" type="application/json">)(.*?)(</script>)',compact,s,flags=re.S)
  # These are photo browsers,not the retained legacy selection questionnaire.
  # Receiving selection/request pages retain their data/controllers unchanged.
  s=re.sub(r'<script\b[^>]*id="designSelectionData"[^>]*>.*?</script>|<script\b[^>]*data-mr-selection-module[^>]*>.*?</script>|<link\b[^>]*data-mr-selection-style[^>]*>','',s,flags=re.S)
  if route=='/collections/':
   # Lightweight shell only;an existing basket is opened on deliberate Contact
   #→Request a Quote. No counter,form or catalogue download on photograph view.
   if not re.search(r'<body[^>]*data-universal-quotation',s):s=s.replace('<body ','<body data-universal-quotation ',1)
   if not re.search(r'<script[^>]*src="/assets/quotation-bootstrap.js',s):s=s.replace('</head>','<script src="/assets/quotation-bootstrap.js" defer></script></head>',1)
 s=re.sub(r'(<link\b[^>]*rel="apple-touch-icon"[^>]*href=")[^"]+',lambda m:m[1]+'/assets/images/favicon-192.png',s)
 if route=='/measurement-submission/':s=s.replace('<a href="/measurements/#tape-reading-guide">','<a data-measure-guide-open href="/measurements/#tape-reading-guide">')
 if route.startswith(('/clothing/','/mensuits/','/womensuits/'))or route=='/uniforms-group-orders/':
  title=re.search(r'<h1\b[^>]*>(.*?)</h1>',s,re.S)
  if title:
   text='Hello Mr Sewing. I would like to discuss '+unescape(re.sub('<[^>]+>','',title[1]))+'. '+('For a group, please advise on quantity, sizes, design, fabric, sample and preferred date. 'if route=='/uniforms-group-orders/'else'')+'https://mrsewingfashion.com'+route
   s=re.sub(r'(<a\b(?=[^>]*data-service-contact="whatsapp")[^>]*href=")[^"]*',lambda m:m[1]+escape('/whatsapp/?'+urlencode({'text':text}),quote=True),s)

 s=s.replace('Request This Design opens the configurator here; only Save selection saves an approved catalogue selection.','Use the small share icons to send the exact design link to Mr Sewing or share it elsewhere. An enquiry does not require saved selections.')
 s=s.replace('Request a design or discuss your own requirements; only an explicit Save selection adds a quotation item.','Share the exact photograph or discuss your own requirements; saved selections remain optional.')
 s=s.replace('Select a reference, review garment quantities, then choose fabric or ask for advice. Suitability and the quotation are confirmed after assessment.','Share this exact reference with Mr Sewing for advice,or share it elsewhere. A photograph is not a quotation,confirmed availability or an accepted order.')
 s=s.replace('Option B: 12-Point Body Measurements (in cm or inches)','Option B: Body measurement references (choose one unit)')
 s=re.sub(r'<script\b[^>]*src="/assets/v101-customer-review.js[^\"]*"[^>]*>\s*</script>|<link\b[^>]*href="/assets/v101-customer-review.css[^\"]*"[^>]*>','',s)
 if route in ['/measurements/','/measurement-submission/']and'id="tape-reading-guide"'not in s:
  guide='<section id="tape-reading-guide" class="home-shell measurement-beginner-guide"><h2>Read your tape before measuring</h2><p>Inches are recommended; centimetres are accepted. Choose one unit and keep it for the whole set. Start at zero,keep the tape level and comfortable without pulling it tight. Ask the team which measurement path is needed for your garment.</p><figure><img src="/assets/measurement-reading/tape-inches-cm.svg" width="760" height="290" alt="Accurate diagram showing whole inches,quarter,half and three-quarter markings,and centimetres divided into ten millimetres"><figcaption>IN means inches;CM means centimetres. 1in=2.54cm. 32¼in≈81.9cm;32½in≈82.6cm. Diagram spacing is illustrative,not a printable calibrated ruler.</figcaption></figure><figure><img src="/assets/measurement-reading/wrist.svg" width="520" height="220" alt="Schematic wrist with a tape around its circumference"><figcaption>Wrist:show the team the tape position and confirm whether body or finished-garment measurements are requested. Do not add an assumed fit allowance.</figcaption></figure><p>You can start an enquiry without measurements. <a href="/booking/">Ask for measurement or fitting assistance</a>.</p></section>'
  s=s.replace('</main>',guide+'</main>',1)
 if route=='/measurement-submission/'and'id="measurementUnit"'not in s:
  block='<fieldset class="measurement-unit-choice"><legend>Choose the unit for body measurements</legend><label for="measurementUnit">Measurement unit</label><select id="measurementUnit" name="Measurement Unit"><option value="">Choose before entering measurements</option><option value="in">Inches (recommended)</option><option value="cm">Centimetres</option></select><p><a href="/measurements/#tape-reading-guide">How to read an inch or centimetre tape</a>. Use one unit for this whole set. Garment-specific paths and missing requirements are confirmed with Mr Sewing; a ready-to-wear suit size is only a reference.</p><p id="measurementUnitSummary" role="status" aria-live="polite"></p></fieldset>'
  s=re.sub(r'(<div class="form-group">\s*<label for="m1">)',lambda m:block+m[1],s,count=1)
 if route=='/guides/fabrics/'and'id="fabric-beginner-help"'not in s:
  block='<section id="fabric-beginner-help" class="home-shell"><h2>Help me choose a fabric</h2><p>Start with how you will wear the garment. You do not need a fabric name to ask for advice.</p><div class="fabric-beginner-fields"><label>Garment or occasion <select data-fabric-help="occasion"><option value="">Not sure yet</option><option>Everyday or work clothing</option><option>Wedding or special occasion</option><option>Group clothing</option></select></label><label>What matters most? <select data-fabric-help="need"><option value="">Help me choose</option><option>Comfort in warm weather</option><option>Structure and formal appearance</option><option>Easy everyday wear</option></select></label><label>Appearance <select data-fabric-help="appearance"><option value="">Open to advice</option><option>Plain</option><option>Patterned or special</option></select></label></div><p>Standard Tier:cotton or polyester,Quality1,2 or3,subject to confirmation. Top Tier:wool,cashmere,linen and other confirmed premium fabrics,quoted individually. Exact composition,colour,availability and suitability are confirmed for the actual cloth.</p><button type="button" data-fabric-help-share>Ask for fabric advice on WhatsApp</button><p data-fabric-help-status role="status"></p><p><a href="#standard-collections">Explore optional fabric names,patterns and colours</a></p></section>'
  match=re.search(r'</h1>',s)
  if match:s=s[:match.end()]+block+s[match.end():]
 return s.replace('</head>','<link rel="stylesheet" href="/assets/v101-customer-review.css"><script src="/assets/v101-customer-review.js" defer></script></head>',1)
