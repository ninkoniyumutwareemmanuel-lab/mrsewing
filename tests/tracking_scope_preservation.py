"""Protect existing authorities/event contracts during approved consent repair.

The controller itself must change for TS-CONSENT-001; identifiers, policy,
event definitions and unrelated privacy gates must not change with it.
Behavior is additionally exercised by the existing and cross-tab Node suites.
"""
from pathlib import Path
import json
import re
import subprocess
import sys
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '6936bbad5dd8275cb19ee42154b3dc3e80c7d806'
AUTHORITIES = (
    '_data/advertising-measurement.json', '_data/meta-pixel.json',
    '_data/suit-package-prices.json', '_data/tuxedo-package-prices.json',
    '_data/policy-documents.json', '_data/customer-request-backend.json',
    '_data/public-api.json', '_data/shop-products.json',
    '_data/shop-public-enquiries.json', '_data/shop-release.json',
    '_data/public-content-policy.json',
    '_data/business.json', '_data/business-hours.json',
    '_templates/whatsapp-consent.js',
)


def original(path):
    return subprocess.check_output(['git', 'show', BASELINE + ':' + path], cwd=ROOT)


def block(source, start, end):
    first = source.index(start)
    return source[first:source.index(end, first)]


def restore_approved_public_coverage(case, source):
    """Reverse only the 4–12 December finite public reporting extensions.

    Static before/after chunks keep the entire older controller comparison
    effective for consent, identifiers, transport, sanitizer and private guards.
    New public identities are independently verified against source-published
    records below and by the Meta/consent behavioural suites.
    """
    approved_changes = [
        (" function initialContextSafe(vendor){try{const u=new URL(initialURL);if(u.hash)return false;for(const[k,v]of [...u.searchParams]){if(k.startsWith('utm_')){if(!config.attribution.keys.includes(k)||!campaignValue(k,v))return false;u.searchParams.delete(k);}}return safeURL(u.href,vendor);}catch{return false;}}\n",
         " function initialContextSafe(vendor){try{const u=new URL(initialURL);for(const[k,v]of [...u.searchParams]){if(k.startsWith('utm_')){if(!config.attribution.keys.includes(k)||!campaignValue(k,v))return false;u.searchParams.delete(k);}}return safeURL(u.href,vendor);}catch{return false;}}\n"),
        (" const known=new Set(['page_view','service_view','design_view','design_selection','fabric_selection','request_started','request_step_completed','request_submission_failed','email_contact_click',...config.conversions.filter(c=>c.enabled).map(c=>c.event)]);\n",
         " const known=new Set(['page_view','service_view','design_view','photo_open','fabric_information_open','service_information_open','design_selection','fabric_selection','request_started','request_step_completed','request_submission_failed','email_contact_click',...config.conversions.filter(c=>c.enabled).map(c=>c.event)]);\n const metaOnlyEvents=new Set(['photo_open','fabric_information_open','service_information_open']);\n const publicActions={request_started:['configuration_open','appointment_configuration'],design_selection:['quotation_addition'],request_step_completed:['quotation_addition','quotation_review']};\n const publicAction=value=>Object.hasOwn(publicActions,value.eventName)&&publicActions[value.eventName].includes(value.publicAction)?value.publicAction:null;\n"),
        (' const metaPublicRoutes=new Set([...config.publicReferrerPaths,...["/faq/prices-packages-payments/","/faq/express-tailoring/","/faq/booking-visiting/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/"]]);\n',
         ' const metaPublicRoutes=new Set([...config.publicReferrerPaths,...Object.values(config.reporting?.designs||{}).map(row=>row.route),...["/faq/prices-packages-payments/","/faq/express-tailoring/","/faq/booking-visiting/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/"]]);\n'),
        ('',
         "  if(publicAction(raw))value.publicAction=raw.publicAction;\n  // Viewer hooks carry only a published ID and bounded photograph ordinal.\n  // Customer configuration, labels and photo URLs never cross this boundary.\n  if(['design_view','photo_open'].includes(raw.eventName)&&publicDesign(raw.publicDesignId)){\n   value.publicDesignId=raw.publicDesignId;\n   if(Number.isInteger(raw.publicPhotoIndex)&&raw.publicPhotoIndex>=0&&raw.publicPhotoIndex<publicDesign(raw.publicDesignId).photoCount)value.publicPhotoIndex=raw.publicPhotoIndex;\n  }\n  if(raw.eventName==='photo_open'&&(!value.publicDesignId||value.publicPhotoIndex===undefined))return null;\n"),
        ('',
         " }\n function publicDesign(id){return typeof id==='string'&&Object.hasOwn(config.reporting?.designs||{},id)?config.reporting.designs[id]:null;}\n function publicDesignContext(id,index){\n  if(!expandedConsentGranted()||!canTrack('meta'))return null;\n  if(id===undefined)id=Object.keys(config.reporting?.designs||{}).find(key=>config.reporting.designs[key].route===location.pathname);\n  const design=publicDesign(id);if(!design)return null;\n  if(index!==undefined&&(!Number.isInteger(index)||index<0||index>=design.photoCount))return null;\n  const canonical=design.canonicalId||id,photo=index===undefined?undefined:(design.photoIndexes?.[index]??index);\n  return{content_ids:[canonical],garment_id:canonical,garment_name:design.name,...(photo!==undefined?{photo_index:photo+1}:{})};\n"),
        ('',
         "  const design=publicDesign(value.publicDesignId);\n  if(design&&['design_view','photo_open'].includes(value.eventName)){\n   params.garment_id=design.canonicalId||value.publicDesignId;params.garment_name=design.name;\n  }\n"),
        ('',
         " function approvedPublicQuery(u,key,value,vendor){\n  return vendor==='meta'&&expandedConsentGranted()&&u.origin===location.origin&&u.searchParams.getAll(key).length===1&&\n   Array.isArray(config.reporting?.navigation?.queries?.[u.pathname]?.[key])&&config.reporting.navigation.queries[u.pathname][key].includes(value);\n }\n function approvedPublicAnchor(u,vendor){\n  try{return vendor==='meta'&&expandedConsentGranted()&&u.origin===location.origin&&\n   Array.isArray(config.reporting?.navigation?.anchors?.[u.pathname])&&config.reporting.navigation.anchors[u.pathname].includes(decodeURIComponent(u.hash.slice(1)));}catch{return false;}\n }\n"),
        ('   const u=new URL(raw,location.href);if(u.hash)return false;\n',
         '   const u=new URL(raw,location.href);if(u.hash&&!approvedPublicAnchor(u,vendor))return false;\n'),
        ("   for(const[k,v]of u.searchParams){if(k==='gender'&&['men','women','all'].includes(v))continue;if(googleDebugMarker(k,v,vendor)&&u.searchParams.getAll(k).length===1)continue;if(!keys.has(k)||!campaignValue(k,v))return false;}\n",
         "   for(const[k,v]of u.searchParams){if(k==='gender'&&['men','women','all'].includes(v))continue;if(approvedPublicQuery(u,k,v,vendor))continue;if(googleDebugMarker(k,v,vendor)&&u.searchParams.getAll(k).length===1)continue;if(!keys.has(k)||!campaignValue(k,v))return false;}\n"),
        ('   try{const r=new URL(document.referrer);if(r.hash)return false;\n',
         '   try{const r=new URL(document.referrer);if(r.hash&&!approvedPublicAnchor(r,vendor))return false;\n'),
        ("    if(r.origin===location.origin){if(!(vendor==='meta'&&expandedConsentGranted()?metaPublicRoutes.has(r.pathname):config.publicReferrerPaths.includes(r.pathname)))return false;for(const[k,v]of r.searchParams)if((k!=='gender'||!['men','women','all'].includes(v))&&!(googleDebugMarker(k,v,vendor)&&r.searchParams.getAll(k).length===1))return false;}\n",
         "    if(r.origin===location.origin){if(!(vendor==='meta'&&expandedConsentGranted()?metaPublicRoutes.has(r.pathname):config.publicReferrerPaths.includes(r.pathname)))return false;for(const[k,v]of r.searchParams)if((k!=='gender'||!['men','women','all'].includes(v))&&!approvedPublicQuery(r,k,v,vendor)&&!(googleDebugMarker(k,v,vendor)&&r.searchParams.getAll(k).length===1))return false;}\n"),
        ('',
         '  if(publicAction(value))params.public_action=value.publicAction;\n'),
        ("  if(config.gtm.productionEnabled&&config.googleAds.enabled&&canTrack('google')&&!sentGoogle.has(key)){\n",
         "  if(!metaOnlyEvents.has(value.eventName)&&config.gtm.productionEnabled&&config.googleAds.enabled&&canTrack('google')&&!sentGoogle.has(key)){\n"),
        (' window.MrCustomerTracking=Object.freeze({consentGranted,expandedConsentGranted,publicPageKey,canTrack,reportingContext,externalTracking:official(),signal});\n',
         ' window.MrCustomerTracking=Object.freeze({consentGranted,expandedConsentGranted,publicPageKey,publicDesignContext,canTrack,reportingContext,externalTracking:official(),signal});\n'),
    ]
    for before, after in approved_changes:
        case.assertEqual(source.count(after), 1, 'Approved public reporting extension drift')
        source = source.replace(after, before, 1)
    return source


