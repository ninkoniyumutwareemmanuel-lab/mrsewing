"""R4 matching suit-reference landings and gated category galleries; no product/stock fiction."""
from pathlib import Path
from html import escape
from urllib.parse import urlencode
import json,re
from customer_navigation import breadcrumb
ROOT=Path(__file__).resolve().parents[1]
BASE='/suits/'
def model():return json.loads((ROOT/'_data/suit-reference-categories.json').read_text())
def categories():
 """Resolve legacy placements and explicitly approved catalogue relationships.

 ``categoryId`` is a reviewed placement, unlike ``proposedCategoryId``. A future
 approved reference therefore needs no second hand-maintained page photo list.
 Held uploads remain held, and malformed/conflicting live placements fail closed.
 """
 result=model()['categories'];known={c['id']:c for c in result}
 source=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']
 for record in source:
  category_id=record.get('categoryId')
  if category_id is None:continue
  assert category_id in known, 'A design categoryId must reference a registered category'
  category=known[category_id]
  assert record['gender']==category['gender'], 'Design audience and reviewed category must agree'
  old=[c['id'] for c in result if record['id'] in c['designIds']]
  assert not old or old==[category_id], 'Conflicting legacy and catalogue category placement'
  if not record.get('published'):continue
  permission=record.get('publicationPermission',{})
  assert record.get('rightsStatus')=='approved' and permission.get('approved') is True and permission.get('evidenceRef'), 'Catalogue placement requires recorded image permission'
  assert record.get('metadataReviewStatus')=='approved' and not record.get('publicationBlockers'), 'Catalogue placement requires approved visual metadata'
  assert isinstance(record.get('categoryPlacementEvidence'),str) and record['categoryPlacementEvidence'].strip(), 'Catalogue placement requires evidence'
  if not old:
   from media_sorting import verified_publication
   assert verified_publication(record) is not None, 'New publication needs its verified first-publication timestamp and evidence'
  if record['id'] not in category['designIds']:category['designIds'].append(record['id'])
 return result
def category_by_id():return {c['id']:c for c in categories()}
def assignment(ident):return next((c for c in categories() if ident in c['designIds']),None)
def references(category,designs):
 pool={d['id']:d for d in designs}
 assert all(ident in pool for ident in category['designIds']),'Category must not publish an unapproved photograph'
 from build_collections import ordered_designs
 return ordered_designs([pool[ident] for ident in category['designIds']])
def landing_route(gender):return '/mensuits/' if gender=='men' else '/womensuits/'
def label(gender):return "Men's Suits" if gender=='men' else "Women's Suits"
def category_label(c):return ("Men's " if c['gender']=='men' else "Women's ")+c['title']
def request_actions(gender):
 return '<div class="suit-request-actions"><a class="home-button home-button-gold" href="/request/custom-tailoring/?suit=1">Request a Quotation</a><a class="home-text-link" href="/services/custom-tailoring/special-order/?category='+gender+'&amp;order=special">Discuss Your Own Design</a></div>'
def planning():
 """Orient direct search visitors without copying shared commercial rules."""
 return ('<section class="suit-planning" aria-labelledby="suit-planning-title"><h2 id="suit-planning-title">From Design to Quotation</h2>'
  '<ol><li>Open a design to inspect the full photographs and select your references. Review each garment and quantity in Your Selected Designs.</li>'
  '<li>Choose one shared fabric preference: explore fabric, ask for advice or request assessment of your own fabric.</li>'
  '<li>Add the relevant measurements or fitting arrangements, requested deadline and delivery needs. Review the details before submitting your quotation request.</li></ol>'
  '<p>Fabric, suitability, price and timing are assessed for your request. A selected photograph is a reference for discussion.</p>'
  '<nav class="suit-guide-links" aria-label="Plan your suit request"><a href="/suits/#suit-pricing">Suit Pricing &amp; Quotations</a><a href="/guides/fabrics/">Fabrics &amp; Customisation</a><a href="/measurements/">Measurements &amp; Fittings</a>'
  '<a href="/customer-information/">Customer Information</a><a href="/customer-information/#standard">Standard Service</a><a href="/customer-information/#express">Express Service</a><a href="/customer-information/#on-site">On-Site Services</a><a href="/customer-information/#payments">Payment Conditions</a></nav></section>')
