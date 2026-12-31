"""Home-only source/context and repeatable projection;no new media approval."""
from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from homepage_daily import decorate,presentation
s=(R/'index.html').read_text();assert decorate(s)==s
p,a=presentation(s);assert p['scope']=='homepage';assert all(not k.startswith('private-')for k in p['groups'])
assert all(g['dateBasis']in {'verified-publication','approved-source-intake','unknown'}for g in p['groups'].values())
assert all(g['priorityAt'] is None for g in p['groups'].values()if g['dateBasis']=='unknown')
assert list(p['photos'])==sorted(p['photos'])
categories=json.loads((R/'_data/universal-service-configuration.json').read_text())['categories']
from html.parser import HTMLParser
class Links(HTMLParser):
 def __init__(self):super().__init__();self.values=[]
 def handle_starttag(self,t,a):
  d=dict(a)
  if t=='a'and'data-home-clothing-category'in d:self.values.append((d['data-home-clothing-category'],d['href']))
l=Links();l.feed(s);assert l.values==[(c['id'],c['route'])for c in categories]
for row in a:
 assert row['poolGroups'] or row['fixedReason'];assert row['privateCandidatesEligible'] is False
for card in p['cards']:
 for pool in card['pools']:
  assert pool['groupId']in p['groups']
  assert all(key in p['photos']and key.startswith(pool['groupId']+':')for key in pool['photos'])
print('PASS repeatable Home-only projection,23category parity,source-backeddate basis,privatehold exclusion,photo/group indices and truthful fixed-image exceptions')
