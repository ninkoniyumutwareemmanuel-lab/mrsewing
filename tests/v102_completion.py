"""Focused new source-category/guarded-draft requirements,not historical full QA."""
from pathlib import Path
import json,sys,re,subprocess
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from universal_quotation import catalogue
from private_v102_completion import draft_html,rebase,ensure_bubu_navigation,BUBU
m=catalogue();c=next(c for c in m['categories']if c['route']==BUBU);assert c['designIds']==['MS-225'];d=next(d for d in m['designs']if d['id']=='MS-225');assert c['id']in d['categoryIds']and not d.get('pricing')
s=(R/BUBU.strip('/')/'index.html').read_text()
for fact in ['Agbada','senator','motif','Rwanda','Kigali','maker','tailor']:assert fact.lower()in s.lower()
assert 'noindex'not in re.search(r'<meta[^>]*name="robots"[^>]*>',s)[0];assert 'MS-225'in s
# Copied shells must not send contents/skip links to their previous page.
assert '<base href="/review/new/">'in rebase('<base href="/about/"><a class="skip-link" href="/about/#main-content">Skip</a>','/review/new/')
assert 'srcset="/assets/logo.webp 96w"'in rebase('<img srcset="assets/logo.webp 96w">','/review/new/')
header='<header><li><a href="/clothing/african-menswear/" aria-current="page">African &amp; Nigerian-Style Menswear</a></li></header>'
assert ensure_bubu_navigation(header).count(BUBU)==1
for n in ['_data/commercial-policy.json','terms-and-conditions/current/index.html']:
 assert(R/n).read_bytes()==subprocess.check_output(['git','show','faae1780:'+n],cwd=R)
print('PASS new Bubu exact reference/variants/intent,source indexing,draft rebase and accessible menu;prices/effectiveTerms unchanged')
