#!/usr/bin/env python3
"""Generate only the existing Suits landing and its explicitly scoped assets."""
import argparse
from pathlib import Path
from customer_site import frame
from service_homepages import suits_content
from suits_review import outputs
from site_seo import finalize
from build_clean_urls import clean_document

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
generated=outputs()
generated[ROOT/'suits.html']=finalize(frame('/suits/','Suits in Kigali, Rwanda','Plan a custom-made suit in Kigali.',suits_content(),service={'id':'suits','title':'Suit Tailoring','route':'/suits/'}),ROOT/'suits.html')
for path,text in generated.items():
 if args.check:
  if not path.is_file()or path.read_text()!=text:raise SystemExit('Stale Suits output: '+str(path.relative_to(ROOT)))
 else:path.write_text(text)
clean=clean_document('suits.html');path=ROOT/'suits/index.html'
if args.check:
 if path.read_text()!=clean:raise SystemExit('Stale clean Suits route')
else:path.write_text(clean)
print('PASS: Suits source, compatible route and scoped assets synchronized; no other pages generated.')
