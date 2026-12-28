"""Tiny owner-approved launcher/footer correction only; no historical suite."""
import sys,re,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_shared_review_ui import pages
from shared_review_ui import ROOT,MAIN,eligible,social_icon
from site_seo import route_for
base='21677a812bef4768e54c7372f8db3301b0e4a96a';rows=[];launchers=0
button=r'<button\b[^>]*data-before-ordering-launch[^>]*>.*?</button>'
foot=r'<footer\b[^>]*class="[^"]*service-minimal-footer[^>]*>.*?</footer>'
for p,s in pages():
 rel=str(p.relative_to(ROOT));old=subprocess.check_output(['git','show',base+':'+rel],cwd=ROOT,text=True);route=route_for(p)
 if not eligible(s,route):assert s==old,rel;continue
 b=re.findall(button,s,re.S);assert bool(b)==(route in MAIN),rel
 if b:assert len(b)==1 and re.search(r'>Before You Order</button>$',b[0]),rel;launchers+=1
 oldfooter=re.search(foot,old,re.S)[0];newfooter=re.search(foot,s,re.S)[0];expected=oldfooter
 for label in ['Facebook','Instagram','TikTok','YouTube']:expected=expected.replace('<span>'+label+'</span>',social_icon(label))
 expected=re.sub(r'(<a\b[^>]*href=")[^"]*("[^>]*aria-label="Facebook")',r'\g<1>https://www.facebook.com/mrsewingfashion/\2',expected)
 assert newfooter==expected,(rel,'footer changed outside requested icons/Facebook URL')
 assert re.sub(button,'LAUNCHER',re.sub(foot,'FOOTER',s,flags=re.S),flags=re.S)==re.sub(button,'LAUNCHER',re.sub(foot,'FOOTER',old,flags=re.S),flags=re.S),(rel,'unrelated content/config/control change')
 assert newfooter.count('<svg')==4 and newfooter.count('aria-hidden="true"')==4,rel
 rows.append({'path':rel,'route':route,'status':'PASS','launcher':bool(b)})
for n in ['assets/shared-review-ui.js','assets/customer-tracking.js','assets/enquiry-measurement.js','terms-and-conditions/current/index.html','_redirects','sitemap.xml']:
 assert (ROOT/n).read_bytes()==subprocess.check_output(['git','show',base+':'+n],cwd=ROOT),n
print(json.dumps({'status':'PASS','baseline':base,'documents':len(rows),'launcherDocuments':launchers,'eligibleLandingRoutes':len(MAIN),'scopeAndPanelContentUnchanged':True,'footerLinks':'Only Facebook changes to owner-specified canonical profile; other destinations unchanged','rows':rows},indent=2))
