"""Project only the existing information panel; do not rebuild page content."""
from pathlib import Path
import argparse
ROOT=Path(__file__).resolve().parents[1]
CONTROL='<button type="button" data-service-info-size aria-expanded="false" aria-label="Expand information panel to full screen">Expand</button>'
def outputs():
 out={}
 for p in ROOT.rglob('*.html'):
  if any(x in p.relative_to(ROOT).parts for x in {'.git','node_modules','docs','_templates','tests','assets','.github'}):continue
  s=p.read_text()
  if 'data-before-ordering-launch' in s and 'id="mrServiceInformation"' in s:
   if 'data-service-info-size' not in s:s=s.replace('<button type="button" data-service-info-close',CONTROL+'<button type="button" data-service-info-close')
   out[p]=s
 for name in ['service-experience.js','shared-review-ui.css']:
  out[ROOT/'assets'/name]=(ROOT/'_templates'/name).read_text()
 return out
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args()
 for p,s in outputs().items():
  if args.check:assert p.read_text()==s,str(p)
  elif p.read_text()!=s:p.write_text(s)
 print('PASS scoped panel projection')
