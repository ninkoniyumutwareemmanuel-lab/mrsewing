"""Bounded V1.04 source projection,using maintained controllers and actual metadata."""
from pathlib import Path
import json
from v104_corrections import ROOT,decorate
ASSETS=['homepage-daily-photos.js','photo-browser.js','gallery-photo-grid.js','gallery-photo-grid.css','shared-review-ui.js','shared-review-ui.css','universal-quotation.js','quotation-bootstrap.js','service-experience.js','event-textile-enquiry.js','quotation-arrangements.js','v101-customer-review.js']
def outputs():
 out={ROOT/'assets'/n:(ROOT/'_templates'/n).read_text()for n in ASSETS}
 from universal_quotation import outputs as quotation_outputs
 # Catalogue bytes/prices intentionally unchanged;generate only updated rule engine.
 out[ROOT/'assets/universal-quotation-engine.mjs']=(ROOT/'scripts/edge/universal-quotation-engine.mjs').read_text();out[ROOT/'assets/daily-photo-order.mjs']=(ROOT/'scripts/edge/daily-photo-order.mjs').read_text()
 from enquiry_options import customer_client
 out[ROOT/'assets/customer-site.js']=customer_client()
 from service_experience import topic_content
 payload=json.loads((ROOT/'assets/service-information/faq.json').read_text());payload['html']=topic_content('faq');out[ROOT/'assets/service-information/faq.json']=json.dumps(payload,ensure_ascii=False)+'\n'
 from shared_review_ui import outputs as shared_outputs
 out[ROOT/'assets/shared-photo-groups.json']=shared_outputs()[ROOT/'assets/shared-photo-groups.json']
 groups=json.loads(out[ROOT/'assets/shared-photo-groups.json'])['groups']
 for p in sorted(ROOT.rglob('*.html')):
  if any(x in p.relative_to(ROOT).parts for x in ['.git','.github','docs','_templates']):continue
  if p.relative_to(ROOT).as_posix()=='terms-and-conditions/current/index.html':continue
  text=p.read_text();out[p]=decorate(text,p,groups)
 return out
if __name__=='__main__':
 for p,v in outputs().items():p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v)
 print('PASS V1.04 bounded shared source projection;no commercial/Terms activation')
