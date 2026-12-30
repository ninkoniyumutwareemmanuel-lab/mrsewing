"""Bounded Home-only presentation data from existing permission-gated sources.
No new photographs, publication dates, commercial facts or navigation order.
"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from html import escape,unescape
from datetime import datetime,timezone
import json,re
ROOT=Path(__file__).resolve().parents[1]
CARD='[data-home-service-choice],.tailoring-feature-photo,.home-work-card,.home-shop-category'

def path(value):return unquote(urlsplit(unescape(value or '')).path).lstrip('/')

def timestamp(value):
 try:
  t=datetime.fromisoformat(value.replace('Z','+00:00'))
  return t.astimezone(timezone.utc).isoformat()if t.utcoffset()is not None else None
 except (ValueError,TypeError,AttributeError):return None

class Inventory(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.cards=[];self.refs=[];self.images={}
 def handle_starttag(self,tag,attrs):
  a=dict(attrs);hidden=any(t=='noscript'for t,x in self.stack)
  if tag=='a'and not hidden and('data-home-service-choice'in a or set(a.get('class','').split())&{'tailoring-feature-photo','home-work-card','home-shop-category'}):
   a['_cardIndex']=len(self.cards);self.cards.append(dict(href=a.get('href',''),classes=a.get('class',''),image=None))
  if not hidden and ('data-project'in a or'data-reference'in a):self.refs.append(a.get('data-project',a.get('data-reference')))
  if tag=='img'and not hidden:
   full=next((x['data-photo-source']for t,x in reversed(self.stack)if x.get('data-photo-source')),a.get('data-image-src')or a.get('src'))
   if full:self.images.setdefault(path(full),a)
   card=next((x for t,x in reversed(self.stack)if'_cardIndex'in x),None)
   if card is not None and self.cards[card['_cardIndex']]['image']is None:self.cards[card['_cardIndex']]['image']=dict(a)
  if tag not in {'img','meta','link','br','hr','input','source','wbr'}:self.stack.append((tag,a))
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,-1,-1):
   if self.stack[i][0]==tag:self.stack=self.stack[:i];break

def presentation(source):
 from media_sorting import verified_publication
 groups=json.loads((ROOT/'assets/shared-photo-groups.json').read_text())['groups']
 # This is the existing PUBLIC loader output,not the private-review overlay.
 groups=[g for g in groups if not g.get('privateReviewOnly')and not g['id'].startswith('private-')]
 raw={d['id']:d for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
 categories=json.loads((ROOT/'_data/universal-service-configuration.json').read_text())['categories'];cats={c['route']:c['id']for c in categories}
 inv=Inventory();inv.feed(source);meta={};aliases={};photos={};by_photo={}
 for i,g in enumerate(groups):
  pubs=[]
  for ident in g.get('designIds',[]):
   record=raw.get(ident,{})
   value=verified_publication(record)
   if value:pubs.append(value)
   for im in record.get('images',[]):
    permission=im.get('publicationPermission',{})
    if permission.get('approved')is True and permission.get('evidenceRef'):
     value=verified_publication(im)
     if value:pubs.append(value)
  stamp=max(pubs).isoformat()if pubs else timestamp(g.get('intakeAt'))
  meta[g['id']]=dict(id=g['id'],priorityAt=stamp,dateBasis='verified-publication'if pubs else'approved-source-intake'if stamp else'unknown',rank=i,kind=g['kind'])
  aliases[g['id']]=g['id']
  for ident in g.get('designIds',[]):aliases.setdefault(ident,g['id'])
  for index,p in enumerate(g['images']):
   item=dict(src=p['src'],display=p.get('thumb')or p['src'],alt=p.get('alt')or g['name'],width=p['width'],height=p['height'],srcset=p.get('srcset',''),index=index)
   key=g['id']+':'+str(index);photos[key]=item
   for value in [p['src'],p.get('thumb'),p.get('preview'),*[v.strip().split()[0]for v in p.get('srcset','').split(',')if v.strip()]]:
    if value:by_photo.setdefault(path(value),g['id'])
 records={};cards=[];used_photos={};audit=[]
 def register(g,ident=None):
  ident=ident or g['id'];records[ident]={**meta[g['id']],'id':ident}
 def poolrow(g):
  register(g);scope='Stock illustration — not completed Mr Sewing work'if g.get('stockIllustration')else'Made by Mr Sewing'if g['kind']=='project'else'Design inspiration'
  keys=[g['id']+':'+str(i)for i in range(len(g['images']))]
  for k in keys:used_photos[k]=photos[k]
  return dict(groupId=g['id'],scope=scope,photos=keys)
 for ref in dict.fromkeys(inv.refs):
  g=next((g for g in groups if g['id']==aliases.get(ref)),None)
  if g:register(g,ref)
  else:records[ref]=dict(id=ref,priorityAt=None,dateBasis='unknown',rank=len(records),kind='existing-home-reference')
 for index,card in enumerate(inv.cards):
  route=urlsplit(unescape(card['href'])).path;im=card['image'];current=by_photo.get(path((im or{}).get('data-image-src')or(im or{}).get('src')));current_group=next((g for g in groups if g['id']==current),None);eligible=[];reason=''
  if not im:reason='No existing cleared Home photograph;preserve the blank area'
  elif route in cats:eligible=[g for g in groups if cats[route]in g.get('categoryIds',[])and g['kind']in {'project','design'}]
  elif route=='/services/curtains/':eligible=[g for g in groups if g.get('stockIllustration')and g['id'].startswith('stock-curtain-')]
  elif route in {'/services/wedding-tailoring/','/services/graduation-tailoring/'} and current_group:eligible=[current_group]
  elif route=='/services/express-tailoring/' and current_group:eligible=[g for g in groups if g['kind']==current_group['kind']and'mens-suits'in g.get('categoryIds',[])]
  elif current_group and 'tailoring-feature-photo'in card['classes']:
   eligible=[g for g in groups if g['kind']==current_group['kind']and set(g.get('categoryIds',[]))&set(current_group.get('categoryIds',[]))]
  elif current_group and set(card['classes'].split())&{'home-work-card','home-shop-category'}:eligible=[current_group]
  else:reason='Single approved service/brand/Home-specific illustration;no source-owned matching alternative'
  if not eligible and not reason:reason='No source-owned matching alternative;retain existing valid Home image'
  pools=[poolrow(g)for g in eligible]
  cards.append(dict(slot=index,route=route,pools=pools))
  audit.append(dict(slot=index,route=route,currentSource=(im or{}).get('data-image-src')or(im or{}).get('src'),currentGroup=current,poolGroups=len(pools),poolViews=sum(len(x['photos'])for x in pools),fixedReason=reason,privateCandidatesEligible=False))
 # A small card is not another full-angle catalogue. Existing older families
 # use their primary view;the newest family retains all verified alternatives.
 # Full viewers/rows keep every existing view and original index unchanged.
 for card in cards:
  pools=card['pools']
  if not pools:continue
  latest=sorted(pools,key=lambda p:(-(datetime.fromisoformat(records[p['groupId']]['priorityAt']).timestamp()if records[p['groupId']]['priorityAt']else 0),records[p['groupId']]['rank']))[0]['groupId']
  for p in pools:
   if p['groupId']!=latest:p['photos']=p['photos'][:1]
 keep={key for c in cards for p in c['pools']for key in p['photos']}
 slim={}
 for key in sorted(keep):
  p=used_photos[key]
  slim[key]=dict(src=p['src'],index=p['index'],fromDOM=True)if path(p['src'])in inv.images else p
 return dict(schemaVersion=1,scope='homepage',groups=records,photos=slim,cards=cards),audit

def decorate(source):
 """Refresh only the stale clothing list and append Home-only bounded logic."""
 from commercial_policy import Edits
 from homepage_content import clothing_destinations
 source=Edits(source,lambda tag,a:clothing_destinations()if tag=='div'and a.get('id')=='clothing'else None).result()
 source=re.sub(r'<script\b[^>]*id="home-daily-photo-data"[^>]*>.*?</script>','',source,flags=re.S)
 source=re.sub(r'<script\b[^>]*src="/assets/homepage-daily-photos.js"[^>]*>.*?</script>','',source,flags=re.S)
 data,audit=presentation(source)
 payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
 return source.replace('</body>','<script id="home-daily-photo-data" type="application/json">'+payload+'</script><script type="module" src="/assets/homepage-daily-photos.js"></script></body>',1)
