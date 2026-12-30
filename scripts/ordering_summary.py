"""Concise practical ordering guides;approved commercial facts stay central.

Detailed legal obligations remain at their existing FAQ/agreement destinations.
These are summaries,never replacement contracts or deadline confirmations.
"""
from html import escape
import re
from commercial_policy import model,money

SCOPE={
 '/services/custom-tailoring/':('custom','custom-tailoring'),'/suits/':('suits','custom-tailoring'),'/mensuits/':('suits','custom-tailoring'),'/womensuits/':('suits','custom-tailoring'),
 '/services/alterations/':('alterations','alterations'),'/services/garment-care/':('care','garment-care'),'/services/mobile-fitting/':('onsite',None),'/services/vip/':('vip',None),'/services/express-tailoring/':('express',None),
 '/services/wedding-tailoring/':('wedding','custom-tailoring'),'/services/graduation-tailoring/':('graduation','custom-tailoring'),'/services/curtains/':('curtains',None),'/services/event-textiles/':('event-textiles',None),
 '/clothing/mens-trousers/':('trousers','custom-tailoring'),'/clothing/womens-trousers/':('trousers','custom-tailoring'),'/clothing/mens-shirts/':('shirt','custom-tailoring'),'/clothing/womens-shirts-blouses/':('shirt','custom-tailoring'),'/clothing/complete-outfits/':('outfit','custom-tailoring'),'/clothing/jackets-separates/':('jacket','custom-tailoring'),'/uniforms-group-orders/':('uniforms',None)}

# Explicit landing/style guide coverage follows the shared category registry.
from pathlib import Path
import json
_ROOT=Path(__file__).resolve().parents[1]
_CATEGORY_ROWS=json.loads((_ROOT/'_data/universal-service-configuration.json').read_text())['categories']
_JOURNEYS=json.loads((_ROOT/'_data/v1-service-journeys.json').read_text())['pages']
for _category in _CATEGORY_ROWS:
 if _category['route'] not in SCOPE:
  _page=_JOURNEYS.get(_category['id'],{})
  SCOPE[_category['route']]=('special-garment','custom-tailoring' if _page.get('schedule')=='custom-tailoring' else None)
for _gender in ('men','women'):
 for _style in ('single-breasted','double-breasted','three-piece'):
  SCOPE['/'+_gender+'suits/'+_style+'/']=('suits','custom-tailoring')
SCOPE.update({'/mensuits/tuxedos-formalwear/':('special-garment','custom-tailoring'),'/mensuits/kaunda/':('special-garment','custom-tailoring'),'/womensuits/skirt-suits/':('suits','custom-tailoring')})

def faq_link(route,kind):
 topic={'alterations':'alterations','care':'garment-care','onsite':'mobile-fitting','express':'express-tailoring','wedding':'wedding-tailoring','graduation':'graduation-tailoring','suits':'collections-designs','custom':'custom-tailoring','shirt':'shirts-trousers-outfits','trousers':'shirts-trousers-outfits','jacket':'shirts-trousers-outfits','outfit':'shirts-trousers-outfits'}.get(kind)
 if topic:return '/faq/'+topic+'/'
 if kind=='vip':return '/faq/booking-visiting/'
 if kind=='special-garment' and not route.startswith('/clothing/'):return '/faq/collections-designs/'
 return route+('#service-faq' if kind=='special-garment' else '#curtain-faq' if kind=='curtains' else '#event-faq' if kind=='event-textiles' else '#service-faq' if kind=='uniforms' else '#vip-faq')

