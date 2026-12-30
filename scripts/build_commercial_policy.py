"""Focused central commercial-policy projection; do not rebuild Home/category layouts or legal documents."""
from pathlib import Path
import argparse,json,re
from commercial_policy import ROOT,decorate
from shared_review_ui import decorate as controls,outputs as shared_outputs
from build_shared_review_ui import pages

def outputs():
 out={p:controls(s,p)for p,s in pages()}
 from build_commerce import loyalty,referral
 for route,fn in [('/loyalty-program/',loyalty),('/referral-program/',referral)]:
  p=ROOT/route.strip('/')/'index.html';out[p]=fn()
  legacy=ROOT/(route.strip('/')+'.html')
  if legacy.exists():
   # Preserve legacy redirect script/metadata authority by migrating original
   # body at final projection rather than creating another entry route.
   from site_seo import finalize
   out[legacy]=finalize(fn(),legacy)
 from customer_site import information
 for route in ['/benefits/','/payments/','/customer-information/','/delivery-and-collection/','/guides/fabrics/']:
  p=ROOT/route.strip('/')/'index.html'
  if route!='/guides/fabrics/':
   from site_seo import finalize
   out[p]=finalize(information(route),p)
 from faq_help import outputs as faq_outputs
 out.update(faq_outputs())
 from universal_quotation import outputs as quotation_outputs
 out.update(quotation_outputs())
 # All current topic/FAQ metadata projections share the same authoritative text.
 for key in list(out):
  if key.suffix=='.html':out[key]=controls(out[key],key)
 for name in ['commercial-policy.css','commercial-policy.js']:out[ROOT/'assets'/name]=(ROOT/'_templates'/name).read_text()
 out[ROOT/'assets/universal-quotation.js']=(ROOT/'_templates/universal-quotation.js').read_text()
 out[ROOT/'assets/service-experience.js']=(ROOT/'_templates/service-experience.js').read_text()
 from service_experience import outputs as service_outputs
 out.update({p:v for p,v in service_outputs().items()if p.parent==ROOT/'assets/service-information'and p.suffix=='.json'})
 # Ordering fragments derive the page's current projected main, not stale disk.
 from shared_review_ui import MAIN,topic,Sections
 for route in MAIN:
  if route=='/':continue
  p=ROOT/route.strip('/')/'index.html';s=out.get(p,p.read_text());row=topic(route)
  if route=='/collections/':s=out.get(ROOT/'clothing/complete-outfits/index.html',s)
  fragment=''.join(Sections(s).out)
  out[ROOT/row['asset'].lstrip('/')]=json.dumps({'schemaVersion':1,'id':row['id'],'route':route,'title':row['label'],'html':fragment},ensure_ascii=False)+'\n'
 # Compatibility asset from the former Outfits hub: current Gallery has no
 # ordering launcher. Keep the old asset ID, but derive it from its actual
 # garment-category successor rather than leave obsolete timings on disk.
 legacy=ROOT/'assets/service-information/orderingcollections.json'
 if legacy.exists():
  route='/clothing/complete-outfits/';path=ROOT/route.strip('/')/'index.html';source=out.get(path,path.read_text())
  out[legacy]=json.dumps({'schemaVersion':1,'id':'orderingcollections','route':route,'title':'Before Ordering Complete Outfits','legacyRoute':'/collections/','html':''.join(Sections(source).out)},ensure_ascii=False)+'\n'
 out.pop(ROOT/'faq/index.html',None)
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();out=outputs()
 for path,text in out.items():
  if a.check:assert path.exists()and path.read_text()==text,'Stale commercial output '+str(path.relative_to(ROOT))
  else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 from build_clean_urls import clean_document
 path=ROOT/'faq/index.html';text=clean_document('faq.html')
 if a.check:assert path.read_text()==text,'Stale FAQ canonical projection'
 else:path.write_text(text)
 print('PASS focused central commercial projection',len(out),'outputs; frozen legal documents not rebuilt')
if __name__=='__main__':main()
