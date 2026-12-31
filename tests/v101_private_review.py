"""Source-only V1.01 authority/parity checks. No private photos or transports."""
from pathlib import Path
import json,subprocess,sys,re
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from build_v101_customer_review import ASSETS
from v101_customer_review import shares
for n in ASSETS:assert(R/'assets'/n).read_bytes()==(R/'_templates'/n).read_bytes(),n
assert shares('/collections/designs/ms-117/','MS-117').count('<button')==2
assert 'data-quotation-design'not in shares('/test/')
legacy=(R/'assets/collection-design.js').read_text();assert "if($('share-design'))"in legacy;assert"if(enquiry)enquiry.href="in legacy and'if(link){const u=new URL(link.href)'in legacy
B='1d6361631e98a4c4e58f433bcd616f729d613849'
for n in['_data/commercial-policy.json','_data/customer-projects.json','terms-and-conditions/current/index.html']:
 assert(R/n).read_bytes()==subprocess.check_output(['git','show',B+':'+n],cwd=R),n
for n in subprocess.check_output(['git','ls-files','*.pdf'],cwd=R,text=True).splitlines():assert(R/n).read_bytes()==subprocess.check_output(['git','show',B+':'+n],cwd=R),n
s=(R/'assets/measurement-reading/tape-inches-cm.svg').read_text();assert '2.54'in s and'32'in s
for n in['scripts/build_photo_only_gallery.py','scripts/build_photo_viewer.py','scripts/private_candidate_preview.py']:
 assert '(?=[\\s>])'in(R/n).read_text(),n
assert '<script-script'not in(R/'collections/index.html').read_text()
assert 'quotation-bootstrap.js'in(R/'collections/index.html').read_text()
print('PASS shared generated asset parity,two accessible share actions,optional legacy enquiry dependency,frozen prices/projects/effective Terms/PDFs,educational tape reference')
