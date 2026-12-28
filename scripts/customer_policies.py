"""Single owner-approved public fact source; no private management material."""
import json
from html import escape
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def facts():
 from commercial_policy import apply_facts
 return apply_facts(json.loads((ROOT/'_data/customer-policy-facts.json').read_text()))

def sections(service):
 f=facts();f['texts']=__import__('public_content').public_texts(f['texts']);rows=[]
 if service in ['custom-tailoring','alterations','garment-care']:rows.append(('timing','Service Turnaround',f['texts'][f['services'][service]['timingTextKey']]))
 if service in ['custom-tailoring','alterations','garment-care']:rows.append(('charges','Express, after-hours and overnight',f['texts']['policyCharges']))
 if service=='custom-tailoring':
  rows.append(('prices','Standard qualities and starting quotations',f['texts']['policySuitPrices']))
  rows.append(('children','Children’s tailoring',f['texts']['policyChildren']+' '+f['texts']['policyParentChild']))
  rows.extend([('payments','Payments before production and release',' '.join(f['texts'][k] for k in ['policyDomesticPayment','policyInternationalPayment','policyPaymentVerification'])),('fabric','Customer-supplied fabric and design references',f['texts']['policyOwnFabric'])])
 if service in ['custom-tailoring','alterations']:rows.append(('corrections','Fitting and workmanship concerns','Report concerns promptly, preferably through official WhatsApp. The reporting guidance is within 72 hours after receipt or collection without limiting applicable customer rights. Mr Sewing assesses its own errors, corrects feasible errors without an additional tailoring charge and may provide a company-funded remake if proper correction is impossible. Customer-supplied measurement errors require an assessment; a replacement may need a separate quotation.'))
 if service in ['alterations','garment-care']:rows.append(('payment','Payment and garment assessment','Payment and balance arrangements are confirmed in your quotation before work starts. Full payment is required before release. Inspection determines suitability, work and the final price; not every garment or treatment can be accepted.'))
 if service in ['custom-tailoring','alterations','garment-care']:rows.append(('transport','Collection and delivery',f['texts']['policyCustomDelivery'] if service=='custom-tailoring' else f['texts']['policyTransport']))
 if service=='mobile-fitting':rows.append(('mobile','Choose the appropriate mobile service',' '.join(f['texts'][k] for k in ['policyMobileMeasurement','policyMobileConsultation','policyMobileAssistance'])))
 if service in ['mobile-fitting','vip']:rows.append(('vip','Individually quoted VIP assistance',f['texts']['policyVIP']))
 return rows

def render(service):
 out=[]
 for id,title,text in sections(service):
  content='<p>'+escape(text)+'</p>'
  out.append('<section class="release-section" id="service-info-'+id+'"><h2>'+escape(title)+'</h2>'+content+'</section>')
 return ''.join(out)
