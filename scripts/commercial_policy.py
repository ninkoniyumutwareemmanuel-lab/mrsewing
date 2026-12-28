"""One current commercial authority, source-driven guides and safe legacy wording migration."""
from pathlib import Path
from html import escape,unescape
from html.parser import HTMLParser
import json,re
ROOT=Path(__file__).resolve().parents[1]

def model():
 c=json.loads((ROOT/'_data/commercial-policy.json').read_text());assert c['schemaVersion']==1 and c['currency']=='RWF'
 assert c['qualityOrder']==[3,2,1] and c['fabrics']['legacyTierMapping'] is None
 for row in c['ordinary']:assert set(row['startingRwf'])=={'3','2','1'}and all(type(v)is int and v>0 for v in row['startingRwf'].values())
 return c

def money(n):return format(n,',')+' RWF'
def row(ident,c=None):return next(r for r in(c or model())['ordinary']if r['id']==ident)
def starting(ident):return min(row(ident)['startingRwf'].values())
def timing_service(kind):
 return {'suits':'custom-tailoring','shirt':'custom-tailoring','trousers':'custom-tailoring','jacket':'custom-tailoring','outfit':'custom-tailoring','care':'garment-care'}.get(kind,kind)

def timing(service='custom-tailoring'):
 service=timing_service(service);t=model()['timing'];row=t['services'].get(service)
 if row:
  return row['label']+': Standard completion estimate '+row['standard']+'; Express completion estimate '+row['express']+'. '+t['conditions']+(' Group-specific completion arrangements are confirmed individually.'if service=='custom-tailoring'else'')
 labels={'curtains':'Curtain consultation, measurement, sewing and installation','uniforms':'Uniform and group orders','onsite':'On-site appointments','mobile-fitting':'On-site appointments','vip':'VIP assistance'}
 return labels.get(service,'This service')+' require individually confirmed scheduling. Garment Standard and Express estimates do not apply automatically.'

def timing_overview():
 t=model()['timing'];s=t['services'];a=s['custom-tailoring'];b=s['alterations'];g=s['garment-care']
 return 'Custom Tailoring & Suits: Standard '+a['standard']+'; Express '+a['express']+'. Alterations & Repairs: Standard '+b['standard']+'; Express '+b['express']+'. Garment Care & Cleaning (including accepted dry cleaning): Standard '+g['standard']+'; Express '+g['express']+'. '+t['conditions']+' Curtains, on-site appointments and group-specific schedules are individually confirmed.'

def express_charges():
 return 'Eligible Express adds '+str(model()['timing']['expressPercent'])+'% of the actual agreed eligible service base. The underlying service, final scope and any other separately approved charges must be confirmed in the quotation before acceptance.'

def timing_for_route(route):
 kind=route_kind(route or '')
 if route in {'/service-cmt/','/service-standard/','/service-sketches/'}:kind='custom-tailoring'
 if kind=='express' or not kind:return timing_overview()
 return timing(kind)

def completion_list():
 t=model()['timing']['services']['custom-tailoring']
 return '<dl class="suit-completion-estimates"><div><dt>Standard suit estimate</dt><dd>'+escape(t['standard'])+'</dd></div><div><dt>Express suit estimate</dt><dd>'+escape(t['express'])+'</dd></div></dl>'

def timing_cards(service):
 service=timing_service(service);row=model()['timing']['services'].get(service)
 if not row:return ''
 noun='tailoring'if service=='custom-tailoring'else'service'
 return '<div class="p1-timing"><article><h3>Standard '+noun+' estimate</h3><strong>'+escape(row['standard'])+'</strong></article><article><h3>Express '+noun+' estimate</h3><strong>'+escape(row['express'])+'</strong></article></div>'
def fabrics():
 c=model()['fabrics'];return c['specialAppearance']+' Standard Tier is limited to '+', '.join(c['standard'])+'. Quality 1 is the highest Standard quality, not premium tier. Top Tier / premium fabrics ('+', '.join(c['topTier'])+' and other confirmed premium fabrics) require individual quotation. Quality 3, 2 and 1 are not mappings from historical numbered fabric tiers. Composition, stock, availability and garment suitability must be confirmed for the actual material.'
def discounts():
 c=model();d=c['discounts'];return ('Two or more complete suits: '+str(d['completeSuits']['percent'])+'% on the total qualifying complete-suit order. Returning customers: '+str(d['returning']['percent'])+'% from the second separate purchase, subject to verified purchase history and confirmation of applicable eligibility. Customer discounts do not stack; use the single highest eligible customer discount. '+d['unresolved']+'.')
