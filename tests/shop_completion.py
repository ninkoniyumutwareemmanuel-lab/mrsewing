"""Shop final private review contracts; fixtures stay outside the website root."""
import copy,json,os,re,sys,tempfile
from html import escape
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from shop_catalog import load,ordered,route,category_route,categories
from public_enquiries import approved,design_references
from build_commerce import outputs,shop,draft_page

OUT=Path(os.environ.get('SHOP_REVIEW_ARTIFACTS',str(Path(tempfile.gettempdir())/'mrsewing-shop-completion')))
OUT.mkdir(parents=True,exist_ok=True)
enquiries=approved()
assert len(enquiries)==26 and load()==[]
references=design_references()
assert {'MS-174','MS-175','MS-176'} <= {p['id'] for p in references}
assert len({p['id'] for p in references})==len(references)
display=ordered(enquiries+references)
assert [p['id'] for p in display[:len(references)]]==[p['id'] for p in ordered(references)]
assert all(set(p)=={'id','slug','name','category','description','images'} for p in enquiries)
raw=json.loads((ROOT/'_data/shop-products.json').read_text())['products']
assert all(p['publicationStatus']=='draft' and p['priceRwf'] is None and p['stockQuantity'] is None and p['availability'] is None and not p['variations'] for p in raw)

# Ordering must use evidenced original publication, before categories/related slicing.
legacy=copy.deepcopy(enquiries[0]);legacy['id']='QA_LEGACY';legacy['slug']='qa-legacy'
older=copy.deepcopy(legacy);older.update(id='QA_OLD',slug='qa-old')
newer=copy.deepcopy(legacy);newer.update(id='QA_NEW',slug='qa-new')
tie=copy.deepcopy(legacy);tie.update(id='QA_A_TIE',slug='qa-a-tie')
fixture=[legacy,older,newer,tie]
evidence={p['id']:copy.deepcopy(p) for p in fixture}
evidence['QA_OLD'].update(published_at='2026-11-01T10:00:00Z',published_at_evidence='Synthetic fixture only')
for ident in ['QA_NEW','QA_A_TIE']:evidence[ident].update(published_at='2026-11-29T10:00:00Z',published_at_evidence='Synthetic fixture only')
expected=['QA_A_TIE','QA_NEW','QA_OLD','QA_LEGACY']
assert [p['id'] for p in ordered(fixture,evidence)]==expected
# A metadata edit and unsupported/date-only/unevidenced date cannot counterfeit publication.
evidence['QA_OLD'].update(updated_at='2030-01-01T00:00:00Z',description='Edited caption')
evidence['QA_LEGACY']['published_at']='2031-01-01T00:00:00Z'
assert [p['id'] for p in ordered(fixture,evidence)]==expected
assert ordered(enquiries)==enquiries  # explicit legacy fallback; current dates unknown

rendered=outputs()
pages={('/' if path==ROOT/'index.html' else '/'+str(path.relative_to(ROOT).parent)+'/'):source for path,source in rendered.items() if path.suffix=='.html' and path.is_relative_to(ROOT/'shop')}
listing=pages['/shop/']
assert listing.count('data-product-card')==len(display)
assert 'Our catalogue is being prepared' not in listing and 'Coming Soon' not in listing
assert 'Reference designs are not Shop stock' in listing
assert '<option value="newest">Newest first</option>' in listing
assert 'data-shop-reset' in listing and 'id="shopCount" role="status"' in listing
assert 'data-product-id' not in re.search(r'<script type="application/json" id="shopData">(.*?)</script>',listing,re.S)[1]
assert json.loads(re.search(r'<script type="application/json" id="shopData">(.*?)</script>',listing,re.S)[1])=={'products':[]}
assert not re.search(r'"@type"\s*:\s*"(?:Product|Offer)"',listing)
for p in enquiries:
 source=pages[route(p)]
 assert p['name'].replace('&','&amp;') in source
 assert 'data-shop-whatsapp-form' in source and 'data-enlarge' in source
 assert 'id="enquiryQuantity"' in source and 'max="999"' in source
 assert 'id="enquiryPreferences"' in source and 'id="enquiryPayment"' in source
 assert not re.search(r'id="productSelection"|data-commerce-form|Product ID:|candidateEvidence|missingInformation',source)
 assert not re.search(r'"@type"\s*:\s*"(?:Product|Offer)"',source)
 assert 'content="noindex, nofollow"' in source
 assert 'https://mrsewingfashion.com'+route(p) in source
 assert category_route(p['category']) in pages
 for image in p['images']:assert (ROOT/image['src'].lstrip('/')).is_file()
