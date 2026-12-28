#!/usr/bin/env python3
"""Build/check the bounded existing service pass; never rebuild protected pages."""
import argparse
from pathlib import Path
from service_review import ROUTES
from site_seo import ROOT,finalize

def outputs():
 from build_journey import services,service_page
 from customer_site import service_page as principal,process_page
 from build_completion import care_info_page
 records={s['route']:s for s in services()};out={}
 out[ROOT/'assets/service-review.css']=(ROOT/'_templates/service-review.css').read_text()
 for route in ROUTES:
  if route=='/services/vip/':text=principal('vip')
  elif route.endswith('/garment-care/services/'):text=care_info_page('services')
  elif route.endswith('/garment-care/planning/'):text=care_info_page('planning')
  elif route in {'/our-process/','/made-to-measure/'}:text=process_page(route)
  else:text=service_page(records[route])
  path=ROOT/route.strip('/')/'index.html';out[path]=finalize(text,path)
 # Maintain the existing content-bearing service aliases through their original
 # source identity; exact server redirects are preserved separately.
 import json
 aliases=json.loads((ROOT/'_data/route-aliases.json').read_text())
 for name,route in aliases.items():
  if route not in ROUTES:continue
  old=(ROOT/name).read_text()
  if '<main'not in old or 'http-equiv="refresh"'in old:continue
  text=out[ROOT/route.strip('/')/'index.html']
  from build_clean_urls import legacy_script
  text=text.replace('<head>','<head>'+legacy_script(name),1)
  out[ROOT/name]=finalize(text,ROOT/name)
 # Propagate the latest owner-confirmed care/alteration website estimates only
 # through their existing public information/FAQ projections. Never rebuild
 # effective Terms, Privacy, Refund, Home, Curtains or clothing categories.
 from customer_site import information
 for route in ['/customer-information/']:
  p=ROOT/route.strip('/')/'index.html';out[p]=finalize(information(route),p)
 from faq_help import outputs as faq_outputs,catalogue
 owners=catalogue()[3]
 targets={ROOT/'faq.html',*[ROOT/'faq'/owners[k]/'index.html'for k in ['alter-timing','care-timing','alterations-cost','washing-suit-cost']]}
 out.update({p:v for p,v in faq_outputs().items()if p in targets})
 from service_experience import outputs as info_outputs
 out.update({p:v for p,v in info_outputs().items()if p.suffix=='.json' and p.parent==ROOT/'assets/service-information'})
 return out

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');a=parser.parse_args()
 out=outputs()
 for path,text in out.items():
  if a.check:assert path.is_file()and path.read_text()==text,'Stale scoped service output: '+str(path.relative_to(ROOT))
  else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 from build_clean_urls import clean_document
 p=ROOT/'faq/index.html';text=clean_document('faq.html')
 if a.check:assert p.read_text()==text,'Stale FAQ search/canonical projection'
 else:p.write_text(text)
 print('PASS:12 service/options pages plus scoped timing information/FAQ projections synchronized; Home/categories/Curtains/effective Terms/Privacy/Refund not rebuilt.')
if __name__=='__main__':main()
