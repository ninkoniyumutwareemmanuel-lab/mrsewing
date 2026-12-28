"""Apply only current owner wording/FAQ corrections to existing outputs."""
import argparse,json
from owner_review_corrections import ROOT,decorate
from build_shared_review_ui import pages

def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 out={path:decorate(s,path)for path,s in pages()}
 for path in list((ROOT/'assets/service-information').glob('*.json'))+list((ROOT/'assets').glob('*faq*.json')):
  out[path]=decorate(path.read_text(),path)
 out[ROOT/'assets/shared-review-ui.js']=(ROOT/'_templates/shared-review-ui.js').read_text()
 for path,text in out.items():
  if a.check:assert path.read_text()==text,'Stale owner correction '+str(path.relative_to(ROOT))
  elif path.read_text()!=text:path.write_text(text)
 from shared_review_ui import outputs
 # Reuse existing authoritative page extraction for ordering guides only.
 for path,text in outputs().items():
  if path.parent!=ROOT/'assets/service-information' or not path.name.startswith('ordering'):continue
  text=decorate(text,path)
  if a.check:assert path.read_text()==text,'Stale ordering guide '+str(path)
  else:path.write_text(text)
 print('PASS bounded owner wording/FAQ projection')
if __name__=='__main__':main()
