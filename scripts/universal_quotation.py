"""Shared Phase Two quotation projections from existing approved authorities.

The new configuration owns presentation and explicit Phase Two rules; it does
not duplicate design publication, fabric descriptions, stock or legal approval.
"""
from pathlib import Path
from urllib.parse import unquote
import json,re,math
ROOT=Path(__file__).resolve().parents[1]

def configuration():
    data=json.loads((ROOT/'_data/universal-service-configuration.json').read_text())
    assert data['schemaVersion']==1 and data['publication']=='protected-staging-review'
    from commercial_policy import model,discounts
    current=model();data['onsite']['rates']=current['onsiteBaseFees']
    data['rules']['commercialGuidance']={'discountNotice':discounts(),'confirmationRequired':True,'startingPricesAreFinal':False,'expressPercent':current['timing']['expressPercent'],'combinedCleaningPercent':current['combinedCleaningPercent']}
    assert len(data['onsite']['activities'])==7
    assert len(data['onsite']['rates']['kigali'])==len(data['onsite']['rates']['outside'])==6
    return data

def published_pricing_rules(config):
    """One public/client/server projection; held or unapproved rates stay private.

    The independently approved On-site base table is a separate authority.
    Detailed garment/service rows require both current publication permission
    and individual approval. Internal editor notes are never browser payloads.
    """
    from public_content import policy
    rules = dict(config['rules'])
    allowed = {'kind','designId','categoryId','fabricId','priority','patternId','colourId',
               'calculation','currency','unitPrice','approvalStatus','approvalReference',
               'quantityDiscountEligible','specialFabric','workCodes','careCodes'}
    rows = config['rules'].get('prices', []) if policy()['servicePricesVisible'] else []
    rules['prices'] = [{key: value for key, value in row.items() if key in allowed}
                       for row in rows if isinstance(row, dict)
                       and row.get('approvalStatus') == 'approved'
                       and isinstance(row.get('approvalReference'), str)
                       and row['approvalReference'].strip() and len(row['approvalReference']) <= 200
                       and not re.search(r'[\x00-\x1f\x7f]', row['approvalReference'])
                       and type(row.get('unitPrice')) is int and row['unitPrice'] > 0
                       and row.get('currency', 'RWF') == 'RWF'
                       and row.get('kind') in {'garment','alterations','garment-care'}]
    return rules

def verified_design_aliases(designs, portfolios):
    """Group only published photographs verified as one approved work project.

    Legacy photo-specific records/routes remain in their original authorities.
    A project's existing primary design is the quotation identity; every image
    in an alias must already belong to that same permission-checked project.
    Names, matching colours or similar garments are never association evidence.
    """
    pool={d['id']:d for d in designs};aliases={};evidence={}
    from build_collections import design_route
    for project_id,project in portfolios.items():
        canonical=project['designRef']
        if canonical not in pool:raise ValueError('An approved project needs its published canonical design')
        images={unquote(i['src']) for i in project['images']}
        for design in designs:
            photos={unquote(i['src']) for i in design['images']}
            if design['id']==canonical or not photos or not photos <= images:continue
            previous=aliases.get(design['id'])
            if previous and previous!=canonical:raise ValueError('Conflicting verified design-project identity')
            aliases[design['id']]=canonical
            evidence[design['id']]={'canonicalDesignId':canonical,'projectId':project_id,'projectRoute':project['route'],'legacyRoute':design_route(design),'primaryImage':design['images'][0]['src']}
    if set(aliases)&set(aliases.values()):raise ValueError('Verified design aliases must resolve directly to a canonical design')
    return aliases,evidence

def published_design_media(designs, portfolios):
    """The shared permission-checked photograph sequence for each design.

    Quotation and public measurement must use the same verified angle count;
    legacy photo-specific references remain aliases, not additional garments.
    """
    aliases,evidence=verified_design_aliases(designs,portfolios)
    published_photos={unquote(image['src']):image for design in designs for image in design['images']}
    media={}
    for design in designs:
        if design['id'] in aliases:continue
        images=[{key:image[key] for key in ('src','thumb','srcset','avif','alt','width','height','position','fit') if key in image} for image in design['images']]
        known={unquote(image['src']) for image in images}
        for project in portfolios.values():
            if project['designRef']!=design['id']:continue
            for photo in project['images']:
                if unquote(photo['src']) not in known:
                    original=published_photos.get(unquote(photo['src']),photo)
                    images.append({key:original[key] for key in ('src','thumb','srcset','avif','alt','width','height','position','fit') if key in original})
                    known.add(unquote(photo['src']))
        media[design['id']]=images
    return media,aliases,evidence

