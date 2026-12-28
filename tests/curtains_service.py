"""Focused curtain routing, content, intake separation and immutable legal checks."""
import sys,json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from curtains import data
from site_seo import _Metadata,INDEXABLE_ROUTES
from service_experience import topic_model,quote_route
from terms_reader import EFFECTIVE_HTML_SHA256
s=(ROOT/'services/curtains/index.html').read_text();d=data();meta=_Metadata(s)
assert meta.canonicals==['https://mrsewingfashion.com/services/curtains/']
assert d['route'] in INDEXABLE_ROUTES and 'https://mrsewingfashion.com/services/curtains/' in (ROOT/'sitemap.xml').read_text()
assert all(word in meta.meta['description'] for word in ['curtains','Kigali','measurement','installation'])
assert s.count('<h1')==1 and 'Amarido' in s
assert 'id="curtainEnquiryForm"' in s and 'id="customerRequestForm"' not in s
assert 'data-universal-quotation-script' not in s and 'data-quotation-context' not in s
for field in ['Neighborhood','Rooms','Windows','Window Details','Existing Rod / Track','Project','Preferred Date']:
 assert 'name="'+field+'"' in s,field
assert re.search(r'<input[^>]*name="Preferred Date"[^>]*>',s)and'required'not in re.search(r'<input[^>]*name="Preferred Date"[^>]*>',s)[0]
for bad in ['name="Quantity"','name="Design Reference"','70%','100,000','blinds']:
 assert bad not in s,bad
assert quote_route('curtains')=='#curtain-enquiry'
assert [t['id']for t in topic_model('curtains')]==['curtains','privacy','refund','support']
assert json.loads((ROOT/'assets/service-information/curtains.json').read_text())['route']==topic_model('curtains')[0]['route']
js=(ROOT/'assets/curtains.js').read_text();assert 'MrEnquirySubmission(' in js and 'providerOutcome' in js
assert not any(k in js for k in ['MrDesignSelections','localStorage','MrUniversalQuotation'])
for file in ['index.html','services.html','services/index.html','mensuits/index.html','services/custom-tailoring/index.html']:
 html=(ROOT/file).read_text();assert 'href="/services/curtains/"'in html,file
assert hashlib.sha256((ROOT/'terms-and-conditions/current/index.html').read_bytes()).hexdigest()==EFFECTIVE_HTML_SHA256
assert d['representativeImage']is None and ('LOGO'in meta.meta['og:image'].upper()or'logo'in meta.meta['og:image'])
print('PASS: curtain service route/SEO, approved scope, isolated intake, scoped Info, discovery, honest image fallback and frozen Terms.')
