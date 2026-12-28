"""Scoped panel and frozen-v14 content/route/data preservation."""
from pathlib import Path
import subprocess,sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from build_before_order_panel import CONTROL,outputs
BASE='11ee752b5246e4877386ab996826d6df9a3cc030'
checks=[]
for name in subprocess.check_output(['git','ls-tree','-r','--name-only',BASE],cwd=ROOT,text=True).splitlines():
 p=ROOT/name
 if name.endswith('.html'):
  old=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,text=True);new=p.read_text()
  assert new.replace(CONTROL,'')==old,(name,'unexpected content change')
  if 'data-before-ordering-launch' in old and 'id="mrServiceInformation"'in old:
   assert new.count('data-service-info-size')==1,name
   import re
   cfg=json.loads(re.search(r'<script[^>]*data-service-experience-config[^>]*>(.*?)</script>',new,re.S)[1])
   for row in cfg['topics']:
    payload=json.loads((ROOT/row['asset'].lstrip('/')).read_text())
    assert payload['id']==row['id'] and payload['route']==row['route'],(name,row)
    guide=ROOT/row['route'].split('?')[0].split('#')[0].strip('/')
    assert guide.is_file() or (guide/'index.html').is_file(),(name,'missing guide',row['route'])
   checks.append({'path':name,'topics':len(cfg['topics']),'direct':cfg.get('directTopic',False)})
 elif name.startswith(('assets/service-information/','_data/','assets/images/')) or name in ['sitemap.xml','_redirects','assets/photo-browser.js','assets/shared-photo-groups.json','assets/shared-review-ui.js','assets/universal-quotation.js','assets/customer-tracking.js','assets/meta-event-adapter.js']:
  assert p.read_bytes()==subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT),(name,'frozen source changed')
for p,s in outputs().items():assert p.read_text()==s,str(p)
print(json.dumps({'status':'PASS','baseline':BASE,'panels':checks,'preservation':'all HTML identical except panel size control; JSON/media/Gallery/viewer/quotes/SEO/tracking preserved'},indent=2))
