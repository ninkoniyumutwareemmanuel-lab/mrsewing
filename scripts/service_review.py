"""Bounded shared presentation pass over existing approved service authorities.

No pricing, policies, forms, image associations or appointment rules are owned
here. Non-scoped pages and good existing social cards remain untouched.
"""
from pathlib import Path
from html import escape
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[1]
ROUTES={
 '/services/custom-tailoring/':'custom-tailoring','/services/alterations/':'alterations',
 '/services/garment-care/':'garment-care','/services/mobile-fitting/':'mobile-fitting',
 '/services/vip/':'vip','/services/express-tailoring/':'express',
 '/services/wedding-tailoring/':'wedding-tailoring','/services/graduation-tailoring/':'graduation-tailoring',
 '/services/garment-care/services/':'care-services','/services/garment-care/planning/':'care-planning',
 '/our-process/':'order-process','/made-to-measure/':'measurements'}
FAQ={
 'mobile-fitting':['onsite-package','mobile-confirm','onsite-payment'],
 'express':['express-request','express-details','express-delivery'],
 'wedding-tailoring':['wedding-enquiry','wedding-fittings','wedding-quote'],
 'graduation-tailoring':['graduation-reference','graduation-fitting','graduation-inclusions'],
 'care-services':['care-enquiry','care-preparation','care-timing'],
 'care-planning':['care-enquiry','care-handover','care-timing'],
 'order-process':['production-start','quotation-response-times'],
 'measurements':['online-measurements','locations']}
START='<!-- shared-service-review:start -->';END='<!-- shared-service-review:end -->'

def _section(title,body):return '<section class="release-section"><h2>'+escape(title)+'</h2>'+body+'</section>'
def _process(steps):
 return _section('How to begin','<ol class="service-steps">'+''.join('<li>'+('<strong>'+escape(s['title'])+'</strong><span>'+escape(s['description'])+'</span>'if isinstance(s,dict)else escape(s))+'</li>'for s in steps)+'</ol>')
def _related():
 from site_shell import destination,link
 return _section('Related services','<nav class="release-related" aria-label="Related service destinations">'+''.join(link(destination(k))for k in ['custom-tailoring','alterations','garment-care','mobile-fitting','curtains'])+'</nav>')
def _single_action(match):
 first=re.search(r'<(?:a|button)\b[\s\S]*?</(?:a|button)>',match[2])
 return match[1]+(first[0]if first else match[2])+match[3]
def _image(route,ident):
 if ident in {'wedding-tailoring','graduation-tailoring'}:
  from project_catalog import for_service
  projects=for_service(route)
  if not projects:return None,None
  image=projects[0]['images'][0]
  alt=projects[0]['title']+' — completed graduation project used as a ceremonial tailoring reference'
 else:
  key={'express':'custom-tailoring','care-services':'garment-care','care-planning':'garment-care','order-process':'custom-tailoring','measurements':'mobile-fitting'}.get(ident,ident)
  record=json.loads((ROOT/'_data/service-hero-images.json').read_text())['images'].get(key)
  if not record:return None,None
  image=record
  assert hashlib.sha256((ROOT/image['src'].lstrip('/')).read_bytes()).hexdigest()==image['sha256'],'Approved service image changed'
  alt='Illustrative service presentation — '+image['alt']
 return image,alt
def _social(source,route,ident):
 from site_seo import _Metadata,_replace_meta
 old=_Metadata(source).meta.get('og:image','')
 if old and 'logo'not in old.lower():return source
 image,alt=_image(route,ident)
 if not image:return source
 for name in ['og:image','twitter:image']:source=_replace_meta(source,name,'https://mrsewingfashion.com'+image['src'],property=name.startswith('og:'))
 for name in ['og:image:alt','twitter:image:alt']:source=_replace_meta(source,name,alt,property=name.startswith('og:'))
 for name,key in [('og:image:width','width'),('og:image:height','height')]:source=_replace_meta(source,name,str(image[key]),property=True)
 return _replace_meta(source,'twitter:card','summary_large_image')