def body(route):
 kind,timing=SCOPE[route];c=model();prices=[];times=[];request=[];faq='custom-tailoring'
 def ordinary(ids):
  return [r['label']+' (ordinary standard design): '+', '.join('Quality '+str(q)+' '+money(r['startingRwf'][str(q)])for q in c['qualityOrder'])+'.'for r in c['ordinary']if r['id']in ids]
 if kind in{'custom','suits','shirt','trousers','jacket'}:
  ids=[r['id']for r in c['ordinary']]if kind=='custom'else['two-piece','three-piece','two-piece-shirt','three-piece-shirt']if kind=='suits'else[kind]
  prices=ordinary(ids)+['Starting prices,not fixed quotes or ceilings. Actual fabric,design and work are confirmed in your quotation.','Standard cotton/polyester Quality 1,2 or3;premium or special fabrics are individually quoted.']
  request=['Share a design or describe the garment,fabric preference and preferred completion date.','Measurements may follow the quotation;the team confirms what is needed before production.']
 elif kind=='special-garment':
  category=next((c for c in _CATEGORY_ROWS if c['route']==route),None);page=_JOURNEYS.get(category['id'],{}) if category else {}
  prices=['This garment requires an individual quotation after confirming the design, fabric and work; ordinary suit, shirt or trouser prices are not automatically assigned.']
  request=page.get('requirements',['Share the exact style, required pieces, quantities, fabric preference and date.','Confirm measurements, fit and construction with the team before production.'])
 elif kind=='alterations':
  faq='alterations';prices=[r['label']+': from '+money(r['startingRwf'])+'.'for r in c['alterations']]+['Work and condition require assessment;the suit-jacket figure is not a whole-suit price.','Same-garment cleaning with alteration adds '+str(c['combinedCleaningPercent'])+'% of the actual agreed alteration amount.']
  request=['Describe the garment,condition and each adjustment or repair;include a photo of the actual item when helpful.','Confirm fitting,collection or delivery arrangements with the team.']
 elif kind=='care':
  faq='garment-care';prices=['Standalone care is individually quoted after checking fabric,care label,condition and required treatment.','Cleaning combined with alteration on the same garment adds '+str(c['combinedCleaningPercent'])+'% of the actual agreed alteration amount;not a standalone cleaning tariff.'];request=['Describe the garments,quantity,care needs and stains or damage.','Check & Fix is an assessment;extra chargeable repairs require your approval. Confirm handover arrangements.']
 elif kind=='onsite':
  faq='mobile-service';fees=c['onsiteBaseFees'];prices=[str(i+1)+' hour'+('s'if i else'')+': within Kigali '+money(fees['kigali'][i])+';outside Kigali '+money(fees['outside'][i])+'.'for i in range(6)]+['One package includes the seven appointment activities;no individual-activity or personnel surcharge.','Independent appointments require100% of the confirmed fee before attendance or dispatch;order-linked eligibility/extra costs need confirmation.'];times=['Standard appointment window:10:00–16:00 Africa/Kigali. Reserved service time excludes travel.','Preferred dates and times are enquiries,not confirmed availability.'];request=['Give exact address,purpose,region,duration,participants and expected workload. Include an existing order reference when applicable.']
 elif kind=='express':
  faq='express-service';prices=['Eligible Express adds '+str(c['timing']['expressPercent'])+'% of the actual agreed eligible service base;scope and final amount must be confirmed.'];times=['Custom Tailoring & Suits: estimated '+c['timing']['services']['custom-tailoring']['express']+'.','Alterations and Garment Care: estimated '+c['timing']['services']['alterations']['express']+'.','Availability and completion require feasibility,inspection where needed,materials,fittings and capacity confirmation.'];request=['Tell us the actual service and requested deadline first;an urgent enquiry does not reserve a completion slot.']
 elif kind in{'wedding','graduation'}:
  prices=['Your ceremony garment and any group arrangements are individually quoted.'];request=['Share the occasion,date,garment requirements,quantity and design reference if available.','For a group,include individual sizes/variations and the preferred fitting arrangements.']
  if kind=='wedding':request.append('Identify the wearer and garment: groom or wedding-party clothing, civil or traditional ceremony requirements; confirm each group member’s specification.')
  if kind=='graduation':request.append('Distinguish a graduation suit from a gown or cap;confirm the exact scope and schedule individually.')
 elif kind=='curtains':
  faq='custom-tailoring';prices=['Fabric/style,measurement,sewing and hanging/installation by agreement are individually quoted.'];request=['Give neighbourhood,room/window counts,new or replacement curtains,and whether a rod/track exists (yes,no or unsure).','Share available window details/photos and an optional preferred date;the team confirms measurement and installation scope.']
 elif kind=='event-textiles':
  prices=['Table covers,skirting and the agreed textile work are individually quoted.'];request=['Give venue/date,table quantities and dimensions,preferred fabric/style,and the preparation or installation scope.','Confirm which textiles are needed;furniture,equipment or venue supply is not implied.']
 elif kind=='uniforms':
  prices=['Group garments require an individual quotation;ordinary individual prices or discount stacking are not assumed.'];request=['Give quantity,garment specifications,individual sizes/variations,logo requirements,fabric,sample needs and event/delivery date.']
 elif kind=='outfit':
  prices=['Coordinated components,fabrics,colours,garment counting and any discount eligibility are individually confirmed.'];request=['Describe each component and wearer/quantity;share relevant designs and the preferred completion date.']
 else:
  prices=['Dedicated face-to-face personalized guidance is individually quoted for the agreed scope.'];request=['Describe the assistance,location,participants and preferred date. No unlisted inclusions are promised.']
 if timing:
  t=c['timing']['services'][timing];prefix='Made-to-order suit: 'if kind in{'wedding','graduation'}else''
  times=[prefix+'Standard estimate: '+t['standard']+';Express estimate: '+t['express']+'.','Completion depends on feasibility,inspection where needed,materials,fittings and capacity;the team must agree the deadline.']
  if timing=='custom-tailoring':times.append('Production begins at the official production-start notice,not when you first request a quote.')
  if kind in{'wedding','graduation'}:times.append('Other ceremony garments and group schedules are individually confirmed.')
  prices.append('Eligible Express surcharge: '+str(c['timing']['expressPercent'])+'% of the actual agreed eligible service base.')
 elif not times:times=['The schedule and any urgent request are individually confirmed for this service.']
 def readable(x):
  x=re.sub(r';(?=\S)','; ',x);x=re.sub(r',(?=[A-Za-z])',', ',x)
  return x.replace('Quality 1,2 or3','Quality 1, 2 or 3').replace('require100%','require 100%').replace('window:10:00','window: 10:00')
 def section(title,items):return '<section class="ordering-quick-section"><h2>'+title+'</h2><ul>'+''.join('<li>'+escape(readable(x))+'</li>'for x in items)+'</ul></section>'
 # Links preserve the existing dedicated policy/FAQ authorities,not copied legal walls.
 return '<article data-ordering-summary="'+kind+'">'+section('Price',prices)+section('Timing',times)+section('What to provide',request)+'<p class="ordering-detail-links"><a href="'+faq_link(route,kind)+'">Detailed FAQs</a> · <a href="/terms-and-conditions/current/">Applicable Terms</a> · <a href="'+route+'">Service page</a></p><p>Summary only. Your confirmed quotation and applicable agreement define the scope. Existing accepted orders keep their agreed arrangements.</p></article>'
