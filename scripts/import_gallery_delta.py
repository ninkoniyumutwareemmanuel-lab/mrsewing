"""Explicit offline authoring: import only the exact approved asset manifest Git blobs."""
from pathlib import Path
import argparse,subprocess,json,hashlib,re
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
CATEGORY={"Men's Suits":'mens-suits',"Women's Suits":'womens-suits',"Men's Shirts":'mens-shirts',"Women's Shirts & Blouses":'womens-shirts-blouses',"Men's Trousers":'mens-trousers',"Women's Trousers":'womens-trousers','Complete Outfits':'complete-outfits','Jackets & Separates':'jackets-separates','Uniforms & Group Orders':'uniforms-group-orders'}
TYPE={"Men's Suits":'suit',"Women's Suits":'suit',"Men's Shirts":'shirt',"Men's Trousers":'trousers',"Women's Trousers":'trousers','Complete Outfits':'outfit','Jackets & Separates':'jacket','Uniforms & Group Orders':'gown'}
def dump(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def blob(head,path):return subprocess.check_output(['git','show',head+':'+path],cwd=ROOT)
def intake(head,path):
 rows=subprocess.check_output(['git','log',head,'--diff-filter=A','--format=%cI%x09%H','--',path],cwd=ROOT,text=True).strip().splitlines();assert rows,'No original intake evidence: '+path;return rows[-1].split('\t')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--evidence-output',required=True);ap.add_argument('--expected-groups',type=int,default=51);ap.add_argument('--expected-photos',type=int,default=138);args=ap.parse_args();head=args.commit;assert re.fullmatch('[0-9a-f]{40}',head)
 raw=blob(head,'_data/gallery-asset-staging-2026-12-26.json');manifest=json.loads(raw);assert len(manifest['designs'])==args.expected_groups
 paths=[p['image'].lstrip('/')for d in manifest['designs']for p in [d,*d.get('alternate_images',[])]];assert len(paths)==len(set(paths))==args.expected_photos
 previous={d['image']:d for d in json.loads((ROOT/'_data/gallery-asset-staging-2026-12-26.json').read_text())['designs']}
 source=json.loads((ROOT/'_data/collection-designs.json').read_text());registry=json.loads((ROOT/'_data/collection-id-registry.json').read_text());inventory=json.loads((ROOT/'_data/collection-image-inventory.json').read_text());delivery=json.loads((ROOT/'_data/image-delivery.json').read_text());known={r['originalImagePath']for r in inventory['images']};report={'head':head,'groups':args.expected_groups,'paths':args.expected_photos,'newFiles':[],'unchangedFiles':[],'newFamilies':[],'updatedFamilies':[],'unmatchedCategories':[],'categoryMapping':[]}
 # Verify all existing bytes before writing anything, then add missing paths only.
 blobs={}
 for path in paths:
  assert path.startswith('assets/images/')and path.endswith('.webp')and'..'not in path;contents=blob(head,path);blobs[path]=contents
  if(ROOT/path).exists():assert(ROOT/path).read_bytes()==contents,'Existing approved original changed at source: '+path
 for path,contents in blobs.items():
  target=ROOT/path
  if target.exists():report['unchangedFiles'].append(path)
  else:target.write_bytes(contents);report['newFiles'].append(path)
 evidence='Owner-approved Gallery asset-only manifest '+head+'; reference illustrations only; no completed-work/stock/material/price/accessory inclusion claim.'
 for d in manifest['designs']:
  allpaths={p['image']for p in [d,*d.get('alternate_images',[])]};matches=[r for r in source['designs']if r.get('galleryReference')and any(i['src']in allpaths for i in r['images'])];assert len(matches)<=1,'Manifest merges distinct existing identities; review required'
  if matches and previous.get(d['image'])==d:
   r=matches[0];report['categoryMapping'].append({'id':r['id'],'name':r['name'],'category':d['category'],'categoryIds':r['catalogueMetadata']['categoryIds'],'views':len(r['images']),'route':'/collections/designs/'+r['slug']+'/','scopeNote':'Existing unchanged family retained'});continue
  if matches:r=matches[0];old=json.dumps(r,sort_keys=True)
  else:
   ident='MS-'+str(source['nextId']);source['nextId']+=1;slug=re.sub('[^a-z0-9]+','-',d['name'].lower()).strip('-');assert not any(r['slug']==slug for r in source['designs']);gender='women'if d['category'].startswith("Women's")else'men'
   r={'id':ident,'slug':slug,'gender':gender,'styles':[],'occasions':[],'colors':[],'garmentType':TYPE[d['category']],'published':True,'rightsStatus':'approved','provenance':'design_inspiration','publicationBasis':'owner-approved-gallery-manifest','sources':['_data/gallery-asset-staging-2026-12-26.json'],'sourceAnchor':d['image'].lstrip('/'),'metadataReviewStatus':'approved','publicationBlockers':[],'publicationPermission':{'approved':True,'evidenceRef':evidence},'galleryReference':True};source['designs'].append(r);registry[ident]=r['sourceAnchor'];old=None;report['newFamilies'].append(ident)
  r['name']=d['name'];r['description']=d['description'];r['provenanceEvidence']=d['provenance'];r['metadataEvidence']=[evidence];r['groupingEvidence']='Exact primary/alternate/colour/styling family grouping supplied in approved manifest '+head+'; no visual similarity inference.'
  images=[]
  for item in [d,*d.get('alternate_images',[])]:
   path=item['image'].lstrip('/');p=ROOT/path;contents=p.read_bytes()
   with Image.open(p)as im:
    w,h=im.size;assert(w,h)==(item.get('width',d['width']),item.get('height',d['height'])),path
    if path not in delivery:
     variants=[]
     for width in (320,480,768):
      if width>=w:continue
      height=round(h*width/w);resized=im.resize((width,height),Image.Resampling.LANCZOS);tmp=ROOT/'assets/images'/(p.stem+'-'+str(width)+'.webp');resized.save(tmp,'WEBP',quality=92,method=6,**({'icc_profile':im.info['icc_profile']}if im.info.get('icc_profile')else{}));out=tmp.with_name(tmp.stem+'.'+hashlib.sha256(tmp.read_bytes()).hexdigest()[:10]+'.webp');tmp.rename(out);vp=out.relative_to(ROOT).as_posix();v={'src':vp,'width':width,'height':height,'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()};variants.append(v)
      if vp not in known:inventory['images'].append({'originalImagePath':vp,'sourceOriginal':path,'designId':r['id'],'galleryLocation':'/collections/designs/'+r['slug']+'/','groupedWithOtherPhotographs':True,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/image-delivery.json']});known.add(vp)
     delivery[path]={'width':w,'height':h,'originalBytes':len(contents),'sourceSha256':hashlib.sha256(contents).hexdigest(),'variants':variants,'deliveryScope':'approved-gallery-design-references-2026-12-26','encoding':'Uncropped Lanczos320/480/768,WebP92;original untouched,no upscale or generated alterations.'}
   images.append({'src':item['image'],'originalPath':path,'width':w,'height':h,'position':'center','fit':'contain','alt':item['alt'],'viewLabel':item.get('variant','Primary design reference'),'publicationPermission':{'approved':True,'evidenceRef':evidence}})
   if path not in known:inventory['images'].append({'originalImagePath':path,'designId':r['id'],'galleryLocation':'/collections/designs/'+r['slug']+'/','groupedWithOtherPhotographs':len(allpaths)>1,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/gallery-asset-staging-2026-12-26.json']});known.add(path)
  r['images']=images
  cats=list(dict.fromkeys(CATEGORY[k.replace('’',"'")]for k in [d['category'],*d.get('related_categories',[])]if k.replace('’',"'")in CATEGORY));report['unmatchedCategories']+=list(set(k for k in d.get('related_categories',[])if k.replace('’',"'")not in CATEGORY))
  if old is None:
   tag=re.sub('[^a-z0-9]+','-',d['subtype'].lower()).strip('-');r['styles']=[tag];r['catalogueMetadata']={'approvalStatus':'approved','approvalReference':evidence,'audiences':[r['gender']],'garmentTypes':[r['garmentType']],'categoryIds':cats,'styleTags':[{'id':tag,'name':d['subtype'],'categoryIds':cats}],'quantityDiscountEligible':False};stamp,commit=intake(head,r['sourceAnchor']);r.update(mediaDateAdded=stamp[:10],mediaDateBasis='verified-upload',mediaDateEvidence='Primary original first committed at '+stamp+' in '+commit+';not a website publication date.')
  else:
   # Existing stable identities/tiers/discount flags remain; add only explicit related placements.
   meta=r['catalogueMetadata'];meta['categoryIds']=list(dict.fromkeys(meta.get('categoryIds',[])+cats));meta['approvalReference']=evidence
   if old!=json.dumps(r,sort_keys=True):report['updatedFamilies'].append(r['id'])
  report['categoryMapping'].append({'id':r['id'],'name':r['name'],'category':d['category'],'categoryIds':cats,'views':len(images),'route':'/collections/designs/'+r['slug']+'/','scopeNote':'Trousers not pictured'if 'Trousers are not pictured'in d['description']else''})
 byId={r['id']:r for r in source['designs']}
 for item in inventory['images']:
  record=byId.get(item.get('designId'))
  if record and record.get('galleryReference'):item.update(groupedWithOtherPhotographs=len(record['images'])>1,provenance='design_inspiration',rightsStatus='approved',galleryLocation='/collections/designs/'+record['slug']+'/')
 for name,data in [('collection-designs.json',source),('collection-id-registry.json',registry),('collection-image-inventory.json',inventory),('image-delivery.json',delivery)]:dump(ROOT/'_data'/name,data)
 (ROOT/'_data/gallery-asset-staging-2026-12-26.json').write_bytes(raw)
 # Immutable first intake for the primary, never updated when new alternate views arrive.
 oldOrder=json.loads((ROOT/'_data/gallery-intake-order.json').read_text());records=oldOrder['records'];knownIds={r['id']for r in records}
 for r in source['designs']:
  if r['id']in knownIds or r['id']not in report['newFamilies']:continue
  stamp,commit=intake(head,r['sourceAnchor']);records.append({'id':r['id'],'primaryPath':r['sourceAnchor'],'firstIntake':stamp,'evidenceCommit':commit,'sourceRef':head})
 records.sort(key=lambda r:(r['firstIntake'],r['id']),reverse=True);oldOrder['designIds']=[r['id']for r in records];dump(ROOT/'_data/gallery-intake-order.json',oldOrder)
 report['unmatchedCategories']=sorted(set(report['unmatchedCategories']));report['newFilesCount']=len(report['newFiles']);report['unchangedFilesCount']=len(report['unchangedFiles']);dump(Path(args.evidence_output),report);print(json.dumps({k:report[k]for k in ['head','groups','paths','newFilesCount','unchangedFilesCount','newFamilies','unmatchedCategories']},indent=2))
if __name__=='__main__':main()