def decorate(source,route):
 if route not in ROUTES or '<main'not in source or 'http-equiv="refresh"'in source:return source
 ident=ROUTES[route]
 source=re.sub(re.escape(START)+r'[\s\S]*?'+re.escape(END),'',source)
 source=re.sub(r'<!-- service-review-visual:start -->[\s\S]*?<!-- service-review-visual:end -->','',source)
 source=re.sub(r'(<div class="(?:service-hero-actions|p2-hero-actions)">)([\s\S]*?)(</div>)',_single_action,source,count=1)
 if ident in {'alterations','garment-care'}:
  # One illustrated enquiry area; the current review action and unique work choices
  # use the existing configurator. Remove repeated generic enquiry rows only.
  source=re.sub(r'<div class="service-hero-actions">[\s\S]*?</div>','',source,count=1)
  source=re.sub(r'<div class="service-contact-actions">[\s\S]*?</div>','',source)
  from build_homepage import Section
  parser=Section(source,'section',('class','mr-pricing-component'));parser.feed(source)
  if parser.markup:
   pricing=re.sub(r'<p><a\b[^>]*class="home-button home-button-gold"[^>]*>[\s\S]*?</a></p>','',parser.markup)
   source=source.replace(parser.markup,pricing,1)
 if ident=='vip':source=re.sub(r'<div class="service-contact-actions">[\s\S]*?</div>','',source)
 if ident=='mobile-fitting':source=re.sub(r'<button\b[^>]*>Prepare My On-site Request</button>','',source)
 parts=[]
 if ident=='graduation-tailoring':
  parts.append(_section('Academic attire is a separate request','<p>A graduation suit and academic gowns or caps are different garments. For an institution’s specification, quantities and sizes, <a href="/clothing/graduation-gowns-caps/">explore Graduation Gowns &amp; Caps enquiries</a>. A suit project does not establish who made a gown visible in its photograph.</p>'))
 if ident=='wedding-tailoring':
  parts.append(_section('Coordinate each garment','<p>Specify the groom’s suit, party clothing and any dress separately. <a href="/clothing/womens-dresses/">Discuss women’s occasion or bridal-dress requirements</a>, or <a href="/uniforms-group-orders/">prepare a group enquiry</a>. Reference styling does not create an included package.</p>'))
 if ident in {'alterations','garment-care'}:
  row=json.loads((ROOT/'_data/v1-service-improvements.json').read_text())[ident]
  parts.append(_section(row['heading'],'<ul>'+''.join('<li>'+escape(t)+'</li>'for t in row['items'])+'</ul><details><summary>'+escape(row['question'])+'</summary><p>'+escape(row['answer'])+'</p></details>'))
 from service_homepages import faq_section
 if ident in {'express','wedding-tailoring','graduation-tailoring'}:
  from build_journey import services
  record=next(s for s in services()if s['id']==ident)
  if ident in {'wedding-tailoring','graduation-tailoring'}:
   source=source.replace('Choose your tailoring service experience and design, then confirm the requirements and quotation for your occasion.',escape(record['intro']),1)
   if ident=='wedding-tailoring':source=re.sub(r'<h1[^>]*>Ceremony Tailoring</h1>',lambda _:'<h1>'+escape(record['title'])+'</h1>',source,count=1)
  parts.append(_process(record['steps']))
  parts.append(_section('What to share','<ul>'+''.join('<li>'+escape(s)+'</li>'for s in record['requirements'])+'</ul>'))
 if ident in {'care-services','care-planning'}:
  from service_landings import configuration
  parts.append(_process(configuration()['garment-care']['steps']))
  parts.append('<p><a href="/request/garment-care/" class="home-button home-button-gold">Request a Garment Care Quotation</a></p>')
 if ident in {'order-process','measurements'}:
  if ident=='measurements':
   from custom_tailoring_landing import content_data
   parts.append(_process(content_data()['process']['steps']))
  parts.append('<p><a href="/services/custom-tailoring/special-order/" class="home-button home-button-gold">Request a Quotation</a></p>')
 if ident=='vip':
  from service_landings import configuration
  record=configuration()['vip']
  # The older universal VIP FAQ has an unresolved people/duration threshold.
  # Use only the existing scoped VIP page's approved quotation/schedule text.
  rows=[('How is VIP assistance quoted?',record['pricing']),('How is the schedule confirmed?',record['timing']),('What should I include in my request?',record['requirementsIntro'])]
  parts.append(_section('VIP questions',''.join('<details class="service-information-detail"><summary>'+escape(q)+'</summary><p>'+escape(a)+'</p></details>'for q,a in rows)))
 if ident in FAQ:parts.append(faq_section(FAQ[ident],'Questions before you start','service-review-faq'))
 if ident in {'express','wedding-tailoring','graduation-tailoring','care-services','care-planning','order-process','measurements'}:parts.append(_related())
 if ident=='express':
  source=re.sub(r'<a class="home-button home-button-gold" href="/customer-information/#express">', '<a class="home-text-link" href="/customer-information/#express">',source)
  source=source.replace('<h2>Choose the Service You Need</h2>','<h2 id="express-service-choice">Choose the Service You Need</h2>')
  # One action selects the actual department; it never assumes a suit order.
  anchor='<p><a class="home-button home-button-gold" href="/services/express-tailoring/#express-service-choice">Choose Your Service</a></p>'
  if anchor not in source:source=re.sub(r'(</h1><p>[\s\S]*?</p>)',lambda m:m[0]+anchor,source,count=1)
 if ident in {'express','care-services','care-planning','order-process','measurements'}:
  image,alt=_image(route,ident)
  if image:
   from phase_one_image_delivery import attributes
   visual='<!-- service-review-visual:start --><figure class="service-review-visual"><img src="'+escape(image['src'],quote=True)+'" width="'+str(image['width'])+'" height="'+str(image['height'])+'" alt="'+escape(alt,quote=True)+'"'+attributes(image,'(min-width: 1000px) 680px, 90vw')+' loading="eager" decoding="async"><figcaption>Illustrative service presentation</figcaption></figure><!-- service-review-visual:end -->'
   source=re.sub(r'(<section class="release-intro">[\s\S]*?</section>)',lambda m:m[0]+visual,source,count=1)
  source=re.sub(r'<link[^>]*href="/assets/service-review.css"[^>]*>','',source)
  source=source.replace('</head>','<link rel="stylesheet" href="/assets/service-review.css"></head>',1)
 if parts:source=source.replace('</main>',START+'<div class="home-shell service-review-supplement">'+''.join(parts)+'</div>'+END+'</main>',1)
 return _social(source,route,ident)