def referral():
 c=model()['referral'];return 'Referrer commission: '+money(c['suitRwf'])+' per qualifying suit or '+money(c['shirtRwf'])+' per qualifying shirt, subject to existing verified attribution and eligibility conditions. The referred customer must be new; attribution is established before the first deposit with one referrer and no self-referrals. The first qualifying order must be completed, fully paid and handed over. No automatic repeat commission or unverified payout date is promised.'
def combined():
 c=model();p=c['combinedCleaningPercent'];base=50000;add=base*p//100
 return 'Same-garment alteration plus cleaning adds '+str(p)+'% of the actual agreed alteration amount. Example: '+money(base)+' alteration + '+money(add)+' cleaning = '+money(base+add)+'. This example is not an assessment of your garment or a standalone cleaning tariff. Standalone care, uniform repairs and unlisted work require individual quotation.'
def inclusions():return 'Confirm the actual package inclusions in the quotation. These starting prices do not infer gifts, complimentary cleaning, delivery or a shirt unless the selected priced package explicitly includes a shirt. Historical accepted quotations and binding package commitments remain unchanged.'
def texts():
 c=model();ordinary='Ordinary standard-design suit starting prices: '+ '; '.join(r['label']+' — '+', '.join('Quality '+str(q)+': '+money(r['startingRwf'][str(q)])for q in c['qualityOrder'])for r in c['ordinary']if 'piece'in r['id'])+'. '+c['startingPriceDisclaimer']+' '+fabrics()
 suit='Ordinary two-piece suits start at '+money(starting('two-piece'))+' and three-piece suits at '+money(starting('three-piece'))+'. '+c['startingPriceDisclaimer']
 delivery='Collection, delivery, transport and any package inclusions must be confirmed in the agreed quotation. Existing accepted delivery commitments remain binding and included delivery must not be charged twice. This starting-price guide does not grant new complimentary delivery or imply a universal shipping rate.'
 t={'policyAllGarmentPrices':'; '.join(r['label']+' — '+', '.join('Quality '+str(q)+': '+money(r['startingRwf'][str(q)])for q in c['qualityOrder'])for r in c['ordinary'])+'. '+c['startingPriceDisclaimer'],'policySuitPrices':ordinary,'policyMensStarting':suit,'policyWomensStarting':suit,'policyTierExplanation':fabrics(),'policyTailoringTime':timing('custom-tailoring'),'policyAlterationTime':timing('alterations'),'policyCareTime':timing('garment-care'),'policyStandardTailoring':timing('custom-tailoring'),'policyExpressTailoring':'Express Custom Tailoring & Suits is estimated at '+c['timing']['services']['custom-tailoring']['express']+'. '+c['timing']['conditions'],'policyExpressServices':timing_overview(),'policyServiceCompletionOverview':timing_overview(),'policyCharges':express_charges(),'policyChargeExample':'Eligible Express adds '+str(c['timing']['expressPercent'])+'% of the actual agreed eligible service amount; other separately approved charges require agreement.',
 'policyAlterationStarting':'; '.join(r['label']+' starts at '+money(r['startingRwf'])for r in c['alterations'])+'. Final work is assessed; suit jacket is not a whole-suit price.','policyCombinedCleaning':combined(),'policyBulk':discounts(),'policyProgrammeLoyalty':'A '+str(c['discounts']['returning']['percent'])+'% returning-customer benefit begins with the second separate purchase; verified history and applicable eligibility require confirmation.','policyProgrammeReferralCustomer':'The current schedule approves referrer commissions. Any customer benefit is separately confirmed under the applicable customer discount conditions; no additional referred-customer percentage is assumed.','policyProgrammeReferrerCommission':referral(),'policyProgrammeGroup':discounts(),'policyProgrammeDiscountCombination':'Customer discounts do not stack; apply the single highest eligible customer discount. Referrer commission is separate and remains subject to verification.',
 'policyParentChild':'Children’s tailoring is assessed individually; no automatic children’s promotional discount is offered under the current schedule. Existing accepted commitments are preserved.','policyChildren':'Children’s custom clothing is assessed for the actual design, measurements, material and requirements; confirm the quotation individually.',
 'policyAllSuitBenefits':inclusions(),'policyGiftBenefits':inclusions(),'policyCleaningBenefits':inclusions(),'policyCustomDelivery':delivery,'policyKigaliDelivery':delivery,'policyOutsideKigaliDelivery':delivery,'policyTransport':delivery}
 return t