def approved_metadata(record):
    """Optional structured metadata is usable only after an explicit review.

    File arrival, a descriptive filename, and image permission alone never grant
    garment placement, style, fabric eligibility or a commercial price.
    """
    data=record.get('catalogueMetadata', {})
    if not isinstance(data,dict) or data.get('approvalStatus')!='approved' or not isinstance(data.get('approvalReference'),str) or not data['approvalReference'].strip():return {}
    if record.get('publicationBlockers') or record.get('published') is not True:return {}
    return data


def approved_starting_price(record):
    from public_content import policy
    if not policy()['servicePricesVisible']:return None
    if record.get('published') is not True or record.get('publicationBlockers'):return None
    price=approved_metadata(record).get('startingPrice',record.get('approvedStartingPrice'))
    if not isinstance(price,dict) or price.get('approvalStatus')!='approved' or not isinstance(price.get('approvalReference'),str) or not price['approvalReference'].strip():return None
    amount=price.get('amount',price.get('startingPrice'))
    if isinstance(amount,bool) or not isinstance(amount,(int,float)) or not math.isfinite(amount) or amount<=0 or price.get('currency')!='RWF':return None
    return {'startingPrice':amount,'currency':'RWF','status':'approved-publication','authority':price['approvalReference'],'approvalStatus':'approved','approvalReference':price['approvalReference']}


def classify_categories(configuration, designs, source, suit_categories, aliases=None):
    """Project reviewed garment/audience/style relationships without page lists.

    Legacy suit-category placements remain an explicit approved authority.
    Future garments use catalogueMetadata with its own approval reference, or
    existing fully reviewed garment metadata. A multi-category relationship must
    be explicit; in particular an ordinary suit does not become a group uniform.
    The publication loader supplies the already permission-gated stable order.
    """
    aliases=aliases or {};canonical=lambda ident:aliases.get(ident,ident)
    canonical_ids=list(dict.fromkeys(canonical(d['id']) for d in designs))
    known={c['id']:c for c in configuration['categories']}
    garment_aliases={'suit':'suit','tuxedo':'suit','trouser':'trousers','trousers':'trousers','pants':'trousers','shirt':'shirt','blouse':'shirt','skirt':'skirt','outfit':'outfit','complete outfit':'outfit','jacket':'jacket','blazer':'jacket','uniform':'group','group':'group',**{name:name for name in ('dress','jumpsuit','kimono','traditional-garment','clergy-garment','academic-gown','african-outfit','print-outfit','childrens-occasionwear')}}
    placements={ident:set() for ident in canonical_ids};tags={ident:[] for ident in canonical_ids}
    for suit in suit_categories:
        for raw_id in suit['designIds']:
            ident=canonical(raw_id)
            if ident not in placements:raise ValueError('Unpublished legacy style association')
            placements[ident].update(c['id'] for c in known.values() if c['garment']=='suit' and c['gender']==suit['gender'])
            tag={'id':suit['id'],'name':suit['title']}
            if tag not in tags[ident]:tags[ident].append(tag)
    for design in designs:
        record=source[design['id']];ident=canonical(design['id']);metadata=approved_metadata(record)
        evidence=record.get('metadataEvidence',[])
        reviewed=bool(metadata) or (record.get('published') is True and record.get('metadataReviewStatus')=='approved' and isinstance(evidence,list) and bool(evidence) and all(isinstance(ref,str) and ref.strip() for ref in evidence) and not record.get('publicationBlockers'))
        if not reviewed:continue
        explicit=metadata.get('categoryIds',record.get('categoryIds',[]))
        if not isinstance(explicit,list):raise ValueError('Reviewed categoryIds must be a list')
        for category_id in explicit:
            if category_id not in known:raise ValueError('Reviewed categoryId must reference a registered category')
            placements[ident].add(category_id)
        audiences=metadata.get('audiences',[metadata.get('audience',design.get('gender'))])
        if isinstance(audiences,str):audiences=[audiences]
        garments=metadata.get('garmentTypes',[metadata.get('garmentType',design.get('garmentType'))])
        if isinstance(garments,str):garments=[garments]
        garments={garment_aliases.get(str(g).casefold().strip()) for g in garments}
        for category in known.values():
            if category.get('metadataAssociation')!='explicit-only' and category['garment'] in garments and (category['gender']=='all' or category['gender'] in audiences):placements[ident].add(category['id'])
        raw_tags=metadata.get('styleTags',record.get('styleTags',[]))
        if not raw_tags:
            labels={re.sub(r'[^a-z0-9]+','-',name.casefold()).strip('-'):name for c in known.values() for name in c.get('styleExamples',[])}
            raw_tags=[]
            for style in [*record.get('styles',[]),*record.get('occasions',[])]:
                legacy=next((tag for tag in tags[ident] if tag['id'].endswith('-'+style)),None)
                raw_tags.append(legacy or {'id':style,'name':labels.get(style,style.replace('-',' ').title())})
        for tag in raw_tags:
            if not isinstance(tag,dict) or not re.fullmatch(r'[a-z0-9-]+',str(tag.get('id',''))) or not str(tag.get('name','')).strip():raise ValueError('Reviewed style tags need a stable id and name')
            normalized={k:tag[k] for k in ('id','name','categoryIds') if k in tag}
            if normalized not in tags[ident]:tags[ident].append(normalized)
    result=[]
    for raw in configuration['categories']:
        ids=[ident for ident in canonical_ids if raw['id'] in placements[ident]]
        shared=[]
        if raw['garment']=='group':
            shared=[ident for ident in canonical_ids if ident not in ids]
            # Category membership is an allowed quotation context, checked by
            # both browser and server. sharedReferenceIds preserves the
            # distinction from an approved uniform garment/style placement.
            ids=list(canonical_ids)
        styles=[{'id':'all','name':'All Designs','status':'approved-publication','designIds':ids}]
        if raw['garment']=='suit':
            styles.extend({'id':suit['id'],'name':suit['title'],'status':'approved-publication','designIds':[ident for ident in ids if any(tag['id']==suit['id'] for tag in tags[ident])]} for suit in suit_categories if suit['gender']==raw['gender'])
        for ident in ids:
            if ident in shared:continue
            for tag in tags[ident]:
                if tag.get('categoryIds') and raw['id'] not in tag['categoryIds']:continue
                style=next((s for s in styles if s['id']==tag['id']),None)
                if style is None:
                    style={'id':tag['id'],'name':tag['name'],'status':'approved-publication','designIds':[]};styles.append(style)
                if ident not in style['designIds']:style['designIds'].append(ident)
        merged=[]; semantic={}
        for style in styles:
            key=re.sub(r'[^a-z0-9]+','',style['name'].casefold().replace('&','and'))
            if key in semantic:
                prior=semantic[key]
                prior['designIds']=list(dict.fromkeys(prior['designIds']+style['designIds']))
            else:semantic[key]=style;merged.append(style)
        styles=merged
        result.append({**{k:v for k,v in raw.items() if k!='styleExamples'},'designIds':ids,'styles':styles,'sharedReferenceIds':shared,**({'displayDesignIds':[i for i in canonical_ids if raw['id']in placements[i]and source[i].get('catalogueMetadata',{}).get('groupDisplayApproved')is True]}if raw['garment']=='group'else{}),'referenceStatus':'group-assessment; capability confirmation required' if raw['garment']=='group' else ('approved-publication' if ids else 'approved-garment-photographs-pending'),'styleExamples':[{'name':n,'status':'owner-evaluation; not a confirmed capability'} for n in raw.get('styleExamples',[])]})
    return result,tags


