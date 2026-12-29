"""Photo-only existing Gallery projection; metadata and other routes preserved."""
import json,re,argparse
from pathlib import Path
from html import escape
from commercial_policy import Edits
ROOT=Path(__file__).resolve().parents[1]
def decorate(s,path):
 if Path(path).relative_to(ROOT).as_posix()not in {'collections.html','collections/index.html'}:return s
 from shared_review_ui import outputs as shared_outputs
 groups=json.loads(shared_outputs()[ROOT/'assets/shared-photo-groups.json'])['groups']
 groups.sort(key=lambda g:g.get('galleryRank',1000000))
 raw={d['id']:d for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
 designs=[]
 for g in groups:
  if g['kind']not in {'design','project'}:continue
  cats=g.get('categoryIds',[])
  if g['kind']=='design' and 'uniforms-group-orders'not in raw[g['id']].get('catalogueMetadata',{}).get('categoryIds',[]):cats=[c for c in cats if c!='uniforms-group-orders']
  images=[{'position':'center','fit':'contain','avif':'',**i}for i in g['images']]
  designs.append({'id':('project-'+g['id'])if g['kind']=='project'else g['id'],'name':g['name'],'description':g['description'],'categoryIds':cats,'intakeAt':g.get('intakeAt'),'images':images,'url':g['route'],'provenance':'made_by_mr_sewing'if g['kind']=='project'else'design_inspiration'})
 data={'designs':designs}
 categories=json.loads((ROOT/'_data/universal-service-configuration.json').read_text())['categories'];tabs='<nav class="gallery-category-pills" aria-label="Gallery categories"><button type="button" data-gallery-category="" aria-pressed="true">All</button>'+''.join('<button type="button" data-gallery-category="'+c['id']+'" aria-pressed="false">'+escape(c['name'])+'</button>'for c in categories)+'</nav>'
 from build_collections import picture
 cards=''.join('<article class="show-card" data-id="'+d['id']+'"><a class="design-preview" href="'+d.get('url',d.get('route',''))+'" aria-label="Open '+escape(d['name'],quote=True)+'">'+picture(d['images'][0],i<2).replace('(min-width: 768px) 680px, 100vw','(max-width:699px) 48vw, (max-width:1099px) 31vw, 24vw')+'</a></article>'for i,d in enumerate(data['designs']))
 intro='<section class="home-shell show-introduction" aria-labelledby="show-title"><h1 id="show-title">Gallery</h1>'+tabs+'</section>'
 browser='<section class="home-shell show-browser" aria-label="Garment photographs"><div id="design-grid" class="show-grid">'+cards+'</div><p class="gallery-photo-status" data-gallery-status role="status" aria-live="polite"></p><div data-gallery-end aria-hidden="true"></div><noscript><p>All approved designs are shown. Open a photograph for its details.</p></noscript></section>'
 def choose(t,a):
  if t=='section'and'show-introduction'in a.get('class',''):return intro
  if t=='section'and'show-browser'in a.get('class',''):return browser
  if a.get('id')=='service-pricing'or'data-quotation-context'in a or'data-before-ordering-launch'in a:return''
 s=Edits(s,choose).result();s=re.sub(r'<script data-gallery-priority>.*?</script>','',s,flags=re.S);s=re.sub(r'\sdata-universal-quotation(?:="[^"]*")?(?=[\s>])','',s);s=s.replace('class="showroom-browse-page"','class="showroom-browse-page gallery-photo-only"')
 s=re.sub(r'<script\b[^>]*src="/assets/(?:collections-v3|gallery-photo-grid)\.js[^\"]*"[^>]*>\s*</script>','',s);s=re.sub(r'<link\b[^>]*href="/assets/gallery-photo-grid.css[^\"]*"[^>]*>','',s)
 s=re.sub(r'(<script id="showroom-data" type="application/json">).*?(</script>)',lambda m:m[1]+json.dumps(data,ensure_ascii=False,separators=(',',':'))+m[2],s,flags=re.S)
 if 'id="showroom-data"'not in s:s=s.replace('</body>','<script id="showroom-data" type="application/json">'+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script></body>',1)
 assets='<link rel="stylesheet" href="/assets/gallery-photo-grid.css"><script src="/assets/gallery-photo-grid.js" defer></script>'
 viewer='<script src="/assets/photo-browser.js" defer></script>'
 s=s.replace(viewer,assets+viewer,1)if viewer in s else s.replace('</head>',assets+'</head>',1)
 return __import__('seo_review').decorate(s,path)
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 for name in ['collections.html','collections/index.html','assets/gallery-photo-grid.js','assets/gallery-photo-grid.css']:
  path=ROOT/name;s=decorate(path.read_text(),path)if name.endswith('.html')else(ROOT/'_templates'/Path(name).name).read_text()
  if a.check:assert path.read_text()==s,'Stale photo gallery '+name
  else:path.write_text(s)
 print('PASS photo-only Gallery projection')
if __name__=='__main__':main()
