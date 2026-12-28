"""Bounded v15 SEO/source/share/schema contracts; no real transports."""
from pathlib import Path
import sys,subprocess,re,json,xml.etree.ElementTree as ET
from urllib.parse import unquote,urlsplit
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from site_seo import _Metadata,DOMAIN,INDEXABLE_ROUTES
from seo_review import decorate,config,business
BASE='3551cf14fea96370aa41fc9f9463f3011594cc44'
oldmap=[x.text for x in ET.fromstring(subprocess.check_output(['git','show',BASE+':sitemap.xml'],cwd=R)).findall('.//{*}loc')]
newmap=[x.text for x in ET.parse(R/'sitemap.xml').findall('.//{*}loc')]
assert set(oldmap)<=set(newmap)
assert set(newmap)-set(oldmap)=={DOMAIN+r for r in config()['additionalIndexableRoutes']}
rows=[];business_ids=[]
def nodes(v):
 if isinstance(v,list):
  for x in v:yield from nodes(x)
 elif isinstance(v,dict):
  yield v
  for x in v.values():yield from nodes(x)
for name in subprocess.check_output(['git','ls-files','*.html'],cwd=R,text=True).splitlines():
 if any(x in name.split('/')for x in ['.github','docs','_templates','tests','assets']):continue
 old=subprocess.check_output(['git','show',BASE+':'+name],cwd=R,text=True);new=(R/name).read_text();a=_Metadata(old);b=_Metadata(new)
 assert a.canonicals==b.canonicals,(name,'canonical changed')
 assert new==decorate(new,R/name),(name,'not idempotent')
 if len(b.canonicals)!=1:continue
 route=urlsplit(b.canonicals[0]).path
 # Nothing changes within the customer UI except the authorized payment intent.
 if '<body' in old:
  ob=old[old.index('<body'):];nb=new[new.index('<body'):]
  ob=re.sub(r'<script[^>]*type="application/ld\+json"[^>]*>.*?</script>','',ob,flags=re.S)
  nb=re.sub(r'<script[^>]*type="application/ld\+json"[^>]*>.*?</script>','',nb,flags=re.S)
  if route in ['/payments/','/services/express-tailoring/']:
   ob=re.sub(r'(<h1\b[^>]*>).*?(</h1>)',r'\1\2',ob,flags=re.S)
   nb=re.sub(r'(<h1\b[^>]*>).*?(</h1>)',r'\1\2',nb,flags=re.S)
   nb=re.sub(r'<p data-seo-express-link>.*?</p>','',nb,flags=re.S)
  assert ob==nb,(name,'customer body changed')
 if route in INDEXABLE_ROUTES and name==('index.html'if route=='/'else route.strip('/')+'/index.html'):
  assert b.meta['robots']=='index, follow'
  photo=b.meta['og:image'];p=R/unquote(urlsplit(photo).path).lstrip('/');assert p.is_file(),(route,photo)
  with Image.open(p)as im:w,h=im.size
  assert w>=200 and h>=200,(route,'unhelpful share dimensions')
  assert b.meta['twitter:image']==photo
  assert b.meta['og:url']==b.canonicals[0]
  if 'og:image:width'in b.meta:assert int(b.meta['og:image:width'])==w,(route,'wrong image width')
  if 'og:image:height'in b.meta:assert int(b.meta['og:image:height'])==h,(route,'wrong image height')
  rows.append({'route':route,'image':photo,'width':w,'height':h,'logo':'logo'in photo.lower()})
 for raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',new,re.S):
  for node in nodes(json.loads(raw)):
   assert node.get('@type')!='Tailor',(name,'nonexistent type')
   if node.get('@type')=='LocalBusiness':
    assert node['telephone']=='+250787411501';assert node['address']==business()['address'];assert 'https://www.facebook.com/mrsewingfashion/'in node['sameAs'];business_ids.append(node.get('@id'))
 if route in ['/collections/','/our-work/'] and 'id="showroom-data"'in new:
  designs=json.loads(re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',new,re.S)[1])['designs'];listings=[]
  for raw in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',new,re.S):listings += [n for n in nodes(json.loads(raw))if n.get('@type')=='ItemList']
  assert len(listings)==1
  li=listings[0];assert li['numberOfItems']==len(designs)==(81 if route=='/collections/'else 6)
  assert [x['url']for x in li['itemListElement']]==[DOMAIN+d.get('url',d.get('route'))for d in designs]
  assert len(set(x['url']for x in li['itemListElement']))==len(designs)
for name in subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines():
 assert not name.startswith(('assets/','functions/','terms-and-conditions/')),(name,'protected runtime/media/legal changed')
for name in ['_redirects','_headers','_data/customer-policy-facts.json','_data/commercial-policy.json','assets/service-experience.js','assets/photo-browser.js','assets/shared-photo-groups.json','assets/gallery-photo-grid.js','assets/universal-quotation.js','assets/customer-tracking.js','terms-and-conditions/current/index.html']:
 if (R/name).exists():assert (R/name).read_bytes()==subprocess.check_output(['git','show',BASE+':'+name],cwd=R),(name,'frozen dependency')
print(json.dumps({'status':'PASS','oldSitemap':len(oldmap),'newSitemap':len(newmap),'preserved':len(oldmap),'added':sorted(set(newmap)-set(oldmap)),'publicShareAssets':rows,'businessNodes':len(business_ids),'customerUI':'unchanged except authorized Payments H1/Express link','Gallery':81,'OurWork':6,'held':config()['held']},indent=2))
