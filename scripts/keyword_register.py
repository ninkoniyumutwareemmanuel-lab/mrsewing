"""Generate the legacy flat keyword map from the authoritative intent register.

Edit seo-search-intent.json only. This compatibility projection never decides
indexing, changes metadata, invents terms or overrides curated search ownership.
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def project(intent, existing):
    pages=intent['pages'];old={r['route']:r for r in existing}
    assert len({r['route'] for r in pages})==len(pages),'Duplicate authoritative route'
    output=[]
    for row in pages:
        terms=row['keywordCandidates']
        assert row['secondaryTopics'] and all(terms.get(k) for k in ('kigali','rwanda','global')),'Incomplete approved intent'
        previous=old.get(row['route'],{})
        item={'route':row['route'],'intent':row['searchIntent'],**{k:terms[k] for k in ('kigali','rwanda','global')},
              'method':previous.get('method','Generated compatibility projection of seo-search-intent.json. Editorial candidates only; no measured search volume or ranking.')}
        if row.get('publicationSource'):item['publicationSource']=row['publicationSource']
        output.append(item)
    return output

def synchronize(check=False):
    source=json.loads((ROOT/'_data/seo-search-intent.json').read_text())
    path=ROOT/'_data/seo-keyword-map.json';old=json.loads(path.read_text());new=project(source,old)
    if old==new:return False
    if check:raise SystemExit('Legacy keyword map is stale: regenerate from seo-search-intent.json')
    path.write_text(json.dumps(new,ensure_ascii=False,indent=2)+'\n');return True

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();synchronize(a.check)
    print('PASS authoritative intent -> legacy keyword-map compatibility projection')
