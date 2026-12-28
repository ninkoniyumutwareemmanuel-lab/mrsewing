#!/usr/bin/env python3
"""Source and optional rendered contracts for the complete staging SEO map."""
import argparse
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from site_seo import DOMAIN,INDEXABLE_ROUTES,finalize,social_metadata

class Page(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=True)
        self.meta=defaultdict(list);self.canonical=[];self.titles=[];self.h1=0
        self.capture=False;self.feed(source)
    def handle_starttag(self,tag,attributes):
        attrs=dict(attributes)
        if tag=='meta':self.meta[attrs.get('name') or attrs.get('property')].append(attrs.get('content',''))
        if tag=='link' and attrs.get('rel')=='canonical':self.canonical.append(attrs.get('href'))
        if tag=='title':self.capture=True
        if tag=='h1':self.h1+=1
    def handle_endtag(self,tag):
        if tag=='title':self.capture=False
    def handle_data(self,text):
        if self.capture:self.titles.append(text)

def path(route):return ROOT/'index.html' if route=='/' else ROOT/route.strip('/')/'index.html'
def schema(source):
    return [json.loads(x) for x in re.findall(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',source,re.I|re.S)]

def facts(source):
    return [n for block in schema(source) for n in (block.get('@graph',[block]) if isinstance(block,dict) else block)
            if isinstance(n,dict) and n.get('@type') in ['LocalBusiness','Organization','Service','FAQPage','Product','Offer']]

def run(rendered=False):
    metadata=json.loads((ROOT/'_data/public-page-seo.json').read_text())
    intent=json.loads((ROOT/'_data/seo-search-intent.json').read_text())
    keyword=json.loads((ROOT/'_data/seo-keyword-map.json').read_text())
    assert set(metadata)==INDEXABLE_ROUTES,'Metadata must cover production-eligible routes exactly'
    assert {p['route'] for p in intent['pages']}==INDEXABLE_ROUTES,'Intent coverage'
    assert {p['route'] for p in keyword}==INDEXABLE_ROUTES,'Legacy keyword-map parity'
    assert len({p['primaryTopic'].casefold() for p in intent['pages']})==len(intent['pages']),'One distinct primary intent per page'
    assert all(p['secondaryTopics'] and all(p['keywordCandidates'].get(k) for k in ['kigali','rwanda','global']) for p in intent['pages']),'Natural local/national/global candidates'
    suits=next(p for p in intent['pages'] if p['route']=='/suits/')
    assert set(['suit','suits','suit in Kigali','suits in Kigali','suit in Rwanda','suits in Rwanda'])<=set(suits['secondaryTopics'])
    assert all('starting prices' not in p['primaryTopic'].lower() for p in intent['pages'] if p['route'].startswith('/guides/fabrics/'))
    assert not any(r.startswith('/shop/') for r in INDEXABLE_ROUTES),'Shop release hold'
    assert not {'/terms-and-conditions/','/terms-and-conditions/current/','/our-process/','/made-to-measure/','/services/repair-and-care/'} & INDEXABLE_ROUTES
    titles={};descriptions={};count=0
    for route in sorted(INDEXABLE_ROUTES):
        original=path(route).read_text()
        source=original if rendered else finalize(original,path(route))
        page=Page(source);expected=metadata[route]
        assert page.titles==[expected['title']],('title',route,page.titles)
        assert page.meta['description']==[expected['description']],('description',route)
        assert page.canonical==[DOMAIN+route],('canonical',route,page.canonical)
        assert page.h1==1,('H1',route)
        assert page.meta['robots']==['index, follow'],('index eligibility',route)
        assert expected['title'] not in titles,('duplicate title',route,titles.get(expected['title']))
        assert expected['description'] not in descriptions,('duplicate description',route)
        titles[expected['title']]=route;descriptions[expected['description']]=route
        for key,value in [('og:title',expected['title']),('og:description',expected['description']),('og:url',DOMAIN+route),('twitter:title',expected['title']),('twitter:description',expected['description'])]:
            assert page.meta[key]==[value],('social field mismatch',route,key,page.meta[key])
        assert page.meta['og:image'] and page.meta['og:image:alt'] and page.meta['twitter:image:alt'],('social image accessibility',route)
        assert len(page.meta['og:image'])==1 and not page.meta['keywords'],('duplicate social image or obsolete keywords',route)
        assert 'data-staging-indexing' in source and 'noindex, nofollow' in source,('staging safeguard',route)
        assert facts(source)==facts(original),('business/service/FAQ facts changed by SEO',route)
        schema(source)
        # Final pages include later approved layout/gallery projections. Test
        # the SEO finalizer's actual idempotence f(f(x)) == f(x), rather than
        # requiring it to undo none of those intentionally separate layers.
        finalized=finalize(source,path(route))
        assert finalize(finalized,path(route))==finalized,('finalization is not idempotent',route)
        count+=1
    for route in ['/booking/','/measurement-submission/','/request/','/services/custom-tailoring/fabric/','/services/custom-tailoring/selected-designs/','/shop/','/terms-and-conditions/','/terms-and-conditions/current/','/made-to-measure/','/our-process/']:
        source=path(route).read_text()
        if not rendered:source=finalize(source,path(route))
        assert Page(source).meta['robots']==['noindex, follow'],('sensitive/held/thin route accidentally indexed',route)
    # Regression: an alias may deliberately canonicalize to a different route.
    # Apostrophes, ampersands and quotes must survive without duplicate fields.
    fixture='''<html><head><title>Women's &amp; Men's "Fit"</title><meta name="description" content="Compare cloth &amp; fit."><link href="https://mrsewingfashion.com/suits/" rel="canonical"><meta content="wrong" property="og:title"><meta property="og:title" content="duplicate"><meta property="og:url" content="wrong"><meta property="og:image" content="/hero-custom-tailoring.webp"></head><body><h1>Fit</h1><img src="/hero-custom-tailoring.webp" alt="Tailoring &amp; fitting reference"></body></html>'''
    result=social_metadata(fixture,'/legacy-suits/')
    parsed=Page(result)
    assert parsed.meta['og:title']==['Women\'s & Men\'s "Fit"']
    assert parsed.meta['og:url']==[DOMAIN+'/suits/'],'Alias social URL must follow its canonical target'
    assert parsed.meta['og:image:alt']==['Tailoring & fitting reference']
    assert social_metadata(result,'/legacy-suits/')==result
    held=finalize(fixture.replace('<body>','<body data-publication-hold>'),path('/suits/'))
    assert Page(held).meta['robots']==['noindex, follow'],'Publication hold overrides index eligibility'
    headers=(ROOT/'_headers').read_text()
    assert 'https://mrsewing-staging.pages.dev/*' in headers and 'X-Robots-Tag: noindex, nofollow, noarchive' in headers
    if rendered:
        sitemap={n.text for n in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')}
        assert sitemap=={DOMAIN+r for r in INDEXABLE_ROUTES},'Sitemap must contain precisely eligible canonical pages'
    return {'status':'PASS','routes':count,'mode':'rendered generated output' if rendered else 'in-memory finalization; generated files unchanged','externalIndexing':'NOT VERIFIED','checks':['unique metadata and canonicals','distinct local/national/global search intent','source-backed social accessibility','alias/escaping/idempotence','business facts preserved','transactional/Shop/Terms holds','staging noindex']}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--rendered',action='store_true');parser.add_argument('--report');args=parser.parse_args()
    report=run(args.rendered)
    if args.report:Path(args.report).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
