"""Approved curtain service and isolated enquiry; garment selection is never read."""
from pathlib import Path
from html import escape, unescape
import json,re
ROOT=Path(__file__).resolve().parents[1]

def data():return json.loads((ROOT/'_data/curtains-service.json').read_text())
def section(ident,title,body):
 from phase_one_presentation import section as shared
 return shared(ident,title,body)
def information():
 d=data()
 return '<p>'+escape(d['scope'])+'</p><ol class="p1-process">'+''.join('<li><h3>'+escape(t)+'</h3><p>'+escape(p)+'</p></li>'for t,p in d['steps'])+'</ol><p>Confirm the curtain-specific scope, quotation and arrangements with the team. Garment package prices, garment advances and independent appointment fees are not automatically applied to this enquiry.</p>'
def related_link():return '<p data-curtains-related><a class="home-text-link" href="/services/curtains/">Custom Curtains &amp; Installation (Amarido)</a> — fabric and style consultation, measurement and agreed installation.</p>'
def form():
 from terms_reader import effective_consent_metadata
 EFFECTIVE_HTML_SHA256=effective_consent_metadata()['sha256']
 existing=(ROOT/'_templates/homepage-quotation.html').read_text();action=unescape(re.search(r'<form[^>]*action="([^"]+)"',existing)[1]);key=unescape(re.search(r'name="access_key" value="([^"]+)"',existing)[1]);assert action=='https://api.web3forms.com/submit'
 def inp(ident,name,label,type='text',required=True,extra=''):
  return '<div><label for="'+ident+'">'+label+(' (required)'if required else ' (optional)')+'</label><input id="'+ident+'" name="'+name+'" type="'+type+'" '+('required 'if required else '')+extra+'></div>'
 def select(ident,name,label,choices):return '<div><label for="'+ident+'">'+label+' (required)</label><select id="'+ident+'" name="'+name+'" required><option value="">Select an option</option>'+''.join('<option>'+escape(x)+'</option>'for x in choices)+'</select></div>'
 fields=inp('curtainNeighborhood','Neighborhood','Neighborhood / area',extra='maxlength="160" autocomplete="address-level3"')+select('curtainProperty','Property','Property type',['Home','Apartment','Office — assessment required'])+select('curtainProject','Project','New or replacement curtains',['Replacement curtains','Newly built home / apartment','Newly occupied home / apartment','Other — describe below'])+inp('curtainRooms','Rooms','Number of rooms','number',extra='min="1" max="9999" step="1" inputmode="numeric"')+inp('curtainWindows','Windows','Number of windows','number',extra='min="1" max="9999" step="1" inputmode="numeric"')+select('curtainRail','Existing Rod / Track','Is a rod or track already present?',['Yes','No','Unsure'])+inp('curtainDate','Preferred Date','Preferred date','date',False)
 fields+='<div class="curtain-full"><label for="curtainDetails">Room / window details and fabric or style requirements (required)</label><textarea id="curtainDetails" name="Window Details" maxlength="4000" rows="4" required></textarea></div>'
 fields+=inp('requestName','Full Name','Full name',extra='autocomplete="name" maxlength="160"')+inp('requestPhone','Phone Number','Phone / WhatsApp','tel',extra='autocomplete="tel" maxlength="40" inputmode="tel"')+inp('requestEmail','Email Address','Email address','email',False,'autocomplete="email" maxlength="254"')
 return ('<p>Tell us about your windows for a curtain-specific quotation. Saved garment choices stay separate. A request does not confirm a price, appointment or completion date.</p>'
 +'<form id="curtainEnquiryForm" action="'+escape(action,quote=True)+'" method="post" data-curtain-enquiry><input type="hidden" name="access_key" value="'+escape(key,quote=True)+'"><input type="hidden" name="Agreement Snapshot" value="'+EFFECTIVE_HTML_SHA256+'"><div class="honey-field" aria-hidden="true"><label for="curtainWebsite">Leave empty</label><input id="curtainWebsite" name="botcheck" tabindex="-1" autocomplete="off"></div><div class="curtain-fields">'+fields+'</div><label class="request-check"><input id="curtainConsent" type="checkbox" required><span>I have read the <a href="/terms-and-conditions/current/">current Terms &amp; Conditions</a> and <a href="/privacy-policy/">Privacy Policy</a> and request review of my curtain enquiry. Final arrangements require confirmation.</span></label><button type="submit" disabled class="home-button home-button-gold">Review Curtain Enquiry</button></form>'
 +'<section id="curtainReview" hidden tabindex="-1"><h3>Review Your Curtain Enquiry</h3><dl></dl><button type="button" data-curtain-edit class="home-button home-button-outline">Edit details</button> <button type="button" data-curtain-send class="home-button home-button-gold">Submit Curtain Enquiry</button></section><p id="curtainStatus" role="status" aria-live="polite"></p><section id="curtainSuccess" hidden tabindex="-1"><h3>Enquiry accepted for review</h3><p>The submission service accepted your curtain enquiry. Actual email receipt is not confirmed here. The team must confirm the quotation and arrangements.</p></section><p><a data-curtain-chat class="home-button home-button-outline" href="/whatsapp/?text=Hello%20Mr%20Sewing.%20I%20would%20like%20to%20discuss%20custom%20curtains%20%28Amarido%29.">Request Quote on WhatsApp</a></p><noscript><p>JavaScript is required for review and confirmed submission. Please use the permanent Call or WhatsApp actions to discuss curtains.</p></noscript>')