for category in categories(enquiries):
 source=pages[category_route(category)]
 assert 'aria-current="page">'+escape(category,quote=True)+'</a>' in source

# Sale behaviours are verified using explicitly synthetic, never deployed records.
base={'id':'QA_0','slug':'qa-only-0','name':'Synthetic QA 0','category':'QA only','description':'Private synthetic fixture; not merchandise.','publicationStatus':'published','approval':{'publicDisplay':True,'source':'Synthetic test only','date':'2026-11-29'},'images':[{'src':'/hero-custom-tailoring.webp','alt':'Synthetic QA test asset, not merchandise','width':1024,'height':1024,'rightsApproved':True,'approvalSource':'Synthetic test only'}],'availability':'Available in Stock','priceRwf':12345,'priceApproved':True,'stockQuantity':3,'variations':[{'id':'qa-a','size':'QA M','colour':'QA blue','stockQuantity':2},{'id':'qa-b','size':'QA L','colour':'QA blue','stockQuantity':1}],'specifications':{'Scope':'Synthetic only'},'careInstructions':'Synthetic only','orderingNotes':'Not merchandise','seoTitle':'Synthetic QA 0','seoDescription':'Private synthetic fixture only.','socialImage':'/hero-custom-tailoring.webp'}
fixtures=[]
for n,status in enumerate(['Available in Stock','Available on Backorder','Out of Stock']):
 p=copy.deepcopy(base);p.update(id='QA_'+str(n),slug='qa-only-'+str(n),name='Synthetic QA '+str(n),availability=status)
 if n:
  p['stockQuantity']=0;p['priceRwf']=None
  for v in p['variations']:v['stockQuantity']=0
 fixtures.append(p)
assert load({'schemaVersion':1,'products':fixtures})==fixtures
for changes in [{'priceApproved':False},{'stockQuantity':10},{'approval':{}},{'images':[]},{'availability':'Available on Orders'}]:
 invalid=copy.deepcopy(base);invalid.update(changes)
 try:load({'schemaVersion':1,'products':[invalid]})
 except AssertionError:pass
 else:raise AssertionError('Publication gate accepted '+repr(changes))
sale_pages={('/'+str(path.relative_to(ROOT).parent)+'/'):source for path,source in outputs(fixtures).items() if path.suffix=='.html' and path.is_relative_to(ROOT/'shop')}
# Verify the renderer, category view and related slice consume that same order.
ordering_records=[{**p,**{k:v for k,v in evidence[p['id']].items() if k in ['published_at','published_at_evidence','updated_at']}} for p in fixture]
order_pages={'/shop/':shop([],drafts=ordering_records),category_route(legacy['category']):shop([],legacy['category'],ordering_records)}
for source in order_pages.values():
 assert re.findall(r'<a class="product-card[^>]+href="([^"]+)"',source)==[route(next(p for p in ordering_records if p['id']==ident)) for ident in expected]
related_source=draft_page(legacy,ordering_records)
assert re.findall(r'<a class="product-card[^>]+href="([^"]+)"',related_source)==[route(next(p for p in ordering_records if p['id']==ident)) for ident in expected if ident!='QA_LEGACY']
# Exercise the real gallery renderer with several individually approved fixture views.
multiple=copy.deepcopy(enquiries[0]);multiple['images']+=copy.deepcopy(enquiries[1]['images'])
assert draft_page(multiple,enquiries).count('data-enlarge')==2
(OUT/'fixtures.json').write_text(json.dumps({'pages':pages,'salePages':sale_pages,'orderPages':order_pages,'enquiries':enquiries,'references':references,'sourceOrder':[route(p) for p in display]},ensure_ascii=False))
(OUT/'sale-fixtures.json').write_text(json.dumps(fixtures))
report={'status':'PASS','scope':'In-memory rendering and private synthetic fixtures only; no site generation or external request','approvedEnquiries':len(enquiries),'approvedReferenceEnquiries':len(references),'publishedSaleProducts':len(load()),'categories':categories(display),'checkedLegacyDetailPages':len(enquiries),'ordering':'Evidenced timestamp descending, stable ID tie-break, metadata edit stable; undated approved source-order fallback','publicationGates':True,'multiplePhotoEnlargement':True,'realOrdersOrMessages':False}
(OUT/'contracts.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