def apply_facts(data):
 c=model();data['texts'].update(texts());data['priceLines']=[texts()['policySuitPrices']]
 for service in ['custom-tailoring','alterations','garment-care']:
  data['services'][service].update(standardTurnaround=c['timing']['services'][service]['standard'],expressTurnaround=c['timing']['services'][service]['express'],startingPriceSource='_data/commercial-policy.json',startingPriceRwf=starting('two-piece')if service=='custom-tailoring'else min(r['startingRwf']for r in c['alterations'])if service=='alterations'else None)
 return data

def ordinary_table(ids=None):
 c=model();rows=[r for r in c['ordinary']if ids is None or r['id']in ids]
 out='<div class="commercial-table-scroll"><table class="commercial-table"><caption>Ordinary standard-design starting prices — RWF</caption><thead><tr><th scope="col">Garment / package</th>'+''.join('<th scope="col">Quality '+str(q)+'</th>'for q in c['qualityOrder'])+'</tr></thead><tbody>'
 for r in rows:out+='<tr data-commercial-row="'+r['id']+'"><th scope="row">'+escape(r['label'])+'</th>'+''.join('<td>'+format(r['startingRwf'][str(q)],',')+'</td>'for q in c['qualityOrder'])+'</tr>'
 return out+'</tbody></table></div><p>'+escape(c['startingPriceDisclaimer'])+'</p><p>'+escape(fabrics())+'</p><p>'+escape(inclusions())+'</p>'
def alteration_table():
 c=model();return '<div class="commercial-table-scroll"><table class="commercial-table"><caption>Alteration starting prices — RWF</caption><thead><tr><th scope="col">Garment</th><th scope="col">Starting price</th></tr></thead><tbody>'+''.join('<tr><th scope="row">'+escape(r['label'])+'</th><td>'+money(r['startingRwf'])+'</td></tr>'for r in c['alterations'])+'</tbody></table></div><p>Suit jacket only is not a price for altering a complete suit. Uniform repairs, complex and unlisted work require individual assessment. Starting prices are not fixed prices or ceilings.</p><p>'+escape(combined())+'</p>'

def route_kind(route):
 if route in {'/services/alterations/','/booking-adjustment/'}or route.startswith('/request/alterations/'):return'alterations'
 if route.startswith('/services/garment-care/')or route.startswith('/request/garment-care/'):return'care'
 if route=='/services/mobile-fitting/':return'onsite'
 if route=='/services/curtains/':return'curtains'
 if route=='/services/vip/':return'vip'
 if route=='/services/express-tailoring/':return'express'
 if route=='/uniforms-group-orders/':return'uniforms'
 if 'shirts'in route:return'shirt'
 if 'trousers'in route:return'trousers'
 if 'jackets'in route:return'jacket'
 if route in {'/clothing/complete-outfits/','/collections/'}:return'outfit'
 if route=='/services/custom-tailoring/':return'custom-tailoring'
 if route in {'/suits/','/mensuits/','/womensuits/','/services/wedding-tailoring/','/services/graduation-tailoring/'}:return'suits'
 return None

def guide_body(kind):
 if kind=='custom-tailoring':body=ordinary_table()
 elif kind=='suits':body=ordinary_table(['two-piece','three-piece','two-piece-shirt','three-piece-shirt'])
 elif kind in {'shirt','trousers','jacket'}:body=ordinary_table([kind])
 elif kind=='alterations':body=alteration_table()
 elif kind=='care':body='<p>Standalone garment care is individually quoted after inspection of material, care label, condition and required work.</p><p>'+escape(combined())+'</p>'
 elif kind=='onsite':
  c=model();fees=c['onsiteBaseFees']
  return '<div class="commercial-table-scroll"><table class="commercial-table"><caption>Independent On-site appointment base fees — RWF</caption><thead><tr><th>Reserved hours</th><th>Within Kigali</th><th>Outside Kigali</th></tr></thead><tbody>'+''.join('<tr><th>'+str(i+1)+'</th><td>'+money(fees['kigali'][i])+'</td><td>'+money(fees['outside'][i])+'</td></tr>'for i in range(6))+'</tbody></table></div><p>One seven-activity appointment package; no personnel or individual-activity surcharge. Reserved time excludes travel. Standard appointment window:10:00–16:00 Africa/Kigali. Independent appointments require100% of the confirmed agreed fee before attendance/dispatch. Tax, availability and complete payable amount require confirmation. Order-linked eligibility and additional visits remain separately assessed.</p>'
 elif kind=='express':body='<p>'+escape(timing_overview())+'</p><p>'+escape(express_charges())+'</p><p>Select the actual underlying service so its agreed base and eligibility can be confirmed.</p>'
 else:body='<p>'+escape({'curtains':'Curtain fabric/style, measurement, sewing and installation are individually quoted; no standard curtain price is published.','vip':'Dedicated face-to-face personalized guidance is individually quoted with agreed scope.','uniforms':'Uniform and group requirements require an individual quotation; do not infer ordinary individual discounts.','outfit':'Coordinated outfit components and garment counting require an individual quotation; separate-piece and combination discount eligibility is not inferred.'}.get(kind,'Confirm your garment and requirements for an individual quotation.'))+'</p>'
 if kind not in {'express','vip'}:body+='<p>'+escape(timing(kind))+'</p>'
 if timing_service(kind)in model()['timing']['services']:body+='<p>'+escape(express_charges())+'</p>'
 if kind in {'custom-tailoring','suits'}:body+='<p>'+escape(discounts())+'</p>'
 elif kind in {'shirt','trousers','jacket','outfit','uniforms'}:body+='<p>Separate-piece, outfit and combination discount eligibility requires individual confirmation; customer discounts do not stack.</p>'
 return body

