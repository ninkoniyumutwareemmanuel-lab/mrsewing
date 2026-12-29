"""Idempotent V1.01 projection over maintained pages;no candidate-photo import."""
from pathlib import Path
import argparse
from v101_customer_review import decorate
ROOT=Path(__file__).resolve().parents[1]
ASSETS=['v101-customer-review.js','v101-customer-review.css','shared-review-ui.js','shared-review-ui.css','photo-browser.js','gallery-photo-grid.js','universal-quotation.js']
def outputs():
 out={ROOT/'assets'/name:(ROOT/'_templates'/name).read_text()for name in ASSETS}
 for suffix in ['*.html','*.htm']:
  for p in sorted(ROOT.rglob(suffix)):
   if p.relative_to(ROOT).parts[0]in['.git','.github','docs','artifacts','node_modules']:continue
   before=p.read_text();after=__import__('v103_corrections').decorate(decorate(before,p),p)
   if before!=after:out[p]=after
 return out
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');opt=a.parse_args();out=outputs();changed=[]
 for p,s in out.items():
  if not p.exists()or p.read_text()!=s:
   if opt.check:raise AssertionError('Stale V1.01 projection '+str(p.relative_to(ROOT)))
   p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s);changed.append(p.relative_to(ROOT).as_posix())
 print('PASS V1.01 shared projection;changed',len(changed))
if __name__=='__main__':main()