def restore_approved_meta_coverage(case, source):
    """Retain the old complete adapter guard around approved public coverage.

    Only the exact finite taxonomy, published-photo/context reporting, bounded
    repeated public actions and observer coverage below may differ. Pixel IDs,
    consent/withdrawal, event IDs, lead deduplication and transport remain under
    the historical comparison and the behavioural Meta suites.
    """
    approved_changes = [
        (" const extendedMap={service_view:'ServiceView',design_selection:'DesignSelection',fabric_selection:'FabricSelection',request_started:'RequestStart',request_step_completed:'RequestProgress',email_contact_click:'Contact',directions_click:'DirectionsClick'};\n",
         " const extendedMap={service_view:'ServiceView',photo_open:'PhotoOpen',fabric_information_open:'FabricInformationOpen',service_information_open:'ServiceInformationOpen',design_selection:'DesignSelection',fabric_selection:'FabricSelection',request_started:'RequestStart',request_step_completed:'RequestProgress',email_contact_click:'Contact',directions_click:'DirectionsClick'};\n"),
        (" const extendedSeen=new Set();let engagementTimer=null,engagementMs=0,lastTick=0,photoObserver=null,photoMutationObserver=null;\n const designRefs=new Set('MS-147 MS-148 MS-149 MS-150 MS-151 MS-117 MS-069 MS-139 MS-140 MS-141 MS-142 MS-096 MS-005 MS-006 MS-083 MS-143 MS-144 MS-145 MS-146 MS-007 MS-029 MS-030 MS-031 MS-032 MS-033 MS-034 MS-035 MS-036'.split(' '));\n",
         ' const extendedSeen=new Set(),photoLoads=new WeakSet();let engagementTimer=null,engagementMs=0,lastTick=0,photoObserver=null,photoMutationObserver=null,photoScan=null,activityCount=0;\n'),
        ("  for(const key of ['public_page_id','public_page_name','page_section','service_name','garment_id','garment_name','faq_topic','contact_channel','traffic_source','traffic_medium','campaign_public_id','campaign_label_status']){\n",
         "  for(const key of ['public_page_id','public_page_name','page_section','service_name','garment_id','garment_name','faq_topic','contact_channel','traffic_source','traffic_medium','campaign_public_id','campaign_label_status','public_action']){\n"),
        (' function custom(name,identity,extra={}){\n',
         ' function custom(name,identity,extra={},repeat=false){\n'),
        ("   if(!expanded()||!eligible()||!publicPage()||extendedSeen.size>=80)return;\n   const key=name+'|'+identity;if(extendedSeen.has(key)||!initialize())return;\n",
         "   if(!expanded()||!eligible()||!publicPage()||activityCount>=200)return;\n   const key=name+'|'+identity;if((!repeat&&extendedSeen.has(key))||!initialize())return;\n"),
        ('   extendedSeen.add(key);\n',
         '   if(!repeat)extendedSeen.add(key);activityCount++;\n'),
        ('',
         ' function designContext(id,index){return window.MrCustomerTracking?.publicDesignContext?.(id,index)||null;}\n'),
        ("  if(photoObserver||typeof IntersectionObserver!=='function')return;\n  const path=publicPage(),selector=path==='/'?'.moving-gallery-card img':path==='/collections/'?'.show-card .design-preview img':/^\\/collections\\/designs\\//.test(path||'')?'#open-photo img':'';\n",
         "  if(photoObserver){photoScan?.();return;}\n  if(typeof IntersectionObserver!=='function')return;\n  const path=publicPage(),selector=path?'.moving-gallery-card img,.show-card .design-preview img,.p2-design-card img,#open-photo img,#photo-viewer img,#mrUniversalQuotation .mr-q-photo-frame img':'';\n"),
        ('    const img=e.target;if(!img.complete||!img.naturalWidth)continue;\n',
         "    const img=e.target;if(!img.complete||!img.naturalWidth||img.hasAttribute?.('data-image-pending'))continue;\n"),
        ("    const card=img.closest('.moving-gallery-card,.show-card');\n    const id=card?.dataset.reference||card?.dataset.id;\n    if(designRefs.has(id)){\n     const group=card.closest('.collection-preview')?.getAttribute('aria-labelledby');\n",
         "    const card=img.closest('.moving-gallery-card,.show-card,.p2-design-card');\n    const id=img.dataset?.publicDesignId||card?.dataset.reference||card?.dataset.id||card?.dataset.designId;\n    const ordinal=img.dataset?.publicPhotoIndex??card?.dataset.publicPhotoIndex;\n    const index=ordinal===undefined?0:Number(ordinal);\n    const context=designContext(id,index)||(!card&&path.startsWith('/collections/designs/')?designContext(undefined,index):null);\n    if(context){\n     const group=card?.closest('.collection-preview')?.getAttribute('aria-labelledby');\n"),
        ("     custom('PhotoView',section+'|'+id,{content_ids:[id],gallery_section:section});\n    }else if(!card&&path.startsWith('/collections/designs/'))custom('PhotoView','primary',{photo_index:1});\n",
         "     custom('PhotoView',section+'|'+context.content_ids[0]+'|'+context.photo_index,{...context,gallery_section:section});\n    }\n"),
        ("   if(!img.complete)img.addEventListener('load',()=>{if(photoObserver&&expanded()&&eligible()&&publicPage()===path){photoObserver.unobserve(img);photoObserver.observe(img);}},{once:true});\n",
         "   if(!photoLoads.has(img)){\n    photoLoads.add(img);\n    img.addEventListener?.('load',()=>{if(photoObserver&&expanded()&&eligible()&&publicPage()===path){photoObserver.unobserve(img);photoObserver.observe(img);}});\n   }\n"),
        ('  document.querySelectorAll(selector).forEach(observe);\n',
         '  photoScan=()=>{if(expanded()&&eligible()&&publicPage()===path)document.querySelectorAll(selector).forEach(observe);};\n  photoScan();\n'),
        ("  const grid=path==='/collections/'?document.getElementById('design-grid'):null;\n  if(grid&&typeof MutationObserver==='function'){\n",
         "  const grids=[...document.querySelectorAll('#design-grid,.p2-design-grid,.suit-design-grid')];\n  if(grids.length&&typeof MutationObserver==='function'){\n"),
        ('   photoMutationObserver.observe(grid,{childList:true,subtree:true});\n',
         '   for(const grid of grids)photoMutationObserver.observe(grid,{childList:true,subtree:true});\n'),
        ("  else if(/^\\/(mensuits|womensuits)\\//.test(path))custom('CollectionView',path);\n",
         "  else if(/^\\/(?:mensuits|womensuits)(?:\\/[^/]+)*\\/$/.test(path)||/^\\/(?:clothing\\/[^/]+|uniforms-group-orders)\\/$/.test(path))custom('CollectionView',path);\n"),
        ("   const n=target.hasAttribute('data-photo')?Number(target.dataset.photo):0;\n",
         "   const n=Number(target.hasAttribute('data-photo')?target.dataset.photo:target.dataset.publicPhotoIndex||0);\n"),
        ("   const n=candidates.indexOf(target);if(n>=0&&n<200)custom('FAQInteraction','topic-'+n,{item_index:n+1,faq_action:'topic_click'});\n",
         "   const n=candidates.indexOf(target);if(n>=0&&n<200)custom('FAQInteraction','topic-'+n,{item_index:n+1,faq_action:'topic_click'},true);\n"),
        ("   const n=candidates.indexOf(target);if(n>=0&&n<200)custom('FAQInteraction','answer-'+n,{item_index:n+1,faq_action:'answer_open'});\n",
         "   const n=candidates.indexOf(target);if(n>=0&&n<200)custom('FAQInteraction','answer-'+n,{item_index:n+1,faq_action:'answer_open'},true);\n"),
        ("   custom('GalleryInteraction',target.id,{gallery_action:target.id==='photo-next'?'next':'previous'});\n",
         "   custom('GalleryInteraction',target.id,{gallery_action:target.id==='photo-next'?'next':'previous'},true);\n"),
        ("   if(['men-gallery-heading','women-gallery-heading'].includes(group))custom('GalleryInteraction',group,{gallery_section:group});\n",
         "   if(['men-gallery-heading','women-gallery-heading'].includes(group))custom('GalleryInteraction',group,{gallery_section:group},true);\n"),
        ("  if(['style-filter','occasion-filter','color-filter','gender-filter'].includes(id))custom('FilterUse',id,{filter_type:id});\n",
         "  if(['style-filter','occasion-filter','color-filter','gender-filter'].includes(id))custom('FilterUse',id,{filter_type:id},true);\n"),
        ("   if(Number.isInteger(n)&&n>=0&&n<30)custom('PhotoOpen',String(n),{photo_index:n+1});\n",
         "   const context=designContext(undefined,n);\n   if(context)custom('PhotoOpen',String(n),context,true);\n"),
        ('',
         " window.addEventListener('mrsewing:quotation-safe-view',()=>{if(expanded()&&eligible()&&publicPage())observePublicPhotos();});\n"),
        ('    if(photoObserver){photoObserver.disconnect();photoObserver=null;}\n',
         '    if(photoObserver){photoObserver.disconnect();photoObserver=null;}photoScan=null;\n'),
        ("   if((name==='Lead'||name==='ServiceView')&&services.has(value.service))parameters.content_category=value.service;\n",
         "   if(name==='ViewContent'&&!value.publicDesignId){const context=designContext();if(context)Object.assign(parameters,context);}\n   if(['ViewContent','PhotoOpen'].includes(name)&&value.publicDesignId){\n    const context=designContext(value.publicDesignId,value.publicPhotoIndex);\n    if(!context)return;Object.assign(parameters,context);\n   }\n   if(name==='PhotoOpen'&&(!value.publicDesignId||value.publicPhotoIndex===undefined))return;\n   if(['Lead','ServiceView','ServiceInformationOpen'].includes(name)&&services.has(value.service))parameters.content_category=value.service;\n"),
    ]
    for before, after in approved_changes:
        case.assertEqual(source.count(after), 1, 'Approved Meta reporting extension drift')
        source = source.replace(after, before, 1)
    return source


