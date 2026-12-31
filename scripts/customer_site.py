"""Sanitised customer release driven by the owner's explicit 5 November decisions.
Internal source registers/reconciliations live outside the deployment root.
"""
from pathlib import Path
from html import escape,unescape
import json,re
import customer_guides as guides
from customer_navigation import breadcrumb
from urllib.parse import urlencode
ROOT=Path(__file__).resolve().parents[1]
DOMAIN='https://mrsewingfashion.com'
BASE='/services/custom-tailoring/'

def data():return json.loads((ROOT/'_data/customer-release.json').read_text())
def service_map():return {s['id']:s for s in data()['services']}
def link(url,label,cls='home-text-link'):return '<a class="'+cls+'" href="'+escape(url,quote=True)+'">'+escape(label)+'</a>'
def intro(title,text,label='Mr Sewing Fashion · Kigali, Rwanda'):
 return '<section class="release-intro"><p class="home-eyebrow">'+escape(label)+'</p><h1>'+escape(title)+'</h1><p>'+escape(text)+'</p></section>'
def section(title,paragraphs,id=None):
 from customer_information import expand
 return '<section class="release-section"'+(' id="'+escape(id,quote=True)+'"' if id else '')+'><h2>'+escape(title)+'</h2>'+''.join('<p>'+escape(expand(p))+'</p>' for p in (paragraphs if isinstance(paragraphs,list) else [paragraphs]))+'</section>'
def related():
 return ''
def hero(ident):
 s=service_map()[ident]
 image=json.loads((ROOT/'_data/service-hero-images.json').read_text())['images'][ident]
 assert (ROOT/image['src'].lstrip('/')).is_file(),image['src']
 responsive=__import__('phase_one_image_delivery').attributes(image,'(min-width: 1000px) 45vw, 100vw') if ident in {'custom-tailoring','alterations','garment-care'} else ''
 photo='<img src="'+escape(image['src'],quote=True)+'" width="'+str(image['width'])+'" height="'+str(image['height'])+'" alt="'+escape(image['alt'],quote=True)+'"'+responsive+' loading="eager" fetchpriority="high" decoding="async">'
 actions=[('/mensuits/','Explore Men’s Suits'),('/womensuits/','Explore Women’s Suits')] if ident=='custom-tailoring' else [(__import__('service_landings').whatsapp_url(ident),__import__('service_landings').contact_actions()['label'])]
 if ident=='custom-tailoring':actions.append((BASE+'special-order/','Special Tailoring'))
 return '<section class="service-hero" style="--hero-mobile-position:'+escape(image.get('mobilePosition','50% 50%'),quote=True)+'"><div class="service-hero-copy"><p class="service-breadcrumb" role="navigation" aria-label="Breadcrumb">'+link('/','Home','')+' / '+link('/services/','Services','')+'</p><p class="home-eyebrow">Our Service</p><h1>'+escape(s['title'])+'</h1><p>'+escape(s['intro'])+'</p><div class="service-hero-actions">'+''.join(link(u,t,'home-button home-button-gold') for u,t in actions)+'</div><ul class="service-features"><li><span aria-hidden="true">◇</span> Personal guidance</li><li><span aria-hidden="true">✂</span> Individually assessed</li><li><span aria-hidden="true">✓</span> Agreed quotation</li></ul></div><div class="service-hero-photo">'+photo+'</div></section>'