def price_section(route):
 kind=route_kind(route)
 if not kind:return''
 return '<section id="service-pricing" class="mr-pricing-component commercial-guide" data-pricing-component data-phase-section="pricing" data-commercial-guide="'+kind+'" tabindex="-1"><h2>Pricing &amp; Quotation Guide</h2><details data-service-pricing><summary>Explore Pricing</summary>'+guide_body(kind)+'</details></section>'

def chooser():
 from shared_review_ui import MAIN_SERVICES,MAIN
 return '<details class="home-pricing-overview commercial-home-pricing" data-commercial-chooser><summary>Explore Pricing</summary><nav aria-label="Choose a service price guide">'+''.join('<a href="'+r+'?pricing=1#service-pricing">'+escape('Wedding & Ceremony Tailoring'if r=='/services/wedding-tailoring/'else MAIN[r])+'</a>'for r in MAIN_SERVICES)+'</nav><p>Choose the service you need to read its starting-price or individual-quotation guide. Prices are not fixed ceilings; material, design, actual work and finish determine the final quotation.</p></details>'

class Edits(HTMLParser):
 def __init__(self,s,choose):
  super().__init__(convert_charrefs=False);self.s=s;self.choose=choose;self.starts=[0]+[m.end()for m in re.finditer('\n',s)];self.stack=[];self.changes=[];self.feed(s)
 def pos(self):l,c=self.getpos();return self.starts[l-1]+c
 def handle_starttag(self,t,a):
  if t in {'br','img','hr','input','meta','link','source','wbr'}:return
  attrs=dict(a);replacement=self.choose(t,attrs)
  active=any(x[3]for x in self.stack);self.stack.append((t,self.pos(),replacement,replacement is not None or active))
 def handle_endtag(self,t):
  ix=next((i for i in range(len(self.stack)-1,-1,-1)if self.stack[i][0]==t),None)
  if ix is None:return
  tag,start,replacement,_=self.stack[ix];parent_active=any(x[3]for x in self.stack[:ix]);self.stack=self.stack[:ix]
  if replacement is not None and not parent_active:self.changes.append((start,self.pos()+len('</'+t+'>'),replacement))
 def result(self):
  s=self.s
  for a,b,r in sorted(self.changes,reverse=True):s=s[:a]+r+s[b:]
  return s

def replace_elements(s,choose):return Edits(s,choose).result()

def migrate_wording(s,route=None):
 current=texts();retired=json.loads((ROOT/'_data/commercial-superseded-wording.json').read_text());old=retired['phrases']
 for phrase in retired.get('routeScopedTimingPhrases',[]):
  value=timing_for_route(route)
  for a,b in [(phrase,value),(escape(phrase),escape(value)),(json.dumps(phrase,ensure_ascii=False)[1:-1],json.dumps(value,ensure_ascii=False)[1:-1])]:s=s.replace(a,b)
 for phrase,key in sorted(old.items(),key=lambda r:-len(r[0])):
  if key not in current:continue
  value=current[key]
  for a,b in [(phrase,value),(escape(phrase),escape(value)),(json.dumps(phrase,ensure_ascii=False)[1:-1],json.dumps(value,ensure_ascii=False)[1:-1])]:s=s.replace(a,b)
 # Collapse only adjacent copies of the same migrated timing sentence.
 for value in {timing_for_route(route),timing('custom-tailoring'),timing('alterations'),timing('garment-care')}:
  for text in [value,escape(value),json.dumps(value,ensure_ascii=False)[1:-1]]:
   while text+' '+text in s:s=s.replace(text+' '+text,text)
 # Retired literal wording in legacy FAQ/form projections, not old binding documents.
 for a,b in [('Tier / Quality','Standard quality'),('Tier 1 / Quality 1 through Tier 4 / Quality 4','Quality 3, 2 and 1 within Standard Tier'),('How does the children’s 50% discount work?','How are children’s tailoring quotations assessed?'),('3% discount','5% discount'),('3% off','10% off'),('6,000 RWF','10,000 RWF'),('6,000','10,000')]:s=s.replace(a,b)
 # Existing fabric IDs/tier metadata are not relabelled as new quality levels.
 s=re.sub(r' — Tier [1-4] \(reference\)',' — existing collection reference; confirm material',s)
 return s