def catalogue():
    from build_collections import load,design_name,design_route,workmanship_label
    from suit_references import categories as suit_categories
    from fabric_collections import catalogue as fabric_catalogue, verified_projection
    from portfolio_requests import model as portfolio_model
    cfg=configuration();designs=load()[0];source={d['id']:d for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']};suits=suit_categories()
    portfolios=portfolio_model();media,aliases,alias_evidence=published_design_media(designs,portfolios)
    canonical=lambda ident:aliases.get(ident,ident)
    categories,style_tags=classify_categories(cfg,designs,source,suits,aliases)
    records=[]
    for d in designs:
        if d['id'] in aliases:continue
        record=source[d['id']];metadata=approved_metadata(record);images=media[d['id']]
        projects=[{'id':p,'route':v['route'],'name':v['name']} for p,v in portfolios.items() if v['designRef']==d['id']]
        family=[row for row in designs if canonical(row['id'])==d['id']]
        project_name=next((p['name'] for p in portfolios.values() if p['designRef']==d['id']),None) if len(family)>1 else None
        records.append({'galleryReference':record.get('galleryReference') is True,'id':d['id'],'name':project_name or design_name(d),'route':design_route(d),'categoryIds':[c['id'] for c in categories if d['id'] in c['designIds']],'styles':list(dict.fromkeys(style for row in family for style in row['styles'])),'description':d.get('description') or 'Discuss this made-to-order design reference and your requirements.','images':images,'gender':metadata.get('audience',d['gender']),'audiences':metadata.get('audiences',[metadata.get('audience',d['gender'])]),'garment':metadata.get('garmentType',d.get('garmentType','suit')),'garmentTypes':metadata.get('garmentTypes',[metadata.get('garmentType',d.get('garmentType','suit'))]),'provenance':d['provenance'],'workmanshipLabel':workmanship_label(d),'madeToOrder':True,'availability':'Made to order / subject to assessment','shopEligible':record.get('shopEnquiry',{}).get('enabled') is True,'quantityDiscountEligible':metadata.get('quantityDiscountEligible') is True,'fabricEligibility':metadata.get('fabricEligibility',{}),'metadataApprovalReference':metadata.get('approvalReference'),'styleTags':style_tags[d['id']],'pricing':approved_starting_price(record),'projects':projects})
    fc=fabric_catalogue();fabrics=[]
    for collection in fc['collections']:
        for style in collection['styles']:
            fabrics.append({'id':style['id'],'name':style['name'],'collectionId':collection['id'],'collectionName':collection['name'],'group':collection['group'],'legacyTier':None,'commercialTier':None,'appearance':'unverified','family':None,'composition':None,'construction':None,'description':style['name']+' is a reference in '+collection['name']+'. Confirm the actual material, appearance, suitability and availability with the team.','suitableCategories':[],'availability':'confirmation-required','selectable':True,'requestOnly':True,'pricing':None,'guideRoute':'/guides/fabrics/'+collection['id']+'/','colourIds':[],**verified_projection(style)})
    legacy=json.loads((ROOT/'_data/fabric-reference-catalogue.json').read_text())
    for row in legacy['fabrics']:
        fabrics.append({'id':row['id'],'name':row['name'],'collectionId':None,'collectionName':'Existing '+row['category']+' tailoring reference','group':None,'legacyTier':row['tier'],'commercialTier':None,'appearance':'unverified','family':None,'composition':None,'construction':None,'description':row['description']+' '+row['specificationNote'],'suitableCategories':[c['id'] for c in categories if c['gender']==row['category'] and c['garment']=='suit'],'availability':row['availability'],'selectable':True,'requestOnly':True,'pricing':None,'guideRoute':'/guides/fabrics/','colourIds':[],**verified_projection(row)})
    education=json.loads((ROOT/'_data/fabric-classifications.json').read_text());educational=[]
    for group in ('fibres','constructions','patterns'):
        for row in education.get(group,[]):educational.append({**row,'group':group,'selectable':False,'commercialEligibility':'unverified; educational example only'})
    from catalogue_review_fixtures import projection as review_projection
    review_fixtures=review_projection(categories,cfg.get('reviewFixtures',{}))
    from service_request_fields import GARMENTS
    services=[]
    for row in cfg['services']:
        services.append({**row,'garments':[{'id':k,'name':v} for k,v in GARMENTS.items()],'workOptions':cfg['alterationOptions'] if row['id']=='alterations' else [],'careOptions':cfg['careOptions'] if row['id'] in ('alterations','garment-care') else [],'careEvaluationOptions':cfg['careEvaluationOptions'] if row['id']=='garment-care' else []})
    business=json.loads((ROOT/'_data/business.json').read_text());api=json.loads((ROOT/'_data/public-api.json').read_text()) if (ROOT/'_data/public-api.json').exists() else {}
    from terms_reader import effective_consent_metadata
    return {'schemaVersion':1,'currency':cfg['currency'],'publication':cfg['publication'],'categories':categories,'designs':records,'reviewFixtures':review_fixtures,'designAliases':aliases,'designAliasEvidence':alias_evidence,'fabrics':fabrics,'colours':json.loads((ROOT/'_data/fabric-colours.json').read_text())['colours'],'patterns':fc['patterns'],'educationalFabrics':educational,'fabricSummaries':education['summaries'],'services':services,'onsite':cfg['onsite'],'rules':published_pricing_rules(cfg),'contacts':{'telephone':business['telephone'],'whatsappDigits':re.sub(r'\D','',business['telephone']),'email':business['email']},'api':{'endpoint':'/api/selected-design-request','backendOrigin':api['backendOrigin'],'productionOrigins':api['productionOrigins']},'terms':effective_consent_metadata(),'payment':{'enabled':False,'channels':[],'reason':'Verified payment account details, tax treatment, final quotation and applicable legal approval are required before payment instructions are available.'}}

def outputs():
    data=catalogue();encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'\n';engine=(ROOT/'scripts/edge/universal-quotation-engine.mjs').read_text()
    return {ROOT/'assets/universal-quotation-catalogue.json':encoded,ROOT/'assets/universal-quotation-engine.mjs':engine,ROOT/'functions/_lib/universal-quotation-data.js':'/* Generated from existing approved sources; do not edit independently. */\nexport const quotationCatalogue = '+encoded.rstrip()+';\n'}
