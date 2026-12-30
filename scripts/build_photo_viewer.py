"""Shared viewer assets and genuine-only Our Work photo browser; freeze metadata."""
import json,re,argparse
from pathlib import Path
from html import escape
from commercial_policy import Edits
from build_shared_review_ui import pages
from shared_review_ui import ROOT,outputs as shared_outputs

def work(source):
 from project_catalog import projects
 from universal_quotation import catalogue
 from build_journey import project_picture
 model=catalogue();records=projects();payload=[]
 for p in records:
  image=p['images'][0];ids={i['src']for i in p['images']};related=[d for d in model['designs']if any(i['src']in ids for i in d['images'])];cats=p.get('categoryIds')or sorted({c for d in related for c in d['categoryIds']if c!='uniforms-group-orders'})
  payload.append({'id':'project-'+p['slug'],'name':p['title'],'description':p['context'],'categoryIds':cats,'images':[{k:i[k]for k in ('src','alt','width','height','fit','position')if k in i}for i in p['images']],'url':'/our-work/'+p['slug']+'/','provenance':'made_by_mr_sewing'})
 labels={c['id']:c['name']for c in model['categories']};categories=sorted({c for d in payload for c in d['categoryIds']});tabs='<nav class="gallery-category-pills" aria-label="Completed work categories"><button type="button" data-gallery-category="" aria-pressed="true">All</button>'+''.join('<button type="button" data-gallery-category="'+c+'" aria-pressed="false">'+escape(labels[c])+'</button>'for c in categories)+'</nav>'
 intro='<section class="journey-intro"><h1>Our Work</h1>'+tabs+'</section>'
 cards=''.join('<article class="show-card" data-id="'+d['id']+'"><a class="design-preview" href="'+d['url']+'" aria-label="Open '+escape(d['name'],quote=True)+'">'+project_picture(p['images'][0],i<2).replace('<img ','<img data-image-src="'+p['images'][0]['src']+'" ',1)+'</a></article>'for i,(d,p)in enumerate(zip(payload,records)))
 browser='<section class="mr-work-photo-browser"><div class="show-grid" id="design-grid">'+cards+'</div><p class="gallery-photo-status" data-gallery-status role="status" aria-live="polite"></p><div data-gallery-end aria-hidden="true"></div><noscript><p>All verified completed projects are shown.</p></noscript></section>'
 def choose(tag,a):
  if tag=='section'and'journey-intro'in a.get('class',''):return intro
  if tag=='div'and('work-project-grid'in a.get('class','')or a.get('id')=='design-grid')or tag=='section'and'mr-work-photo-browser'in a.get('class',''):return browser
  if tag=='nav'and'work-links'in a.get('class',''):return''
  if 'data-quotation-context'in a:return''
 source=re.sub(r'<p[^>]*data-gallery-status[^>]*>.*?</p>|<div[^>]*data-gallery-end[^>]*>.*?</div>|<noscript><p>All verified completed projects are shown.</p></noscript>','',source,flags=re.S)
 s=Edits(source,choose).result();s=re.sub(r'\sdata-universal-quotation(?:="[^"]*")?(?=[\s>])','',s)
 if 'gallery-photo-only'not in re.search(r'<body[^>]*>',s)[0]:s=re.sub(r'<body\b', '<body class="gallery-photo-only"',s,count=1)
 s=re.sub(r'<script id="showroom-data".*?</script>|<link[^>]*href="/assets/gallery-photo-grid.css"[^>]*>|<script[^>]*src="/assets/gallery-photo-grid.js"[^>]*>\s*</script>','',s,flags=re.S)
 return s.replace('</head>','<link rel="stylesheet" href="/assets/gallery-photo-grid.css"><script src="/assets/gallery-photo-grid.js" defer></script></head>',1).replace('</body>','<script id="showroom-data" type="application/json">'+json.dumps({'designs':payload},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script></body>',1)

def outputs():
 out={ROOT/'assets'/n:(ROOT/'_templates'/n).read_text()for n in ['shared-review-ui.js','shared-review-ui.css','photo-browser.js','gallery-photo-grid.js']}
 for p,s in pages():
  if 'data-shared-review-ui'not in s or any(x in p.parts for x in ['terms-and-conditions','privacy-policy','refund-policy','staff']):continue
  s=re.sub(r'<script\b[^>]*src="/assets/photo-browser.js[^\"]*"[^>]*>\s*</script>','',s)
  if p==ROOT/'our-work/index.html':s=work(s)
  s=s.replace('</head>','<script src="/assets/photo-browser.js" defer></script></head>',1)
  out[p]=s
 shared=shared_outputs();out[ROOT/'assets/shared-photo-groups.json']=shared[ROOT/'assets/shared-photo-groups.json'];return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 for path,s in outputs().items():
  if a.check:assert path.read_text()==s,'Stale photo viewer '+str(path.relative_to(ROOT))
  elif not path.exists()or path.read_text()!=s:path.write_text(s)
 print('PASS shared viewer and verified Our Work projection')
if __name__=='__main__':main()
