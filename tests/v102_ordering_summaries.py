"""Focused source-backed practical summaries;no price or legal activation."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
from html import unescape
import sys,json,re,subprocess
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from ordering_summary import SCOPE,body
from shared_review_ui import topic
from commercial_policy import model,money
c=model()
for route in SCOPE:
 p=R/topic(route)['asset'].lstrip('/');data=json.loads(p.read_text());html=data['html'];assert 'data-ordering-summary'in html
 assert '<table'not in html and len(re.sub('<[^>]+>',' ',html).split())<=310,(route,'wall of text')
 assert all(x in html for x in['<h2>Price</h2>','<h2>Timing</h2>','<h2>What to provide</h2>','/terms-and-conditions/current/'])
 # V1.03: the approved detailed FAQ can be a specific topic or the same service's FAQ anchor.
 href=unescape(re.search(r'<p class="ordering-detail-links"><a href="([^"]+)"',html)[1]);u=urlsplit(href)
 assert href!='/faq/' and not u.netloc
 target=R/unquote(u.path).strip('/')/'index.html';assert target.is_file(),(route,href)
 if u.fragment:assert 'id="'+u.fragment+'"'in target.read_text(),(route,href)
 assert len(re.findall(r'<li>',html))<=20
 if route in['/services/wedding-tailoring/','/services/graduation-tailoring/']:
  assert 'individually quoted'in html and'150,000'not in html and'1–3 weeks'in html and'2–5 days'in html
 if route in['/services/alterations/','/services/garment-care/']:assert'one week'in html and'24–48 hours'in html and'20%'in html
 if route=='/services/mobile-fitting/':
  for fees in c['onsiteBaseFees'].values():
   for fee in fees:assert money(fee)in html
 if route in['/services/curtains/','/services/event-textiles/','/uniforms-group-orders/','/services/vip/']:assert'1–3 weeks'not in html and'24–48 hours'not in html
for n in['_data/commercial-policy.json','terms-and-conditions/current/index.html']:
 assert(R/n).read_bytes()==subprocess.check_output(['git','show','faae1780:'+n],cwd=R),n
print('PASS'+str(len(SCOPE))+'concise service/category ordering summaries;12approvedonsitefees;wedding/graduation individualquote;correct estimates;unchangedcentralprices/effectiveTerms')
