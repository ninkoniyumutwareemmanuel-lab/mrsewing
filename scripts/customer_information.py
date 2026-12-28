"""Shared owner-confirmed customer facts. No supplier costs or draft retail rates."""
import json,re
from pathlib import Path
from html import escape
ROOT=Path(__file__).resolve().parents[1]
def information():
 data=json.loads((ROOT/'_data/customer-information.json').read_text());texts=__import__('public_content').public_texts(__import__('customer_policies').facts()['texts'])
 for key,ref in [('timing','policyTailoringTime'),('alterationTiming','policyAlterationTime'),('careTiming','policyCareTime'),('suitPayment','policyDomesticPayment')]:data[key]=texts[ref]
 data['delivery']=' '.join(dict.fromkeys([texts['policyCustomDelivery'],texts['policyTransport']]))
 from commercial_policy import inclusions,fabrics
 for key in ['package','extras','higherCollections']:data[key]=inclusions()
 data['contents']='A two-piece suit is jacket and trousers; a three-piece adds a waistcoat. A shirt is included only in an explicitly priced suit-plus-shirt package.'
 data['priceScheduleStatus']=fabrics()
 return data
def cotton_table():
 from commercial_policy import ordinary_table
 return ordinary_table()

def historical_cotton_table():
 return '<div class="tw"><table class="price-table"><caption>Cotton standard suit base prices — RWF</caption><thead><tr><th scope="col">Standard suit</th><th scope="col">Base price (RWF)</th></tr></thead><tbody>'+''.join('<tr><th scope="row">'+escape(row['garment'])+'</th><td>'+format(row['priceRwf'],',')+'</td></tr>' for row in information()['cotton'])+'</tbody></table></div>'
def expand(text):
 data=information();data.update(__import__('public_content').public_texts(__import__('customer_policies').facts()['texts']));data['cotton_table']=cotton_table()
 if '{{fabricClass' in text:
  from fabric_classifications import public_summary
  data.update({token:public_summary(key) for token,key in [('fabricClassElegra','elegra'),('fabricClassPatternedSpecial','patterned-special'),('fabricClassClassification','classification'),('fabricClassPricing','pricing'),('fabricClassAvailability','availability')]})
 for key,value in data.items():
  if isinstance(value,str):text=text.replace('{{'+key+'}}',value)
 assert not re.search(r'{{\w+}}',text),text
 return text