def decorate(s,path):
 from site_seo import route_for
 route=route_for(path)
 if '<main'not in s or route.startswith(('/terms-and-conditions/','/privacy-policy/','/refund-policy/','/staff/')):return s
 s=migrate_wording(s,route)
 s=__import__('customer_consistency').concise_card_notes(s)
 kind=route_kind(route)
 def choose(t,a):
  cl=a.get('class','');id=a.get('id','')
  if t=='section'and (id=='service-review-faq'or a.get('aria-labelledby')=='service-review-faq'):
   from service_review import ROUTES,FAQ
   ident=ROUTES.get(route)
   if ident in FAQ:
    from service_homepages import faq_section
    return faq_section(FAQ[ident],'Questions before you start','service-review-faq')
  if t=='dl'and'suit-completion-estimates'in cl:return completion_list()
  if t=='div'and'p1-timing'in cl and timing_service(kind)in model()['timing']['services']:return timing_cards(kind)
  if cl=='announcement-bar':return''
  if kind=='onsite'and'p2-rate-table'in cl:return '<p><a href="/services/mobile-fitting/?pricing=1#service-pricing">Read the current appointment base-fee guide</a></p>'
  if t=='section'and'data-commercial-fabrics'in a:return '<section class="commercial-fabrics" data-commercial-fabrics><h2>Standard Tier and Top Tier</h2><p>'+escape(fabrics())+'</p><a href="/services/custom-tailoring/?pricing=1#service-pricing">See Standard garment starting prices</a></section>'
  if 'offer' in cl and any(x in cl for x in ['ticker','banner','marquee','strip']):return''
  if t=='details'and'home-pricing-overview'in cl:return chooser()
  if t=='details'and'data-service-onsite'in a and kind!='onsite':return '<details data-service-onsite><summary>Explore On-site Service</summary><p>Request professional assistance independently or in connection with your order. Scope, availability, eligibility and complete charges require confirmation.</p><a href="/services/mobile-fitting/?pricing=1#service-pricing">Read On-site Service information and appointment fees</a></details>'
  if t=='section'and kind and('data-pricing-component'in a or id in {'pricing','suit-pricing','service-info-prices','service-pricing'}):return price_section(route)
  if t=='section'and id=='service-info-children':return '<section id="service-info-children"><h2>Children’s tailoring</h2><p>'+escape(texts()['policyParentChild'])+'</p></section>'
 s=replace_elements(s,choose)
 from shared_review_ui import MAIN
 if route in MAIN and route!='/'and kind and 'data-commercial-guide'not in s:s=s.replace('</main>',price_section(route)+'</main>',1)
 if route=='/' and 'data-commercial-chooser'not in s:s=s.replace('</main>',chooser()+'</main>',1)
 if route=='/guides/fabrics/'and'data-commercial-fabrics'not in s:s=s.replace('</main>','<section class="commercial-fabrics" data-commercial-fabrics><h2>Standard Tier and Top Tier</h2><p>'+escape(fabrics())+'</p><a href="/services/custom-tailoring/?pricing=1#service-pricing">See Standard garment starting prices</a></section></main>',1)
 # Display terminology only; keep every route/canonical and structured identity.
 s=s.replace('>Wedding Tailoring<','>Wedding &amp; Ceremony Tailoring<').replace('>Wedding &amp; Civil Wedding Tailoring<','>Wedding &amp; Ceremony Tailoring<')
 for name in ['commercial-policy.css','commercial-policy.js']:
  s=re.sub(r'<link\b[^>]*href="/assets/'+re.escape(name)+r'[^"]*"[^>]*>', '', s)
  s=re.sub(r'<script\b[^>]*src="/assets/'+re.escape(name)+r'[^"]*"[^>]*>\s*</script>', '', s)
 return s.replace('</head>','<link rel="stylesheet" href="/assets/commercial-policy.css"><script src="/assets/commercial-policy.js" defer></script></head>',1)