def href(c,design):
 from build_collections import design_route
 return design_route(design)+'?'+urlencode({'category':c['gender'],'suitCategory':c['id'],'design':design['id'],'order':'standard'})
def wrap(route,title,description,body,pending=False,gallery=False):
 from customer_site import frame
 from announcement_bar import decorate as with_offer
 html=frame(route,title,description,'<div class="suit-reference-view'+(' suit-gallery-view' if gallery else '')+'">'+body+'</div>',kind='CollectionPage')
 html=html.replace('</head>','<link rel="stylesheet" href="/assets/suit-references.css"></head>')
 if pending:html=html.replace('<main ','<main data-publication-hold ',1)
 return with_offer(html)

def audience_designs(gender,designs,homepage=False):
 """One source-ordered eligible audience projection, before limiting or paging.

 Existing ``homepagePreview:false`` exclusions remain intact for legacy media.
 Newly reviewed catalogue relationships follow the owner's permanent projection
 rule without reviving older excluded photographs or treating uploads as approval.
 """
 from build_collections import ordered_designs
 eligible=set()
 for category in categories():
  if category['gender']!=gender:continue
  for design in references(category,designs):
   if homepage and category.get('homepagePreview') is False and design.get('categoryId')!=category['id']:continue
   eligible.add(design['id'])
 return ordered_designs([design for design in designs if design['id'] in eligible])

def featured_designs(gender,designs):
 """Prominent audience preview from the same ordered publication authority."""
 from build_collections import picture,design_route,design_name,workmanship_label
 from clothing_categories import reference_enquiry_prompt
 from service_landings import whatsapp_url
 selected=audience_designs(gender,designs)[:3];cards=[]
 for n,design in enumerate(selected):
  cards.append('<article class="suit-design-item"><a class="suit-design-card" href="'+design_route(design)+'" data-design-id="'+design['id']+'">'+picture(design['images'][0],eager=n==0)+'<div class="suit-category-copy"><h3>'+escape(design_name(design))+'</h3><p class="suit-workmanship">'+escape(workmanship_label(design))+'</p></div></a></article>')
 audience="Men’s" if gender=='men' else "Women’s"
 return ('<section class="'+gender+'-featured-designs suit-featured-designs" aria-labelledby="'+gender+'-featured-title"><h2 id="'+gender+'-featured-title">Featured '+audience+' Design References</h2><div class="suit-design-grid">'+''.join(cards)+'</div><p>'+escape(reference_enquiry_prompt())+'</p><p><a class="home-text-link" href="'+escape(whatsapp_url('suits'),quote=True)+'">Contact Us on WhatsApp</a></p></section>') if cards else ''

def featured_womens_designs(designs):
 """Compatibility name retained for the existing women's projection."""
 return featured_designs('women',designs)

def featured_mens_designs(designs):
 return featured_designs('men',designs)

def landing(gender,designs):
 from phase_two_pages import render_category
 from universal_quotation import catalogue
 model=catalogue()
 return render_category(next(c for c in model['categories'] if c['id']==('mens-suits' if gender=='men' else 'womens-suits')),model)

