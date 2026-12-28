"""Apply only metadata/schema and the approved payment-intent clarification."""
import subprocess,argparse
from seo_review import ROOT,decorate
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();changed=[]
for name in subprocess.check_output(['git','ls-files','*.html'],cwd=ROOT,text=True).splitlines():
 if any(x in name.split('/')for x in ['.github','docs','_templates','tests','assets']):continue
 path=ROOT/name;old=path.read_text();new=decorate(old,path)
 if old!=new:
  changed.append(name)
  if not a.check:path.write_text(new)
if a.check:assert not changed,'Stale SEO projection '+str(changed)
print('PASS bounded SEO projection; changed',len(changed))
