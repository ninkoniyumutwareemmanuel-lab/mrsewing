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
    """Reverse only the 4 December finite public reporting extensions.

    Static before/after chunks keep the entire older controller comparison
    effective for consent, identifiers, transport, sanitizer and private guards.
    New public identities are independently verified against source-published
    records below and by the Meta/consent behavioural suites.
    """
    approved_changes = [
        (" const known=new Set(['page_view','service_view','design_view','design_selection','fabric_selection','request_started','request_step_completed','request_submission_failed','email_contact_click',...config.conversions.filter(c=>c.enabled).map(c=>c.event)]);\n",
         " const known=new Set(['page_view','service_view','design_view','photo_open','fabric_information_open','service_information_open','design_selection','fabric_selection','request_started','request_step_completed','request_submission_failed','email_contact_click',...config.conversions.filter(c=>c.enabled).map(c=>c.event)]);\n const metaOnlyEvents=new Set(['photo_open','fabric_information_open','service_information_open']);\n const publicActions={request_started:['configuration_open','appointment_configuration'],design_selection:['quotation_addition'],request_step_completed:['quotation_addition','quotation_review']};\n const publicAction=value=>Object.hasOwn(publicActions,value.eventName)&&publicActions[value.eventName].includes(value.publicAction)?value.publicAction:null;\n"),
        (' const metaPublicRoutes=new Set([...config.publicReferrerPaths,...["/faq/prices-packages-payments/","/faq/express-tailoring/","/faq/booking-visiting/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/"]]);\n',
         ' const metaPublicRoutes=new Set([...config.publicReferrerPaths,...Object.values(config.reporting?.designs||{}).map(row=>row.route),...["/faq/prices-packages-payments/","/faq/express-tailoring/","/faq/booking-visiting/","/faq/custom-tailoring/","/faq/wedding-tailoring/","/faq/graduation-tailoring/","/faq/mobile-fitting/","/faq/alterations/","/faq/garment-care/","/faq/collections-designs/","/faq/measurements-fittings/","/faq/production-delivery/","/faq/cancellations-changes/","/faq/privacy-photographs/"]]);\n'),
        ('',
         "  if(publicAction(raw))value.publicAction=raw.publicAction;\n  // Viewer hooks carry only a published ID and bounded photograph ordinal.\n  // Customer configuration, labels and photo URLs never cross this boundary.\n  if(['design_view','photo_open'].includes(raw.eventName)&&publicDesign(raw.publicDesignId)){\n   value.publicDesignId=raw.publicDesignId;\n   if(Number.isInteger(raw.publicPhotoIndex)&&raw.publicPhotoIndex>=0&&raw.publicPhotoIndex<publicDesign(raw.publicDesignId).photoCount)value.publicPhotoIndex=raw.publicPhotoIndex;\n  }\n  if(raw.eventName==='photo_open'&&(!value.publicDesignId||value.publicPhotoIndex===undefined))return null;\n"),
        ('',
         " }\n function publicDesign(id){return typeof id==='string'&&Object.hasOwn(config.reporting?.designs||{},id)?config.reporting.designs[id]:null;}\n function publicDesignContext(id,index){\n  if(!expandedConsentGranted()||!canTrack('meta'))return null;\n  if(id===undefined)id=Object.keys(config.reporting?.designs||{}).find(key=>config.reporting.designs[key].route===location.pathname);\n  const design=publicDesign(id);if(!design)return null;\n  if(index!==undefined&&(!Number.isInteger(index)||index<0||index>=design.photoCount))return null;\n  return{content_ids:[id],garment_id:id,garment_name:design.name,...(index!==undefined?{photo_index:index+1}:{})};\n"),
        ('',
         "  const design=publicDesign(value.publicDesignId);\n  if(design&&['design_view','photo_open'].includes(value.eventName)){\n   params.garment_id=value.publicDesignId;params.garment_name=design.name;\n  }\n"),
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
         ' const extendedSeen=new Set();let engagementTimer=null,engagementMs=0,lastTick=0,photoObserver=null,photoMutationObserver=null,photoScan=null,activityCount=0;\n'),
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
         "  if(photoObserver){photoScan?.();return;}\n  if(typeof IntersectionObserver!=='function')return;\n  const path=publicPage(),selector=path?'.moving-gallery-card img,.show-card .design-preview img,.p2-design-card img,#open-photo img,#mrUniversalQuotation .mr-q-photo-frame img':'';\n"),
        ("    const card=img.closest('.moving-gallery-card,.show-card');\n    const id=card?.dataset.reference||card?.dataset.id;\n    if(designRefs.has(id)){\n     const group=card.closest('.collection-preview')?.getAttribute('aria-labelledby');\n",
         "    const card=img.closest('.moving-gallery-card,.show-card,.p2-design-card');\n    const id=img.dataset?.publicDesignId||card?.dataset.reference||card?.dataset.id||card?.dataset.designId;\n    const index=img.dataset?.publicPhotoIndex===undefined?0:Number(img.dataset.publicPhotoIndex);\n    const context=designContext(id,index)||(!card&&path.startsWith('/collections/designs/')?designContext(undefined,index):null);\n    if(context){\n     const group=card?.closest('.collection-preview')?.getAttribute('aria-labelledby');\n"),
        ("     custom('PhotoView',section+'|'+id,{content_ids:[id],gallery_section:section});\n    }else if(!card&&path.startsWith('/collections/designs/'))custom('PhotoView','primary',{photo_index:1});\n",
         "     custom('PhotoView',section+'|'+context.content_ids[0]+'|'+index,{...context,gallery_section:section});\n    }\n"),
        ('  document.querySelectorAll(selector).forEach(observe);\n',
         '  photoScan=()=>{if(expanded()&&eligible()&&publicPage()===path)document.querySelectorAll(selector).forEach(observe);};\n  photoScan();\n'),
        ("  const grid=path==='/collections/'?document.getElementById('design-grid'):null;\n  if(grid&&typeof MutationObserver==='function'){\n",
         "  const grids=[...document.querySelectorAll('#design-grid,.p2-design-grid,.suit-design-grid')];\n  if(grids.length&&typeof MutationObserver==='function'){\n"),
        ('   photoMutationObserver.observe(grid,{childList:true,subtree:true});\n',
         '   for(const grid of grids)photoMutationObserver.observe(grid,{childList:true,subtree:true});\n'),
        ("  else if(/^\\/(mensuits|womensuits)\\//.test(path))custom('CollectionView',path);\n",
         "  else if(/^\\/(mensuits|womensuits|clothing\\/[^/]+|uniforms-group-orders)\\/$/.test(path))custom('CollectionView',path);\n"),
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
    published = {row['id']: row for row in load()[0]}
    case.assertEqual(set(reporting['designs']), set(published))
    for ident, record in reporting['designs'].items():
        case.assertEqual(record, {'name': design_name(published[ident]),
                                  'route': design_route(published[ident]),
                                  'photoCount': len(published[ident]['images'])})
        case.assertRegex(ident, r'^MS-[0-9]+$')
        case.assertRegex(record['route'], r'^/collections/designs/[a-z0-9-]+/$')
        case.assertGreater(record['photoCount'], 0)
        case.assertNotIn('REVIEW-', json.dumps(record))
        case.assertNotRegex(json.dumps(record), r'"(?:email|phone|address|requirements|fabric|images|price)"')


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
