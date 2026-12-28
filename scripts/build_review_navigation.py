"""Synchronize existing shared headers/assets without regenerating page content."""
import argparse,subprocess
from pathlib import Path
from build_homepage import Section
from custom_tailoring import component
from site_seo import route_for
ROOT=Path(__file__).resolve().parents[1]
BASE='c43c94c248249b00ef6986eadc9b64604043a39d'
def outputs():
 out={};oldcss=subprocess.check_output(['git','show',BASE+':_templates/shared/navigation.css'],cwd=ROOT,text=True);css=(ROOT/'_templates/shared/navigation.css').read_text();oldjs=subprocess.check_output(['git','show',BASE+':_templates/shared/navigation.js'],cwd=ROOT,text=True);js=(ROOT/'_templates/shared/navigation.js').read_text()
 for name in subprocess.check_output(['git','ls-files','*.html','assets/*.js'],cwd=ROOT,text=True).splitlines():
  if name == 'terms-and-conditions/current/index.html' or name.startswith(('_','.','docs/','tests/','functions/')):continue
  p=ROOT/name;s=p.read_text();new=s
  if name.endswith('.html'):
   parser=Section(s,'header',('id','home'));parser.feed(s)
   if parser.markup:new=new.replace(parser.markup,component('header',route_for(p)).rstrip(),1)
   if css not in new:new=new.replace(oldcss,css)
  else:new=new.replace(oldjs,js) if js not in new else new
  if name.endswith(".html"):
   from service_experience import decorate
   from universal_experience import decorate as quotation
   from image_scheduling import finalize
   new=finalize(quotation(decorate(new,p),p),route_for(p))
  if new!=s:out[p]=new
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args();out=outputs()
 if args.check and out:raise SystemExit('Stale shared navigation: '+str(next(iter(out))))
 for path,s in out.items():path.write_text(s)
 print('PASS shared navigation:',len(out),'changed')
