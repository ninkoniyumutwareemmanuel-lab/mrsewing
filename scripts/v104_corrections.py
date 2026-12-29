"""V1.04 owner-authorized integrated,source/private shared projection.
No price,Terms,publication-permission or production-host activation.
"""
from pathlib import Path
from html import escape,unescape
from urllib.parse import urlsplit
import re,json
ROOT=Path(__file__).resolve().parents[1]
STYLE_ROUTES={**{'/mensuits/'+name+'/':('mens-suits','men-'+name)for name in ['single-breasted','double-breasted','three-piece','kaunda','tuxedos-formalwear']},**{'/womensuits/'+name+'/':('womens-suits','women-'+name)for name in ['single-breasted','double-breasted','three-piece','skirt-suits']}}
def decorate(s,path,groups=None):
 from site_seo import route_for
 route=route_for(path)
 c=re.search(r'<link\b(?=[^>]*rel="canonical")[^>]*href="([^"]+)"',s)
 canonical=urlsplit(unescape(c[1])).path if c else route
 if canonical in STYLE_ROUTES:
  cat,style=STYLE_ROUTES[canonical]
  def scope(m):
   tag=re.sub(r'\sdata-quotation-(?:category|style)="[^"]*"','',m[0]);return tag[:-1]+' data-quotation-category="'+cat+'" data-quotation-style="'+style+'">'
  s=re.sub(r'<(?:body|main)\b[^>]*data-universal-quotation[^>]*>',scope,s)
 # Semantic navigation intent;true photo controls and project/design galleries stay viewer actions.
 def navigation(m):
  if '<img'not in m[0]or'data-navigation-intent'in m[1]:return m[0]
  href=re.search(r'\bhref="([^"]*)"',m[1])
  if not href:return m[0]
  u=urlsplit(unescape(href[1]));p=u.path
  if not p or re.search(r'\.(?:webp|jpg|jpeg|png|avif)$',p,re.I)or re.search(r'/(?:collections/designs|review/designs|our-work)/[^/]+/$',p):return m[0]
  if any(v in m[1]for v in ['data-photo-source','design-preview','data-gallery','stock-illustration-photo']):return m[0]
  return m[1][:-1]+' data-navigation-intent="true">'+m[2]+'</a>'
 s=re.sub(r'(<a\b[^>]*>)(.*?)</a>',navigation,s,flags=re.S)
 # All approved clothing categories from the same central taxonomy.
 if 'p2-category-navigation'in s:
  from phase_two_pages import category_links
  s=re.sub(r'<nav\b[^>]*class="p2-category-navigation"[^>]*>.*?</nav>',lambda _:category_links(),s,flags=re.S)
 if 'data-service-catalogue'in s:s=re.sub(r'<small class="mr-service-photo-caption">.*?</small>','',s,flags=re.S)
 # Broader topics only in broad support/consultation forms,not dedicated forms.
 from enquiry_options import options
 def topics(m):
  opening=m[1];name=re.search(r'id="([^"]+)"',opening)[1];home=name=='supportTopic';placeholder='<option value="">Select a service</option>'if 'required'in opening else''
  return opening+placeholder+''.join('<option'+(''if home else' value="'+r['id']+'"')+'>'+escape('VIP Personalized Guidance'if home and r['id']=='vip'else r['title'])+'</option>'for r in options())+'</select>'
 for id in ['supportTopic','quoteService']:
  s=re.sub(r'(<select\b(?=[^>]*id="'+id+r'")[^>]*>).*?</select>',topics,s,flags=re.S)
 if re.search(r'<form\b[^>]*data-kind="(?:support|consultation)"',s):s=re.sub(r'(<select\b(?=[^>]*id="requestService")[^>]*>).*?</select>',topics,s,flags=re.S)
 if canonical.startswith('/booking-workplace'):
  s=re.sub(r'<option\b[^>]*>[^<]*MIC[^<]*</option>','',s)
  s=re.sub(r'MIC Building[^<\.]*','Main Workshop — KN 441 St, Norvège, Karama, Kigali',s)
 # A base href=/ must not send service-local hash navigation back to Home.
 if canonical in ['/services/event-textiles/','/services/curtains/']:
  anchor='#event-enquiry'if'event-textiles'in canonical else'#curtain-enquiry'
  s=s.replace('href="'+anchor+'"','href="'+canonical+anchor+'"')
 # Essential OG image type/dimensions from existing cleared asset bytes,never a new illustration.
 from site_seo import _replace_meta
 from PIL import Image
 im=re.search(r'<meta\b[^>]*property="og:image"[^>]*content="([^"]+)"',s)
 if im:
  from urllib.parse import unquote
  img=ROOT/unquote(urlsplit(unescape(im[1])).path).lstrip('/')
  if img.is_file():
   with Image.open(img)as picture:
    for key,v in [('og:image:type',Image.MIME.get(picture.format,'')),('og:image:width',str(picture.width)),('og:image:height',str(picture.height))]:
     if v:s=_replace_meta(s,key,v,property=True)
 # The Gallery JSON must survive every final projection;use actual existing grid IDs.
 if 'id="design-grid"'in s:
  if groups is None:groups=json.loads((ROOT/'assets/shared-photo-groups.json').read_text())['groups']
  rows={g['id']:g for g in groups};ids=re.findall(r'<article\b[^>]*data-id="([^"]+)"',s)
  data=[]
  for id in ids:
   g=rows.get(unescape(id))or rows.get(unescape(id).removeprefix('project-'))
   if g:data.append(dict(id=unescape(id),categoryIds=g.get('categoryIds',[]),intakeAt=g.get('intakeAt')))
  if len(data)!=len(ids):raise ValueError('Unresolved Gallery IDs '+str(set(ids)-set(rows)))
  s=re.sub(r'<script id="showroom-data"[^>]*>.*?</script>','',s,flags=re.S)
  s=s.replace('</body>','<script id="showroom-data" type="application/json">'+json.dumps({'designs':data},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script></body>',1)
 return s
