"""Parameterized checks for the bounded service pass, preserving protected output."""
from pathlib import Path
from html import unescape
import sys,json,re,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from service_review import ROUTES,FAQ,decorate
from site_seo import _Metadata,INDEXABLE_ROUTES
from service_experience import quote_route
from terms_reader import EFFECTIVE_HTML_SHA256
rows=[]
for route,ident in ROUTES.items():
 path=ROOT/route.strip('/')/'index.html';s=path.read_text();m=_Metadata(s)
 assert m.canonicals==['https://mrsewingfashion.com'+route],route
 assert len(re.findall(r'<h1\b',s))==1,route
 assert m.meta['robots']==('index, follow'if route in INDEXABLE_ROUTES else 'noindex, follow'),route
 assert not re.search(r'(?:service-hero-actions|p2-hero-actions)[^>]*>[\s\S]*?service-chat-button',s.split('</section>',1)[0]),route
 for actions in re.findall(r'<div class="(?:service-hero-actions|p2-hero-actions)">([\s\S]*?)</div>',s)[:1]:assert len(re.findall(r'<(?:a|button)\b',actions))==1,route
 assert len(re.findall(r'<details class="service-information-detail"',s))>=2,route
 assert 'mr-service-contact-bar'in s and 'data-service-contact="quote"'in s,route
 assert 'logo'not in m.meta['og:image'].lower(),route
 assert m.meta['og:image']==m.meta['twitter:image'],route
 assert 'src="/assets/service-experience.js' in s,route
 if ident in {'care-services','care-planning','order-process','measurements','express'}:assert 'service-review-visual'in s and 'Illustrative service presentation'in s,route
 if ident=='express':assert 'id="express-service-choice"'in s and quote_route('express')=='/services/express-tailoring/#express-service-choice'
 if ident=='mobile-fitting':assert 'Prepare My On-site Request'not in s and 'Seven Included Activities'in s
 if ident=='vip':assert 'service-contact-actions'not in s and 'five people'not in s
 if ident in {'alterations','garment-care'}:
  assert 'One week'in s and '24–48 hours'in s,route
  assert s.count('id="service-enquiry"')==1,route
  assert 'Request an Assessment</button>'not in s and 'service-hero-actions">'not in s,route
 if ident=='vip':assert 'face-to-face'in s and 'personalized guidance'in s
 again=decorate(decorate(s,route),route)
 assert again.count('<!-- shared-service-review:start -->')==s.count('<!-- shared-service-review:start -->'),route
 assert again.count('<!-- service-review-visual:start -->')==s.count('<!-- service-review-visual:start -->'),route
 assert len(re.findall(r'<details class="service-information-detail"',again))==len(re.findall(r'<details class="service-information-detail"',s)),route
 rows.append({'route':route,'status':'PASS','social':m.meta['og:image'],'faqDetails':len(re.findall(r'<details class="service-information-detail"',s))})
assert hashlib.sha256((ROOT/'terms-and-conditions/current/index.html').read_bytes()).hexdigest()==EFFECTIVE_HTML_SHA256
assert (ROOT/'_templates/service-experience.js').read_bytes()==(ROOT/'assets/service-experience.js').read_bytes()
print(json.dumps({'status':'PASS','routes':rows,'frozenTerms':'PASS','sharedAsset':'PASS'},indent=2))
