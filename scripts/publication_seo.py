"""Project approved photograph publications into the existing shared SEO maps.

This is not another catalogue or indexing authority. Existing permission-gated
loaders and site_seo.INDEXABLE_ROUTES decide eligibility. Curated entries retain
their exact values; only explicitly marked generated entries follow later
canonical catalogue/project edits.
"""
from copy import deepcopy
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
GENERATOR='approved-photograph-publication-v1'
FILES=('public-page-seo.json','seo-search-intent.json','seo-keyword-map.json')


def source_models():
    from build_collections import load,design_route
    from project_catalog import projects
    from site_seo import INDEXABLE_ROUTES,DOMAIN
    models={}
    for design in load()[0]:
        route=design_route(design)
        if route not in INDEXABLE_ROUTES:continue
        models[route]=entry(route,design['name'],'design',design['id'],len(design['images']),DOMAIN)
    for project in projects():
        route='/our-work/'+project['slug']+'/'
        if route not in INDEXABLE_ROUTES:continue
        models[route]=entry(route,project['title'],'project',project['slug'],len(project['images']),DOMAIN)
    return models


def entry(route,name,kind,ident,image_count,domain='https://mrsewingfashion.com'):
    """Use approved public identity only; no stock, prices or new capabilities."""
    assert kind in ('design','project') and name.strip() and image_count>0
    assert route.startswith('/collections/designs/' if kind=='design' else '/our-work/')
    assert route.endswith('/') and not route.startswith('//') and '?' not in route and '#' not in route
    marker={'generator':GENERATOR,'kind':kind,'id':ident}
    if kind=='project':
        title=name+' | Our Work | Mr Sewing Fashion'
        description=(name+': completed Mr Sewing tailoring in Kigali, Rwanda. View '
                     +str(image_count)+' approved project photographs and discuss a similar outfit.')
        primary=name.lower()+' completed tailoring project in Kigali'
        secondary=[name+' customer project','completed custom tailoring in Rwanda','finished garment project photographs']
        intent='completed tailoring project and customer photograph gallery'
        global_term=name+' completed tailoring project photographs'
    else:
        title=name+' | Mr Sewing Fashion'
        description=('Explore '+name+' for custom tailoring in Kigali, Rwanda. View its photographs and discuss fabrics, measurements and a quotation with Mr Sewing Fashion.')
        primary=name.lower()+' custom tailoring in Kigali'
        secondary=[name+' garment reference','custom-made clothing design in Kigali','fabric and fit quotation for '+name]
        intent='specific garment photograph and custom-tailoring quotation'
        global_term=name+' custom-tailoring photograph reference'
    candidates={'kigali':primary,'rwanda':name+(' completed tailoring project' if kind=='project' else ' custom tailoring')+' in Rwanda','global':global_term}
    basis='Owner-approved public garment/project identity and existing publication/permission gates. Editorial search candidates only; no search-volume, ranking, indexing or account-receipt verification.'
    return {
        'metadata':{'title':title,'description':description,'publicationSource':marker},
        'intent':{'route':route,'pageId':('project-' if kind=='project' else 'design-')+ident,
                  'primaryTopic':primary,'secondaryTopics':secondary,'keywordCandidates':candidates,
                  'searchIntent':intent,'canonical':domain+route,'basis':basis,'publicationSource':marker},
        'keyword':{'route':route,'intent':intent,**candidates,
                   'method':'Source-backed publication projection; editorial candidates, no current volume/ranking verified. Authoritative ownership: seo-search-intent.json.',
                   'publicationSource':marker}}


def managed(value):
    return isinstance(value,dict) and isinstance(value.get('publicationSource'),dict) and value['publicationSource'].get('generator')==GENERATOR


def projected(metadata,intent,keyword,models):
    """Return deterministic maps while preserving every unrelated curated row."""
    metadata=deepcopy(metadata);intent=deepcopy(intent);keyword=deepcopy(keyword)
    assert isinstance(metadata,dict) and isinstance(intent.get('pages'),list) and isinstance(keyword,list)
    assert len({row['route'] for row in intent['pages']})==len(intent['pages'])
    assert len({row['route'] for row in keyword})==len(keyword)
    # Withdraw only source-owned generated entries. The existing publication
    # builders separately require review of obsolete physical routes.
    metadata={route:row for route,row in metadata.items() if not managed(row) or route in models}
    intent['pages']=[row for row in intent['pages'] if not managed(row) or row['route'] in models]
    keyword=[row for row in keyword if not managed(row) or row['route'] in models]
    intents={row['route']:i for i,row in enumerate(intent['pages'])}
    keywords={row['route']:i for i,row in enumerate(keyword)}
    for route,model in sorted(models.items()):
        assert not route.startswith('/shop/'),'Shop publication and indexing remain separately held'
        if route not in metadata or managed(metadata[route]):metadata[route]=deepcopy(model['metadata'])
        if route not in intents:
            intents[route]=len(intent['pages']);intent['pages'].append(deepcopy(model['intent']))
        elif managed(intent['pages'][intents[route]]):intent['pages'][intents[route]]=deepcopy(model['intent'])
        if route not in keywords:
            keywords[route]=len(keyword);keyword.append(deepcopy(model['keyword']))
        elif managed(keyword[keywords[route]]):keyword[keywords[route]]=deepcopy(model['keyword'])
    return metadata,intent,keyword


def synchronize(check=False):
    paths=[ROOT/'_data'/name for name in FILES]
    original=[json.loads(path.read_text()) for path in paths]
    result=projected(*original,source_models())
    changed=[]
    for path,before,after in zip(paths,original,result):
        if before==after:continue
        changed.append(path.name)
        if check:raise SystemExit('Stale approved-publication SEO projection: '+path.name)
        path.write_text(json.dumps(after,ensure_ascii=False,indent=2)+'\n')
    return changed


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    changed=synchronize(check=args.check)
    print('PASS: approved photograph publication SEO maps '+('synchronized.' if args.check else 'prepared; changed '+str(len(changed))+' maps.'))
