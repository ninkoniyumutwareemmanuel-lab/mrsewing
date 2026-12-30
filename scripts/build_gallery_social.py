"""Mechanical, uncropped social layout of already-cleared reference photos.

Original photographs are neither retouched nor replaced. This derived sharing
card is not an extra garment/design, completed-work claim or new photo source.
"""
from pathlib import Path
from PIL import Image,ImageOps
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def build():
 records={r['id']:r for r in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
 canvas=Image.new('RGB',(1200,630),'#12100c');evidence=[]
 for slot,ident in enumerate(['MS-285','MS-145','MS-225']):
  r=records[ident];assert r['published']and r['rightsStatus']=='approved'and r['provenance']=='design_inspiration'
  path=ROOT/r['images'][0]['src'].lstrip('/');raw=path.read_bytes()
  with Image.open(path)as im:
   photo=ImageOps.contain(ImageOps.exif_transpose(im).convert('RGB'),(376,598),Image.Resampling.LANCZOS)
   canvas.paste(photo,(12+slot*400+(376-photo.width)//2,16+(598-photo.height)//2))
  evidence.append(dict(designId=ident,source=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),operation='uncropped contain resize; no model/garment/colour change, no retouch'))
 out=ROOT/'assets/social/gallery-design-references-v1.jpg';out.parent.mkdir(parents=True,exist_ok=True);canvas.save(out,quality=92,optimize=True,subsampling=0)
 data=dict(kind='derived-sharing-layout-only',dimensions=[1200,630],provenance='Design Inspiration only; not verified completed work',sources=evidence,output=out.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(out.read_bytes()).hexdigest())
 (ROOT/'_data/gallery-social-preview.json').write_text(json.dumps(data,indent=2)+'\n')
 inventory_path=ROOT/'_data/collection-image-inventory.json'
 inventory=json.loads(inventory_path.read_text());name=out.relative_to(ROOT).as_posix()
 inventory['images']=[r for r in inventory['images']if r['originalImagePath']!=name]
 inventory['images'].append(dict(originalImagePath=name,sourceOriginal=name,designId=None,galleryLocation='/collections/',groupedWithOtherPhotographs=False,provenance='design_inspiration',rightsStatus='approved',missing=False,excludedReason='Derived social layout only; not a separate garment or original photograph',legacyReferences=['_data/gallery-social-preview.json','_data/seo-review.json'],derivedFrom=[r['source']for r in evidence],sha256=data['sha256']))
 inventory_path.write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n')
 print('PASS uncropped three-reference social layout; original source hashes retained')
if __name__=='__main__':build()
