#!/usr/bin/env python3
"""Validate the centralized design registry and build three V3 showrooms and eligible static garment pages."""
from site_seo import finalize
import argparse,csv,io,json,re
from html import escape
from pathlib import Path
from urllib.parse import quote, urlencode
import shared_components as shared
from build_homepage import reserve_image_space
from build_clean_urls import legacy_script
from homepage_resources import delivery,CSS as ICON_CSS
ROOT=Path(__file__).resolve().parents[1]
PAGES={'collections.html':('all','Design References'),'mensuits.html':('men',"Men's Suits"),'womensuits.html':('women',"Women's Suits")}
SIZES='(min-width: 1100px) 280px, (min-width: 600px) 30vw, calc((100vw - 52px) / 2)'

def validate_inventory_paths(root,known):
    """Keep website assets strict; local ignored tooling output is not website media."""
    for path in root.rglob('*'):
        parts=path.relative_to(root).parts
        if path.is_file() and '__pycache__' not in parts and parts[0] not in {'.git','artifacts','node_modules','.wrangler'} and path.suffix.lower() in ['.jpeg','.jpg','.png','.webp','.avif','.gif','.svg']:
            assert str(path.relative_to(root)) in known, 'Uninventoried asset: '+str(path)

def ordered_designs(designs):
    """Apply the same verified-date policy to whole and category galleries."""
    from media_sorting import newest_first
    evidence={r['id']:r for r in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']}
    ordered=newest_first(designs,evidence=evidence)
    # Genuine completed work leads the reference browser; dates sort within each group.
    return [d for d in ordered if d["provenance"]=="made_by_mr_sewing"]+[d for d in ordered if d["provenance"]!="made_by_mr_sewing"]

def load():
    content=json.loads((ROOT/'_data/collection-designs.json').read_text());registry=json.loads((ROOT/'_data/collection-id-registry.json').read_text())
    from project_catalog import projects
    approved_projects=projects()
    evidence={i['src']:p for p in approved_projects for i in p['images'] if i.get('permissionEvidenceRef') and i.get('projectAssociationEvidenceRef')}
    ids=set(); slugs=set(); originals=set();published=[]
    assert content["schemaVersion"]==1
    optim=json.loads((ROOT/'_data/image-delivery.json').read_text());avif=json.loads((ROOT/'_data/homepage-media.json').read_text())
    for record in content['designs']:
        ident=record['id'];assert re.fullmatch(r'MS-\d{3,}',ident) and ident not in ids,ident;ids.add(ident)
        assert record['slug'] not in slugs and re.fullmatch(r'[a-z0-9-]+',record['slug']);slugs.add(record['slug'])
        assert isinstance(record['name'],str) and record['name'].strip()
        for key in ['styles','occasions','colors']:
            assert isinstance(record[key],list) and all(isinstance(v,str) and v for v in record[key])
        assert record['gender'] in ['men','women','unclassified']
        assert record['provenance'] in ['made_by_mr_sewing','design_inspiration','unverified']
        assert record['rightsStatus'] in ['review_required','approved','restricted']
        assert isinstance(record['published'],bool) and record['images']
        assert not record['published'] or record['rightsStatus']=='approved' or (record['rightsStatus']=='review_required' and record['publicationBasis']=='existing_public_display' and record['sources']),ident
        assert registry[ident]==record['sourceAnchor'],ident
        if record['provenance']!='unverified':assert record.get('provenanceEvidence'),ident
        if record['styles'] or record['occasions'] or record['colors']:assert record['metadataEvidence'],ident
        if len(record['images'])>1:assert record.get('groupingEvidence'),'Multi-image grouping needs evidence'
        images=[]
        for image in record['images']:
            if record['published'] and 'publicationPermission' in image:
                permission=image['publicationPermission']
                assert permission.get('approved') is True and permission.get('evidenceRef'),'Unverified individual photograph cannot be published'
            path=ROOT/image['src'].lstrip('/');assert path.resolve().is_relative_to(ROOT) and path.is_file() and image['alt'] and image['width']>0 and image['height']>0,(ident,path)
            assert re.fullmatch(r'(?:center|top|bottom|left|right|\d{1,3}% \d{1,3}%)',image['position'])
            if '%' in image['position']:assert all(0<=int(v.rstrip('%'))<=100 for v in image['position'].split())
            if 'fit' in image:assert image['fit']=='contain', 'Only reviewed full-garment containment is supported'
            original=image['originalPath'];originals.add(original)
            variants=optim.get(original,{}).get('variants',[])
            fallback=[v for v in variants if v['src'].endswith('.webp') and v['width']<=960]
            # Original fallback remains available; browser selects smaller candidates.
            candidates=[{'src':'/'+v['src'],'width':v['width']} for v in fallback]
            candidates.append({'src':image['src'],'width':image['width']})
            avifs=[{'src':'/'+v['src'],'width':v['width']} for v in avif.get(original,{}).get('variants',[]) if v['width']<=960]
            for v in candidates+avifs:assert (ROOT/v['src'].lstrip('/')).is_file(),v
            images.append({**{k:image[k] for k in ['position','width','height']},'alt':({'r4.jpeg':'Person wearing a light jacket and matching trousers','r7.jpeg':'Person wearing a light jacket with navy trousers','h1.jpeg':'Person wearing an off-white suit','h2.jpeg':'Side view of a person in an off-white suit','h3.jpeg':'Person holding a diploma scroll'}.get(image['originalPath']) or ('Garment photograph shown for design inspiration' if image['alt'].lower().startswith('tailoring design') else re.sub(r'\s*[—·-]\s*MS-\d+\s*$','',image['alt']))),'src':quote(image['src'],safe='/'),'thumb':quote(candidates[0]['src'],safe='/'),'srcset':', '.join(quote(v['src'],safe='/')+' '+str(v['width'])+'w' for v in candidates),'avif':', '.join(quote(v['src'],safe='/')+' '+str(v['width'])+'w' for v in avifs)})
            images[-1].update({key:image[key] for key in ['viewLabel','catalogueNo','fit'] if key in image})
        # Existing-public display is not publication permission (owner 5 Nov §28).
        permitted=record['rightsStatus']=='approved' or all(i['src'] in evidence for i in record['images'])
        if record.get('family') and record['published']:
            permission=record.get('publicationPermission',{})
            assert record['rightsStatus']=='approved' and permission.get('approved') is True and permission.get('evidenceRef'), 'Family publication needs recorded permission'
            assert record.get('metadataReviewStatus')=='approved' and not record.get('publicationBlockers'), 'Family metadata/placement requires final review'
            from suit_references import categories as publication_categories
            legacy_placement = any(record['id'] in category['designIds'] for category in publication_categories())
            metadata = record.get('catalogueMetadata', {})
            known_categories = {c['id'] for c in json.loads((ROOT / '_data/universal-service-configuration.json').read_text())['categories']}
            reviewed_placement = metadata.get('approvalStatus') == 'approved' and bool(metadata.get('approvalReference')) and bool(metadata.get('categoryIds')) and set(metadata['categoryIds']) <= known_categories
            assert legacy_placement or reviewed_placement, 'Prepared family must have deliberate reviewed category placement'
        if record['published'] and permitted:
            item={k:record[k] for k in ['id','slug','name','gender','styles','occasions','colors','garmentType','description','provenance']}|{'images':images}
            item.update({key:record[key] for key in ['stockIllustration','projectRoute','family','catalogueNumbers','metadataReviewStatus','publicationBlockers','proposedCategoryId','categoryId','galleryReference'] if key in record})
            project=evidence.get(record['images'][0]['src'])
            if project:item.update(name=project['title'],description=project['context'],provenance='made_by_mr_sewing')
            # These two category assignments were explicitly owner-approved in the homepage brief.
            item['gender']={'/r7.jpeg':'men','/h2.jpeg':'women'}.get(record['images'][0]['src'],item['gender'])
            published.append(item)
    assert not ids.intersection(content['retiredIds'])
    assert set(registry)==ids|set(content['retiredIds']),'Registry entries must remain present or explicitly retired'
    assert content['nextId']>max(int(i.split('-')[1]) for i in registry)
    inventory=json.loads((ROOT/'_data/collection-image-inventory.json').read_text())
    source_records={r['id']:r for r in content['designs']}
    for row in inventory['images']:
        record=source_records.get(row['designId'])
        if record:
            row['provenance']=record['provenance'];row['rightsStatus']=record['rightsStatus']
            row['galleryLocation']=design_route(record) if record['published'] else None
            row['groupedWithOtherPhotographs']=len(record['images'])>1
        elif row['designId'] in content['retiredIds']:
            row['galleryLocation']=None;row['excludedReason']='Design retired; source asset retained.'
    known={r['originalImagePath'] for r in inventory['images']}
    validate_inventory_paths(ROOT,known)
    assert all((ROOT/r['originalImagePath']).is_file() for r in inventory['images'])
    # Preserve deterministic existing display order without coupling stable IDs to order.
    priorities={'m1.jpeg':0,'w-classicsuittwo1.jpeg':1,'r4.jpeg':2,'r7.jpeg':3,'h1.jpeg':4}
    path_by_id=registry
    published.sort(key=lambda d:(priorities.get(path_by_id[d['id']],10),d['id']))
    published=ordered_designs(published)
    return published,inventory

def picture(image,eager=False):
    attrs=f'width="{image["width"]}" height="{image["height"]}" alt="{escape(image["alt"],quote=True)}" decoding="async" loading="'+('eager" fetchpriority="high"' if eager else 'lazy"')
    fit=';object-fit:contain;background:#000' if image.get('fit')=='contain' else ''
    src=f'<img data-image-src="{image["src"]}" src="{image["thumb"]}" srcset="{image["srcset"]}" sizes="{SIZES if not eager else "(min-width: 768px) 680px, 100vw"}" {attrs} style="object-position:{image["position"]}{fit}">'
    return ('<picture><source type="image/avif" srcset="'+image['avif']+'" sizes="'+(SIZES if not eager else '(min-width: 768px) 680px, 100vw')+'">'+src+'</picture>') if image['avif'] else src

def design_name(d):
    # Use the reviewed public garment name, never its technical reference number.
    # Older renderers discarded these names and produced many identical cards.
    name=re.sub(r'\s*[—·-]\s*MS-\d+\b','',d.get('name','')).strip()
    if name and name.casefold() not in {'tailoring design','men’s kaunda suit',"men's kaunda suit"}:
        view=d.get('images',[{}])[0].get('viewLabel')
        return name+(' — '+view if view and len(d['images'])==1 and d.get('provenance')=='made_by_mr_sewing' else '')
    from suit_references import model
    label=model()['references'].get(d['id'],{}).get('label','')
    label=re.sub(r'\s*[—·-]\s*MS-\d+\b','',label).strip()
    if label:return label
    # These terms come only from the reviewed V2 category metadata.
    style = ' & '.join(s.replace('-', ' ').title().replace('Double Breasted', 'Double-Breasted') for s in d['styles'])
    if d['gender'] == 'women':return (style+' Women’s Suit').strip()
    if d['gender'] == 'men':return (style+' Tailored Suit').strip()
    return 'Garment Design Inspiration'

def photo_description(design):
    text=design.get('description','')
    if design.get('stockIllustration') or design.get('workmanshipLabel')=='Stock Illustration':
        return re.split(r'(?<=\.)\s+',text,maxsplit=1)[0]
    return text

def workmanship_label(design):
    """Only the completion/permission-gated loader can supply the work mark."""
    from project_catalog import projects
    completed={image['src'] for project in projects() for image in project['images']}
    verified=(design.get('provenance')=='made_by_mr_sewing'
              and bool(design.get('images'))
              and all(image['src'] in completed for image in design['images']))
    return 'Made by Mr Sewing' if verified else 'Stock Illustration' if design.get('stockIllustration') else 'Design Inspiration'

def design_route(d):
    if d.get('projectRoute'):
        assert re.fullmatch(r'/our-work/[a-z0-9-]+/',d['projectRoute']),'Verified project route required'
        return d['projectRoute']
    return '/collections/designs/'+d['slug']+'/'

def design_description(d):
    return d['description'] or 'A starting point for your personal tailoring consultation. Share the photograph with us to discuss your preferences and what is possible.'

def card(design,eager=False,priority=False):
    photo=picture(design["images"][0])
    if eager:photo=photo.replace('loading="lazy"','loading="eager"')
    if priority:photo=photo.replace('loading="eager"','loading="eager" fetchpriority="high"',1)
    request='<a class="show-design-details" href="'+design_route(design)+'">Design details</a>' if design.get('galleryReference') else '<button type="button" class="home-button" data-quotation-design="'+design['id']+'">Request This Design</button>'
    return f'<article class="show-card" data-id="{design["id"]}"><a class="design-preview view-details-btn" data-quotation-view="{design["id"]}" href="{design_route(design)}">{photo}<span class="show-card-copy">{escape(design_name(design))}</span><span class="show-workmanship">{workmanship_label(design)}</span></a><p class="show-quotation-status">Made to order · quotation required</p>{request}</article>'

def chrome(route):
    header=delivery(re.sub(r'<img\b[^>]*>',reserve_image_space,shared.header(route)),'header')
    return header,delivery(shared.footer(),'footer')

def fill(template,values):
    source=(ROOT/'_templates'/template).read_text()
    for key,value in values.items():source=source.replace('{{'+key+'}}',value)
    assert not re.search(r'{{\w+}}',source),'Unexpanded showroom placeholder'
    return '<!-- Generated by scripts/build_collections.py; edit collection templates. -->\n'+source

def public_data(d):
    from suit_references import assignment,category_label
    c=assignment(d['id'])
    return dict(d,name=design_name(d),workmanship=workmanship_label(d),url=design_route(d),**({'gender':c['gender'],'suitCategory':c['id'],'suitCategoryLabel':category_label(c),'categoryUrl':c['route']} if c else {}))

def json_script(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')

def gallery_preloads(designs):
    """Discover one matching first photograph before the large gallery body.

    Hints derive from the same ordered registry, including filtered gender
    entry points. Advanced/search/legacy-design contexts retain normal image
    discovery instead of preloading a potentially unrelated photograph.
    """
    hints={}
    prepared=[public_data(d) for d in designs]
    for gender in ('all','men','women'):
        first=next((d for d in prepared if gender=='all' or d['gender']==gender),None)
        if first is None:continue
        image=first['images'][0]
        hints[gender]={'imagesrcset':image['avif'] or image['srcset'],'imagesizes':SIZES,
                       **({'type':'image/avif'} if image['avif'] else {})}
    return ('<script data-gallery-priority>(()=>{const p=new URL(location.href).searchParams;'
            'if(["q","style","occasion","garment","design"].some(k=>p.get(k))||/^#design-/.test(location.hash))return;'
            'const hints='+json_script(hints)+';const key=p.get("gender");const hint=Object.hasOwn(hints,key)?hints[key]:hints.all;if(!hint)return;'
            'const link=document.createElement("link");link.rel="preload";link.as="image";link.setAttribute("fetchpriority","high");'
            'for(const[k,v]of Object.entries(hint))link.setAttribute(k,v);document.head.append(link);})();</script>')

def render(name,gender,title,designs):
    if gender in ['men','women']:
        from suit_references import landing
        return landing(gender,designs)
    seo=json.loads((ROOT/'_data/page-seo.json').read_text())[name];route='/'+name[:-5]+'/'
    selected=[d for d in designs if gender=='all' or d['gender']==gender]
    header,footer=chrome(route)
    options=lambda key:''.join('<option value="'+escape(v,quote=True)+'">'+escape(v.replace('-',' ').title())+'</option>' for v in sorted({v for d in selected for v in d[key]} | ({'graduation','wedding','civil-wedding'} if key=='occasions' else set())))
    from clothing_categories import nav as clothing_nav
    nav=clothing_nav(designs)
    # Every eligible design is a crawlable photograph/name card before JS runs.
    # The enhanced browser applies its existing filters and 12-card pagination.
    values={'header':header,'footer':footer,'title':escape(__import__('site_shell').destination('showroom')['label'] if gender=='all' else title),'page_title':escape(seo['title'],quote=True),'description':escape(seo['description'],quote=True),'route':route,'legacy_redirect':legacy_script(name),'styles':shared.component_css()+'\n'+ICON_CSS+'\n'+(ROOT/'_templates/collections.css').read_text(),'cards':''.join(card(d,i<4,i==0) for i,d in enumerate(selected)),'styles_options':options('styles'),'occasions_options':options('occasions'),'data':json_script({'designs':[public_data(d) for d in selected],'defaultGender':gender}),'fallback':''.join('<li><a href="'+design_route(d)+'">'+escape(design_name(d))+'</a></li>' for d in selected),'count':str(len(selected)),'collection_nav':nav}
    schema={'@context':'https://schema.org','@type':'CollectionPage','@id':'https://mrsewingfashion.com'+route+'#webpage','url':'https://mrsewingfashion.com'+route,'name':seo['title'],'description':seo['description'],'about':{'@id':'https://mrsewingfashion.com/#organization'},'mainEntity':{'@type':'ItemList','numberOfItems':len(selected),'itemListElement':[{'@type':'ListItem','position':i+1,'name':design_name(d),'url':'https://mrsewingfashion.com'+design_route(d)} for i,d in enumerate(selected)]}}
    values['schema']=json_script(schema)
    values['gallery_preloads']=gallery_preloads(selected)
    html=fill('collections.html',values)
    if gender!='all':
        html=re.sub(r'<nav class="show-collection-links".*?</nav>', '<p class="gallery-special"><a href="/services/custom-tailoring/special-order/?category='+gender+'&amp;order=special">Special Order — Send Your Own Design</a></p>',html,flags=re.S)
        html=re.sub(r'<details class="show-legacy">.*?</details>', '<p><a class="home-text-link" href="/services/custom-tailoring/">Back</a></p>',html,flags=re.S)
    return html

def recommendations(d,designs):
    from suit_references import assignment,categories
    current=assignment(d['id'])
    # Publication alone is not evidence of category or gender.
    if not current:return [],[]
    pool={other['id']:other for other in designs}
    # Existing R4 classification identifies these as two views of one garment.
    garment=lambda ident:'MS-005' if ident=='MS-006' else ident
    used={garment(d['id'])};photos={image['src'] for image in d['images']}
    def take(ident):
        other=pool.get(ident)
        if not other or garment(ident) in used:return None
        image_paths={image['src'] for image in other['images']}
        if photos.intersection(image_paths):return None
        used.add(garment(ident));photos.update(image_paths)
        return other
    similar=[]
    for ident in current['designIds']:
        other=take(ident)
        if other:similar.append(other)
        if len(similar)==4:break
    more=[]
    for category in categories():
        if category['gender']!=current['gender'] or category['id']==current['id']:continue
        # One approved representative per other category, in stable collection order.
        ordered=[category['coverDesignId'],*[i for i in category['designIds'] if i!=category['coverDesignId']]]
        for ident in ordered:
            if ident not in category['designIds']:continue
            other=take(ident)
            if other:more.append(other);break
        if len(more)==4:break
    return similar,more

def render_design(d,designs):
    # Keep historical photo-specific URLs while presenting every already
    # permission-checked angle on the canonical project's existing detail page.
    from portfolio_requests import model as portfolio_model
    from universal_quotation import published_design_media
    media,aliases,_=published_design_media(designs,portfolio_model())
    if d['id'] not in aliases:
        d={**d,'images':[{'thumb':photo['src'],'srcset':photo['src']+' '+str(photo['width'])+'w','avif':'','position':'center',**photo} for photo in media[d['id']]]}
    from suit_references import assignment,model as suit_model
    assigned=assignment(d['id'])
    if assigned:
        designs=[{**r,'gender':assignment(r['id'])['gender']} for r in designs if assignment(r['id']) and assignment(r['id'])['gender']==assigned['gender']]
        d={**d,'gender':assigned['gender']}
    route=design_route(d);header,footer=chrome(route);name=design_name(d);similar,more=recommendations(d,designs)
    url='https://mrsewingfashion.com'+route
    msg='Hello Mr Sewing! I would like to discuss this design.\nDesign: '+name+'\nLink: '+url
    image=d['images'][0]
    # No unsupported Product/offers/ownership claims.
    schema={'@context':'https://schema.org','@type':'WebPage','name':name+' | Mr Sewing','url':url,'description':design_description(d),'primaryImageOfPage':{'@type':'ImageObject','contentUrl':'https://mrsewingfashion.com'+image['src']}}
    from selected_designs import image_url
    selection={'service':'custom-tailoring','order':'standard','design':d['id'],'photo':image_url(image['src']),'experience':'standard'}
    if assigned:selection.update(category=assigned['gender'],suitCategory=assigned['id'])
    def identified_picture(photo,index,eager=False):
        return picture(photo,eager).replace('<img ','<img data-public-design-id="'+escape(d['id'],quote=True)+'" data-public-photo-index="'+str(index)+'" ',1)
    thumbnails=''.join('<button type="button" data-photo="'+str(i)+'" aria-label="View photograph '+str(i+1)+'">'+identified_picture(photo,i)+'</button>' for i,photo in enumerate(d['images'])) if len(d['images'])>1 else ''
    if len(d['images'])>1:
        thumbnails+='<noscript><nav aria-label="Full garment photographs">'+''.join('<a class="home-text-link" href="'+escape(photo['src'],quote=True)+'">View photograph '+str(i+1)+'</a>' for i,photo in enumerate(d['images']))+'</nav></noscript>'
    values={'header':header,'footer':footer,'route':route,'name':escape(name),'meta_title':escape(name+' — Design | Mr Sewing Fashion',quote=True),'meta_description':escape('Explore '+name.lower()+' with Mr Sewing Fashion in Kigali. View the garment photographs and discuss your custom-tailoring preferences.',quote=True),'description':escape(photo_description(d) if d.get('stockIllustration') else design_description(d),quote=True),'workmanship':workmanship_label(d),'styles':shared.component_css()+'\n'+ICON_CSS+'\n'+(ROOT/'_templates/collections.css').read_text(),'photo':identified_picture(image,0,True),'image':image['src'],'image_alt':escape(image['alt'],quote=True),'whatsapp':escape('/services/custom-tailoring/fabric/?'+urlencode(selection),quote=True),'schema':json_script(schema),'data':json_script({'design':public_data(d)}),'similar':''.join(card(other) for other in similar) or '<p class="related-empty">'+('There are no other approved designs in this category yet.' if assigned else 'Explore the suit categories for more design inspiration.')+'</p>','more':''.join(card(other) for other in more) or '<p class="related-empty">Explore the suit categories for more design inspiration.</p>','thumbnails':thumbnails}
    html=fill('collection-design.html',values)
    from suit_references import assignment,category_label
    c=assignment(d['id'])
    if c:
        html=html.replace('</head>','<link rel="stylesheet" href="/assets/suit-references.css"></head>')
        html=html.replace('href="/services/custom-tailoring/">← Custom Tailoring &amp; Suits','href="'+c['route']+'">← Back')
        from customer_navigation import breadcrumb
        crumbs=[('Suits','/suits/'),("Men's Suits" if c['gender']=='men' else "Women's Suits",'/mensuits/' if c['gender']=='men' else '/womensuits/'),(c['title'],c['route']),(name,None)]
        trail=breadcrumb(crumbs)
        trail=trail.replace('href="'+c['route']+'"','class="design-back" href="'+c['route']+'"')
        html=re.sub(r'<a class="design-back"[^>]*>.*?</a>',lambda _:trail,html,count=1)
        html=html.replace('<p class="design-note">','<p class="design-reference-category">'+escape(category_label(c))+'</p><p class="design-note">',1)
        breadcrumb_schema={'@context':'https://schema.org','@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':i+1,'name':label,'item':'https://mrsewingfashion.com'+(href or route)} for i,(label,href) in enumerate(crumbs)]}
        html=html.replace('</head>','<script type="application/ld+json">'+json_script(breadcrumb_schema)+'</script></head>',1)
    from design_families import family_navigation
    html=html.replace('<section class="design-related"',family_navigation(d,designs,picture)+'<section class="design-related"',1)
    if d.get('galleryReference') and not d.get('stockIllustration'):
        html=html.replace('<p class="design-note">','<details class="photo-information"><summary>Photo information</summary><p>Design reference, not completed Mr Sewing work or a real-client record. Styling accessories and other garments shown are not included; confirm exact specifications and feasibility.</p></details><p class="design-note">',1)
    if d.get('stockIllustration'):
        credit=d['stockIllustration'];note='<details class="photo-information"><summary>Photo information &amp; credits</summary><p class="stock-photo-credit">Stock illustration, not completed Mr Sewing work. Photo: '+escape(credit['photographer'])+' · <a href="'+escape(credit['sourceURL'],quote=True)+'" rel="noopener">Source</a> · <a href="'+escape(credit['licenseURL'],quote=True)+'" rel="noopener">License</a>. No endorsement implied.</p><p>'+escape(d['description'])+'</p></details>'
        html=html.replace('<p class="design-note">',note+'<p class="design-note">',1)
    from announcement_bar import decorate as with_offer
    return with_offer(html)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    designs,inventory=load();outputs={ROOT/name:render(name,*config,designs) for name,config in PAGES.items()}
    from suit_references import outputs as suit_outputs
    outputs.update(suit_outputs(designs))
    outputs.update({ROOT/design_route(d).strip('/')/'index.html':render_design(d,designs) for d in designs})
    outputs[ROOT/'collections/designs/sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>https://mrsewingfashion.com'+design_route(d)+'</loc></url>\n' for d in designs)+'</urlset>\n'
    expected={ROOT/design_route(d).strip('/')/'index.html' for d in designs}
    # Retain legacy reference URLs without displaying unverified photographs.
    from customer_site import frame,intro,related
    for record in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']:
        if record['published'] and record['id'] not in {d['id'] for d in designs}:
            path=ROOT/'collections/designs'/record['slug']/'index.html'
            value=frame('/collections/designs/'+record['slug']+'/', 'Design Unavailable', 'Explore current garment designs or discuss your tailoring idea with Mr Sewing Fashion in Kigali.', intro('This Design Is Unavailable','Browse current designs or discuss your own tailoring idea with us.')+related()).replace('<main ', '<main data-publication-hold ',1)
            outputs[path]=value;expected.add(path)
    stale=set((ROOT/'collections/designs').glob('*/index.html'))-expected
    if stale:raise SystemExit('Review obsolete garment pages before publication: '+', '.join(str(p.relative_to(ROOT)) for p in sorted(stale)))
    outputs[ROOT/'assets/collections-navigation.js']='/* Generated from the approved shared menu controller. */\n'+shared.menu_script()+'\nfunction legacyOrderBookmark(){if(location.hash===\"#orderModal\")location.replace(\"/#orderModal\");}\naddEventListener(\"hashchange\",legacyOrderBookmark);legacyOrderBookmark();\n'
    out=io.StringIO();fields=['originalImagePath','sourceOriginal','designId','galleryLocation','groupedWithOtherPhotographs','provenance','rightsStatus','missing','excludedReason','legacyReferences'];writer=csv.DictWriter(out,fields,lineterminator="\n");writer.writeheader()
    for r in inventory['images']:writer.writerow({k: ('; '.join(r['legacyReferences']) if k=='legacyReferences' else r.get(k)) for k in fields})
    outputs[ROOT/'docs/collection-image-migration.csv']=out.getvalue()
    records=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']
    outputs[ROOT/'docs/collection-rights-review.md']='# Collection image rights review\n\nOwnerR61 explicitly authorises repository media for website use; this records owner-represented permission, not an independent third-party licence audit.\nThe effective loader still requires deliberate publication/category placement. Prepared R53 designs remain unpublished for that reason, not because the owner has not authorised the files.\nReference photographs are not evidence of stock or completed Mr Sewing work.\nVerified family views and variants retain their existing identities and source filenames.\n\n'+f'{len(designs)} existing-public designs; {len(records)} original garment records; {len(inventory["images"])} total image assets inventoried.\n\n| ID | Original | Showroom | Provenance | Rights |\n| --- | --- | --- | --- | --- |\n'+'\n'.join('| '+r['id']+' | `'+r['sourceAnchor']+'` | '+('existing public display preserved' if r['published'] else 'excluded pending review')+' | '+r['provenance']+' | '+r['rightsStatus']+' |' for r in records)+'\n'
    for path,output in outputs.items():
        if path.suffix=='.html':output=finalize(output,path)
        if args.check:
            if not path.exists() or path.read_text()!=output:raise SystemExit('Stale collection output: '+str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(output)
    print(f'PASS: {len(designs)} published designs validated; 3 showroom sources, static garment pages and migration/rights reports '+('synchronized.' if args.check else 'generated.'))
if __name__=='__main__':main()
