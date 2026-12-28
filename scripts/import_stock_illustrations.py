"""Import the six exact owner-cleared stock illustrations, never merchandise or genuine work."""
from pathlib import Path
import argparse,json,subprocess,hashlib,re
from PIL import Image
from import_gallery_delta import intake
ROOT=Path(__file__).resolve().parents[1]
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--commit',required=True);ap.add_argument('--evidence-output',required=True);a=ap.parse_args();assert a.commit=='63c541ea004d8ca946897a64baa8c4c6ac958e4c'
 raw=subprocess.check_output(['git','show',a.commit+':_data/stock-illustration-staging-2026-12-27.json'],cwd=ROOT);m=json.loads(raw);assert len(m['images'])==6 and len({p['path']for p in m['images']})==6
 src=json.loads((ROOT/'_data/collection-designs.json').read_text());inv=json.loads((ROOT/'_data/collection-image-inventory.json').read_text());delivery=json.loads((ROOT/'_data/image-delivery.json').read_text());reg=json.loads((ROOT/'_data/collection-id-registry.json').read_text());order=json.loads((ROOT/'_data/gallery-intake-order.json').read_text());known={x['originalImagePath']for x in inv['images']};report=[]
 for p in m['images']:
  path=p['path'];assert path.startswith('assets/images/stock-illustrations/')and '..'not in path and path.endswith('.webp');b=subprocess.check_output(['git','show',a.commit+':'+path],cwd=ROOT);assert hashlib.sha256(b).hexdigest()==p['web_sha256']and len(b)==p['web_bytes'];f=ROOT/path
  if f.exists():assert f.read_bytes()==b
  else:f.parent.mkdir(exist_ok=True);f.write_bytes(b)
  curtain=p['category']=='Curtains & Installation';cats=[]if curtain else['womens-shirts-blouses']if 'Shirts'in p['category']else['jackets-separates'];typ='shirt'if 'Shirts'in p['category']else'jacket';ident=None;route='/services/curtains/';stamp,commit=intake(a.commit,path)
  evidence='Owner-approved lateV19 stock illustration '+a.commit+';not genuineMrSewingwork,retailstock,endorsement,price or confirmed manufacturing specification. Source/license metadata supplied by owner.'
  if not curtain:
   matches=[d for d in src['designs']if any(i['src']=='/'+path for i in d['images'])];assert not matches,'Do not reimport an existing stock family'
   ident='MS-'+str(src['nextId']);src['nextId']+=1;slug=re.sub('[^a-z0-9]+','-',p['title'].lower()).strip('-')+'-stock-inspiration';route='/collections/designs/'+slug+'/';assert not any(d['slug']==slug for d in src['designs'])
   w,h=p['web_dimensions'];image={'src':'/'+path,'originalPath':path,'width':w,'height':h,'position':'center','fit':'contain','alt':p['alt']+' Stock illustration, not completed Mr Sewing work.','viewLabel':p['title'],'publicationPermission':{'approved':True,'evidenceRef':evidence}}
   d={'id':ident,'slug':slug,'name':p['title'],'description':p['description']+' Stock illustration for design discussion, not completed Mr Sewing work or ready-made stock. Specifications and feasibility require staff confirmation; no endorsement or exact replica availability is implied.','gender':'women','styles':['stock-reference'],'occasions':[],'colors':[],'garmentType':typ,'images':[image],'published':True,'rightsStatus':'approved','provenance':'design_inspiration','provenanceEvidence':p['ownership'],'metadataReviewStatus':'approved','metadataEvidence':[evidence],'publicationPermission':{'approved':True,'evidenceRef':evidence},'publicationBlockers':[],'publicationBasis':'owner-approved-stock-illustration','sourceAnchor':path,'sources':['_data/stock-illustration-staging-2026-12-27.json'],'galleryReference':True,'stockIllustration':{'photographer':p['photographer'],'sourceURL':p['source_url'],'licenseURL':p['license'],'ownership':p['ownership']},'mediaDateAdded':stamp[:10],'mediaDateBasis':'verified-upload','mediaDateEvidence':'First approved file intake '+stamp+' in '+commit+';not public publication.','catalogueMetadata':{'approvalStatus':'approved','approvalReference':evidence,'audiences':['women'],'garmentTypes':[typ],'categoryIds':cats,'styleTags':[{'id':'stock-reference','name':'Stock design references','categoryIds':cats}],'quantityDiscountEligible':False}}
   src['designs'].append(d);reg[ident]=path;order['records'].append({'id':ident,'primaryPath':path,'firstIntake':stamp,'evidenceCommit':commit,'sourceRef':a.commit})
  with Image.open(f)as im:
   w,h=im.size;assert[w,h]==p['web_dimensions'];variants=[]
   for width in (320,480,768):
    if width>=w:continue
    height=round(h*width/w);out=f.with_name(f.stem+'-'+str(width)+'.webp');im.resize((width,height),Image.Resampling.LANCZOS).save(out,'WEBP',quality=92,method=6,**({'icc_profile':im.info['icc_profile']}if im.info.get('icc_profile')else{}));new=out.with_name(out.stem+'.'+hashlib.sha256(out.read_bytes()).hexdigest()[:10]+'.webp');out.rename(new);vp=new.relative_to(ROOT).as_posix();variants.append({'src':vp,'width':width,'height':height,'bytes':new.stat().st_size,'sha256':hashlib.sha256(new.read_bytes()).hexdigest()})
    if vp not in known:inv['images'].append({'originalImagePath':vp,'sourceOriginal':path,'designId':ident,'galleryLocation':route,'groupedWithOtherPhotographs':False,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/image-delivery.json']});known.add(vp)
   delivery[path]={'width':w,'height':h,'originalBytes':len(b),'sourceSha256':p['web_sha256'],'variants':variants,'deliveryScope':'owner-approved-stock-illustrations-only','encoding':'UncroppedWebP92;approvedGitwebassetexact,ICCpreserved,noupscale;upstreamrawsource not retrieved.'}
  if path not in known:inv['images'].append({'originalImagePath':path,'designId':ident,'galleryLocation':route,'groupedWithOtherPhotographs':False,'provenance':'design_inspiration','rightsStatus':'approved','missing':False,'excludedReason':None,'legacyReferences':['_data/stock-illustration-staging-2026-12-27.json']});known.add(path)
  report.append({'path':path,'id':ident,'category':p['category'],'route':route,'sha256':p['web_sha256'],'provenance':p['ownership'],'rightsBasis':evidence,'originalUpstreamLicenseIndependentlyVerified':False})
 order['records'].sort(key=lambda r:(r['firstIntake'],r['id']),reverse=True);order['designIds']=[r['id']for r in order['records']]
 for n,d in [('collection-designs.json',src),('collection-image-inventory.json',inv),('image-delivery.json',delivery),('collection-id-registry.json',reg),('gallery-intake-order.json',order)]:dump(ROOT/'_data'/n,d)
 (ROOT/'_data/stock-illustration-staging-2026-12-27.json').write_bytes(raw);dump(Path(a.evidence_output),{'status':'PASS','stockFiles':6,'garmentReferences':3,'curtainIllustrations':3,'records':report});print('PASS6exactstockillustrations/3garmentreferences/3curtainillustrations;nogenuineorstock-statusclaims')
if __name__=='__main__':main()
