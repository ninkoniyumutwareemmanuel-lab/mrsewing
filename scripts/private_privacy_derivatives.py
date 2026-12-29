"""Exact-pixel crop/opaque privacy copies,owner-private only;never in public build."""
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import argparse,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def apply(plan,output):
 plan,output=Path(plan).resolve(),Path(output).resolve();assert not plan.is_relative_to(ROOT)and not output.is_relative_to(ROOT);output.mkdir(exist_ok=False)
 proof=[]
 for r in json.loads(plan.read_text()):
  source=Path(r['source']);assert sha(source)==r['sha256'];original=ImageOps.exif_transpose(Image.open(source)).convert('RGB');im=original.copy();mask=Image.new('1',im.size);draw=ImageDraw.Draw(im);mark=ImageDraw.Draw(mask)
  for poly in r.get('opaquePolygons',[]):draw.polygon([tuple(p)for p in poly],fill=(30,30,30));mark.polygon([tuple(p)for p in poly],fill=1)
  # No generated replacement pixels;all pixels outside the explicit mask survive.
  assert all(a==b for a,b,m in zip(original.getdata(),im.getdata(),mask.getdata())if not m)
  if r.get('crop'):im=im.crop(r['crop'])
  p=output/(r['id']+'-privacy-safe.webp');im.save(p,'WEBP',lossless=True,method=5);decoded=Image.open(p);assert decoded.convert('RGB').tobytes()==im.tobytes()and not decoded.getexif()and not decoded.info.get('xmp')
  proof.append(dict(id=r['id'],sourceSHA256=r['sha256'],assetPath=str(p),assetSHA256=sha(p),width=im.width,height=im.height,crop=r.get('crop'),opaquePolygons=r.get('opaquePolygons',[]),unchangedOutsideMask=True,exactOutputRGB=True,metadataStripped=True,reason=r['reason'],publicReleaseApproved=False))
 (output.parent/'LOCAL_PRIVACY_REPAIR_PROOF.json').write_text(json.dumps(proof,indent=2));print('PASS exact private repairs',len(proof))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--output',required=True);a=p.parse_args();apply(a.plan,a.output)
