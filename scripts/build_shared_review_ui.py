"""Bounded shared UI projection: content and metadata are not rebuilt."""
from pathlib import Path
import argparse
from shared_review_ui import ROOT,decorate,outputs

def pages():
 from site_seo import route_for
 for p in sorted(ROOT.rglob('*.html')):
  if any(x in p.relative_to(ROOT).parts for x in {'.git','node_modules','customer-content-reference','docs','_templates','functions','tests','assets'}):continue
  text=p.read_text()
  if '<html'in text and ('rel="canonical"'in text):yield p,text

def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');args=a.parse_args();out={p:decorate(s,p)for p,s in pages()}
 out.update(outputs());out[ROOT/'assets/service-experience.js']=(ROOT/'_templates/service-experience.js').read_text()
 out[ROOT/'assets/enquiry-measurement.js']=(ROOT/'_templates/enquiry-measurement.js').read_text()
 out[ROOT/'assets/curtains.js']=(ROOT/'_templates/enquiry-submission-guard.js').read_text()+'\n'+(ROOT/'_templates/curtains.js').read_text()
 import json
 meta=json.loads((ROOT/'_data/meta-pixel.json').read_text())
 out[ROOT/'assets/meta-event-adapter.js']=(ROOT/'_templates/meta-event-adapter.js').read_text().replace('/*meta-event-config*/null',json.dumps({k:meta[k]for k in ['productionEnabled','pixelId']},separators=(',',':')))
 tracking=json.loads((ROOT/'_data/advertising-measurement.json').read_text())
 public={k:tracking[k]for k in ['externalEventsEnabled','attribution','contact','publicReferrerPaths']}
 import tracking_reporting
 public['publicReferrerPaths']=tracking_reporting.public_referrer_paths(tracking['publicReferrerPaths'])
 public['gtm']={k:tracking['gtm'][k]for k in ['containerId','productionEnabled']}
 public['googleAds']={'enabled':tracking['googleAds']['enabled']}
 public['conversions']=[{k:c[k]for k in ['event','enabled']}for c in tracking['conversions']]
 public['reporting']=tracking_reporting.reporting_config()
 out[ROOT/'assets/customer-tracking.js']=(ROOT/'_templates/customer-tracking.js').read_text().replace('/*customer-tracking-config*/null',json.dumps(public,separators=(',',':')))
 for p,s in out.items():
  if args.check:assert p.exists()and p.read_text()==s,'Stale shared projection: '+str(p.relative_to(ROOT))
  elif not p.exists()or p.read_text()!=s:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
 print('PASS shared projection',len(out),'outputs')
if __name__=='__main__':main()
