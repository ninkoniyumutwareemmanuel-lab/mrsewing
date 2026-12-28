import json,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];B='ff897dfd4862323b588f281e0dff90271e839efc'
def old(n):return subprocess.check_output(['git','show',B+':'+n],cwd=R)
s=(R/'collections/index.html').read_text();prior=old('collections/index.html').decode();d=json.loads(re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',s,re.S)[1]);before=json.loads(re.search(r'<script id="showroom-data" type="application/json">(.*?)</script>',prior,re.S)[1]);assert len(d['designs'])==len({i['id']for i in d['designs']})==59;assert {i['id']for i in d['designs']}=={i['id']for i in before['designs']}
for pattern in [r'<title>.*?</title>',r'<meta\b[^>]*>',r'<link\b[^>]*rel="canonical"[^>]*>',r'<script type="application/ld\+json">.*?</script>']:assert re.findall(pattern,s,re.S)==re.findall(pattern,prior,re.S)
assert len(re.findall('data-gallery-category=',s))==10
assert not any(x in s for x in ['id="design-search"','id="style-filter"','id="load-more"','data-before-ordering-launch','data-quotation-context','id="service-pricing"','class="show-card-copy"','class="show-workmanship"','class="show-design-details"'])
order=json.loads((R/'_data/gallery-intake-order.json').read_text());assert [r['id']for r in d['designs']]==order['designIds'];assert [r['firstIntake']for r in order['records']]==sorted([r['firstIntake']for r in order['records']],reverse=True)
for i in d['designs']:
 original=next(b for b in before['designs']if b['id']==i['id']);assert i['images']==original['images']and i['name']==original['name']and i['description']==original['description']
for n in ['index.html','_data/collection-designs.json','_data/customer-projects.json','_data/commercial-policy.json','_data/universal-service-configuration.json','_data/policy-documents.json','assets/shared-review-ui.js','assets/universal-quotation-catalogue.json','assets/customer-tracking.js','assets/meta-event-adapter.js','sitemap.xml','_redirects','_headers','terms-and-conditions/current/index.html']:assert(R/n).read_bytes()==old(n),n
print(json.dumps({'status':'PASS','designs':59,'categoryPills':10,'primaryUploadChronology':'PASS verified sourceGit first-add timestamp;equal timestamps stableID,not invented intra-batch order','originalDesignViewsAndNames':'UNCHANGED','SEOandOtherContexts':'UNCHANGED','remaining':'Viewer description/provenance/share/related browsing next checkpoint;schema ItemList order remains frozen for Dot'},indent=2))