def phase_one_landing(gender,designs):
 from build_collections import picture,SIZES
 from service_information import service_layout
 from service_homepages import suit_order_information
 from customer_policies import facts
 title=label(gender);route=landing_route(gender)
 description="Explore men's custom suit styles with Mr Sewing Fashion in Kigali. Compare single-breasted, double-breasted, three-piece, Kaunda and formalwear references for work, weddings and other occasions." if gender=='men' else "Explore women's tailored suits with Mr Sewing Fashion in Kigali. Compare single-breasted, double-breasted, skirt-suit and three-piece references for professional clothing, ceremonies and personal occasions."
 intro='<header class="suit-intro">'+breadcrumb([('Suits',BASE),(title,None)])+'<h1>'+escape(title)+'</h1><p>'+escape(description)+'</p><p>Choose a style to browse designs, or start a quotation with your own requirements. Each garment is assessed individually.</p>'+request_actions(gender)+'</header>'
 service=facts()['services']['custom-tailoring']
 featured=featured_designs(gender,designs)
 body=featured+'<p class="suit-landing-estimates">Standard suit estimate: '+escape(service['standardTurnaround'])+'. Express suit estimate: '+escape(service['expressTurnaround'])+'. Assessment, feasibility and the agreed completion date apply.</p><section aria-labelledby="suit-styles-heading"><h2 id="suit-styles-heading">Explore Suit Styles</h2><div class="suit-category-grid">'
 for n,c in enumerate(c for c in categories() if c['gender']==gender):
  refs=references(c,designs);cover=refs[0] if refs else None
  photo=picture({**cover['images'][0],'position':'50% 0%'},eager=n==0).replace(SIZES,'(min-width: 700px) 560px, 100vw') if cover else '<div class="suit-photo-pending"><span>Reference photograph pending</span></div>'
  body+='<a class="suit-category-card" href="'+c['route']+'?category='+gender+'&amp;suitCategory='+c['id']+'">'+photo+'<div class="suit-category-copy"><h3>'+escape(c['title'])+'</h3><p>'+escape(c['description'])+'</p><span class="suit-open">Open category <span aria-hidden="true">→</span></span>'+('<small>Approved photographs are not yet available.</small>' if not refs else '')+'</div></a>'
 return wrap(route,title,description,intro+service_layout('suits',body+'</div></section>'+suit_order_information(gender)))
def gallery(c,designs):
 from build_collections import picture,SIZES,design_name,workmanship_label
 topics={'single-breasted':('single-breasted suit','Single-Breasted Suit'),'double-breasted':('double-breasted suit','Double-Breasted Suit'),'tuxedos-formalwear':('tuxedo and formalwear','Tuxedo & Formalwear'),'three-piece':('three-piece suit','Three-Piece Suit'),'skirt-suits':('skirt suit','Skirt Suit'),'kaunda':('Kaunda suit','Kaunda Suit')}
 topic,heading=topics[c['slug']]
 intro=c['description']+' Discuss your preferred fit, occasion and garment details with Mr Sewing Fashion in Kigali.'
 refs=references(c,designs);title=category_label(c);body='<header class="suit-intro">'+breadcrumb([('Suits',BASE),(label(c['gender']),landing_route(c['gender'])),(c['title'],None)])+'<h1>'+escape(title)+'</h1><p>'+escape(intro)+'</p><p class="suit-reference-note">Photographs are design references, not a guarantee of ready-made stock or fabric availability.</p>'+request_actions(c['gender'])+'</header>'
 if refs:
  body+='<section aria-labelledby="reference-heading"><h2 id="reference-heading">Explore '+escape(heading)+' Designs</h2><p class="suit-instructions">Tap a suit photograph to view its details.</p><div class="suit-design-grid">'
  for d in refs:
   name=design_name(d)
   body+='<article class="suit-design-item"><a class="suit-design-card" data-design-id="'+d['id']+'" href="'+escape(href(c,d),quote=True)+'">'+picture(d['images'][0]).replace(SIZES,'(min-width: 700px) 560px, 100vw')+'<div class="suit-category-copy"><h3>'+escape(name)+'</h3><p class="suit-workmanship">'+workmanship_label(d)+'</p></div></a></article>'
  body+='</div></section>'
 else:body+='<section class="suit-empty" aria-labelledby="references-pending-heading"><h2 id="references-pending-heading">Approved Reference Photographs Pending</h2><p>There are no approved photographs for this category in the current preview. This does not indicate stock availability. Return to '+escape(label(c['gender']))+' to explore other categories or send your own design through Special Order.</p></section>'
 return wrap(c['route'],title,c['description']+' Browse design references for an individually assessed tailoring quotation.',body+planning(),pending=not refs,gallery=True)
def outputs(designs):
 out={ROOT/'mensuits.html':landing('men',designs),ROOT/'womensuits.html':landing('women',designs)}
 out.update({ROOT/c['route'].strip('/')/'index.html':gallery(c,designs) for c in categories()});out[ROOT/'assets/suit-references.css']=(ROOT/'_templates/suit-references.css').read_text()
 return out
