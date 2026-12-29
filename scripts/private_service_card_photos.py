"""Exact approved-archive service-card overlay for an existing guarded review.

Never imported by the production build. Fictional service demonstrations only;
no garment catalogue,price,form or actual-work publication authority is added.
"""
from pathlib import Path
from html import escape
import csv,hashlib,io,json,re,zipfile,argparse
from PIL import Image
from service_catalogue import ALTERATION_COPY,CARE_COPY
from commercial_policy import Edits
ROOT=Path(__file__).resolve().parents[1]

def verified_archive(archive,expected_sha256):
 raw=Path(archive).read_bytes();actual=hashlib.sha256(raw).hexdigest()
 if actual!=expected_sha256:raise ValueError('Archive identity mismatch:expected '+expected_sha256+';received '+actual)
 with zipfile.ZipFile(io.BytesIO(raw))as z:
  assert z.testzip()is None
  for n in z.namelist():assert not Path(n).is_absolute()and'..'not in Path(n).parts
  rows=list(csv.DictReader(io.StringIO(z.read('manifest.csv').decode('utf-8-sig'))));assert len(rows)==12
  expected={('alterations',k)for k in ALTERATION_COPY}|{('garment-care',r[0])for r in CARE_COPY};assert {(r['service'],r['option_key'])for r in rows}==expected
  files={}
  for r in rows:
   assert r['provenance']=='Gemini AI-assisted illustration, not actual Mr Sewing work'
   assert r['alt_text'].startswith('AI-assisted illustration:')
   assert(int(r['width']),int(r['height']))==(864,1152)
   for key,w,h in [('preview',480,640),('full',864,1152)]:
    n=r[key];assert Path(n).name==n and n.endswith('.webp');data=z.read(n);assert hashlib.sha256(data).hexdigest()==r[key+'_sha256'],n
    with Image.open(io.BytesIO(data))as im:assert im.format=='WEBP'and im.size==(w,h)
    files[n]=data
 return rows,files,actual

def overlay_page(source,service,rows,prefix='/assets/owner-private-service-cards/'):
 bykey={r['option_key']:r for r in rows if r['service']==service};seen=[]
 def card(m):
  key=m[2];assert key in bykey and key not in seen;seen.append(key);r=bykey[key]
  image='<img src="'+prefix+r['preview']+'" srcset="'+prefix+r['preview']+' 480w, '+prefix+r['full']+' 864w" sizes="(max-width:600px) calc(100vw - 40px), (max-width:1000px) 44vw, 30vw" width="864" height="1152" loading="lazy" decoding="async" alt="'+escape(r['alt_text'],quote=True)+'" data-photo-source="'+prefix+r['full']+'">'
  original=re.sub(r'<noscript\b[^>]*>.*?</noscript>','',m[0],flags=re.S)
  text,count=re.subn(r'<img\b[^>]*>',lambda _:image,original,count=1);assert count==1
  text=text.replace('class="mr-service-choice"','class="mr-service-choice" data-photo-card',1)
  text=text.replace('<div>','<div><small class="mr-service-photo-caption">AI-assisted illustration · not actual Mr Sewing staff, workshop or customer work.</small>',1)
  assert '/assets/service-illustrations/'not in text
  return text
 source=re.sub(r'(<article\b[^>]*data-service-option="([^"]+)"[^>]*>).*?</article>',card,source,flags=re.S);assert set(seen)==set(bykey)and len(seen)==6
 source=Edits(source,lambda t,a:''if t=='section'and'private-service-illustrations'in a.get('class','').split()else None).result()
 source=source.replace('Explanatory illustrations. A selection requests assessment;','AI-assisted illustrations, not actual Mr Sewing work. A selection requests assessment;',1)
 css='''<style data-v102-service-card-photos>.mr-service-choice[data-photo-card]{display:flex;flex-direction:column}.mr-service-choice[data-photo-card]>img{display:block;width:100%;height:auto;min-height:0;aspect-ratio:3/4;object-fit:contain}.mr-service-photo-caption{display:block;font-size:12px;line-height:1.5;color:#dfcda7;margin-bottom:12px}.mr-service-choice[data-photo-card]>div{flex:1}@media(max-width:600px){.mr-service-choice[data-photo-card]{display:block}.mr-service-choice[data-photo-card]>img{height:auto;min-height:0;aspect-ratio:3/4}}</style>'''
 assert 'data-v102-service-card-photos'not in source
 return source.replace('</head>',css+'<script src="/assets/service-card-controls.js" defer></script></head>',1)

def install(site,archive,expected_sha256):
 site=Path(site).resolve();assert not site.is_relative_to(ROOT)
 assert(site/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'
 assert"form-action 'none'"in(site/'_headers').read_text()
 rows,files,archive_sha=verified_archive(archive,expected_sha256)
 (site/'assets/service-card-controls.js').write_bytes((ROOT/'_templates/service-card-controls.js').read_bytes())
 target=site/'assets/owner-private-service-cards';assert not target.exists();target.mkdir()
 for n,v in files.items():(target/n).write_bytes(v)
 proof=[]
 for service in['alterations','garment-care']:
  path=site/'services'/service/'index.html';source=path.read_text();assert 'preview-safety.js'in source and'noindex'in source
  after=overlay_page(source,service,rows);path.write_text(after)
  proof.append(dict(route='/services/'+service+'/',cards=6,oldSHA256=hashlib.sha256(source.encode()).hexdigest(),newSHA256=hashlib.sha256(after.encode()).hexdigest(),selectionAttributesPreserved=True))
 registry=site/'assets/shared-photo-groups.json';data=json.loads(registry.read_text());before_private=[g for g in data['groups']if g.get('privateReviewOnly')and g['kind']!='illustration'];assert len(before_private)==125 and sum(len(g['images'])for g in before_private)==234
 data['groups']=[g for g in data['groups']if not g['id'].startswith('private-service-illustration-')]
 for r in rows:
  data['groups'].append(dict(id='v102-service-card-'+r['service']+'-'+r['option_key'],kind='illustration',route='/services/'+r['service']+'/',name=r['title'],description='Fictional AI-assisted demonstration for discussing this service. Availability,scope and suitability require assessment.',provenanceLabel='AI-assisted illustration · not actual Mr Sewing staff,workshop or customer work',stockIllustration=True,privateReviewOnly=True,publicReleaseApproved=False,images=[dict(src='/assets/owner-private-service-cards/'+r['full'],preview='/assets/owner-private-service-cards/'+r['preview'],thumb='/assets/owner-private-service-cards/'+r['preview'],alt=r['alt_text'],width=864,height=1152,fit='contain',position='center')]))
 assert before_private==[g for g in data['groups']if g.get('privateReviewOnly')and g['kind']!='illustration']
 registry.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
 result=dict(status='PASS',archiveSHA256=archive_sha,files=24,cards=12,routes=proof,preservedExistingPhotos=234,preservedExistingGroups=125,realSends=False,publicApproval=False)
 (site.parent/'SERVICE_CARD_OVERLAY.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',required=True);p.add_argument('--archive',required=True);p.add_argument('--expected-sha256',required=True);a=p.parse_args();install(a.site,a.archive,a.expected_sha256)
