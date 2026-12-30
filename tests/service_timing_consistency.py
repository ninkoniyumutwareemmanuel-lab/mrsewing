"""Owner28December service scopes; no blanket range, price/legal/response drift."""
import sys,json,subprocess,copy,re,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
import commercial_policy as cp
from customer_policies import facts
from customer_information import information,expand
# V1.03 preserves the exact independently recovered V1.02 baseline; no claim that unavailable90945056 history was recovered.
B='d2385f6c3e07b42db36b5ba436812262a0ba928a'
def old(n):return subprocess.check_output(['git','show',B+':'+n],cwd=R)
class Timing(unittest.TestCase):
 def test_exact_service_values_and_unchanged_commercial_terms(self):
  c=cp.model();previous=json.loads(old('_data/commercial-policy.json'));self.assertEqual({k:v for k,v in c.items()if k!='timing'},{k:v for k,v in previous.items()if k!='timing'})
  self.assertEqual(c['timing']['expressPercent'],35);expected={'custom-tailoring':('1–3 weeks','2–5 days'),'alterations':('one week','24–48 hours'),'garment-care':('one week','24–48 hours')}
  for service,pair in expected.items():self.assertEqual((facts()['services'][service]['standardTurnaround'],facts()['services'][service]['expressTurnaround']),pair)
 def test_no_tailoring_range_on_independent_group_or_curtain_guides(self):
  for kind in ['curtains','onsite','uniforms','vip']:
   value=cp.guide_body(kind)
   for text in ['1–3 weeks','2–5 days','one week','24–48 hours','35%']:self.assertNotIn(text,value,(kind,text))
  for kind in ['suits','shirt','trousers','jacket','outfit']:
   self.assertIn('1–3 weeks',cp.guide_body(kind));self.assertIn('2–5 days',cp.guide_body(kind))
 def test_quotation_and_production_clock_not_redefined(self):
  previous=json.loads(old('_data/customer-policy-facts.json'))['texts'];now=facts()['texts']
  for key in ['policyQuotationTargets','policyProductionStart','policyDeadlineAssessment','policyOwnFabric']:self.assertEqual(now[key],previous[key])
  self.assertIn('24–48 hours',now['policyQuotationTargets']);self.assertIn('2–5 days',now['policyTailoringTime']);self.assertNotIn('calendar',cp.timing());self.assertNotIn('working hours',cp.timing())
 def test_central_update_propagates_without_cross_service_change(self):
  c=copy.deepcopy(cp.model());c['timing']['services']['custom-tailoring']['express']='fixture-duration'
  with patch('commercial_policy.model',return_value=c):
   for value in [cp.timing(),cp.timing_overview(),cp.texts()['policyExpressTailoring'],information()['timing'],expand('{{policyTailoringTime}}')]:self.assertIn('fixture-duration',value)
   self.assertNotIn('fixture-duration',cp.timing('garment-care'))
 def test_historical_migration_never_rewrites_approved_duration_substrings(self):
  self.assertIn('1–3 weeks',cp.migrate_wording('<p>Standard1–3 weeks.</p>','/suits/'))
  self.assertNotIn('24–48 hours',cp.migrate_wording('Ordinary1–3 weeks.','/suits/'))
 def test_express_faq_uses_current_authority_not_old_literal_or_only_link(self):
  from service_homepages import faq_section
  value=faq_section(['express-request','express-delivery'],'Express questions','test-timing-faq')
  self.assertIn('2–5 days',value);self.assertNotIn('24–48 hours',value);self.assertIn('official production-start',value)
  from customer_guides import fabric_request_notes
  self.assertIn('2–5 days',fabric_request_notes());self.assertNotIn('2–3 days',fabric_request_notes())
  fragment=json.loads((R/'assets/service-information/orderingservicesexpresstailoring.json').read_text())['html']
  # V1.02 intentionally replaced full FAQ text with concise service-specific bullets.
  rows=re.findall(r'<li>(.*?)</li>',fragment,re.S)
  tailor=next(x for x in rows if 'Custom Tailoring &amp; Suits:'in x)
  care=next(x for x in rows if 'Alterations and Garment Care:'in x)
  self.assertIn('2–5 days',tailor);self.assertNotIn('24–48 hours',tailor)
  self.assertIn('24–48 hours',care);self.assertNotIn('2–5 days',care)

 def test_effective_legal_assets_and_identity_remain_frozen(self):
  for n in ['terms-and-conditions/current/index.html','terms-and-conditions/index.html','terms-and-conditions.html','assets/policy-documents/terms-and-conditions/1.0.pdf','assets/policy-documents/terms-and-conditions/1.2.pdf','_data/policy-documents.json','functions/_lib/terms-consent-data.js','_redirects','_headers']:
   current=(R/n).read_bytes();previous=old(n)
   if n in ['terms-and-conditions/index.html','terms-and-conditions.html']:
    # Shared navigation adds the two approved categories;the actual legal document and aliases' legal bodies stay exact.
    self.assertEqual(re.search(rb'<main\b[^>]*>.*?</main>',current,re.S)[0],re.search(rb'<main\b[^>]*>.*?</main>',previous,re.S)[0],n)
    for pattern in [rb'<link\b[^>]*rel="canonical"[^>]*>',rb'<meta\b[^>]*name="robots"[^>]*>']:
     self.assertEqual(re.findall(pattern,current),re.findall(pattern,previous),n)
   else:self.assertEqual(current,previous,n)
 def test_ordering_fragments_scoped_and_valid(self):
  for p in (R/'assets/service-information').glob('ordering*.json'):
   d=json.loads(p.read_text());self.assertIn('html',d);self.assertNotIn('Standard service estimate: one week. Eligible Express:',d['html'])
   if d['route']in ['/services/curtains/','/services/mobile-fitting/','/uniforms-group-orders/']:
    for value in ['1–3 weeks','2–5 days','24–48 hours']:self.assertNotIn(value,d['html'],str(p))
if __name__=='__main__':unittest.main()
