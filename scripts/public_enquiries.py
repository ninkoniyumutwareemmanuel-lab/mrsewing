"""Owner-approved public enquiry displays, independent of sale/stock publication."""
import json,hashlib,re
from datetime import date
from shop_catalog import ROOT,load
KEYS=['id','slug','name','category','description','images']
def display_model(p):return {k:p[k] for k in KEYS}
def fingerprint(p):
 model=display_model(p);assets=[]
 for i in model['images']:
  src=i['src'];assert src.startswith('/') and not src.startswith('//') and '..' not in src
  path=ROOT/src.lstrip('/');assert path.is_file()
  assets.append(hashlib.sha256(path.read_bytes()).hexdigest())
 return hashlib.sha256(json.dumps({'display':model,'assets':assets},sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def approved():
 data=json.loads((ROOT/'_data/shop-products.json').read_text());load(data)
 policy=json.loads((ROOT/'_data/shop-public-enquiries.json').read_text());assert policy['scope']=='public-enquiry-display-only' and policy.get('ownerApproval') and policy.get('date')
 entries=policy['products'];assert len({e['id'] for e in entries})==len(entries)
 by_id={p['id']:p for p in data['products']};out=[]
 for e in entries:
  assert e['id'] in by_id,'Remove obsolete enquiry approval before withdrawing a record'
  p=by_id[e['id']]
  if p['publicationStatus'] in ['published','archived']:continue
  assert p['publicationStatus']=='draft' and fingerprint(p)==e['displayFingerprint'],'Unreviewed display change requires owner approval'
  out.append(display_model(p))
 return out

def design_references(designs=None,records=None):
 """Project explicitly approved tailoring enquiries, never merchandise.

 The authoritative design record supplies both approval and content. Loading
 the ordinary design catalogue first enforces image rights, publication and
 classification; a raw upload or an old Shop draft is not sufficient. This
 projection deliberately has no SKU, stock, price, variation or purchase data.
 """
 from build_collections import load as collection_load,design_route
 from clothing_categories import active
 from suit_references import assignment
 from project_catalog import projects as completed_projects
 if designs is None:designs=collection_load()[0]
 if records is None:records=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']
 by_id={record['id']:record for record in records}
 delivery=json.loads((ROOT/'_data/image-delivery.json').read_text())
 category_rows=active(designs)
 project_routes=None
 from media_sorting import newest_first
 out=[]
 for design in newest_first(designs,evidence=by_id):
  record=by_id.get(design['id'],{})
  permission=record.get('shopEnquiry',{})
  assert isinstance(permission,dict),'Explicit Shop enquiry permission object required'
  if permission.get('enabled') is not True:continue
  approval=permission.get('approval',{})
  assert isinstance(approval,dict) and approval.get('approved') is True,'Shop reference enquiry approval required'
  assert isinstance(approval.get('source'),str) and approval['source'].strip(),'Shop reference approval source required'
  approval_day=approval.get('date')
  assert isinstance(approval_day,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',approval_day),'Dated Shop reference approval required'
  try:date.fromisoformat(approval_day)
  except ValueError:raise AssertionError('Valid Shop reference approval date required') from None
  assert permission.get('availability')=='Available on Backorder','Tailoring references are quotation-only backorders'
  assert record.get('published') is True and record.get('rightsStatus')=='approved','Shop reference publication/rights required'
  assert record.get('provenance') in ('design_inspiration','made_by_mr_sewing'),'Unclassified photographs are not Shop references'
  assert not record.get('publicationBlockers'),'Blocked reference cannot be a Shop enquiry'
  category=assignment(design['id'])
  assert category and category['gender']==design['gender'],'Reviewed category placement required'
  matches=[row for row in category_rows if (row['filterField']=='gender' and row['filterValue']==category['gender']) or (row['filterField']=='garment' and row['filterValue'].casefold()==design['garmentType'].casefold())]
  assert len(matches)==1,'One authoritative clothing category required for Shop projection'
  # Normalize typographic apostrophes to the established Shop category spelling,
  # retaining its existing category route and avoiding duplicate category lists.
  name=matches[0]['name'].replace('’',"'")
  images=[]
  for image in record['images']:
   projected={key:image[key] for key in ('src','alt','width','height','position','fit') if key in image}
   # Reuse the same approved source-to-derivative relationship as collections
   # and project pages. Angles stay attached to their one design; generating a
   # smaller delivery copy never creates a new publication or stock record.
   original=image.get('originalPath',image['src'].lstrip('/'))
   variants={}
   for variant in delivery.get(original,{}).get('variants',[]):
    src=variant.get('src','');width=variant.get('width')
    if not src.endswith('.webp'):continue
    assert type(width) is int and 0<width<=image['width'],'Invalid Shop responsive width'
    path=(ROOT/src.lstrip('/')).resolve()
    assert not src.startswith('//') and path.is_relative_to(ROOT) and path.is_file(),'Missing or unsafe Shop responsive image'
    variants.setdefault(width,{'src':'/'+src.lstrip('/'),'width':width})
   if variants:
    variants.setdefault(image['width'],{'src':image['src'],'width':image['width']})
    projected['responsiveSources']=[variants[width] for width in sorted(variants)]
   images.append(projected)
  projected={'id':design['id'],'slug':design['slug'],'name':design['name'],'category':name,'description':design['description'],'images':images,'referenceDesignId':design['id'],'designUrl':design_route(design),'availability':permission['availability'],'provenance':record['provenance']}
  if record.get('photographNote'):
   note=record['photographNote']
   assert isinstance(note,str) and len(note)<=2000 and not re.search(r'[\x00-\x1f\x7f]',note),'Invalid public photograph note'
   projected['photographNote']=note
  if record['provenance']=='made_by_mr_sewing':
   if project_routes is None:
    project_routes={project['sourceDesignId']:'/our-work/'+project['slug']+'/'
                    for project in completed_projects() if project.get('sourceDesignId')}
   if design['id'] in project_routes:
    projected['completedProjectUrl']=project_routes[design['id']]
  out.append(projected)
 return out