def frame(route,title,description,content,kind='WebPage',service=None):
 from custom_tailoring import component
 import shared_components as shared
 from homepage_resources import CSS as ICON_CSS
 # Dedicated clothing browse pages have their own complete service/p1/p2
 # section styles. The route family follows its owning catalogue configuration;
 # receiving forms, policy pages and other legacy templates keep the full CSS.
 browse_route=route==BASE or route in {c['route'] for c in __import__('universal_quotation').configuration()['categories']}
 frame_styles=shared.browse_component_css() if browse_route else shared.site_css()+'\n'+(ROOT/'_templates/homepage-phase1.css').read_text()
 seo=(json.loads((ROOT/'_data/public-page-seo.json').read_text()).get(route) if route in {BASE,'/suits/'} else None) or json.loads((ROOT/'_data/page-seo.json').read_text()).get(route.strip('/')+'.html')
 if seo:title,description=seo['title'],seo['description']
 else:title=title+' | Mr Sewing Fashion, Kigali'
 if route not in {'/terms-and-conditions/','/terms-and-conditions/review/'} and 'aria-label="Breadcrumb"' not in content and 'service-hero' not in content:content=breadcrumb([('Home','/'),(title.split(' | ')[0],None)])+content
 graph=[{'@type':kind,'@id':DOMAIN+route+'#page','name':title,'url':DOMAIN+route,'description':description,'isPartOf':{'@id':DOMAIN+'/#website'}},{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Home','item':DOMAIN+'/'},{'@type':'ListItem','position':2,'name':title.split(' | ')[0],'item':DOMAIN+route}]}]
 if route=='/about/':
  business=json.loads((ROOT/'_data/business.json').read_text());graph.append({'@type':'Organization','@id':business['@id'],**{k:business[k] for k in ['name','url','telephone','email','logo']},'alternateName':'Mr Sewing','parentOrganization':{'@type':'Organization','name':'NINKONIYUMUTWARE NEXUS LTD'}})
 if route=='/contact/':
  from build_contact import contact_schema
  graph.extend(n for n in contact_schema()['@graph'] if n.get('@type') in ['Organization','Place'])
 if service:graph.append({'@type':'Service','name':service['title'],'serviceType':service['title'],'url':DOMAIN+route,'provider':{'@id':DOMAIN+'/#organization'},'areaServed':'Kigali, Rwanda'})
 source=(ROOT/'_templates/custom-tailoring-page.html').read_text()
 values={'title':escape(title,quote=False),'title_attr':escape(title,quote=True),'description':escape(description,quote=True),'route':route,'content':'<div class="home-shell release-main">'+content+'</div>','header':component('header',route),'footer':(__import__('site_shell').minimal_footer() if route in {BASE,'/services/alterations/','/services/garment-care/'} else component('footer'))+'<script src="/assets/request-context.js" defer></script>','schema':json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c'),'styles':frame_styles+'\n'+ICON_CSS}
 for key,value in values.items():source=source.replace('{{'+key+'}}',value)
 if route in {BASE,'/suits/'}:
  image=json.loads((ROOT/'_data/service-hero-images.json').read_text())['images']['custom-tailoring']
  for key,value in {'og:image':DOMAIN+image['src'],'og:image:width':str(image['width']),'og:image:height':str(image['height']),'og:image:alt':image['alt'],'twitter:image':DOMAIN+image['src'],'twitter:image:alt':image['alt']}.items():
   source=re.sub(r'(<meta\b[^>]*(?:property|name)="'+re.escape(key)+r'"[^>]*content=")[^"]*',lambda m:m[1]+escape(value,quote=True),source)
 source=source.replace('class="tailoring-page"','class="tailoring-page customer-site"').replace('/assets/custom-tailoring.js','/assets/customer-site.js').replace('</head>','<link rel="stylesheet" href="/assets/customer-site.css"></head>')
 if route in {'/terms-and-conditions/','/terms-and-conditions/review/'}:source=source.replace('</head>','<link rel="stylesheet" href="/assets/terms-reader.css?v=r55-20261121"></head>',1)
 if service and service['id']!='custom-tailoring':source=source.replace('</head>','<link rel="stylesheet" href="/assets/service-landings.css?v=20261126"></head>',1)
 assert not re.search(r'{{\w+}}',source)
 if route in {BASE,'/suits/','/services/alterations/','/services/garment-care/','/services/mobile-fitting/','/services/vip/','/customer-information/','/payments/','/benefits/','/delivery-and-collection/','/mensuits/','/womensuits/'}:
  source=source.replace('</style>',__import__('service_options').styletext()+'\n'+__import__('service_homepages').styletext()+'\n'+__import__('service_information').styletext()+'</style>',1)
 if route in {BASE,'/services/alterations/','/services/garment-care/'}:
  source=source.replace('</head>','<link rel="stylesheet" href="/assets/phase-one-pages.css?v=20261202"><script src="/assets/phase-one-pages.js?v=20261202" defer></script></head>',1)
 if route in {'/services/alterations/','/services/garment-care/','/services/mobile-fitting/'}:
  source=source.replace('</style>',__import__('service_catalogue').styletext()+'\n</style>',1)
 if route==BASE:source=__import__('custom_tailoring_mobile').decorate(source)
 if route=='/suits/':
  source=__import__('announcement_bar').decorate(source)
  source=__import__('suits_review').decorate(source)
 return source

def service_page(ident):
 s=service_map()[ident]
 if ident=='custom-tailoring':
  body=__import__('custom_tailoring_landing').render(s,hero)
  return frame(s['route'],s['title'],s['intro'],body,service=s)
 body=__import__('service_landings').content(s,hero,link)
 return frame(s['route'],s['title'],s['intro'],body,service=s)

def overview():
 from site_shell import configuration
 principal=configuration()['serviceNavigation']
 body=intro('Our Services','Custom tailoring, alterations and repairs, and garment care in Kigali. Discuss the service that fits your requirements.')+'<div class="release-cards">'
 for ident in principal:
  s=service_map()[ident]
  body+='<article class="release-card"><h2>'+escape(s['title'])+'</h2><p>'+escape(s['intro'])+'</p>'+link(s['route'],'Explore Service','home-button home-button-gold')+'</article>'
 body+='</div>'+__import__('service_experience').onsite('custom-tailoring')+'<p>For individually assessed premium assistance, '+link('/services/vip/','explore VIP Services','')+'.</p>'
 return frame('/services/','Tailoring & Garment Services','Explore Mr Sewing Fashion custom tailoring, alterations, repairs and garment care in Kigali, with optional on-site assistance.',body)

def design_choice():return standard().replace(DOMAIN+BASE+'standard-order/',DOMAIN+BASE+'design-choice/')

def standard():
 body=breadcrumb([('Home','/'),('Custom Tailoring & Suits',BASE),('Suit Categories',None)])+intro('Choose Your Suit Category','Explore approved website designs, or share your own inspiration using the Special Order alternative within either gallery.')+'<div class="release-cards">'
 for title,src,route,alt in [("Men’s Suits",'/r7.jpeg','/mensuits/','Approved Mr Sewing light-grey jacket and navy-trouser tailoring photograph'),("Women’s Suits",'/h2.jpeg','/womensuits/','Approved Mr Sewing off-white graduation tailoring photograph')]:
  body+='<article class="release-card"><img src="'+src+'" width="'+('2048' if 'r7' in src else '750')+'" height="'+('2056' if 'r7' in src else '938')+'" alt="'+alt+'" loading="lazy" decoding="async"><h2>'+title+'</h2>'+link(route,'Explore '+title,'home-button home-button-gold')+'</article>'
 return frame(BASE+'standard-order/','Men’s & Women’s Suit Design Selection','Browse the two approved suit design categories.',body+'</div>')

def fabric_page():
 body=breadcrumb([('Custom Tailoring & Suits',BASE),('Selected Designs',BASE+'selected-designs/'),('Choose Your Fabric',None)])+intro('Choose Your Fabric','Tell us how you would like to arrange the fabric for your selected designs.')+'<div data-shared-design-summary></div><form id="fabricChoiceForm"><fieldset><legend>Your Fabric Preference</legend>'+''.join('<label class="fabric-choice"><input type="radio" name="sharedFabricChoice" value="'+value+'" required> '+label+'</label>' for value,label in [('now','Choose a Fabric'),('advice','Help Me Choose'),('own','Use My Own Fabric')])+'</fieldset><p class="request-note">Your preference applies to this enquiry. We assess fabric suitability for each garment.</p><p id="fabric-choice-status" role="status" aria-live="polite"></p><div class="request-actions"><button type="submit" class="home-button home-button-gold" data-fabric-preference-continue>Continue</button></div></form><noscript><p>Enable JavaScript to carry your selected designs through fabric preferences and quotation.</p></noscript>'
 from portfolio_requests import model as portfolio_model
 body+='<script id="requestDesignMedia" type="application/json">'+json.dumps(__import__('selected_designs').design_media(),ensure_ascii=False).replace('<','\\u003c')+'</script><script src="/assets/selected-design.js" defer></script><script id="portfolioRequestData" type="application/json">'+json.dumps(portfolio_model(),ensure_ascii=False).replace('<','\\u003c')+'</script>'+guides.script()
 return frame(BASE+'fabric/','Choose Fabric or Request Advice','Choose an illustrative fabric reference or request advice before your suit quotation enquiry.',body)

def subscription():
 return frame('/services/vip/subscription/','VIP Subscription Enquiries','Request an individually assessed quotation for garment-care and alterations subscription needs.',breadcrumb([('Home','/'),('VIP Services','/services/vip/'),('VIP Subscription',None)])+intro('VIP Subscription','Tell us about your garment care and alterations needs. Our team will assess your request and prepare a personalised quotation. No subscription, contract, price or payment is confirmed by an enquiry.')+'<p>'+link('/request/vip-subscription/','VIP Subscription Enquiry','home-button home-button-gold')+'</p>')

def fields(kind,service_id=None):
 if kind=='quotation' and service_id in {'alterations','garment-care'}:
  return __import__('service_request_fields').render_fields(service_id)
 if kind=='consultation':
  from consultation_form import fields as consultation_fields
  return consultation_fields()
 def input_(id,label,name=None,type='text',required=False,extra=''):
  return '<div><label for="'+id+'">'+label+(' <small>(required)</small>' if required else ' <small>(optional)</small>')+'</label><input id="'+id+'" name="'+(name or label)+'" type="'+type+'"'+(' required' if required else '')+' '+extra+'></div>'
 body='<div class="request-fields">'+input_('requestName','Full name','Full Name',required=True,extra='autocomplete="name" maxlength="160"')+input_('requestPhone','Phone / WhatsApp','Phone Number','tel',True,'autocomplete="tel" inputmode="tel" maxlength="40"')+input_('requestEmail','Email address','Email Address','email',extra='autocomplete="email" maxlength="254"')
 if kind=='quotation' and service_id in {'vip','mobile-fitting'}:
  body+=input_('requestLocation','Country,neighbourhood or assistance address','Location',required=True,extra='maxlength="160"')+input_('requestDate','Preferred appointment date','Preferred Date','date',extra='aria-describedby="request-guidance"')
  body+='<input type="hidden" id="requestQuantity" name="Quantity" value="1"><input type="hidden" id="requestGarment" name="Garment Type" value="Professional assistance enquiry">'
  if service_id=='vip':body+=input_('requestVIPAssistance','Personal guidance or assistance needed','VIP Assistance',required=True,extra='maxlength="300"')+input_('requestOccasion','Occasion or purpose','Occasion or Purpose',extra='maxlength="300"')
  else:body+=input_('requestAssistance','Assistance needed','Assistance Type',required=True,extra='maxlength="180"')+input_('requestTime','Preferred start time (Kigali)','Preferred Time','time')+input_('requestParticipants','Expected participants','Participants','number',extra='min="1" step="1"')
  return body+'</div><div><label for="requestMessage">Describe the assistance and any relevant appointment requirements <small>(required)</small></label><textarea id="requestMessage" name="Customer Message" rows="4" maxlength="4000" required></textarea></div>'
 if kind=='quotation':body+=input_('requestLocation','Country or location','Location',required=True,extra='maxlength="160"')+input_('requestQuantity','Number of garments','Quantity','number',True,'min="1" step="1" value="1"')+input_('requestDate','Preferred date','Preferred Date','date',extra='aria-describedby="request-guidance"')+'<div data-custom-only><label for="requestFabric">Fabric preferences (optional)</label><input id="requestFabric" name="Fabric Preferences" maxlength="200"></div><div data-measurement><label for="requestMeasurements">Measurements</label><select id="requestMeasurements" name="Measurements"><option>Not sure yet</option><option>Have measurements</option><option>Need measurement guidance</option></select></div>'
 if kind=='consultation':body+=input_('requestDate','Preferred consultation date','Preferred Consultation Date','date')+input_('requestTime','Preferred consultation time (Kigali)','Preferred Consultation Time','time',extra='min="09:00" max="17:00"')+input_('requestAdditional','Additional information','Additional Information',extra='maxlength="1000"')
 if kind=='refund':body+=input_('requestReference','Order or quotation reference','Order Reference',extra='maxlength="160"')
 if kind=='quotation':
  body+=('<div><label for="requestGarment">Garment type (required)</label><select id="requestGarment" name="Garment Type" required><option value="">Select your garment</option><option>Men’s Suits</option><option>Women’s Suits</option><option value="other">Other Clothing — Specify Your Garment</option></select><div id="otherGarmentField" hidden><label for="requestOtherGarment">Describe your garment (required)</label><input id="requestOtherGarment" name="Other Garment" maxlength="160" disabled></div></div>' if service_id=='garment-care' else input_('requestGarment','Garment type or category','Garment Type',extra='maxlength="160"'))
  if service_id in ['garment-care','alterations']:body+=input_('requestCondition','Garment condition or work required','Garment Condition',extra='maxlength="300"')
  if service_id=='garment-care':body+='<div><label for="requestCollection">Collection or delivery preference (optional)</label><select id="requestCollection" name="Handover Preference"><option>Discuss arrangements</option><option>Request collection assessment</option><option>Request delivery assessment</option></select></div>'
  if service_id=='vip':body+=input_('requestVIPAssistance','Requested VIP assistance','VIP Assistance',required=True,extra='maxlength="300"')+input_('requestOccasion','Occasion or purpose','Occasion or Purpose',extra='maxlength="300"')
  if service_id=='mobile-fitting':body+=input_('requestAssistance','Type of assistance','Assistance Type',required=True,extra='maxlength="180"')+input_('requestTime','Preferred time (Kigali)','Preferred Time','time')+input_('requestParticipants','Participants','Participants','number',extra='min="1" step="1"')+input_('requestEvent','Event details','Event Details',extra='maxlength="300"')
 return body+'</div><div><label for="requestMessage">'+('Describe the issue, relevant dates, remedy requested and any supporting information' if kind=='refund' else 'Consultation purpose' if kind=='consultation' else 'Describe the alteration or repair you need' if service_id=='alterations' else 'Describe the care or cleaning you need' if service_id=='garment-care' else 'Describe your VIP requirements' if service_id=='vip' else 'Describe your garment or design requirements' if kind=='quotation' else 'How Can We Help You?')+' <small>(required)</small></label><textarea id="requestMessage" name="Customer Message" rows="5" maxlength="4000" required></textarea></div>'

def request_form(kind='quotation',special=False,service_id=None):
 existing=(ROOT/'_templates/homepage-quotation.html').read_text();action=unescape(re.search(r'<form[^>]*action="([^"]+)"',existing)[1]);key=unescape(re.search(r'name="access_key" value="([^"]+)"',existing)[1]);assert action=='https://api.web3forms.com/submit'
 body='<section class="release-section" aria-labelledby="request-title"><h2 id="request-title">'+('Refund Request' if kind=='refund' else 'Tell Us About Your Design' if special else 'Your Request')+'</h2><p id="request-guidance">'+('Your request is for human review, not automatic refund approval. Describe available documentation; do not enter payment PINs, full card details or ID scans.' if kind=='refund' else 'Your consultation preferences require review. Submission does not confirm an appointment, service, order or quotation.' if kind=='consultation' else 'This enquiry is for assessment and quotation. A preferred date is not confirmed, and measurements are not required to begin.')+'</p><noscript><p>JavaScript is required for selection review and confirmed submission. Please use the official contact details on the Contact page instead.</p></noscript><form id="customerRequestForm" data-kind="'+kind+'" data-special="'+str(special).lower()+'" data-service="'+(service_id or '')+'" action="'+escape(action,quote=True)+'" method="post"><input type="hidden" name="access_key" value="'+escape(key,quote=True)+'"><input type="hidden" name="subject" value="'+('Refund Review' if kind=='refund' else 'Customer Support' if kind=='support' else 'Consultation Request' if kind=='consultation' else 'Quotation Request')+' - Mr Sewing Fashion"><input type="hidden" name="from_name" value="Mr Sewing Website"><div class="honey-field" aria-hidden="true"><label for="requestWebsite">Leave empty</label><input id="requestWebsite" name="botcheck" tabindex="-1" autocomplete="off"></div>'
 if kind=='consultation':body+='<script src="/assets/consultation.js" defer></script>'
 if kind!='refund':
  body+='<fieldset><legend>'+('Service details' if kind=='quotation' else 'Consultation service' if kind=='consultation' else 'Support topic')+'</legend>'
  if kind in ['support','consultation']:body+='<label for="requestService">Service'+(' (required)' if kind=='consultation' else '')+'</label><select id="requestService" name="Service"'+(' required' if kind=='consultation' else '')+'>'+('<option value="">Select a service</option>' if kind=='consultation' else '')+''.join('<option value="'+s['id']+'">'+escape(s['title'])+'</option>' for s in __import__('enquiry_options').options())+'</select>'
  else:
   body+='<input type="hidden" id="requestService" name="Service" value="'+(service_id or 'custom-tailoring')+'"><input type="hidden" id="requestExperience" name="Service Experience" value="'+('vip' if service_id=='vip' else 'standard')+'"><input type="hidden" id="requestOrder" name="Design Order Type" value="'+('special' if special else 'standard')+'"><p id="requestContextSummary"></p><p class="portfolio-context" id="portfolioRequestContext" hidden></p><input type="hidden" id="requestSuitCategory" name="Suit Category"><div data-standard-design><label for="requestDesign">Selected design record</label><input id="requestDesign" name="Design Reference" readonly><div id="selectedDesignPreview" hidden></div><a data-edit-designs href="/services/custom-tailoring/">Add or Change Designs</a></div><div data-custom-only><label for="requestFabricChoice">Fabric Selection or Assistance</label><select id="requestFabricChoice" name="Fabric Choice"><option value="advice">I would like help choosing my fabric.</option><option value="now">Choose Fabric</option><option value="own">I Have My Own Fabric</option></select><div id="requestFabricReferenceField"><label for="requestFabricSelection">Choose Fabric</label><select id="requestFabricSelection" name="Selected Fabric"><option value="">Select a fabric</option>'+guides.options()+'</select><p class="request-note">We will confirm the fabric, availability and final price with you.</p></div></div><p data-standard-design><a class="request-back" href="/services/custom-tailoring/fabric/">Edit Fabric Selection</a></p><label for="requestPriority">Production priority</label><select id="requestPriority" name="Order Priority"><option value="standard">Standard Priority</option><option value="express">Express Priority</option></select><label class="request-check"><input type="checkbox" id="requestAfterHours" name="After-hours Request" value="Requested">Request after-hours availability (17:00–22:00 Kigali time)</label><p id="priority-guidance" class="request-note"></p>'
   if special:body+='<div><label for="requestCategory">Garment category (optional)</label><select id="requestCategory" name="Originating Suit Category"><option value="">Not specified</option><option value="men">Men’s Suits</option><option value="women">Women’s Suits</option></select></div>'
  body+='</fieldset>'
 if service_id in {'alterations','garment-care'}:body=body.replace('Send Your Design Pictures on WhatsApp','Share photos of your existing garment on WhatsApp')
 if special:body=body.replace('<p data-standard-design><a class="request-back" href="/services/custom-tailoring/fabric/">Edit Fabric Selection</a></p>','')
 if kind=='quotation' and special:body+='<p>After reviewing your request, our team may contact you on WhatsApp to discuss your design and request reference pictures if needed. No photograph upload is required to submit.</p>'
 if kind=='quotation' and not special:body+='<aside id="designPictureSharing" hidden><button type="button" id="shareDesignPictures" class="home-button home-button-gold">Send Your Design Pictures on WhatsApp</button><p>Attach your photographs in WhatsApp and press Send. Pictures are not sent automatically. You can submit the quotation details first.</p></aside>'
 body+=fields(kind,service_id)+'<label class="request-check"><input id="requestConsent" name="Consent" type="checkbox" value="Read and requested review" required><span>'+('I agree to the '+link('/terms-and-conditions/current/','Terms & Conditions','')+' and have read the '+link('/privacy-policy/','Privacy Policy','') if kind in ['quotation','consultation'] else 'I have read the '+link('/privacy-policy/','Privacy Policy',''))+'. I am requesting human review, not automatic acceptance.</span></label><button type="button" id="reviewRequest" class="home-button home-button-gold" disabled>Continue</button></form><section id="requestReview" hidden aria-labelledby="review-title"><h2 id="review-title" tabindex="-1">Review Your Request</h2><dl id="reviewDetails"></dl><p>No order, appointment, payment or refund is confirmed by submitting.</p><div class="request-actions"><button id="editRequest" type="button" class="home-button">Back</button><button id="sendRequest" type="submit" disabled form="customerRequestForm" class="home-button home-button-gold">Submit '+('Refund Request' if kind=='refund' else 'Quotation Request' if kind=='quotation' else 'Consultation Request' if kind=='consultation' else 'Support Request')+'</button></div></section><p id="requestStatus" role="status" aria-live="polite"></p><section id="requestSuccess" hidden tabindex="-1" role="status"><h2>Request Submitted for Review</h2><p>The submission service accepted your request. This is not confirmation of an order, appointment, production start, payment or refund approval. Our team will review the details.</p></section></section>'
 if kind=='consultation':body=body.replace('No order, appointment, payment or refund is confirmed by submitting.','No appointment, service, order or quotation is confirmed by submitting.').replace('The submission service accepted your request. This is not confirmation of an order, appointment, production start, payment or refund approval. Our team will review the details.','The submission service accepted your consultation request for review. This does not confirm an appointment, service, order or quotation. Our team will review your preferences.')
 # Only publication-authorised references may be included in an enquiry.
 from build_collections import load,design_name,design_route
 designs=load()[0]
 from suit_references import assignment,model as suit_model
 from portfolio_requests import model as portfolio_model
 media=__import__('selected_designs').design_media();portfolio=portfolio_model()
 if kind!='quotation':
  media={id:{k:v[k] for k in ['name','image','route']} for id,v in media.items()}
  portfolio={id:{k:v[k] for k in ['name','designRef','route','image']+(['category','suitCategory'] if assignment(v['designRef']) else [])} for id,v in portfolio.items()}
 body+='<script id="requestDesignMedia" type="application/json">'+json.dumps(media,ensure_ascii=False).replace('<','\\u003c')+'</script>'+('<script src="/assets/selected-design.js" defer></script>' if kind=='quotation' else '')
 body+='<script id="portfolioRequestData" type="application/json">'+json.dumps(portfolio,ensure_ascii=False).replace('<','\\u003c')+'</script>'
 body+='<script id="requestSuitCategories" type="application/json">'+json.dumps({d['id']:{'id':assignment(d['id'])['id'],'gender':assignment(d['id'])['gender']} for d in designs if assignment(d['id'])}).replace('<','\\u003c')+'</script>'
 body+='<script id="requestBackendConfig" type="application/json">'+json.dumps(json.loads((ROOT/'_data/customer-request-backend.json').read_text())).replace('<','\\u003c')+'</script><script src="/assets/request-storage.js" defer></script><script src="/assets/customer-refinements.js" defer></script>'
 if kind=='quotation':body+=__import__('quotation_commercial').script()
 if service_id in {'alterations','garment-care'}:body=body.replace('Send Your Design Pictures on WhatsApp','Share photos of your existing garment on WhatsApp')
 if service_id in {'vip','mobile-fitting'}:
  from commercial_policy import Edits
  body=Edits(body,lambda t,a:'' if any(k in a for k in ['data-standard-design','data-custom-only','data-measurement'])or a.get('id')=='designPictureSharing'else None).result()
  body=body.replace('<form id="customerRequestForm"','<form data-v101-assistance="true" id="customerRequestForm"')
 return body+'<script src="/assets/request-draft.js" defer></script><script id="requestDesigns" type="application/json">'+json.dumps({d['id']:suit_model()['references'].get(d['id'],{}).get('label') or design_name(d) for d in designs},ensure_ascii=False).replace('<','\\u003c')+'</script>'+guides.script()

def request_page(special=False):
 route=BASE+'special-order/' if special else '/request/'
 body=breadcrumb([('Home','/'),('Custom Tailoring & Suits',BASE),('Special Tailoring' if special else 'Quotation Request',None)])+intro('Special Tailoring Request' if special else 'Your Quotation Request','Describe your requirements for assessment. Review the details before submitting; an enquiry does not confirm a production order.')+'<ol class="request-progress" aria-label="Request steps"><li>Design & fabric preference</li><li>Priority</li><li>Customer details</li><li>Review</li></ol>'+request_form(special=special)
 if special:body=body.replace('<ol class="request-progress"', '<p class="special-contact-action">'+link(__import__('service_landings').whatsapp_url('special-order'),'Contact Us on WhatsApp','home-button home-button-gold')+'</p><ol class="request-progress"',1)
 return frame(route,'Special Order Design Enquiry' if special else 'Your Service Quotation Request','Review design, fabric preferences, priority and contact details before sending a quotation enquiry.',body)

def information(route):
 from service_information import dedicated_pages, render_destination
 if route in dedicated_pages() or route in {'/benefits/','/delivery-and-collection/'}:
  config = dedicated_pages().get(route) or data()['pages'][route]
  return frame(route,config['title'],config.get('description',config.get('intro','')),render_destination(route))
 if route=='/customer-information/':
  from service_information import configuration,render_hub
  info=configuration()
  return frame(route,info['title'],info['description'],render_hub())
 if route=='/terms-and-conditions/':
  if (ROOT/'_data/effective-terms.json').exists():return __import__('terms_reader').production_terms_html(root=ROOT)
  from terms_reader import render
  return frame(route,'Terms PDF — Protected Staging Review','Review the unactivated Terms PDF; current effective customer Terms remain unchanged.',render())
 if route=='/terms-and-conditions/review/':
  from terms_reader import render
  return frame(route,'Terms PDF — Protected Staging Review','Review the unactivated Terms PDF; current effective customer Terms remain unchanged.',render())
 d=data()['pages'][route];body=breadcrumb([('Home','/'),(d['title'],None)])+intro(d['title'],'Discover materials, textures, patterns and colours for your next custom-made garment.' if route=='/guides/fabrics/' else d['intro'])
 if route=='/guides/fabrics/':
  body+=guides.fabric_guide()
  from selected_designs import design_media
  from portfolio_requests import model as portfolio_model
  body+='<script id="requestDesignMedia" type="application/json">'+json.dumps(design_media()).replace('<','\\u003c')+'</script><script id="portfolioRequestData" type="application/json">'+json.dumps(portfolio_model()).replace('<','\\u003c')+'</script><script src="/assets/selected-design.js" defer></script>'
 if route=='/measurements/':body+=guides.measurements()
 old=json.loads((ROOT/'_data/policy-pages.json').read_text()).get(route.strip('/'),{});oldids=[s['id'] for s in old.get('sections',[])]+list(old.get('legacyAnchors',{}))
 used=set();nav=[]
 for i,s in enumerate(d['sections']):
  ident='locations-heading' if route=='/contact/' and s['title']=='Location' else 'hours-heading' if route=='/contact/' and s['title']=='Hours' else s['id'];used.add(ident);nav.append((ident,s['title']))
 # No repeated jump-navigation bar; section information and anchors stay intact.
 targets={
 '/terms-and-conditions/':{'about':1,'orders':3,'services':8,'pricing':2,'bookings':2,'timelines':6,'design':5,'responsibilities':5,'delivery':8,'returns':10,'photos':12,'contact':7},
 '/refund-policy/':{'scope':1,'before':5,'after':5,'deposit':5,'changes':5,'fit':3,'ours':2,'visits':2,'collection':2,'review':2,'contact':2},
 '/privacy-policy/':{'who':1,'collect':2,'how':3,'why':6,'share':3,'photos':4,'website':5,'rights':7,'contact':7}}.get(route,{})
 for alias,dest in old.get('legacyAnchors',{}).items():targets[alias]=targets.get(dest,1)
 for s,(ident,_) in zip(d['sections'],nav):
  if route=='/guides/fabrics/':continue
  if route=='/guides/fabrics/' and s['title']=='Reference pictures are not stock guarantees':continue
  anchors=''.join('<span class="legacy-anchor" id="'+escape(a,quote=True)+'" aria-hidden="true"></span>' for a in dict.fromkeys(oldids) if a not in used and str(targets.get(a,1))==s['id'])
  body+=anchors+section(s['title'],s['paragraphs'],ident)
 if route=='/measurements/':body+='<p>'+link('/measurement-submission/','Submit Measurements','home-button home-button-gold')+'</p>'
 if route=='/refund-policy/':body+=request_form('refund')
 if route=='/customer-support/':body+=request_form('support')
 if route=='/contact/' or route=='/customer-support/':body+='<section class="release-section"><h2>Official Contacts</h2>'+link('tel:+250787411501','+250 787 411 501')+link('mailto:mrsewingfashiondesigner@gmail.com','mrsewingfashiondesigner@gmail.com')+link('https://wa.me/250787411501','WhatsApp Mr Sewing')+'</section>'
 if route=='/about/':body+='<div class="release-logo"><img src="/assets/images/mr-logo-480.webp" width="1244" height="802" alt="Official Mr Sewing Fashion logo" decoding="async"></div>'
 if route=='/refund-policy/':
  from refund_page import decorate as refund_decorate
  html=frame(route,d['title'],d['intro'],refund_decorate(body+related()))
  return html.replace('class="home-shell release-main"','class="refund-v2"',1)
 if route=='/privacy-policy/':
  from privacy_page import decorate
  html=frame(route,d['title'],d['intro'],decorate(body+related()))
  return html.replace('class="home-shell release-main"','class="privacy-v2"',1)
 return frame(route,d['title'],d['intro'],body+related())

def process_page(route):
 if route=='/our-process/':return frame(route,'How Your Order Works','Understand quotation, acceptance, payment, sourcing, confirmation, production and handover.',intro('How Your Order Works','From enquiry to an individually confirmed service.')+''.join(section(s['title'],s['paragraphs']) for s in data()['pages']['/customer-information/']['sections'] if s['id'] in {'1','2'})+__import__('service_information').links(topics=['payments','delivery','contact']))
 return frame(route,'Made-to-Measure Tailoring','Plan your design, measurements, fittings and quotation with Mr Sewing Fashion.',intro('Made Around Your Measurements','Start with a design and preferences. Consultation and measurements are arranged where applicable; feasibility, fabric and the quotation are confirmed before production.')+related())

def enquiry_receipt_page():
 # Direct entry is not submission evidence. The consent-bound receipt controller
 # replaces these hooks only after the existing provider-accepted handoff.
 body='<section class="release-intro" aria-labelledby="receipt-title"><h1 id="receipt-title" data-enquiry-receipt-heading>Request Status</h1><p data-enquiry-receipt-message>Opening this page does not submit a request.</p><p data-enquiry-receipt-note>Return to your request to review or submit your enquiry.</p><p>'+link('/contact/','Contact Us')+'</p></section>'
 source=frame('/enquiry-received/','Request Status','Review the acknowledgement of a Mr Sewing Fashion enquiry.',body)
 return source.replace('</head>','<meta name="referrer" content="no-referrer"></head>',1)

def extra_routes():return ['/request/vip-subscription/','/media-kit/','/services/vip/','/services/vip/subscription/',BASE+'fabric/','/guides/fabrics/','/customer-information/','/payments/','/delivery-and-collection/','/benefits/','/customer-support/','/request/',BASE+'design-choice/']
def outputs():
 from whatsapp_consent import page as whatsapp_page
 out={ROOT/r.strip('/')/'index.html':information(r) for r in extra_routes() if r in data()['pages'] or r in __import__('service_information').dedicated_pages()}
 for slug in guides.showroom_routes():
  route='/guides/fabrics/'+slug+'/'
  title=slug.capitalize()+' Collection'
  desc='Explore '+title+' fabric types, characteristics, patterns and colours at Mr Sewing Fashion in Kigali.'
  content=breadcrumb([('Home','/'),('Fabric Guide','/guides/fabrics/'),(title,None)])+intro(title,desc)+__import__('fabric_collections').detail_template(slug)
  out[ROOT/route.strip('/')/'index.html']=frame(route,title,desc,content)
 out[ROOT/'whatsapp/index.html']=whatsapp_page()
 out[ROOT/'enquiry-received/index.html']=enquiry_receipt_page()
 # An explicit authenticated review destination, never the effective customer Terms.
 out[ROOT/'terms-and-conditions/review/index.html']=information('/terms-and-conditions/review/')
 from build_collections import load,design_route
 from suit_references import assignment,category_label,model
 from portfolio_requests import model as portfolio_model
 portfolio=portfolio_model()
 out[ROOT/'_data/portfolio-request-allowlist.json']=json.dumps(portfolio,ensure_ascii=False,indent=2)+'\n'
 out[ROOT/'_data/request-reference-allowlist.json']=json.dumps({d['id']:{'name':model()['references'].get(d['id'],{}).get('label',d['name']),'image':d['images'][0]['src'],'route':design_route(d),'audience':d['gender'],'images':[{k:i[k] for k in ['src','alt','width','height']}|{'url':__import__('selected_designs').image_url(i['src'])} for i in d['images']],**({'category':category_label(assignment(d['id'])),'audience':assignment(d['id'])['gender']} if assignment(d['id']) else {})} for d in load()[0]},ensure_ascii=False,indent=2)+'\n'
 refs=json.loads(out[ROOT/'_data/request-reference-allowlist.json'])
 out[ROOT/'functions/_lib/fabric-preferences.js']='/* Generated from approved illustrative colour preferences; no stock claims. */\nexport const colours='+json.dumps({c['id']:{'name':c['name'],'hex':c['hex']} for c in json.loads((ROOT/'_data/fabric-colours.json').read_text())['colours']},ensure_ascii=False)+';\nexport const patterns='+json.dumps(__import__('fabric_collections').patterns(),ensure_ascii=False)+';\n'
 out[ROOT/'scripts/edge/request-data.mjs']='/* Generated from publication-gated references; no customer data. */\nexport const references='+json.dumps(refs,ensure_ascii=False).replace('<','\\u003c')+';\nexport const portfolio='+json.dumps(portfolio,ensure_ascii=False).replace('<','\\u003c')+';\nexport const fabrics='+json.dumps(guides.request_fabrics(),ensure_ascii=False).replace('<','\\u003c')+';\n'
 out[ROOT/'staff/customer-requests/index.html']=frame('/staff/customer-requests/','Customer Requests','Authorised staff review of privately submitted enquiries.',intro('Customer Requests','Authorised Mr Sewing Fashion staff only.')+'<p id="staffStatus" role="status">Loading secure request service…</p><div id="staffRequests"></div><script src="/assets/staff-requests.js" defer></script>')
 out[ROOT/'assets/staff-requests.js']=(ROOT/'_templates/staff-requests.js').read_text()
 out[ROOT/'assets/request-uploads.js']=(ROOT/'_templates/request-uploads.js').read_text()
 out[ROOT/'assets/customer-interactions.js']=(ROOT/'_templates/customer-interactions.js').read_text().replace('/*meta-pixel-config*/null',json.dumps(json.loads((ROOT/'_data/meta-pixel.json').read_text()),separators=(',',':')))
 out[ROOT/'assets/customer-interactions.css']=(ROOT/'_templates/customer-interactions.css').read_text()
 out[ROOT/'assets/enquiry-measurement.js']=(ROOT/'_templates/enquiry-measurement.js').read_text()
 tracking=json.loads((ROOT/'_data/advertising-measurement.json').read_text())
 public_tracking={k:tracking[k] for k in ['externalEventsEnabled','attribution','contact','publicReferrerPaths']}
 public_tracking['publicReferrerPaths']=__import__('tracking_reporting').public_referrer_paths(tracking['publicReferrerPaths'])
 public_tracking['gtm']={k:tracking['gtm'][k] for k in ['containerId','productionEnabled']}
 public_tracking['googleAds']={'enabled':tracking['googleAds']['enabled']}
 public_tracking['conversions']=[{k:c[k] for k in ['event','enabled']} for c in tracking['conversions']]
 public_tracking['reporting']=__import__('tracking_reporting').reporting_config()
 out[ROOT/'assets/customer-tracking.js']=(ROOT/'_templates/customer-tracking.js').read_text().replace('/*customer-tracking-config*/null',json.dumps(public_tracking,separators=(',',':')))
 out[ROOT/'assets/customer-tracking.css']=(ROOT/'_templates/customer-tracking.css').read_text()
 meta_source=json.loads((ROOT/'_data/meta-pixel.json').read_text())
 out[ROOT/'assets/meta-event-adapter.js']=(ROOT/'_templates/meta-event-adapter.js').read_text().replace('/*meta-event-config*/null',json.dumps({k:meta_source[k] for k in ['productionEnabled','pixelId']},separators=(',',':')))
 out[ROOT/'assets/consultation.js']=(ROOT/'_templates/consultation.js').read_text()
 out[ROOT/'assets/request-storage.js']=(ROOT/'_templates/request-storage.js').read_text()
 out[ROOT/'assets/selected-design.js']=(ROOT/'_templates/selected-design.js').read_text()
 out[ROOT/'assets/customer-refinements.js']=(ROOT/'_templates/customer-refinements.js').read_text()
 out[ROOT/'assets/request-draft.js']=(ROOT/'_templates/request-draft.js').read_text()
 out[ROOT/'assets/whatsapp-consent.js']=(ROOT/'_templates/whatsapp-consent.js').read_text()
 # Legacy references are retained without unverified imagery.
 for slug in ['m-classicsuits','m-doublebreasted','m-modernsuits','w-classicsuits','w-doublebreasted','w-modernsuits','reviews','happy-customers']:
  route='/'+slug+'/'
  content=intro('Continue to Our Approved Designs','This earlier gallery is held while publication permission and reference details are verified. Browse the approved references or completed projects.')+'<nav class="release-related" aria-label="Approved galleries">'+link('/mensuits/','Men’s Suits')+link('/womensuits/','Women’s Suits')+link('/our-work/','Completed Mr Sewing Projects')+'</nav>'
  out[ROOT/(slug+'.html')]=frame(route,'Earlier Design Gallery','Browse approved references and evidenced Mr Sewing project photographs.',content).replace('<main ', '<main data-publication-hold ',1)
 out[ROOT/'suits.html']=frame('/suits/','Suits in Kigali, Rwanda','Plan a custom-made suit in Kigali.',__import__('service_homepages').suits_content(),service={'id':'suits','title':'Suit Tailoring','route':'/suits/'})
 out.update(__import__('suits_review').outputs())
 out.update(__import__('quotation_commercial').outputs())
 out[ROOT/'why-choose.html']=frame('/why-choose/','Why Choose Mr Sewing','Personal attention, careful planning and clear communication for your garment needs.',intro('Why Choose Mr Sewing','Personal tailoring and garment assistance, planned around your requirements.')+section('Thoughtful details','Discuss your design, fit and finishing preferences with the team. Assessment, measurements and fittings help refine the agreed result.')+section('Clear arrangements','Your quotation identifies the scope, requirements and confirmed arrangements. Enquiries, official order confirmation and the separate production-start notice are distinct steps.')+section('Professional communication','Ask for clarification and confirmed updates. Customer Support operates Monday–Friday 09:00–17:00 Kigali time excluding Rwandan public holidays; the first-response target is within 24 support working hours.')+related())
 out[ROOT/'services/vip/index.html']=service_page('vip');out[ROOT/'services/vip/subscription/index.html']=__import__('route_recovery').alias('/services/vip/','VIP Services');out[ROOT/(BASE+'fabric/').strip('/')/'index.html']=fabric_page()
 for ident in ['custom-tailoring','alterations','garment-care','mobile-fitting','vip']:
  service=service_map()[ident];route='/request/'+ident+'/'
  out[ROOT/route.strip('/')/'index.html']=frame(route,'Request '+service['title'],'Tell Mr Sewing Fashion about your '+service['title'].lower()+' requirements for assessment and quotation.',breadcrumb([('Home','/'),(service['title'],service['route']),('Request Service',None)])+intro('Request '+service['title'],'Review your details before submitting. A request does not confirm an order or appointment.')+request_form(special=ident=='custom-tailoring',service_id=ident))
 out[ROOT/'booking.html']=frame('/booking/','Book a Consultation','Request a consultation with Mr Sewing Fashion in Kigali.',breadcrumb([('Home','/'),('Contact Us','/contact/'),('Book Consultation',None)])+intro('Book a Consultation','Tell us what you would like to discuss. Normal consultation requests follow the approved business schedule shown for your selected date. Your preferred date and time are subject to confirmation; submitting does not book an appointment.')+request_form('consultation'))
 from v2_pages import subscription_page,media_page
 out[ROOT/'request/vip-subscription/index.html']=__import__('route_recovery').alias('/services/vip/','VIP Services');out[ROOT/'media-kit/index.html']=media_page()
 out[ROOT/'request/index.html']=request_page();out[ROOT/(BASE+'design-choice/').strip('/')/'index.html']=design_choice()
 config=json.loads((ROOT/'_data/public-api.json').read_text());assert config['backendOrigin']=='https://main.mrsewing-staging.pages.dev'
 out[ROOT/'assets/public-api.js']=(ROOT/'_templates/public-api.js').read_text().replace('/* public-api-config */{}',json.dumps(config))
 out[ROOT/'functions/_lib/public-api-config.js']='// Non-secret public intake routing.\nexport const config='+json.dumps(config)+';\n'
 out[ROOT/'assets/customer-site.css']=(ROOT/'_templates/customer-site.css').read_text()
 out[ROOT/'assets/service-landings.css']=(ROOT/'_templates/service-landings.css').read_text()
 out[ROOT/'assets/fabric-showroom.js']=(ROOT/'_templates/fabric-showroom.js').read_text()
 out[ROOT/'assets/terms-reader.css']=(ROOT/'_templates/terms-reader.css').read_text()
 out[ROOT/'assets/terms-reader.js']=(ROOT/'_templates/terms-reader.js').read_text()
 out[ROOT/'assets/contextual-terms.css']=(ROOT/'_templates/contextual-terms.css').read_text()
 out[ROOT/'assets/contextual-terms.js']=__import__('terms_reader').contextual_terms_script(ROOT)
 out[ROOT/'functions/_lib/terms-consent-data.js']='// Exact registered Terms;publication activation is not inferred from API deployment.\nexport const effectiveTerms='+json.dumps(__import__('terms_reader').effective_consent_metadata(),separators=(',',':'))+';\nexport const historicalTerms='+json.dumps(json.loads((ROOT/'_data/effective-terms.json').read_text())['historical'],separators=(',',':'))+';\n'
 import shared_components as shared
 from suit_references import categories,category_label
 out[ROOT/'assets/customer-site.js']=(ROOT/'_templates/enquiry-submission-guard.js').read_text()+'\n'+shared.menu_script()+'\n'+(ROOT/'_templates/customer-site.js').read_text().replace('/* enquiry-service-labels */{}',json.dumps(__import__('enquiry_options').labels(),ensure_ascii=False)).replace('/* suit-category-labels */{}',json.dumps({c['id']:category_label(c) for c in categories()}))
 out[ROOT/'assets/forms.js']=__import__('enquiry_submission_assets').legacy_forms_script(ROOT)
 out.update(__import__('legacy_selection_loading').assets())
 out.update(__import__('image_scheduling').assets())
 out[ROOT/'assets/design-selection-sharing.js']=(ROOT/'_templates/design-selection-sharing.js').read_text()
 out[ROOT/'services/custom-tailoring/selected-designs/index.html']=frame('/services/custom-tailoring/selected-designs/','Selected Designs','Review your selected suit designs before fabric preferences and a quotation request.',breadcrumb([('Custom Tailoring & Suits',BASE),('Selected Designs',None)])+intro('Your Selected Designs','Review your selected designs, share them with someone, or continue your custom-tailoring request.')+'<div data-selection-list></div><p>'+link(BASE,'Browse More Designs')+'</p><div class="selection-actions" data-selection-actions hidden><section class="selection-next" aria-label="Continue your request"><a class="home-button home-button-gold" data-selected-continue href="/services/custom-tailoring/fabric/?multiple=1">Continue</a></section><section aria-labelledby="selection-share-heading"><h2 id="selection-share-heading">Share Designs</h2><p>Send your selected photographs and quantities to Mr Sewing, or share them with someone else.</p><div id="selection-share-options"><button class="home-button home-button-gold" id="selection-share-whatsapp" type="button">Send Selected Designs to Mr Sewing on WhatsApp</button><button class="home-button" id="selection-share-native" type="button">Share with Other Apps</button><button class="home-button" id="selection-share-copy" type="button">Copy Design Links</button><div id="selection-share-parts"></div><p id="selection-share-status" role="status" aria-live="polite"></p><label class="visually-hidden" for="selection-share-text">Complete selected design list to copy</label><textarea id="selection-share-text" rows="10" readonly hidden></textarea></div></section></div><p class="selection-order-note">Sharing designs is not a quotation submission or a confirmed order.</p><noscript><p>Enable JavaScript to review and share your selections, or browse the suit designs using the existing navigation.</p></noscript><script src="/assets/design-selection-sharing.js?v=staging-r45" defer></script>')
 out[ROOT/'assets/request-context.js']=(ROOT/'_templates/request-context.js').read_text().replace('/* public-browse-routes */[]',json.dumps(sorted(__import__('site_seo').INDEXABLE_ROUTES))).replace('/* fabric-reference-ids */[]',json.dumps(list(guides.request_fabrics()))).replace('/* suit-category-ids */[]',json.dumps([c['id'] for c in categories()])).replace('/* portfolio-reference-ids */[]',json.dumps(list(portfolio))).replace('/* selected-photo-urls */[]',json.dumps(sorted({i['url'] for d in refs.values() for i in d['images']}|{i['url'] for p in portfolio.values() for i in p['images']})))
 # Recovery25Nov: preserve established URL access without duplicate galleries.
 from route_recovery import alias as recovered_alias
 out[ROOT/'why-choose/index.html']=out[ROOT/'why-choose.html']
 out[ROOT/'happy-customers.html']=recovered_alias('/our-work/','Completed Mr Sewing Projects')
 out[ROOT/'happy-customers/index.html']=out[ROOT/'happy-customers.html']
 out[ROOT/'showroom/index.html']=recovered_alias('/collections/','Gallery — Explore Clothing Designs',translate_audience=True)
 out.update(__import__('service_experience').outputs())
 out.update(__import__('phase_one_presentation').outputs())
 out.update(__import__('fabric_classifications').assets())
 out.update(__import__('catalogue_review_fixtures').assets())
 out.update(__import__('service_catalogue').assets())
 out.update(__import__('universal_quotation').outputs())
 out.update(__import__('universal_experience').outputs())
 out.update(__import__('curtains').outputs())
 out.update(__import__('v1_additional_services').outputs())
 # Existing legacy-root builders own the suit/Services canonical copies.
 # New category pages have one generator; the existing Mobile builder owns its
 # compatibility aliases and delegates to the same new On-site renderer.
 for path,value in __import__('phase_two_pages').outputs().items():
  if path not in {ROOT/'mensuits/index.html',ROOT/'womensuits/index.html',ROOT/'services/index.html',ROOT/'services/mobile-fitting/index.html'}:
   out[path]=value
 return out
