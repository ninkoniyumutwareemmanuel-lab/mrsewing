"""Single permission/completion-gated portfolio source, without page-builder dependencies."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1]

def linked_design(project):
    """Resolve an explicit completed-work link, never infer one from appearance.

    The existing design catalogue owns the image sequence and publication date.
    The portfolio still needs its own completion and customer-publication consent.
    Legacy independent project records remain supported without migration.
    """
    ident=project.get('sourceDesignId')
    if ident is None:return project
    assert isinstance(ident,str) and re.fullmatch(r'MS-\d{3,}',ident),'Explicit canonical design ID required'
    records=json.loads((ROOT/'_data/collection-designs.json').read_text())['designs']
    matching=[record for record in records if record['id']==ident]
    assert len(matching)==1,'Linked project needs one canonical design'
    record=matching[0];permission=record.get('publicationPermission',{})
    assert record.get('published') is True and record.get('rightsStatus')=='approved','Linked design publication and rights required'
    assert permission.get('approved') is True and permission.get('evidenceRef'),'Linked design publication permission required'
    assert record.get('provenance')=='made_by_mr_sewing' and record.get('provenanceEvidence'),'Design inspiration cannot become completed work'
    assert record.get('metadataReviewStatus')=='approved' and not record.get('publicationBlockers'),'Linked design metadata must be approved'
    from media_sorting import verified_publication
    assert verified_publication(record) is not None,'Linked project needs verified first-publication timestamp'
    assert record.get('name') and record.get('description') and record.get('images'),'Linked design content required'
    assert len(record['images'])==1 or record.get('groupingEvidence'),'Linked multi-angle grouping evidence required'
    for image in record['images']:
        if 'publicationPermission' in image:
            image_permission=image['publicationPermission']
            assert image_permission.get('approved') is True and image_permission.get('evidenceRef'),'Unverified individual photograph cannot enter a completed project'
    selected=record['images']
    if project.get('sourceImagePaths'):
        assert project.get('splitEvidence'),'Owner-evidenced project partition required'
        paths=project['sourceImagePaths'];assert len(paths)==len(set(paths)) and set(paths).issubset({i['src']for i in selected})
        selected=[i for i in selected if i['src']in paths]
    images=[dict(image,permissionEvidenceRef=permission['evidenceRef'],
                 projectAssociationEvidenceRef=record.get('groupingEvidence') or record['provenanceEvidence']) for image in selected]
    shared={'title':record['name'],'context':record['description'],'images':images,
            'published_at':record['published_at'],'published_at_evidence':record['published_at_evidence']}
    for key,value in shared.items():
        if key in project:
            # Images are maintained only in the canonical garment record.
            assert key!='images' and (project[key]==value or project.get('splitEvidence') and key in {'title','context'}),'Linked project must not duplicate or contradict canonical '+key
            if project.get('splitEvidence') and key in {'title','context'}:shared[key]=project[key]
    return dict(project,**shared)

def projects():
    records=json.loads((ROOT/'_data/customer-projects.json').read_text())['projects'];published=[];linked={}
    for p in records:
        assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',p['slug'])
        if not p.get('published'):continue
        assert p.get('completedWorkEvidence') and p.get('publicationPermission',{}).get('approved') is True and p['publicationPermission'].get('evidenceRef'),'Completion and publication permission required'
        p=linked_design(p)
        if p.get('sourceDesignId'):
            paths={i['src']for i in p['images']};prior=linked.setdefault(p['sourceDesignId'],set())
            assert not prior.intersection(paths),'Project partitions cannot repeat a canonical photograph'
            if prior:assert p.get('splitEvidence'),'Multiple project cards require explicit owner evidence'
            prior.update(paths)
        assert p.get('title') and p.get('context') and p.get('images')
        routes=p.get('serviceRoutes',[])
        assert isinstance(routes,list) and len(routes)==len(set(routes)),'Unique service routes required'
        if routes:
            known={service['route'] for service in json.loads((ROOT/'_data/journey-services.json').read_text())}
            assert all(isinstance(route,str) and route in known for route in routes),'Project service placement needs an existing service route'
        for image in p['images']:
            if 'publicationPermission' in image:
                permission=image['publicationPermission']
                assert permission.get('approved') is True and permission.get('evidenceRef'),'Unverified individual photograph cannot be published'
            assert image.get('permissionEvidenceRef') and image.get('projectAssociationEvidenceRef')
            path=(ROOT/image['src'].lstrip('/')).resolve()
            assert image['src'].startswith('/') and path.is_relative_to(ROOT) and path.is_file() and path.suffix.lower() in ['.jpg','.jpeg','.png','.webp','.avif']
            assert image.get('alt') and image.get('width') and image.get('height')
        if p.get('testimonial'):assert p['testimonial'].get('approvalEvidenceRef') and p['testimonial'].get('text')
        published.append(p)
    assert len({p['slug'] for p in records})==len(records)
    from media_sorting import newest_first
    return newest_first(published)

def for_service(route):
    """Only explicit approved relationships enter service-specific previews."""
    return [project for project in projects() if route in project.get('serviceRoutes',[])]

