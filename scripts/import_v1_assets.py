"""Explicit local authoring of exact cleared V1 references; never a build/upload path."""
from pathlib import Path
import json,hashlib,re,subprocess,argparse
from PIL import Image
from import_gallery_delta import blob,intake,dump
ROOT=Path(__file__).resolve().parents[1]
HEAD='fc86a19039ff9255a043fb8e37de8bec3e14c8d2'
MANIFEST='_data/post-launch-v1-asset-staging-2026-12-27.json'
EVIDENCE='Owner-cleared111 V1 design-inspiration files at '+HEAD+';no genuine-work/stock/fabric/price/accessory-inclusion claim;203 newer candidates excluded.'

def main():
 p=argparse.ArgumentParser();p.add_argument('--report',required=True);a=p.parse_args();raw=blob(HEAD,MANIFEST);m=json.loads(raw);ds=m['designs'];assert len(ds)==57 and m['ready_count']==111
 photos=[q for d in ds for q in [d,*d.get('alternate_images',[])]];assert len(photos)==111 and len({q['image']for q in photos})==111
 source=json.loads((ROOT/'_data/collection-designs.json').read_text());registry=json.loads((ROOT/'_data/collection-id-registry.json').read_text());inv=json.loads((ROOT/'_data/collection-image-inventory.json').read_text());delivery=json.loads((ROOT/'_data/image-delivery.json').read_text());order=json.loads((ROOT/'_data/gallery-intake-order.json').read_text());known={r['originalImagePath']for r in inv['images']}
 assert not any(r.get('v1ManifestCommit')==HEAD for r in source['designs']),'Already imported; preserve existing identities'
 originals={};existing_hashes={hashlib.sha256((ROOT/i['originalPath']).read_bytes()).hexdigest():r['id'] for r in source['designs']if r['published']for i in r['images']}
 for q in photos:
  n=q['image'].lstrip('/');assert n.startswith('assets/images/v1-')and'..'not in n
  b=blob(HEAD,n);assert hashlib.sha256(b).hexdigest()==q['sha256'];assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==q['git_blob_sha'];originals[n]=b
  if(ROOT/n).exists():assert(ROOT/n).read_bytes()==b
 for n,b in originals.items():(ROOT/n).write_bytes(b)
 # Only manifest-linked colour variants and inspected same-garment angles merge.
 merges={13:[13,14],24:[24,25,26],33:[33,34,35],36:[36,38,39,40],37:[37,42],45:[45,46],52:[52,53]};skip={j for k,v in merges.items()for j in v if j!=k}|{41}
 names={13:'Six-Button Double-Breasted Suit — Beige & Ivory',24:'Gold-Button Ceremony Suit — Crimson, White & Black',33:'Black Tuxedo & Beaded Bridal Gown References',36:'Black Tuxedo & White Ball Gown References',37:'Coordinated Ceremony Party References',45:'Periwinkle & Ice Blue Double-Breasted Suit References',52:'Chocolate Jacket & Yellow Dress Ceremony References'}
 report={'assetCommit':HEAD,'manifestPhotos':111,'manifestEntries':57,'newRecords':[],'paths':[],'duplicateDecisions':[],'heldCandidatesImported':0,'exactExistingHashMatches':[],'associationHold':[{'indices':[41],'reason':'Standalone groom may repeat a couple reference;exact same-design binding unverified;two files retained but not rendered.'}]}
 for idx,d in enumerate(ds):
  if idx in skip:continue
  indices=merges.get(idx,[idx]);members=[ds[i]for i in indices];pp=[q for member in members for q in [member,*member.get('alternate_images',[])]];name=names.get(idx,d['name']);cats=[];garments=[]
  if d['category']=='Men’s Jackets':cats=['jackets-separates'];garments=['jacket']
  elif d['category']=='Men’s Outfits':cats=['complete-outfits'];garments=['outfit']
  elif d['category']=='Women’s Outfits':cats=['complete-outfits','womens-suits'];garments=['outfit'];
  elif d['category']=='Wedding & Ceremony':
   cats=['complete-outfits'];garments=['outfit']
   if any(w in name.casefold()for w in ['dress','gown']):cats.append('womens-dresses')
   if idx in [37,50]:cats.append('uniforms-group-orders')
  elif d['category']=='Uniforms & Group Orders':cats=['uniforms-group-orders','complete-outfits'];garments=['outfit']
  else:cats=['mens-suits'];garments=['suit']
  if idx in [17,56]:cats=['complete-outfits'];garments=['outfit']
  ident='MS-'+str(source['nextId']);source['nextId']+=1;gender='women'if d['category']=='Women’s Outfits'else'men';slug=re.sub('[^a-z0-9]+','-',name.casefold()).strip('-');assert not any(r['slug']==slug for r in source['designs'])
  tag='wedding-references'if d['category']=='Wedding & Ceremony'else'double-breasted'if'double-breasted'in name.casefold()else'group-ceremony'if'uniforms-group-orders'in cats else'v1-design-reference'
  label={'wedding-references':'Wedding references','double-breasted':'Double-breasted','group-ceremony':'Ceremony group references','v1-design-reference':'Design references'}[tag]
  description=d['description']
  if len(indices)>1:description=name+'. Verified manifest-linked reference views or colour variants, grouped for design discussion. Specify each required garment separately; accessories and other garments are not automatically included.'
  if idx in [17,56,37]:description+=' This reference shows several distinct garments, not a single purchasable garment or fixed package.'
  if idx==54:description+=' Matching ceremony styling for a group; not evidence of corporate or institutional uniforms.'
  r={'id':ident,'slug':slug,'name':name,'description':description,'gender':gender,'styles':[tag],'occasions':[],'colors':[],'garmentType':garments[0],'images':[],'published':True,'rightsStatus':'approved','provenance':'design_inspiration','provenanceEvidence':d['provenance'],'metadataReviewStatus':'approved','metadataEvidence':[EVIDENCE],'publicationPermission':{'approved':True,'evidenceRef':EVIDENCE},'publicationBlockers':[],'publicationBasis':'owner-approved-v1-manifest','sourceAnchor':pp[0]['image'].lstrip('/'),'sources':[MANIFEST],'galleryReference':True,'v1ManifestCommit':HEAD,'family':d['family'],'groupingEvidence':'Exact primary/alternate/background/colour family in manifest; visual inspection confirms retained garment grouping. Broad wedding source family separated by dress/party specification.','catalogueMetadata':{'approvalStatus':'approved','approvalReference':EVIDENCE,'audiences':['men','women']if d['category']=='Wedding & Ceremony'else[gender],'garmentTypes':garments,'categoryIds':cats,'styleTags':[{'id':tag,'name':label,'categoryIds':cats}],'quantityDiscountEligible':False,**({'groupDisplayApproved':True}if'uniforms-group-orders'in cats else{})}}
  for q in pp:
   n=q['image'].lstrip('/');b=originals[n]
   if q['sha256']in existing_hashes:report['exactExistingHashMatches'].append({'path':n,'existingId':existing_hashes[q['sha256']]});raise ValueError('Exact existing original requires identity reconciliation before import')
   with Image.open(ROOT/n)as im:
    assert im.size==(q['width'],q['height']);variants=[]
    for w in (320,480,768):
     if w>=im.width:continue
     h=round(im.height*w/im.width);tmp=ROOT/'assets/images'/(Path(n).stem+'-'+str(w)+'.webp');im.resize((w,h),Image.Resampling.LANCZOS).save(tmp,'WEBP',quality=92,method=6,**({'icc_profile':im.info['icc_profile']}if im.info.get('icc_profile')else{}));v=tmp.with_name(tmp.stem+'.'+hashlib.sha256(tmp.read_bytes()).hexdigest()[:10]+'.webp');tmp.rename(v);vp=v.relative_to(ROOT).as_posix();variants.append({'src':vp,'width':w,'height':h,'bytes':v.stat().st_size,'sha256':hashlib.sha256(v.read_bytes()).hexdigest()})
     if vp not in known:inv['images'].append({'originalImagePath':vp,'sourceOriginal':n,'designId':ident,'galleryLocation':'/collections/designs/'+slug+'/','groupedWithOtherPhotographs':len(pp)>1,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/image-delivery.json']});known.add(vp)
   delivery[n]={'width':q['width'],'height':q['height'],'originalBytes':len(b),'sourceSha256':q['sha256'],'variants':variants,'deliveryScope':'owner-cleared-v1-reference-responsive','encoding':'Existing uncropped Lanczos320/480/768 WebP92;original bytes retained.'}
   r['images'].append({'src':q['image'],'originalPath':n,'alt':q['alt']+' Design Inspiration, not verified Mr Sewing work.','width':q['width'],'height':q['height'],'position':'center','fit':'contain','viewLabel':q.get('variant','Approved reference view'),'publicationPermission':{'approved':True,'evidenceRef':EVIDENCE}})
   if n not in known:inv['images'].append({'originalImagePath':n,'designId':ident,'galleryLocation':'/collections/designs/'+slug+'/','groupedWithOtherPhotographs':len(pp)>1,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':[MANIFEST]});known.add(n)
   report['paths'].append({'path':n,'id':ident,'sha256':q['sha256'],'renderEligible':True,'sourceManifestIndices':indices})
  stamp,commit=intake(HEAD,r['sourceAnchor']);r.update(mediaDateAdded=stamp[:10],mediaDateBasis='verified-upload',mediaDateEvidence='First approved original intake '+stamp+' at '+commit+';not public publication.');source['designs'].append(r);registry[ident]=r['sourceAnchor'];order['records'].append({'id':ident,'primaryPath':r['sourceAnchor'],'firstIntake':stamp,'evidenceCommit':commit,'sourceRef':HEAD});report['newRecords'].append({'id':ident,'name':name,'sourceIndices':indices,'categoryIds':cats,'views':len(pp)})
  if len(indices)>1:report['duplicateDecisions'].append({'indices':indices,'identity':ident,'basis':'Manifest family + inspected consistent garment/colour/angle association;one card,not repeated background/portrait products'})
 for q in [ds[41],*ds[41].get('alternate_images',[])]:
  n=q['image'].lstrip('/');inv['images'].append({'originalImagePath':n,'designId':None,'galleryLocation':None,'groupedWithOtherPhotographs':True,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':'Cleared file held from rendering pending exact groom-design association;not a second duplicate card','legacyReferences':[MANIFEST]});report['paths'].append({'path':n,'sha256':q['sha256'],'renderEligible':False})
 order['records'].sort(key=lambda r:(r['firstIntake'],r['id']),reverse=True);order['designIds']=[r['id']for r in order['records']]
 for n,d in [('collection-designs.json',source),('collection-id-registry.json',registry),('collection-image-inventory.json',inv),('image-delivery.json',delivery),('gallery-intake-order.json',order)]:dump(ROOT/'_data'/n,d)
 (ROOT/MANIFEST).write_bytes(raw);report.update(importedOriginalFiles=len(originals),renderEligiblePhotos=sum(p['renderEligible']for p in report['paths']),newFamilies=len(report['newRecords']),responsiveVariants=sum(len(delivery[p['path']]['variants'])for p in report['paths']if p['renderEligible']))
 dump(Path(a.report),report);print(json.dumps({k:report[k]for k in ['importedOriginalFiles','renderEligiblePhotos','newFamilies','responsiveVariants','heldCandidatesImported']}))
if __name__=='__main__':main()
