"""Explicit owner-private overlay only; never called by production generators.

Inputs are an already guarded sanitized export and a PRIVATE visual-review
manifest outside this repository. No candidate original/metadata is committed.
The output must be a NEW folder outside every checkout. No provider transport.
"""
from pathlib import Path
from html import escape
import argparse,collections,json,re,shutil,hashlib,sys
from PIL import Image,ImageOps
from commercial_policy import Edits

ROOT=Path(__file__).resolve().parents[1]
def install(baseline,manifest,output):
 baseline=Path(baseline).resolve();output=Path(output).resolve();manifest=Path(manifest).resolve()
 assert not output.exists()and not output.is_relative_to(ROOT)and not manifest.is_relative_to(ROOT)
 for n in ['index.html','collections/index.html','our-work/index.html']:
  s=(baseline/n).read_text();assert 'preview-safety.js'in s and re.search(r'<meta[^>]*name="robots"[^>]*content="noindex',s)
 assert (baseline/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'
 assert "form-action 'none'"in(baseline/'_headers').read_text()
 rows=json.loads(manifest.read_text());assert len(rows)==250
 assert all(r['publicReleaseApproved']is False for r in rows)
 selected=[r for r in rows if r['privateDisposition']=='PRIVATE_REVIEW_ONLY']
 shutil.copytree(baseline,output);assets=output/'assets/owner-private-candidates';assets.mkdir()
 groups=collections.OrderedDict();photoAccounting=[]
 for r in selected:
  p=Path(r['sourcePath']);assert p.is_file()and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
  ident=r['sha256'][:20];images={}
  # Uncropped encodes only. Existing supplied800/2000derivatives are used;
  # originals remain outside served output;no retouching/model invention.
  for role,bound in [('thumb',320),('preview',800),('zoom',2000)]:
   supplied=r.get('previewPath'if role=='preview'else'zoomPath'if role=='zoom'else'')
   im=ImageOps.exif_transpose(Image.open(supplied if supplied and Path(supplied).is_file()else p)).convert('RGB');im.thumbnail((bound,bound))
   target=assets/(ident+'-'+role+'.webp');im.save(target,'WEBP',quality=90,method=5);images[role]={'src':'/'+target.relative_to(output).as_posix(),'width':im.width,'height':im.height}
  primary=r['primaryCategory'];gid='private-'+hashlib.sha256(r['reviewGroup'].encode()).hexdigest()[:16]
  g=groups.setdefault(gid,dict(id=gid,kind='project'if r['kind']=='genuine'else'design',name=r['title'],description='',route='/review/designs/'+gid+'/',categoryIds=[primary],images=[],privateReviewOnly=True,publicReleaseApproved=False,provenanceLabel='Owner-confirmed Mr Sewing work · private review; public clearance pending'if r['kind']=='genuine'else'Design Inspiration · private review; not made by Mr Sewing',candidateIds=[],intakeOrder=0))
  assert g['categoryIds']==[primary],('A story must have one reviewed primary category',gid,primary,g['categoryIds'])
  if primary=='event-textiles':g.update(name='Black conference table covers and pleated skirting',route='/our-work/fifa-council-meeting-table-textiles/',description='Owner-supplied views for private review of fitted black table covers and pleated skirting. Mr Sewing confirms the textile work for the March2023 Kigali meeting context;exact image/event attribution and public permissions remain for owner confirmation. No FIFA endorsement,direct contract,chair,furniture or AV supply is claimed.')
  elif not g['description']:g['description']=r['details']+' Owner-supplied work for private portfolio review.'if r['kind']=='genuine'else r['details']+' Design inspiration for discussing tailoring in Kigali or a remote enquiry;fabric,construction and feasibility require assessment.'
  # Only one primary garment category;show exact alternate details below photo.
  g['images'].append(dict(src=images['zoom']['src'],preview=images['preview']['src'],thumb=images['thumb']['src'],width=images['zoom']['width'],height=images['zoom']['height'],alt=r['details'],viewLabel=r['details'],fit='contain',position='center',candidateId=r['candidateId'],srcset=images['thumb']['src']+' '+str(images['thumb']['width'])+'w, '+images['preview']['src']+' '+str(images['preview']['width'])+'w',sizes='(max-width:699px) 48vw,(max-width:1099px) 31vw,24vw'))
  g['candidateIds'].append(r['candidateId']);g['intakeOrder']=max(g['intakeOrder'],r['manifestRow'])
  photoAccounting.append(dict(candidateId=r['candidateId'],originalSHA256=r['sha256'],privateGroup=gid,primaryCategory=primary,images=images,publicReleaseApproved=False,processing='Uncropped responsive encodes;no retouch,AI recreation,sourceoriginal or EXIF copied'))
 library=json.loads((output/'assets/shared-photo-groups.json').read_text());old=library['groups'];new=sorted(groups.values(),key=lambda g:g['intakeOrder'],reverse=True)
 # Keep one story for the existing event-textile route,not a second project.
 routes={g['route']for g in new};old=[g for g in old if g['route']not in routes]
 library['groups']=[g for g in new if g['kind']=='project']+[g for g in old if g['kind']=='project']+[g for g in new if g['kind']!='project']+[g for g in old if g['kind']!='project']
 (output/'assets/shared-photo-groups.json').write_text(json.dumps(library,ensure_ascii=False,separators=(',',':')))
 config=json.loads((ROOT/'_data/universal-service-configuration.json').read_text());categories=config['categories'];extra=[dict(id='womens-skirts',name="Women’s Skirts",route='/clothing/womens-skirts/'),dict(id='made-in-rwanda-shirts',name='Made in Rwanda Shirts',route='/clothing/made-in-rwanda-shirts/')];categories+=extra
 labels={c['id']:c['name']for c in categories};labels['event-textiles']='Event Textiles'
 def payload(g):return dict(id=g['id'],name=g['name'],description=g['description'],images=g['images'],categoryIds=g.get('categoryIds',[]),url=g['route'],provenance='made_by_mr_sewing'if g['kind']=='project'else'design_inspiration')
 def grid(records):
  cards=[]
  for i,g in enumerate(records):
   im=g['images'][0];src=im.get('preview',im['src']);sizes='(max-width:699px) 48vw,(max-width:1099px) 31vw,24vw';ss=im.get('srcset','')
   attrs=(' src="'+escape(src,quote=True)+'"'+(' srcset="'+escape(ss,quote=True)+'" sizes="'+sizes+'"'if ss else''))if i<8 else' data-gallery-preview="'+escape(src,quote=True)+'"'+(' data-image-srcset="'+escape(ss,quote=True)+'"'if ss else'')
   cards.append('<article class="show-card" data-id="'+escape(g['id'],quote=True)+'"><a class="design-preview" href="'+escape(g['route'],quote=True)+'" data-photo-source="'+escape(im['src'],quote=True)+'" aria-label="Open '+escape(g['name'],quote=True)+'"><img'+attrs+' data-image-src="'+escape(im['src'],quote=True)+'" width="'+str(im['width'])+'" height="'+str(im['height'])+'" alt="'+escape(im['alt'],quote=True)+'" loading="'+('eager'if i<8 else'lazy')+'" decoding="async"'+(' fetchpriority="high"'if i<2 else'')+'></a></article>')
  return '<section class="home-shell show-browser" aria-label="Photographs"><div id="design-grid" class="show-grid">'+''.join(cards)+'</div><p class="gallery-photo-status" data-gallery-status role="status" aria-live="polite"></p><div data-gallery-end aria-hidden="true"></div><noscript><p>All review photographs are available below;public release clearance is not inferred.</p></noscript></section>'
 def tabs(records):
  present={c for g in records for c in g.get('categoryIds',[])}
  return '<nav class="gallery-category-pills" aria-label="Photograph categories"><button type="button" data-gallery-category="" aria-pressed="true">All</button>'+''.join('<button type="button" data-gallery-category="'+c['id']+'" aria-pressed="false">'+escape(c['name'])+'</button>'for c in categories if c['id']in present)+'</nav>'
 def attach(s,records):
  s=re.sub(r'<script id="showroom-data".*?</script>','',s,flags=re.S)
  for name in ['gallery-photo-grid.css','gallery-photo-grid.js','photo-browser.js']:
   s=re.sub(r'<(?:link|script)\b[^>]*(?:href|src)="/assets/'+re.escape(name)+r'[^\"]*"[^>]*>(?:\s*</script>)?','',s)
  s=re.sub(r'<body\b', '<body data-owner-private-candidates="true"',s,count=1)
  if 'gallery-photo-only'not in re.search(r'<body[^>]*>',s)[0]:s=re.sub(r'(<body[^>]*class=")',r'\1gallery-photo-only ',s,count=1)if re.search(r'<body[^>]*class=',s)else s.replace('<body ','<body class="gallery-photo-only" ',1)
  s=s.replace('</head>','<link rel="stylesheet" href="/assets/gallery-photo-grid.css"><script src="/assets/gallery-photo-grid.js" defer></script><script src="/assets/photo-browser.js" defer></script><style>.show-grid{width:100%}.show-browser{margin-block:1rem}body.gallery-photo-only .show-grid img{object-fit:contain}.private-review-note{font-size:.85rem;color:#d6bd89}</style></head>',1)
  return s.replace('</body>','<script id="showroom-data" type="application/json">'+json.dumps({'designs':[payload(g)for g in records]},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script></body>',1)
 affected=[]
 for name,kind in [('collections/index.html',None),('collections.html',None),('our-work/index.html','project')]:
  path=output/name;s=path.read_text();records=[g for g in library['groups']if g['kind']in(['project']if kind else['project','design'])]
  def choose(t,a):
   if t=='section'and any(c in a.get('class','')for c in ['show-introduction','journey-intro']):return '<section class="home-shell show-introduction"><h1>'+('Our Work'if kind else'Gallery')+'</h1>'+tabs(records)+'</section>'
   if t=='section'and any(c in a.get('class','')for c in ['show-browser','mr-work-photo-browser']):return grid(records)
  path.write_text(attach(Edits(s,choose).result(),records));affected.append(name)
 for c in categories:
  records=[g for g in library['groups']if c['id']in g.get('categoryIds',[])and g['kind']in['project','design']]
  # Existing uniform display restrictions remain authoritative.
  if c['id']=='uniforms-group-orders':
   eligible=set(next(x for x in config['categories']if x['id']==c['id']).get('displayDesignIds',[]));records=[g for g in records if g.get('privateReviewOnly')or g['id']in eligible]
  path=output/c['route'].strip('/')/'index.html';newpage=not path.exists()
  if newpage:
   s=(output/'clothing/womens-kimonos/index.html').read_text();s=s.replace('/clothing/womens-kimonos/',c['route']);s=s.replace('Women’s Kimonos',c['name']).replace("Women's Kimonos",c['name']);s=re.sub(r'<title>.*?</title>','<title>'+escape(c['name'])+' | Mr Sewing private review</title>',s);s=re.sub(r'<h1\b[^>]*>.*?</h1>','<h1>'+escape(c['name'])+'</h1>',s,flags=re.S)
   text=('Skirt design inspiration for discussing your preferred cut,length and fit. These are owner-private references,not completed Mr Sewing work or available stock.'if c['id']=='womens-skirts'else'Owner-supplied shirt work for private review,including stand collars,contrast panels and decorative trim. Exact garment attribution and public permissions remain gated;local fabric manufacture is not inferred.')
   main='<main class="home-shell"><p><a href="/collections/">Gallery</a> / '+escape(c['name'])+'</p><h1>'+escape(c['name'])+'</h1><p>'+text+'</p><section id="designs"></section><p><a href="/clothing/mens-shirts/">Men’s Shirts</a> · <a href="/clothing/womens-dresses/">Women’s Dresses</a> · <a href="/guides/fabrics/">Fabric Guide</a></p></main>'
   s=Edits(s,lambda t,a:main if t=='main'else None).result()
   from site_seo import _replace_meta
   for field,value in [('description',text),('og:title',c['name']+' | Mr Sewing private review'),('twitter:title',c['name']+' | Mr Sewing private review'),('og:description',text),('twitter:description',text)]:s=_replace_meta(s,field,value,property=field.startswith('og:'))
  else:s=path.read_text()
  def choose(t,a):
   if t=='section'and a.get('id')=='designs':return '<section id="designs" class="home-shell"><h2>Explore Photographs</h2><p class="private-review-note">Owner-private review. Exact public photo clearance remains pending.</p>'+tabs(records)+grid(records)+'</section>'
   if 'data-quotation-context'in a:return''
  s=Edits(s,choose).result();s=attach(s,records);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(s);affected.append(str(path.relative_to(output)))
 # New private stories use existing protected Gallery shell and real shared
 # in-page viewer. No production sitemap or public indexing is added.
 shell=(output/'clothing/womens-dresses/index.html').read_text()
 for g in new:
  path=output/g['route'].strip('/')/'index.html'
  if g['categoryIds']==['event-textiles']:
   if path.exists():
    s=path.read_text();s=s.replace('</main>','<section class="home-shell"><h2>Owner-supplied textile views</h2>'+grid([g])+'</section></main>',1);path.write_text(attach(s,[g]));affected.append(str(path.relative_to(output)))
   continue
  title=escape(g['name']);s=re.sub(r'<title>.*?</title>','<title>'+title+' | Private Mr Sewing review</title>',shell)
  main='<main class="home-shell"><p><a href="'+('/our-work/'if g['kind']=='project'else'/collections/')+'">← '+('Our Work'if g['kind']=='project'else'Gallery')+'</a></p><h1>'+title+'</h1>'+grid([g])+'<p>'+escape(g['description'])+'</p><p>'+escape(g['provenanceLabel'])+'</p><p><a href="'+next(c['route']for c in categories if c['id']==g['categoryIds'][0])+'">'+escape(labels[g['categoryIds'][0]])+'</a></p></main>'
  s=Edits(s,lambda t,a:main if t=='main'else None).result();s=re.sub(r'(<link[^>]*rel="canonical"[^>]*href=")[^"]+',lambda m:m[1]+'https://mrsewingfashion.com'+g['route'],s)
  path.parent.mkdir(parents=True,exist_ok=True);path.write_text(attach(s,[g]));affected.append(str(path.relative_to(output)))
 # Service gallery uses the SAME event group;no second project or stock image.
 event=next(g for g in new if g['categoryIds']==['event-textiles']);p=output/'services/event-textiles/index.html';s=p.read_text();s=s.replace('</main>','<section class="home-shell"><h2>Table-cover and skirting work</h2>'+grid([event])+'</section></main>',1);p.write_text(attach(s,[event]));affected.append(str(p.relative_to(output)))
 for n in ['photo-browser.js','gallery-photo-grid.js']:shutil.copyfile(ROOT/'_templates'/n,output/'assets'/n)
 # Existing shared viewer sees actual per-image details. Private candidate links
 # cannot be silently advertised as existing public URLs.
 p=output/'assets/photo-browser.js';s=p.read_text();s=s.replace('async function shareItem(selected,g=current,p=photos[index],output=status,field=copyField){','async function shareItem(selected,g=current,p=photos[index],output=status,field=copyField){if(g?.privateReviewOnly){if(output)output.textContent="Owner-private candidate: public sharing is unavailable until cleared.";return;}');p.write_text(s)
 summary=dict(ownerPrivateOnly=True,baseSource='1d6361631e98a4c4e58f433bcd616f729d613849',candidatesInspected=250,photosRendered=len(selected),genuinePhotos=sum(r['kind']=='genuine'for r in selected),inspirationPhotos=sum(r['kind']=='inspiration'for r in selected),heldCandidates=250-len(selected),newPrivateGroups=len(new),publiclyApproved=0,affected=affected,photos=photoAccounting,originalsIncluded=False,noProductionWrites=True)
 (output.parent/'PRIVATE_PHOTO_BUILD.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in summary.items()if k not in['photos','affected']},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline-site',required=True);p.add_argument('--review-manifest',required=True);p.add_argument('--output',required=True);a=p.parse_args();install(a.baseline_site,a.review_manifest,a.output)
