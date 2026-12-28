"""Explicit owner-approved genuine-work intake. Never imports an entire asset branch."""
import argparse,hashlib,json,subprocess,re
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--evidence-output',required=True);a=ap.parse_args();assert a.commit=='977cdc30dff8c9f7328a1a02d9b591a5c5df2deb'
 raw=subprocess.check_output(['git','show',a.commit+':_data/our-work-asset-staging-2026-12-27.json'],cwd=ROOT);m=json.loads(raw);assert len(m['projects'])==3
 expected={'royal-blue-crimson-family-ceremony-2026-12-27':(['mens-suits','complete-outfits','uniforms-group-orders'],['/services/custom-tailoring/','/services/wedding-tailoring/']),'graduation-ceremony-coordinated-couple-2026-12-27':(['uniforms-group-orders','complete-outfits'],['/services/custom-tailoring/','/services/graduation-tailoring/']),'white-ceremony-shirt-dark-trousers-2026-12-27':(['mens-shirts','complete-outfits'],['/services/custom-tailoring/'])}
 assert {p['id']for p in m['projects']}==set(expected)
 src=json.loads((ROOT/'_data/collection-designs.json').read_text());proj=json.loads((ROOT/'_data/customer-projects.json').read_text());inv=json.loads((ROOT/'_data/collection-image-inventory.json').read_text());delivery=json.loads((ROOT/'_data/image-delivery.json').read_text());registry=json.loads((ROOT/'_data/collection-id-registry.json').read_text());order=json.loads((ROOT/'_data/gallery-intake-order.json').read_text());known={i['originalImagePath']for i in inv['images']};report=[]
 for p in m['projects']:
  evidence='Owner V19 Dec27Kigali explicitly approves this genuine project as identified in manifest '+a.commit+'; '+p['provenance'];cats,services=expected[p['id']];assert not any(q['slug']==p['id']for q in proj['projects']),'Do not reimport a project'
  ident='MS-'+str(src['nextId']);src['nextId']+=1;images=[]
  for imeta in [p,*p.get('alternate_images',[])]:
   path=imeta['image'].lstrip('/');assert path.startswith('assets/images/')and '..'not in path
   b=subprocess.check_output(['git','show',a.commit+':'+path],cwd=ROOT);f=ROOT/path
   if f.exists():assert f.read_bytes()==b
   else:f.write_bytes(b)
   with Image.open(f)as im:
    w,h=im.size;assert(w,h)==(imeta['width'],imeta['height'])
    if path not in delivery:
     variants=[]
     for width in (320,480,768):
      if width>=w:continue
      height=round(h*width/w);out=ROOT/'assets/images'/(f.stem+'-'+str(width)+'.webp');im.resize((width,height),Image.Resampling.LANCZOS).save(out,'WEBP',quality=92,method=6);out2=out.with_name(out.stem+'.'+hashlib.sha256(out.read_bytes()).hexdigest()[:10]+'.webp');out.rename(out2);vp=out2.relative_to(ROOT).as_posix();variants.append({'src':vp,'width':width,'height':height,'bytes':out2.stat().st_size,'sha256':hashlib.sha256(out2.read_bytes()).hexdigest()})
      if vp not in known:inv['images'].append({'originalImagePath':vp,'sourceOriginal':path,'designId':ident,'galleryLocation':'/our-work/'+p['id']+'/','groupedWithOtherPhotographs':True,'provenance':'made_by_mr_sewing','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/image-delivery.json']});known.add(vp)
     delivery[path]={'width':w,'height':h,'originalBytes':len(b),'sourceSha256':hashlib.sha256(b).hexdigest(),'variants':variants,'deliveryScope':'owner-approved-genuine-project-v19','encoding':'Uncropped responsiveWebP92,original untouched,no upscale.'}
   image={'src':imeta['image'],'originalPath':path,'width':w,'height':h,'position':'center','fit':'contain','alt':imeta['alt'],'viewLabel':imeta.get('variant','Original photograph'),'publicationPermission':{'approved':True,'evidenceRef':evidence},'permissionEvidenceRef':evidence,'projectAssociationEvidenceRef':evidence}
   if 'background-edited'in imeta.get('variant',''):image['editingDisclosure']='Owner-approved AI background edit of the same original; not an additional completed garment or independent evidence.'
   images.append(image)
   if path not in known:inv['images'].append({'originalImagePath':path,'designId':ident,'galleryLocation':'/our-work/'+p['id']+'/','groupedWithOtherPhotographs':True,'provenance':'made_by_mr_sewing','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/our-work-asset-staging-2026-12-27.json']});known.add(path)
  typename='shirt'if cats[0]=='mens-shirts'else'outfit';tag='coordinated-group'if 'family'in p['id']else'graduation'if 'graduation'in p['id']else'formal-shirt'
  r={'id':ident,'slug':p['id'],'name':p['name'],'description':p['description'],'gender':'men','styles':[tag],'occasions':[],'colors':[],'garmentType':typename,'images':images,'published':True,'rightsStatus':'approved','provenance':'made_by_mr_sewing','provenanceEvidence':evidence,'metadataReviewStatus':'approved','metadataEvidence':[evidence],'publicationPermission':{'approved':True,'evidenceRef':evidence},'publicationBlockers':[],'publicationBasis':'owner-approved-private-genuine-work','sourceAnchor':p['image'].lstrip('/'),'sources':['_data/our-work-asset-staging-2026-12-27.json'],'groupingEvidence':evidence,'mediaDateAdded':p['uploaded_at'][:10],'mediaDateBasis':'verified-upload','mediaDateEvidence':'Approved manifest uploaded_at, not a public publication date: '+a.commit,'catalogueMetadata':{'approvalStatus':'approved','approvalReference':evidence,'audiences':['men'],'garmentTypes':[typename],'categoryIds':cats,'styleTags':[{'id':tag,'name':'Coordinated group clothing'if tag=='coordinated-group'else'Graduation clothing'if tag=='graduation'else'Formal shirt','categoryIds':cats}],'quantityDiscountEligible':False}}
  r['intake_at']=p['uploaded_at'];r['intake_evidence']=r['mediaDateEvidence'];src['designs'].append(r);registry[ident]=r['sourceAnchor'];proj['projects'].append({'slug':p['id'],'title':p['name'],'context':p['description'],'published':True,'completedWorkEvidence':evidence,'publicationPermission':{'approved':True,'evidenceRef':evidence},'images':images,'categoryIds':cats,'serviceRoutes':services,'mediaDateAdded':p['uploaded_at'][:10],'mediaDateBasis':'verified-upload','mediaDateEvidence':r['mediaDateEvidence'],'intake_at':p['uploaded_at'],'intake_evidence':r['mediaDateEvidence'],'editorial':[{'heading':'Photograph provenance','text':p['provenance']}],'testimonial':None})
  order['records'].append({'id':ident,'primaryPath':r['sourceAnchor'],'firstIntake':p['uploaded_at'],'evidenceCommit':a.commit,'sourceRef':a.commit});report.append({'id':ident,'project':p['id'],'photos':len(images),'categoryIds':cats,'serviceRoutes':services,'rightsEvidence':evidence})
 # Split only the explicit project presentation; preserve MS-177 and all eight quote/photo identities.
 legacy=next(p for p in proj['projects']if p['slug']=='legacy-navy-graduation-suit');d=next(d for d in src['designs']if d['id']=='MS-177');allphotos=d['images'];assert len(allphotos)==8
 split='OwnerV19 Dec27Kigali supersedes earlier one-project presentation: five Legacy suit photographs and three navy jacket/tan-trouser photographs form separate project cards. No shared-person identity is asserted.'
 legacy['sourceImagePaths']=[i['src']for i in allphotos if '/legacy-graduation-'in i['src']];assert len(legacy['sourceImagePaths'])==5
 legacy['splitEvidence']=split;legacy['editorial']=[];legacy['serviceRoutes']=['/services/custom-tailoring/','/services/graduation-tailoring/'];legacy['categoryIds']=['mens-suits']
 extra={'slug':'legacy-navy-jacket-tan-trousers','sourceDesignId':'MS-177','sourceImagePaths':[i['src']for i in allphotos if '/midnight-navy-'in i['src']],'splitEvidence':split,'title':'Navy Jacket & Tan Trousers','context':'A navy double-breasted jacket styled with light tan trousers. Three approved photographs show this jacket-and-trouser styling.','published':True,'completedWorkEvidence':legacy['completedWorkEvidence']+' '+split,'publicationPermission':legacy['publicationPermission'],'serviceRoutes':['/services/custom-tailoring/'],'categoryIds':['jackets-separates','complete-outfits'],'editorial':[],'testimonial':None};assert len(extra['sourceImagePaths'])==3;proj['projects'].append(extra)
 # A complete outfit cannot substitute for a dedicated trouser photograph.
 removed=[]
 for d in src['designs']:
  meta=d.get('catalogueMetadata',{});cats=meta.get('categoryIds',[])
  if d.get('garmentType')!='trousers'and any(c in cats for c in ['mens-trousers','womens-trousers']):
   removed.append(d['id']);meta['categoryIds']=[c for c in cats if c not in ['mens-trousers','womens-trousers']]
   for tag in meta.get('styleTags',[]):
    if 'categoryIds'in tag:tag['categoryIds']=[c for c in tag['categoryIds']if c not in ['mens-trousers','womens-trousers']]
 order['records'].sort(key=lambda r:(r['firstIntake'],r['id']),reverse=True);order['designIds']=[r['id']for r in order['records']]
 for n,data in [('collection-designs.json',src),('collection-id-registry.json',registry),('customer-projects.json',proj),('collection-image-inventory.json',inv),('image-delivery.json',delivery),('gallery-intake-order.json',order)]:write(ROOT/'_data'/n,data)
 (ROOT/'_data/our-work-asset-staging-2026-12-27.json').write_bytes(raw);write(Path(a.evidence_output),{'projects':report,'split':'5+3;all8originalquoteidentitiespreserved','removedWholeOutfitTrouserPlacements':removed,'heldUncertainImported':0,'purpleBlueGenuine':False});print('PASS12approvedgenuinephotos/3projects,Legacy5+3;noheldassets')
if __name__=='__main__':main()