def assert_universal_measurement_extension(case):
    """Permit only the explicitly approved in-page adapters over Phase One."""
    baseline = '6425ad0efee8cff6e40f8d140c344c03634bea92'
    def prior(name):
        return subprocess.check_output(['git', 'show', baseline + ':' + name], cwd=ROOT, text=True)
    name = '_templates/enquiry-measurement.js'
    expected = prior(name)
    changes = [
        ('function providerAccepted(form,kind,service){', 'function providerAccepted(form,kind,service,options={}){'),
        ("  if(!form||form.id!=='customerRequestForm'||!kinds.has(kind)||!services.has(service))return false;",
         "  const universal=form?.matches?.('form[data-universal-quotation-form]')===true;\n  if(!form||(form.id!=='customerRequestForm'&&!universal)||!kinds.has(kind)||!services.has(service))return false;"),
        ("...(window.top!==window?{embedded:true}:{})}", "...(window.top!==window?{embedded:true}:{}),...(universal&&options.inline===true?{inline:true}:{})}"),
    ]
    for before, after in changes:
        case.assertEqual(expected.count(before), 1, before)
        expected = expected.replace(before, after)
    source = (ROOT / name).read_text()
    case.assertEqual(source, expected, name)
    # The event is a bounded acceptance signal, never customer/form content.
    detail = "{eventId,kind,service,outcome:'provider_accepted',...(window.top!==window?{embedded:true}:{}),...(universal&&options.inline===true?{inline:true}:{})}"
    case.assertIn("emit('mrsewing:enquiry-accepted'," + detail + ')', source)
    case.assertNotRegex(detail, r'address|phone|email|requirements|amount|reference|FormData')
    name = '_templates/customer-tracking.js'
    expected = prior(name)
    changes = [
        ('form[data-quotation-form]', 'form[data-quotation-form],[data-quotation-private]'),
        ('if(signal(value)&&!d.embedded)handoffAccepted(value);', 'if(signal(value)&&!d.embedded&&!d.inline)handoffAccepted(value);'),
        (' function receiptState(){',
         " // In-page quotations retain the same consented queue and private-document\n // transport guard. Closing a sensitive panel can retry delivery, but never\n // bypass URL/referrer, consent, withdrawal, event-ID or duplicate checks.\n window.addEventListener('mrsewing:quotation-safe-view',()=>{if(!privateDocument())flush();});\n function receiptState(){"),
    ]
    for before, after in changes:
        case.assertEqual(expected.count(before), 1, before)
        expected = expected.replace(before, after)
    case.assertEqual(restore_approved_public_coverage(case, (ROOT / name).read_text()), expected, name)
    case.assertIn("()=>{if(!privateDocument())flush();}", expected)
    # New marked controls skip the old popup; every unmarked legacy path stays.
    name = '_templates/customer-interactions.js'
    expected = prior(name)
    before = "   let url;try{url=new URL(link.href,location.href);}catch{return;}"
    after = "   if(link.matches('[data-quotation-open],[data-quotation-design],[data-quotation-view]'))return;\n" + before
    case.assertEqual(expected.count(before), 1)
    case.assertEqual((ROOT / name).read_text(), expected.replace(before, after), name)
    # A new configurator action must not also acquire the old selection
    # handler or have its explicit Request This Design label overwritten.
    name = '_templates/design-selections.js'
    expected = prior(name)
    before = "document.querySelectorAll('[data-select-design]')"
    case.assertEqual(expected.count(before), 2)
    expected = expected.replace(before, "document.querySelectorAll('[data-select-design]:not([data-quotation-design])')")
    before = 'if(button){button.dataset.selectDesign=d.id;'
    case.assertEqual(expected.count(before), 1)
    expected = expected.replace(before, "if(button&&!button.hasAttribute('data-quotation-design')){button.dataset.selectDesign=d.id;")
    # Allow only the reviewed direct Project → Fabric initialization.
    # The entire existing fallback and all other handlers remain frozen.
    before = 'function ensureQuote(){'
    case.assertEqual(expected.count(before), 1)
    direct_link = """
 // A fresh portfolio link carries the selection explicitly. Hydrate it from
 // the same published catalogue as the basket, without waiting for request
 // scripts or closing a separate browsing session.
 if(location.pathname==='/services/custom-tailoring/fabric/'&&params.has('project')&&
    !['selection','selectionFlow','selectionSession','selectionEdit','expressRecovery','multiple'].some(key=>params.has(key))){
  const project=params.get('project'),design=params.get('design'),photo=params.get('photo');
  if(params.get('service')!=='custom-tailoring'||params.get('order')!=='standard'||
     !Object.hasOwn(source.projects,project)||!Object.hasOwn(source.designs,design)||
     source.projects[project].designRef!==design)return [];
  const rows=clean([{project,design,photo,quantity:1,fabricChoice:'advice'}]);
  if(!lifetime.restoreSnapshot({items:rows}))return [];
  const target=lifetime.url(location.pathname+location.search+location.hash);
  params.set('selectionFlow',new URL(target,location.origin).searchParams.get('selectionFlow'));
  history.replaceState(null,'',target);
  return read();
 }
"""
    expected = expected.replace(before, before + direct_link + ' ')
    case.assertEqual((ROOT / name).read_text(), expected, name)


