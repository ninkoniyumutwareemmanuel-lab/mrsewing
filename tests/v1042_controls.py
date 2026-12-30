"""Bounded owner desktop pair/source projection,not a policy change."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from v1042_corrections import decorate,LABEL
for name in ['index.html','uniforms-group-orders/index.html','services/wedding-tailoring/index.html']:
 p=R/name;s=p.read_text();assert decorate(s,p)==s
 if 'data-before-ordering-launch'in s:assert LABEL in s
s=(R/'uniforms-group-orders/index.html').read_text();assert s.count('data-v1042-uniform-sectors')==1
for term in ['school','corporate/workplace','choir','medical','security']:assert term in s
w=(R/'services/wedding-tailoring/index.html').read_text();assert w.count('data-v1042-wedding-contact')==1
css=(R/'_templates/shared-review-ui.css').read_text();assert 'vertical-rl'not in css;assert 'writing-mode:horizontal-tb'in css;assert 'width:92px!important'in css;assert 'height:56px'in css;assert '@media(min-width:1000px)'in css
for n in ['shared-review-ui.css','shared-review-ui.js']:assert(R/'_templates'/n).read_bytes()==(R/'assets'/n).read_bytes()
assert 'wide=w>=1000'in(R/'assets/shared-review-ui.js').read_text()
assert 'grid-template-columns:repeat(3,minmax(0,1fr))!important'in css
print('PASS matched desktop frame/two-line labels/one central projection/idempotence/uniform sectors/exact existing wedding destination/mobile3-column photo rule/generated controller parity')