def render():
 from phase_two_pages import _frame
 from service_experience import service_tools
 from customer_navigation import breadcrumb
 d=data();body=breadcrumb([('Home','/'),('Services','/services/'),(d['name'],None)])+'<section class="p2-category-hero curtain-intro" aria-labelledby="curtains-title"><p class="home-eyebrow">Amarido · Kigali, Rwanda</p><h1 id="curtains-title">'+escape(d['name'])+'</h1><p>'+escape(d['intro'])+'</p><a class="home-button home-button-gold" href="#curtain-enquiry">Plan Your Curtain Enquiry</a></section>'+service_tools('curtains')
 body+=__import__('stock_illustrations').curtain_gallery()
 body+=section('curtain-process','Curtains for your space',information())
 body+=section('curtain-faq','Before you start',''.join('<details class="service-information-detail"><summary>'+escape(q)+'</summary><p>'+escape(a)+'</p></details>'for q,a in d['faqs']))
 body+=section('curtain-enquiry','Request a Curtain Quotation',form())
 body+=section('related-services','Other services','<p><a href="/services/custom-tailoring/">Custom Tailoring</a> · <a href="/services/mobile-fitting/">On-site Service</a> · <a href="/services/">Explore all services</a></p><p>Any separate service and its applicable charges require agreement; a recommendation does not add a charge to your curtain enquiry.</p>')
 seo=json.loads((ROOT/'_data/public-page-seo.json').read_text())[d['route']];source=_frame(d['route'],d['name'],seo['description'],body)
 source=source.replace('class="tailoring-page customer-site phase-one-page phase-two-page"','class="tailoring-page customer-site phase-one-page phase-two-page curtain-page" data-service-launcher-anchor="curtains-title"')
 return source.replace('</head>','<link rel="stylesheet" href="/assets/curtains.css"></head>',1).replace('</body>','<script src="/assets/curtains.js" defer></script></body>',1)
def outputs():
 return {ROOT/'services/curtains/index.html':render(),ROOT/'assets/curtains.css':(ROOT/'_templates/curtains.css').read_text(),ROOT/'assets/curtains.js':(ROOT/'_templates/enquiry-submission-guard.js').read_text()+'\n'+(ROOT/'_templates/curtains.js').read_text(),ROOT/'assets/service-information/curtains.json':json.dumps({'schemaVersion':1,'id':'curtains','title':'Curtain Consultation & Quotation','route':data()['route']+'#curtain-process','html':information()},ensure_ascii=False)+'\n'}