def assert_finite_public_reporting_routes(case):
    """Only source-published category/FAQ identities extend the safe route set."""
    sys.path.insert(0, str(ROOT / 'scripts'))
    from tracking_reporting import public_referrer_paths, reporting_config
    advertising = json.loads((ROOT / '_data/advertising-measurement.json').read_text())
    # The stored authority, identifiers and original allowlist stay frozen;
    # generated configuration may only append the finite new public routes.
    original_paths = advertising['publicReferrerPaths']
    config = json.loads((ROOT / '_data/universal-service-configuration.json').read_text())
    categories = [row['route'] for row in config['categories']]
    faq = json.loads((ROOT / '_data/customer-faqs.json').read_text())
    topics = ['/faq/' + row['slug'] + '/' for row in faq['topics'] if row.get('published', True)]
    expected = list(dict.fromkeys([*original_paths, *categories, *topics]))
    case.assertEqual(public_referrer_paths(original_paths), expected)
    case.assertEqual(len(categories), 9)
    case.assertEqual(len(topics), 21)
    for route in set(expected) - set(original_paths):
        case.assertRegex(route, r'^/(?:clothing/[a-z-]+|uniforms-group-orders|faq/[a-z-]+)/$')
        case.assertNotRegex(route, r'\?|#|^/(?:request|booking|payment|staff|shop)(?:/|$)')
    reporting = reporting_config()
    case.assertEqual(reporting['services']['mobile-fitting'], 'On-site Service')
    for category in config['categories']:
        if category['route'].startswith('/clothing/'):
            case.assertEqual(reporting['pages'][category['route']]['id'], category['id'])
            case.assertEqual(reporting['pages'][category['route']]['service'], 'custom-tailoring')
    # Public photo identities are a finite projection of the same rights- and
    # publication-gated library, including retained photo-specific detail URLs.
    # Illustrations, customer configuration and image URLs are never reporting
    # data; the browser suites also reject unknown IDs and out-of-range photos.
    from build_collections import load, design_route, design_name
    from portfolio_requests import model as portfolio_model
    from universal_quotation import published_design_media
    published = {row['id']: row for row in load()[0]}
    projects = portfolio_model()
    media, aliases, _ = published_design_media(list(published.values()), projects)
    case.assertEqual(set(reporting['designs']), set(published))
    for ident, record in reporting['designs'].items():
        canonical = aliases.get(ident, ident)
        photos = media[canonical]
        indexes = (list(range(len(photos))) if ident == canonical else
                   [next(n for n, photo in enumerate(photos)
                         if unquote(photo['src']) == unquote(image['src']))
                    for image in published[ident]['images']])
        family = [item for item in published if aliases.get(item, item) == canonical]
        project_name = next((project['name'] for project in projects.values()
                             if project['designRef'] == canonical), None) if len(family) > 1 else None
        case.assertEqual(record, {'name': project_name or design_name(published[canonical]),
                                  'route': design_route(published[ident]),
                                  'photoCount': len(indexes), 'canonicalId': canonical,
                                  'photoIndexes': indexes})
        case.assertRegex(ident, r'^MS-[0-9]+$')
        case.assertRegex(record['route'], r'^/collections/designs/[a-z0-9-]+/$')
        case.assertGreater(record['photoCount'], 0)
        case.assertNotIn('REVIEW-', json.dumps(record))
        case.assertNotRegex(json.dumps(record), r'"(?:email|phone|address|requirements|fabric|images|price)"')
    case.assertEqual(reporting['designs']['MS-005']['photoIndexes'], [0, 1, 2])
    case.assertEqual(reporting['designs']['MS-005']['photoCount'], 3)
    for ident, index in (('MS-006', 1), ('MS-007', 2)):
        case.assertEqual(reporting['designs'][ident]['canonicalId'], 'MS-005')
        case.assertEqual(reporting['designs'][ident]['photoIndexes'], [index])
        case.assertEqual(reporting['designs'][ident]['photoCount'], 1)
    # URL eligibility can only use exact choices already published by the
    # showroom and FAQ authorities. Search text never enters this projection.
    navigation = reporting['navigation']
    from clothing_categories import active
    query_choices = {'style': ['', *sorted({value for design in published.values() for value in design['styles']})],
                     'occasion': ['', *sorted({value for design in published.values() for value in design['occasions']} |
                                               {'graduation', 'wedding', 'civil-wedding'})]}
    garments = sorted({row['filterValue'] for row in active(list(published.values())) if row['filterField'] == 'garment'})
    if garments:
        query_choices['garment'] = ['', *garments]
    case.assertEqual(navigation['queries'], {'/collections/': query_choices})
    case.assertNotIn('q', query_choices)
    case.assertEqual(navigation['anchors'], {
        '/faq/' + topic['slug'] + '/': [ident for ident in topic['questions'] if faq['questions'][ident].get('published', True)]
        for topic in faq['topics'] if topic.get('published', True)})


