"""Incremental reviewed photo overlay;original bytes/ledgers never served.

Only explicitly reviewed safe derivatives are imported. Existing candidate
files remain byte-identical. Reuses the shared catalogue/viewer projection.
"""
from pathlib import Path
from PIL import Image,ImageOps
import argparse,json,hashlib,collections,re
from private_candidate_preview import refresh_site
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pixel(im):return hashlib.sha256(im.width.to_bytes(4,'big')+im.height.to_bytes(4,'big')+im.tobytes()).hexdigest()
def install(site,decisions,batch="safe-supplement"):
 assert re.fullmatch(r"[a-z0-9-]{1,50}",batch)
 site=Path(site).resolve();decisions=Path(decisions).resolve();assert not site.is_relative_to(ROOT)and not decisions.is_relative_to(ROOT)
 assert(site/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'and"form-action 'none'"in(site/'_headers').read_text()
 rows=json.loads(decisions.read_text());assert all(r['publicReleaseApproved']is False for r in rows)
 reg=site/'assets/shared-photo-groups.json';data=json.loads(reg.read_text());groups=data['groups'];by={g['id']:g for g in groups};oldPhotos={i['src']:sha(site/i['src'].lstrip('/'))for g in groups if g.get('privateReviewOnly')and g['kind']!='illustration'for i in g['images']};assert sum(n.startswith('/assets/owner-private-candidates/')for n in oldPhotos)==234
 dest=site/('assets/owner-private-v102'+(''if batch=='safe-supplement'else'-'+batch));assert not dest.exists();dest.mkdir();new=[];account=[];corrections=[]
 # Correct only exact source-described garment classifications,never prices.
 for g in groups:
  ids={p.get('candidateId')for p in g['images']};cat='womens-dresses'if'G045'in ids else'womens-suits'if'G039'in ids else'womens-kimonos'if'G040'in ids else None
  if cat and g['categoryIds']!=[cat]:corrections.append(dict(group=g['id'],before=g['categoryIds'],after=[cat],reason='Exact source title/visual garment type;all photos and group identity retained'));g['categoryIds']=[cat]
 family={};seenPixels={};deduplicated=[]
 for r in rows:
  if not r['eligible']:account.append(dict(id=r['id'],status=r['gate'],reason=r['reason'],sourceOriginalSHA256=r['sourceOriginalSHA256'],derivativeSHA256=r['assetSHA256']));continue
  source=Path(r['assetPath']);assert sha(source)==r['assetSHA256'];im=ImageOps.exif_transpose(Image.open(source)).convert('RGB');originalSize=im.size
  if r.get('crop'):im=im.crop(tuple(r['crop']))
  computed='v102-'+hashlib.sha256(r['family'].encode()).hexdigest()[:16]
  gid=r.get('targetGroup')or family.get(r['family'])or(computed if computed in by else None)
  if not gid:
   gid='v102-'+hashlib.sha256(r['family'].encode()).hexdigest()[:16];family[r['family']]=gid
   g=dict(id=gid,kind='project'if r['kind']=='genuine'else'design',route='/review/designs/'+gid+'/',name=r['title'],description=r['caption']+(' Owner-supplied private work reference;exact garment/project attribution and public permissions remain pending.'if r['kind']=='genuine'else' AI-assisted design inspiration only;not actual Mr Sewing work,stock or included accessories.'),provenanceLabel='Owner-supplied private work reference · exact attribution/public permission pending'if r['kind']=='genuine'else'AI-assisted Design Inspiration · not actual Mr Sewing work',privateReviewOnly=True,publicReleaseApproved=False,categoryIds=[r['category']],images=[],candidateIds=[],intakeOrder=r['intakeOrder']);by[gid]=g;new.append(g)
  g=by[gid];assert g.get('privateReviewOnly')and g['kind']in['project','design'];family[r['family']]=gid
  rgb=pixel(im)
  if(gid,rgb)in seenPixels:
   photo=seenPixels[(gid,rgb)];account.append(dict(id=r['id'],status='VERIFIED_EXACT_PIXEL_ALIAS',group=gid,route=g['route'],image=photo['src'],reason='Decoded RGB+dimensions identical within reviewed same source family;one displayed image,all original files retained',sourceOriginalSHA256=r['sourceOriginalSHA256'],derivativeSHA256=r['assetSHA256']));deduplicated.append(r['id']);continue
  images={};stem=hashlib.sha256((r['assetSHA256']+str(r.get('crop'))).encode()).hexdigest()[:20]
  for role,bound in[('thumb',320),('preview',800),('zoom',None)]:
   p=dest/(stem+'-'+role+'.webp');out=im.copy()
   if bound:out.thumbnail((bound,bound));out.save(p,'WEBP',quality=90,method=5)
   elif r.get('crop'):out.save(p,'WEBP',lossless=True,method=5)
   else:
    original=Image.open(source)
    if original.format=='WEBP'and not original.info.get('exif')and not original.info.get('xmp'):p.write_bytes(source.read_bytes())
    else:out.save(p,'WEBP',lossless=True,method=5)
   decoded=Image.open(p).convert('RGB');assert not Image.open(p).getexif()and not Image.open(p).info.get('xmp')
   if role=='zoom':assert pixel(decoded)==rgb
   images[role]=dict(src='/'+p.relative_to(site).as_posix(),width=decoded.width,height=decoded.height,sha256=sha(p))
  photo=dict(src=images['zoom']['src'],preview=images['preview']['src'],thumb=images['thumb']['src'],width=im.width,height=im.height,alt=r['caption'],title=r['title'],viewLabel=r['caption'],fit='contain',position='center',editingDisclosure=r.get('editingDisclosure',''),candidateId=r['id'],srcset=images['thumb']['src']+' '+str(images['thumb']['width'])+'w, '+images['preview']['src']+' '+str(images['preview']['width'])+'w',sizes='(max-width:699px)48vw,(max-width:1099px)31vw,24vw');g['intakeOrder']=max(g.get('intakeOrder',0),r['intakeOrder']);g['images'].append(photo);g.setdefault('candidateIds',[]).append(r['id']);seenPixels[(gid,rgb)]=photo
  account.append(dict(id=r['id'],status='RENDERED_OWNER_PRIVATE',group=gid,route=g['route'],category=g['categoryIds'][0],photoIndex=len(g['images'])-1,images=images,sourceOriginalSHA256=r['sourceOriginalSHA256'],derivativeSHA256=r['assetSHA256'],sourceDimensions=originalSize,crop=r.get('crop'),zoomPixels='EXACT uncropped/cropped supplied derivative RGB;no invented detail',reason=r['reason'],publicReleaseApproved=False))
 # New genuine work first;all preexisting records/images survive. Never add AI
 # references or service illustrations to Our Work.
 new.sort(key=lambda g:-g['intakeOrder'])
 data['groups']=[g for g in new if g['kind']=='project']+[g for g in groups if g['kind']=='project']+[g for g in new if g['kind']=='design']+[g for g in groups if g['kind']!='project']
 for rank,g in enumerate(g for g in data['groups']if g['kind']in['project','design']):g['galleryRank']=rank
 reg.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
 private=[g for g in data['groups']if g.get('privateReviewOnly')and g['kind']in['project','design']];affected=refresh_site(site,data,private)
 allPaths={i['src']for g in data['groups']for i in g['images']};assert set(oldPhotos)<=allPaths,'An existing grouped view disappeared'
 for n,h in oldPhotos.items():assert sha(site/n.lstrip('/'))==h,'Existing photo bytes changed'
 result=dict(status='PASS_INCREMENTAL_SAFE_SCOPE',baseline='faae178066ea3d639ee7054750a70bf01097e323',reviewedCandidates=len(rows),newRendered=sum(a['status']=='RENDERED_OWNER_PRIVATE'for a in account),exactPixelAliases=deduplicated,specificHolds=[a for a in account if a['status']not in['RENDERED_OWNER_PRIVATE','VERIFIED_EXACT_PIXEL_ALIAS']],newGroups=len(new),existing234FilesPreserved=True,categoryCorrections=corrections,allPrivateGroups=len(private),affected=affected,photos=account,privacySupplement='PENDING;no final package authorized yet',realSends=False)
 (site.parent/('SUPPLEMENT_INSTALLED'+(''if batch=='safe-supplement'else'_'+batch)+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in['photos','affected','specificHolds']},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',required=True);p.add_argument('--decisions',required=True);p.add_argument('--batch',default='safe-supplement');a=p.parse_args();install(a.site,a.decisions,a.batch)
