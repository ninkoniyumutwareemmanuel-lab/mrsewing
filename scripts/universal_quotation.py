"""Shared Phase Two quotation projections from existing approved authorities.

The new configuration owns presentation and explicit Phase Two rules; it does
not duplicate design publication, fabric descriptions, stock or legal approval.
"""
from pathlib import Path
from urllib.parse import unquote
import json,re
ROOT=Path(__file__).resolve().parents[1]

def configuration():
    data=json.loads((ROOT/'_data/universal-service-configuration.json').read_text())
    assert data['schemaVersion']==1 and data['publication']=='protected-staging-review'
    assert len(data['onsite']['activities'])==7
    assert len(data['onsite']['rates']['kigali'])==len(data['onsite']['rates']['outside'])==6
    return data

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

def catalogue():
    from build_collections import load,design_name,design_route,workmanship_label
    from suit_references import categories as suit_categories
    from fabric_collections import catalogue as fabric_catalogue
    from portfolio_requests import model as portfolio_model
    cfg=configuration();designs=load()[0];source={d['id']:d for d in json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']};suits=suit_categories()
    portfolios=portfolio_model();aliases,alias_evidence=verified_design_aliases(designs,portfolios)
    canonical=lambda ident:aliases.get(ident,ident)
    categories=[]
    for raw in cfg['categories']:
        ids=list(dict.fromkeys(i for c in suits if raw['garment']=='suit' and c['gender']==raw['gender'] for i in c['designIds']))
        # Group quotations may assess the existing approved references. This is
        # a shared quotation relationship, not proof of uniform capability.
        if raw['garment']=='group':ids=[d['id'] for d in designs]
        if raw['garment']=='outfit':ids=[d['id'] for d in designs if d.get('garmentType','').casefold() in ('outfit','complete outfit')]
        if raw['garment']=='jacket':ids=[d['id'] for d in designs if d.get('garmentType','').casefold() in ('jacket','blazer')]
        ids=list(dict.fromkeys(canonical(ident) for ident in ids))
        styles=[{'id':'all','name':'All Designs','status':'approved-publication'}]
        if raw['garment']=='suit':
            styles.extend({'id':c['id'],'name':c['title'],'status':'approved-publication','designIds':list(dict.fromkeys(canonical(i) for i in c['designIds'] if canonical(i) in ids))} for c in suits if c['gender']==raw['gender'])
        categories.append({**{k:v for k,v in raw.items() if k!='styleExamples'},'designIds':ids,'styles':styles,'referenceStatus':'group-assessment; capability confirmation required' if raw['garment']=='group' else 'approved-publication','styleExamples':[{'name':n,'status':'owner-evaluation; not a confirmed capability'} for n in raw['styleExamples']]})
    records=[]
    for d in designs:
        if d['id'] in aliases:continue
        record=source[d['id']];images=[{key:i[key] for key in ('src','thumb','srcset','avif','alt','width','height','position','fit') if key in i} for i in d['images']]
        projects=[{'id':p,'route':v['route'],'name':v['name']} for p,v in portfolios.items() if v['designRef']==d['id']]
        # Only existing permission/association-checked project images extend the
        # same design. Unrelated uploads are never guessed to be another angle.
        for _,p in portfolios.items():
            if p['designRef']!=d['id']:continue
            known={unquote(i['src']) for i in images}
            for photo in p['images']:
                if unquote(photo['src']) not in known:
                    images.append({k:photo[k] for k in ('src','alt','width','height')});known.add(unquote(photo['src']))
        family=[row for row in designs if canonical(row['id'])==d['id']]
        project_name=next((p['name'] for p in portfolios.values() if p['designRef']==d['id']),None) if len(family)>1 else None
        records.append({'id':d['id'],'name':project_name or design_name(d),'route':design_route(d),'categoryIds':[c['id'] for c in categories if d['id'] in c['designIds']],'styles':list(dict.fromkeys(style for row in family for style in row['styles'])),'description':d.get('description') or 'Discuss this made-to-order design reference and your requirements.','images':images,'gender':d['gender'],'garment':d.get('garmentType','suit'),'provenance':d['provenance'],'workmanshipLabel':workmanship_label(d),'madeToOrder':True,'availability':'Available on Backorder' if record.get('shopEnquiry',{}).get('enabled') else 'Made to order; quotation and confirmation required','shopEligible':record.get('shopEnquiry',{}).get('enabled') is True,'quantityDiscountEligible':True,'pricing':None,'projects':projects})
    fc=fabric_catalogue();fabrics=[]
    for collection in fc['collections']:
        for style in collection['styles']:
            fabrics.append({'id':style['id'],'name':style['name'],'collectionId':collection['id'],'collectionName':collection['name'],'group':collection['group'],'legacyTier':None,'commercialTier':None,'appearance':'unverified','family':None,'composition':None,'construction':None,'description':style['name']+' is a reference in '+collection['name']+'. Confirm the actual material, appearance, suitability and availability with the team.','suitableCategories':[],'availability':'confirmation-required','selectable':True,'requestOnly':True,'pricing':None,'guideRoute':'/guides/fabrics/'+collection['id']+'/','colourIds':[]})
    legacy=json.loads((ROOT/'_data/fabric-reference-catalogue.json').read_text())
    for row in legacy['fabrics']:
        fabrics.append({'id':row['id'],'name':row['name'],'collectionId':None,'collectionName':'Existing '+row['category']+' tailoring reference','group':None,'legacyTier':row['tier'],'commercialTier':None,'appearance':'unverified','family':None,'composition':None,'construction':None,'description':row['description']+' '+row['specificationNote'],'suitableCategories':[c['id'] for c in categories if c['gender']==row['category'] and c['garment']=='suit'],'availability':row['availability'],'selectable':True,'requestOnly':True,'pricing':None,'guideRoute':'/guides/fabrics/','colourIds':[]})
    education=json.loads((ROOT/'_data/fabric-classifications.json').read_text());educational=[]
    for group in ('fibres','constructions','patterns'):
        for row in education.get(group,[]):educational.append({**row,'group':group,'selectable':False,'commercialEligibility':'unverified; educational example only'})
    from service_request_fields import GARMENTS
    services=[]
    for row in cfg['services']:
        services.append({**row,'garments':[{'id':k,'name':v} for k,v in GARMENTS.items()],'workOptions':cfg['alterationOptions'] if row['id']=='alterations' else [],'careOptions':cfg['careOptions'] if row['id'] in ('alterations','garment-care') else [],'careEvaluationOptions':cfg['careEvaluationOptions'] if row['id']=='garment-care' else []})
    business=json.loads((ROOT/'_data/business.json').read_text());api=json.loads((ROOT/'_data/public-api.json').read_text()) if (ROOT/'_data/public-api.json').exists() else {}
    from terms_reader import effective_consent_metadata
    return {'schemaVersion':1,'currency':cfg['currency'],'publication':cfg['publication'],'categories':categories,'designs':records,'designAliases':aliases,'designAliasEvidence':alias_evidence,'fabrics':fabrics,'colours':json.loads((ROOT/'_data/fabric-colours.json').read_text())['colours'],'patterns':fc['patterns'],'educationalFabrics':educational,'fabricSummaries':education['summaries'],'services':services,'onsite':cfg['onsite'],'rules':cfg['rules'],'contacts':{'telephone':business['telephone'],'whatsappDigits':re.sub(r'\D','',business['telephone']),'email':business['email']},'api':{'endpoint':'/api/selected-design-request','backendOrigin':api['backendOrigin'],'productionOrigins':api['productionOrigins']},'terms':effective_consent_metadata(),'payment':{'enabled':False,'channels':[],'reason':'Verified payment account details, tax treatment, final quotation and applicable legal approval are required before payment instructions are available.'}}

def outputs():
    data=catalogue();encoded=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'\n';engine=(ROOT/'scripts/edge/universal-quotation-engine.mjs').read_text()
    return {ROOT/'assets/universal-quotation-catalogue.json':encoded,ROOT/'assets/universal-quotation-engine.mjs':engine,ROOT/'functions/_lib/universal-quotation-data.js':'/* Generated from existing approved sources; do not edit independently. */\nexport const quotationCatalogue = '+encoded.rstrip()+';\n'}