def assert_tracking_authorities_preserved(case):
    for name in AUTHORITIES:
        case.assertEqual((ROOT / name).read_bytes(), original(name), name)
    assert_universal_measurement_extension(case)
    assert_finite_public_reporting_routes(case)
    # CONTENT004–007 moves recorded programme values into the existing facts
    # authority. All pre-existing facts and effective Terms stay identical;
    # only the new, shared programme placeholders may replace release prose.
    name = '_data/customer-policy-facts.json'
    current = json.loads((ROOT / name).read_text())
    current.pop('programmes', None)
    case.assertEqual(current, json.loads(original(name)), name)
    sys.path.insert(0, str(ROOT / 'scripts'))
    from customer_policies import facts
    texts = facts()['texts']
    def restore(value):
        if isinstance(value, dict):
            return {key: restore(row) for key, row in value.items()}
        if isinstance(value, list):
            return [restore(row) for row in value]
        if isinstance(value, str):
            return re.sub(r'{{(policyProgramme\w+)}}', lambda match: texts[match[1]], value)
        return value
    name = '_data/customer-release.json'
    current_release = restore(json.loads((ROOT / name).read_text()))
    old_release = json.loads(original(name))
    # Latest owner reorganizes only these two shared destinations. Their
    # commercial facts remain byte-frozen by the current scope guard.
    for value in (current_release, old_release):
        for route in ('/benefits/', '/delivery-and-collection/'):
            value['pages'].pop(route)
    case.assertEqual(current_release, old_release, name)
    from ia_scope_preservation import assert_information_scope
    assert_information_scope(case)
    source = restore_approved_public_coverage(case, (ROOT / '_templates/customer-tracking.js').read_text())
    before = original('_templates/customer-tracking.js').decode()
    for start, end in (
        (' const allowedServices=', ' const ttl='),
        (' function initialContextSafe(', ' const received='),
        (' function campaignValue(', ' function privateDocument('),
        (' function privateDocument(', ' // Only a bounded'),
        (' function googleDebugMarker(', ' function safeURL('),
        (' function safeURL(', ' function canTrack('),
    ):
        expected = block(before, start, end)
        if start == ' function privateDocument(':
            expected = expected.replace('form[data-quotation-form]', 'form[data-quotation-form],[data-quotation-private]')
        case.assertEqual(block(source, start, end), expected, start)
    case.assertEqual(block(source,' function minimal(',' const successEvents='),block(before,' function minimal(',' function deliver('),'unchanged minimal event sanitizer')
    validation="  const d=e.detail;if(d?.outcome!=='provider_accepted'||!['quotation','consultation','product'].includes(d.kind)||!allowedServices.has(d.service))return;"
    case.assertIn(validation,source)
    case.assertIn(validation,before)
    meta = (ROOT / '_templates/meta-event-adapter.js').read_text()
    old_meta = original('_templates/meta-event-adapter.js').decode()
    for prefix in (' const services=', ' const contactChannels=', ' const extendedMap=', ' const map='):
        line = lambda value: next(row for row in value.splitlines() if row.startswith(prefix))
        expected = line(old_meta)
        if prefix == ' const extendedMap=':
            expected = expected.replace("service_view:'ServiceView',", "service_view:'ServiceView',photo_open:'PhotoOpen',fabric_information_open:'FabricInformationOpen',service_information_open:'ServiceInformationOpen',")
        case.assertEqual(line(meta), expected, prefix)
    for fragment in (
        "ad_personalization:'denied'", "analytics_storage:'denied'",
        "command('set','allow_enhanced_conversions',false)",
        "command('set','allow_ad_personalization_signals',false)",
        "command('set','ads_data_redaction',true)",
    ):
        case.assertIn(fragment, source)


class TrackingScopePreservation(unittest.TestCase):
    def test_private_backend_infrastructure_and_host_readiness_stay_unchanged(self):
        name = 'scripts/edge/customer-requests.mjs'
        current, before = (ROOT / name).read_text(), original(name).decode()
        for prefix in ('export function ready(env)', 'function permittedHost('):
            line = lambda text: next(row for row in text.splitlines() if row.startswith(prefix))
            self.assertEqual(line(current), line(before), prefix)

    def test_identifiers_commercial_legal_metadata_and_event_privacy_contracts(self):
        assert_tracking_authorities_preserved(self)


if __name__ == '__main__':
    unittest.main()
