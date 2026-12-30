"""Bounded owner-approved metadata/schema projection; no customer workflow ownership."""
from pathlib import Path
from functools import lru_cache
from html import escape,unescape
from urllib.parse import urlsplit,unquote
import json,re
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DOMAIN='https://mrsewingfashion.com'
@lru_cache(None)
def config():return json.loads((ROOT/'_data/seo-review.json').read_text())
@lru_cache(None)
def business():return json.loads((ROOT/'_data/business.json').read_text())
@lru_cache(None)
def dimensions(src):
 p=ROOT/unquote(urlsplit(src).path).lstrip('/')
 with Image.open(p)as im:return im.size

def visible_photo(s):
 from site_seo import _Metadata
 for im in _Metadata(s).images:
  candidates=[]
  for key in ['data-image-srcset','srcset']:
   for v in im.get(key,'').split(','):
    parts=v.strip().rsplit(' ',1)
    if len(parts)==2 and parts[1].endswith('w'):candidates.append((int(parts[1][:-1]),parts[0]))
  candidates+= [(0,im[k])for k in ['data-original','data-image-src','src']if im.get(k)]
  for _,src in sorted(candidates,reverse=True):
   if src.startswith('data:')or any(v in src.lower()for v in ['logo','review-fixture','favicon']):continue
   src='/'+urlsplit(src).path.lstrip('/')
   try:w,h=dimensions(src)
   except (OSError,ValueError):continue
   if min(w,h)<400:continue
   return {'src':src,'alt':im.get('alt','Approved garment reference')}

def social_photo(s,route):
 from site_seo import _Metadata
 if route in config()['photos']:return config()['photos'][route]
 if route in ['/services/curtains/','/clothing/womens-shirts-blouses/']:return None
 if route.startswith('/collections/designs/'):
  for raw in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>',s,re.S):
   try:obj=json.loads(raw);d=obj.get('design')
   except (ValueError,AttributeError):continue
   if d and d.get('images'):
    return {'src':d['images'][0]['src'],'alt':d['images'][0].get('alt',d['name'])}
 old=_Metadata(s).meta.get('og:image','')
 if old and 'logo'not in old.lower():return None
 if route.startswith(('/mensuits/','/womensuits/','/clothing/')) or route in ['/services/','/suits/','/collections/']:
  return visible_photo(s)
 return None

def graph(value,route,title,description,listing=None):
 if isinstance(value,list):return [graph(x,route,title,description,listing)for x in value]
 if not isinstance(value,dict):return value
 value={k:graph(v,route,title,description,listing)for k,v in value.items()}
 kind=value.get('@type');types=kind if isinstance(kind,list)else[kind]
 if set(types)&{'Tailor','ClothingStore','LocalBusiness'}:
  ident=value.get('@id');value.update(business())
  if ident:value['@id']=ident
 if set(types)&{'WebPage','CollectionPage','ContactPage','AboutPage'}:
  if value.get('url')==DOMAIN+route or value.get('@id') in {DOMAIN+route+'#page',DOMAIN+route+'#webpage'}:
   value['name']=title;value['description']=description
   if listing is not None:value['mainEntity']=listing
 return value

def decorate(s,path):
 from site_seo import _Metadata,_replace_meta
 if '<head'not in s or '<title'not in s:return s
 parsed=_Metadata(s)
 if len(parsed.canonicals)!=1:return s
 route=urlsplit(parsed.canonicals[0]).path
 if route.startswith(('/terms-and-conditions/','/staff/')):return s
 # Final metadata follows the complete public register; review-only overrides
 # remain a fallback for routes outside that register.
 entry=json.loads((ROOT/'_data/public-page-seo.json').read_text()).get(route,config()['metadata'].get(route))
 if entry and (parsed.meta.get('description') or not re.search(r'<meta\b[^>]*http-equiv=["\']refresh["\']',s,re.I)):
  from sync_page_seo import apply
  s=apply(s,entry)
 if route in config()['headings']:
  s=re.sub(r'<h1\b([^>]*)>.*?</h1>',lambda m:'<h1'+m[1]+'>'+escape(config()['headings'][route])+'</h1>',s,count=1,flags=re.S)
 if route=='/payments/' and 'data-seo-express-link'not in s:
  # Link within the existing introduction, not another CTA block.
  link='<p data-seo-express-link>For urgent garment work, read <a href="/services/express-tailoring/">Express Tailoring availability and confirmation requirements</a>.</p>'
  s=re.sub(r'(</h1>\s*<p[^>]*>.*?</p>)',lambda m:m[1]+link,s,count=1,flags=re.S)
 # Never make aliases/refresh fallbacks indexable.
 if route in config()['additionalIndexableRoutes'] and str(Path(path).relative_to(ROOT))==route.strip('/')+'/index.html' and 'data-publication-hold'not in s:
  if _Metadata(s).meta.get('robots')!='index, follow':s=_replace_meta(s,'robots','index, follow')
 photo=social_photo(s,route)
 if photo:
  w,h=dimensions(photo['src']);url=DOMAIN+photo['src']
  for key in ['og:image','og:image:secure_url','twitter:image']:s=_replace_meta(s,key,url,property=key.startswith('og:'))
  for key in ['og:image:alt','twitter:image:alt']:s=_replace_meta(s,key,photo['alt'],property=key.startswith('og:'))
  for key,v in [('og:image:width',w),('og:image:height',h)]:s=_replace_meta(s,key,str(v),property=True)
  suffix=Path(urlsplit(photo['src']).path).suffix.lower();mime={'.webp':'image/webp','.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.avif':'image/avif'}.get(suffix)
  if mime:s=_replace_meta(s,'og:image:type',mime,property=True)
  s=_replace_meta(s,'twitter:card','summary_large_image')
 listing=None
 if route in ['/collections/','/our-work/']:
  m=re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',s,re.S)
  if m:
   designs=json.loads(m[1])['designs'];items=[]
   # Runtime grid payload is intentionally minimal;recover SEO names/URLs from
   # the same authoritative catalogue/project records,not duplicated browser JSON.
   if any(not d.get('url',d.get('route'))or not d.get('name')for d in designs):
    from universal_quotation import catalogue
    from project_catalog import projects
    from build_collections import load,design_name,design_route
    known={d['id']:{'name':design_name(d),'route':design_route(d)}for d in load()[0]}
    known.update({d['id']:d for d in catalogue()['designs']})
    for p in projects():
     record={'name':p['title'],'route':'/our-work/'+p['slug']+'/'}
     known[p['slug']]=record;known['project-'+p['slug']]=record
    designs=[{**known[d['id']],**d}for d in designs]

   for i,d in enumerate(designs):
    dest=d.get('url',d.get('route'));assert dest and dest.startswith('/')
    items.append({'@type':'ListItem','position':i+1,'name':d['name'],'url':DOMAIN+dest,'item':{'@id':DOMAIN+dest}})
   assert len({i['url']for i in items})==len(items),'Duplicate canonical design/project'
   listing={'@type':'ItemList','numberOfItems':len(items),'itemListElement':items}
 title=unescape(re.search(r'<title>(.*?)</title>',s,re.S)[1]);description=_Metadata(s).meta.get('description','')
 def schema(m):
  old=json.loads(m[2]);new=graph(old,route,title,description,listing)
  return m[0]if new==old else m[1]+json.dumps(new,ensure_ascii=False).replace('<','\\u003c')+m[3]
 s=re.sub(r'(<script[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',schema,s,flags=re.S)
 head,separator,tail=s.partition('</head>')
 return re.sub(r'(?m)^[ \t]+$', '', head)+separator+tail
