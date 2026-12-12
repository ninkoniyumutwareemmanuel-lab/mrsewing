"""Decorative glyph repair must not change policy clauses or destinations."""
from pathlib import Path
import re, subprocess, sys
from html.parser import HTMLParser
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from policy_page_icons import decorate_arrows
ROOT=Path(__file__).resolve().parents[1]
BASE='977f2297756d4600dcceb6ea64dd2e72c5762f4e'
fixture='<p>Policy wording ↗ stays verbatim.</p><a href="/contact/">Contact Mr Sewing ↗</a><a href="/refund-policy/#refund-request">Request a Review ↗</a>'
result=decorate_arrows(fixture)
assert '<p>Policy wording ↗ stays verbatim.</p>' in result
assert result.count('class="policy-link-arrow"')==2
assert result.count('aria-hidden="true"')==2 and result.count('focusable="false"')==2
assert decorate_arrows(result)==result
assert re.findall(r'href="([^"]+)"',result)==re.findall(r'href="([^"]+)"',fixture)
for route,count in [('privacy-policy',7),('refund-policy',5)]:
 path=route+'/index.html'
 before=subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT,text=True)
 current=(ROOT/path).read_text()
 for section in range(1,count+1):
  pattern=r'<section\b(?=[^>]*\bid="'+str(section)+r'")[^>]*>.*?</section>'
  old=re.search(pattern,before,re.S);new=re.search(pattern,current,re.S)
  assert old and new and old[0]==new[0],(route,section,'Approved clause markup must remain byte-identical')
 assert current.count('class="policy-link-arrow"')==2,route
 assert '>Contact Mr Sewing ↗</a>' not in current
 assert ('/contact/' in current)
print('PASS four font-independent policy CTA icons, same links, idempotence, and all12 approved policy sections byte-identical; no agreement or commercial change')
