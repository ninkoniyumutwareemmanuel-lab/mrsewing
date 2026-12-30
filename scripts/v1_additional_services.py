"""Owner-confirmed Event Textiles service and narrowly attributed work story.

The candidate photographs remain in private intake until exact clearance. This
does not add them to the public media registry, project cards or quotations.
"""
from pathlib import Path
from html import escape
import json,re
ROOT=Path(__file__).resolve().parents[1]
ROUTES=('/services/event-textiles/','/our-work/fifa-council-meeting-table-textiles/')

def render(route):
 from phase_two_pages import _frame,_section
 from customer_navigation import breadcrumb
 from service_experience import contact_actions
 from site_seo import finalize
 seo=json.loads((ROOT/'_data/public-page-seo.json').read_text())[route]
 is_service=route==ROUTES[0]
 heading='Event Textiles & Table Covers'if is_service else'Meeting Table Covers & Pleated Skirting'
 body=breadcrumb([('Home','/'),('Services'if is_service else'Our Work','/services/'if is_service else'/our-work/'),(heading,None)])
 if is_service:
  body+='<section class="p2-category-hero"><h1>'+heading+'</h1><p>Custom table covers and skirting for wedding, meeting, conference and corporate settings. Discuss the actual tables, fabric, fit and setup with our Kigali team before an individual quotation.</p><a class="home-button home-button-gold" href="'+ROUTES[0]+'#event-enquiry">Plan an Event Textile Enquiry</a></section>'
  body+=_section('service-requirements','Define the textile work','<p>This service concerns textile covers and skirting. It is separate from curtains, garment uniforms and other event services. Chair covers, furniture, audiovisual equipment and other items are not automatically included.</p><ul><li>Event type, venue or area and preferred date</li><li>Number, shape and exact dimensions of the tables</li><li>Cover fit, drop, pleating, colour and fabric requirements</li><li>Any setup, fitting, collection or handover arrangements for agreement</li></ul>')
  body+=_section('service-process','From dimensions to agreed work','<ol><li>Share the table specification and a reference or sample description.</li><li>Confirm suitable fabric, quantities and how measurements will be checked.</li><li>Agree the quotation, preparation, any setup work and the completion arrangements.</li></ol><p>Remote enquiries can begin with specifications. Any site visit, transport, installation, destination or international delivery requires separate assessment and agreement.</p>')
  body+=_section('service-quotation','Quotation and timing','<span id="service-pricing" class="service-anchor" tabindex="-1"></span><p>Quoted individually for the actual dimensions, fabric, quantities and work. Ordinary garment prices, suit discounts and garment completion estimates are not automatically applied. An enquiry or event date does not reserve capacity, confirm a price or accept a deadline.</p>')
  body+=_section('event-faq','Before arranging the work','<details><summary>Is this part of the curtain service?</summary><p>No. Event table covers and skirting have their own table and setup specifications. <a href="/services/curtains/">Curtains &amp; Installation</a> remains a separate service.</p></details><details><summary>Can you quote from a venue photograph alone?</summary><p>A photograph can help explain the setting, but the team needs actual dimensions, quantities and scope. A room image does not identify the furniture or every item supplied by Mr Sewing.</p></details><details><summary>Are fabric, setup and transport included?</summary><p>Only the items expressly included in the accepted quotation. Confirm fabric, fitting, setup, transport and handover arrangements for the actual event.</p></details>')
  # GET composes an existing consent-mediated WhatsApp draft only. No provider,
  # payment, saved garment selection or automatic send is introduced.
  fields=[('eventKind','Event type','Wedding, meeting, conference or corporate event'),('eventLocation','Venue / area','Venue or area'),('eventCount','Number of tables','Quantity'),('eventDimensions','Table shapes and dimensions','Measurements and required cover drop'),('eventFabric','Fabric, colour and skirting requirements','Fabric, colour, pleating and finishing'),('eventDate','Preferred event / completion date','Preferred date; availability is not confirmed')]
  form='<p>Describe this event textile request independently of saved garment choices. The next step prepares a WhatsApp draft for your review; it does not send a message or confirm an order.</p><form data-event-textile-enquiry method="get" action="/whatsapp/">'
  for ident,label,placeholder in fields:form+='<p><label for="'+ident+'">'+label+'</label><input id="'+ident+'" name="'+ident+'" maxlength="500" placeholder="'+placeholder+'" '+('required'if ident in ['eventKind','eventLocation','eventCount','eventDimensions']else'')+'></p>'
  form+='<input type="hidden" name="text" value="Hello Mr Sewing Fashion. I would like an individual quotation for event table covers and skirting."><button type="submit" class="home-button home-button-gold">Prepare WhatsApp Quotation Draft</button></form><noscript><p>Use Call or WhatsApp and provide the specification above. No completed form is sent automatically.</p></noscript>'
  body+=_section('event-enquiry','Request an Event Textile Quotation',form)
  body+=_section('event-work','A confirmed textile-work example','<p><a href="'+ROUTES[1]+'">Read about the fitted black table covers and pleated skirting for a March 2023 meeting setting in Kigali</a>. Event context is distinguished from the owner-confirmed Mr Sewing textile scope.</p>')
 else:
  body+='<section class="p2-category-hero"><h1>'+heading+'</h1><p>Owner-confirmed Mr Sewing textile work for a meeting setting in Kigali, March 2023.</p></section>'
  body+=_section('event-context','The event context','<p>The supplied official event reference identifies FIFA Council meeting no. 23 on 14 March 2023 in Kigali, ahead of the 73rd FIFA Congress. The supplied venue reporting places the meeting at Kigali Marriott.</p><p><a href="https://inside.fifa.com/official-documents/annual-report/2023/governance/fifa-council-meetings" rel="noopener noreferrer">FIFA annual report: Council meetings</a> · <a href="https://www.the-star.co.ke/sports/football/2023-03-14-big-week-as-world-football-gathers-in-rwanda" rel="noopener noreferrer">Contemporary venue reporting</a>.</p>')
  body+=_section('owner-confirmed-scope','The textile scope','<p>The owner confirms that Mr Sewing prepared fitted black table covers and pleated skirting for this meeting setting. That attribution concerns those textiles only. It does not claim that Mr Sewing supplied furniture, chair covers, audiovisual equipment or every item visible in the room.</p><p>No FIFA endorsement, sponsorship or direct contracting relationship is asserted.</p>')
  body+=_section('project-photographs','Project photographs','<div class="p2-empty-photo-area" aria-hidden="true"></div><p>Project photographs will be shown only after the exact room/setup association and publication suitability are verified. No borrowed FIFA photograph or unrelated room image is substituted.</p>')
  body+=_section('project-enquiry','Discuss your own table specification','<p>For a separate event, start with table dimensions, quantity, fabric and pleating requirements, venue and date. <a href="'+ROUTES[0]+'#event-enquiry">Prepare an event textile enquiry</a>. Each specification and completion arrangement requires its own assessment and quotation.</p>')
 body+=_section('related-services','Related services','<p><a href="/services/curtains/">Curtains &amp; Installation</a> · <a href="/uniforms-group-orders/">Uniforms &amp; Group Orders</a> · <a href="/services/mobile-fitting/">On-site Service</a>.</p>')
 source=_frame(route,heading,seo['description'],body).replace(' data-universal-quotation ',' ')
 source=re.sub(r'<script\b[^>]*src="/assets/quotation-bootstrap.js"[^>]*></script>','',source)
 actions=contact_actions('custom-tailoring').replace('href="/services/custom-tailoring/special-order/"','href="'+ROUTES[0]+'#event-enquiry"').replace(' data-quotation-open="garment"','')
 actions=re.sub(r'(data-service-contact="whatsapp" href=")[^"]*',r'\g<1>/whatsapp/?text=Hello%20Mr%20Sewing%20Fashion.%20I%20would%20like%20an%20individual%20quotation%20for%20event%20table%20covers%20and%20skirting.',actions)
 source=re.sub(r'<div\b[^>]*data-shared-contact[^>]*>.*?<!--shared-contact-->','',source,flags=re.S)
 source=re.sub(r'<nav\b[^>]*data-service-contact-bar[^>]*>.*?</nav>','',source,flags=re.S)
 source=source.replace('</body>',actions+'</body>')
 if is_service:source=source.replace('</head>','<script src="/assets/event-textile-enquiry.js" defer></script><style>[data-event-textile-enquiry] label{display:block}[data-event-textile-enquiry] input{width:100%;max-width:650px;min-height:44px;padding:10px;box-sizing:border-box}</style></head>')
 source=finalize(source,ROOT/route.strip('/')/'index.html')
 # A non-garment textile enquiry must not reopen a saved garment basket.
 source=re.sub(r'\sdata-universal-quotation(?:="[^"]*")?(?=[\s>])','',source)
 source=re.sub(r'<script\b[^>]*data-universal-quotation-script[^>]*>.*?</script>','',source,flags=re.S)
 return source

def outputs():
 return {**{ROOT/r.strip('/')/'index.html':render(r)for r in ROUTES},ROOT/'assets/event-textile-enquiry.js':(ROOT/'_templates/event-textile-enquiry.js').read_text()}

if __name__=='__main__':
 for p,s in outputs().items():p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
 print('PASS distinct event-textile service and attributed work story; no candidate photographs published')
