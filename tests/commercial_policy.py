"""Targeted current commercial guide, source propagation and preservation checks."""
import sys,json,re,html,hashlib,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from commercial_policy import ROOT,model,row,guide_body,decorate,ordinary_table,texts
from build_shared_review_ui import pages
from shared_review_ui import MAIN,Sections
c=model();expected=[[115000,150000,185000],[45000,65000,85000],[60000,85000,110000],[50000,75000,100000],[150000,200000,250000],[200000,275000,350000],[200000,275000,350000],[250000,350000,450000]]
assert [[r['startingRwf'][str(q)]for q in c['qualityOrder']]for r in c['ordinary']]==expected
assert [r['startingRwf']for r in c['alterations']]==[35000,50000,35000,50000,35000,50000,35000,35000,75000,75000]
assert c['fabrics']['standard']==['cotton','polyester']and c['fabrics']['legacyTierMapping']is None
assert c['combinedCleaningPercent']==20 and 50000+50000*c['combinedCleaningPercent']//100==60000
assert c['timing']['services']['custom-tailoring']['standard']=='1–3 weeks' and c['timing']['services']['custom-tailoring']['express']=='2–5 days'
for service in ['alterations','garment-care']:
 assert c['timing']['services'][service]['standard']=='one week' and c['timing']['services'][service]['express']=='24–48 hours'
assert c['timing']['expressPercent']==35 and c['discounts']['completeSuits']['percent']==10 and c['discounts']['completeSuits']['minimum']==2
assert c['discounts']['returning']['percent']==5 and c['discounts']['stacking']is False and c['discounts']['automaticApplication']is False
assert c['referral']['suitRwf']==10000 and c['referral']['shirtRwf']==5000 and c['referral']['payoutDeadlineDays']is None
assert c['onsiteBaseFees']=={'kigali':[100000,110000,120000,130000,140000,150000],'outside':[150000,160000,170000,180000,190000,200000]}
base='90945056c8e5200a9c25713e2fb611f8b7afb14d';checks=[]
for p,s in pages():
 rel=str(p.relative_to(ROOT));old=subprocess.check_output(['git','show',base+':'+rel],cwd=ROOT,text=True)
 for pattern in [r'<link\b[^>]*rel="canonical"[^>]*>',r'<meta\b[^>]*name="robots"[^>]*>']:
  assert re.findall(pattern,s)==re.findall(pattern,old),(rel,'SEO route/indexing changed')
 if '/terms-and-conditions/'in str(p)or'/privacy-policy/'in str(p)or'/refund-policy/'in str(p):assert s==old,rel;continue
 # Original garment/project/guide photographs stay present, in order and unedited.
 imgs=lambda x:re.findall(r'<img\b[^>]*>',x)
 assert imgs(s)==imgs(old),(rel,'photo source/alt/loading changed')
 plain=html.unescape(re.sub('<[^>]*>',' ',re.sub(r'<script\b.*?</script>|<style\b.*?</style>','',s,flags=re.S)))
 assert not re.search(r'(?<!\d)(?:3%|2%|50%|6,000\s*RWF)|2–3 days',plain),(rel,'superseded public claim')
 checks.append(rel)
for route in MAIN:
 if route in {'/','/collections/'}:continue
 s=(ROOT/route.strip('/')/'index.html').read_text();assert s.count('data-commercial-guide=')==1,route
 config=json.loads(re.search(r'<script\b[^>]*data-service-experience-config[^>]*>(.*?)</script>',s,re.S)[1]);assert config['directTopic'] is True and len(config['topics'])==1
for route,ident in [('/clothing/mens-shirts/','shirt'),('/clothing/womens-shirts-blouses/','shirt'),('/clothing/mens-trousers/','trousers'),('/clothing/jackets-separates/','jacket')]:
 s=(ROOT/route.strip('/')/'index.html').read_text();guide=re.search(r'<section id="service-pricing".*?</section>',s,re.S)[0];assert 'data-commercial-row="'+ident+'"'in guide
 assert guide.count('data-commercial-row=')==1 and'100,000 RWF</td>'not in guide and'Within Kigali'not in s,route
for rel in ['terms-and-conditions/current/index.html','assets/policy-documents/terms-and-conditions/1.0.pdf','assets/policy-documents/terms-and-conditions/1.2.pdf','_data/policy-documents.json','_redirects','sitemap.xml','_headers']:
 assert(ROOT/rel).read_bytes()==subprocess.check_output(['git','show',base+':'+rel],cwd=ROOT),rel
from universal_quotation import catalogue
cat=catalogue();assert cat['rules']['quantityDiscounts']==[]and cat['rules']['prices']==[]and cat['onsite']['rates']==c['onsiteBaseFees']
# Temporarily edit one central value; real render functions update together. No page files are rewritten.
path=ROOT/'_data/commercial-policy.json';original=path.read_bytes()
from customer_information import expand
from service_pricing import pricing_model
source=(ROOT/'clothing/mens-shirts/index.html').read_text();care=(ROOT/'services/garment-care/index.html').read_text();curtain=(ROOT/'services/curtains/index.html').read_text()
def views():
 projected=decorate(source,ROOT/'clothing/mens-shirts/index.html')
 return {'guide':ordinary_table(['shirt']),'mainModel':json.dumps(pricing_model('custom-tailoring')),'shirtPage':projected,'beforeOrdering':''.join(Sections(projected).out),'faq':expand('{{policyAllGarmentPrices}}'),'care':decorate(care,ROOT/'services/garment-care/index.html'),'curtains':decorate(curtain,ROOT/'services/curtains/index.html')}
a=views()
try:
 changed=json.loads(original);next(r for r in changed['ordinary']if r['id']=='shirt')['startingRwf']['3']=50001;path.write_text(json.dumps(changed,ensure_ascii=False,indent=2)+'\n');b=views()
 for k in ['guide','mainModel','shirtPage','beforeOrdering','faq']:assert a[k]!=b[k]and'50,001'in b[k],k
 for k in ['care','curtains']:assert a[k]==b[k],k
finally:path.write_bytes(original)
assert path.read_bytes()==original and views()==a
print(json.dumps({'status':'PASS','ordinaryMatrix':expected,'alterationStartingPrices':'PASS10','ratioDiscountReferral':'PASS','sourceDocuments':len(checks),'frozenLegalMediaSEO':'PASS','centralUpdateRevert':'PASS50000→50001 in five consumers; Care/Curtains unchanged; exact original restored','calculationSafety':'No starting price treated as final; no speculative discount application','pdf':'HELD currentVersion null; effective HTML frozen, review PDFs unchanged'},indent=2))
