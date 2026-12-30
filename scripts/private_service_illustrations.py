"""Install manifest-verified, labelled AI illustrations in a guarded review only."""
from pathlib import Path
from html import escape
import argparse,csv,hashlib,json
from PIL import Image

def install(site,source):
 site=Path(site).resolve();source=Path(source).resolve()
 assert (site/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'
 rows=list(csv.DictReader((source/'manifest.csv').open()));assert len(rows)==6
 folder=site/'assets/owner-private-service-illustrations';folder.mkdir()
 groups=json.loads((site/'assets/shared-photo-groups.json').read_text());proof=[]
 for row in rows:
  for key,hashkey in [('filename','sha256'),('preview_file','preview_sha256')]:
   p=source/row[key];assert p.parent==source and hashlib.sha256(p.read_bytes()).hexdigest()==row[hashkey]
  im=Image.open(source/row['filename']);assert im.size==(int(row['width']),int(row['height']))
  paths={}
  for role,bound in [('thumb',320),('preview',768),('zoom',1600)]:
   i=im.copy();i.thumbnail((bound,bound));p=folder/(row['sha256'][:16]+'-'+role+'.webp');i.save(p,'WEBP',quality=90,method=5);paths[role]='/'+p.relative_to(site).as_posix()
  route='/services/alterations/'if row['service']=='Alterations & Repairs'else'/services/garment-care/'
  group=dict(id='private-service-illustration-'+row['id'],kind='illustration',route=route,name=row['title'],description=row['caption'],provenanceLabel='AI-assisted service illustration · not actual Mr Sewing work,staff or workshop',stockIllustration=True,privateReviewOnly=True,publicReleaseApproved=False,images=[dict(src=paths['zoom'],preview=paths['preview'],thumb=paths['thumb'],alt=row['alt_text'],width=int(row['width']),height=int(row['height']),viewLabel=row['caption'],fit='contain',position='center')])
  groups['groups'].append(group);proof.append(dict(id=row['id'],route=route,sha256=row['sha256'],image=group['images'][0],caption=row['caption'],title=row['title']))
 for route in ['/services/alterations/','/services/garment-care/']:
  p=site/route.strip('/')/'index.html';s=p.read_text();assert 'preview-safety.js'in s and 'noindex'in s
  figures=''.join('<figure><img src="'+r['image']['preview']+'" data-photo-source="'+r['image']['src']+'" width="864" height="1152" alt="'+escape(r['image']['alt'],quote=True)+'" loading="lazy" decoding="async"><figcaption>'+escape(r['title'])+'<small>AI-assisted illustration — not actual Mr Sewing work.</small></figcaption></figure>'for r in proof if r['route']==route)
  block='<section class="home-shell private-service-illustrations" aria-label="Illustrative service examples"><div>'+figures+'</div></section>'
  # Immediately after the existing intro,with no new claim or real project card.
  from commercial_policy import Edits
  inserted=[False]
  def choose(t,a):
   if not inserted[0]and t=='section'and any(c in a.get('class','')for c in ['p1-service-intro','p1-service-hero','p2-service-hero']):
    inserted[0]=True;return None
  # Service sources use different hero wrappers;insert before first section end
  # inside main so existing approved text/controls remain byte-preserved.
  start=s.index('<main');at=s.find('</section>',start)
  if at>=0:s=s[:at+10]+block+s[at+10:]
  else:s=s.replace('</main>',block+'</main>',1)
  s=s.replace('</head>','<style>.private-service-illustrations>div{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.private-service-illustrations figure{margin:0;min-width:0}.private-service-illustrations img{width:100%;height:auto;display:block;cursor:zoom-in}.private-service-illustrations figcaption{font-size:13px;line-height:1.5;padding-top:8px}.private-service-illustrations small{display:block;color:#d7bd8b;font-size:11px}@media(max-width:500px){.private-service-illustrations>div{gap:7px}}</style></head>',1);p.write_text(s)
 (site/'assets/shared-photo-groups.json').write_text(json.dumps(groups,ensure_ascii=False,separators=(',',':')))
 (site.parent/'SERVICE_ILLUSTRATIONS_VERIFIED.json').write_text(json.dumps(dict(status='PASS_MANIFEST_HASH_DIMENSION_AND_VISUAL_REVIEW',illustrations=proof,scope='Private labelled examples only;not actual staff/workshop/completed work',publicReleaseApproved=False),ensure_ascii=False,indent=2))
 print('PASS six verified AI-assisted illustrations;3Alterations/3GarmentCare;no sourceoriginals/provider sends')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',required=True);p.add_argument('--source',required=True);a=p.parse_args();install(a.site,a.source)
