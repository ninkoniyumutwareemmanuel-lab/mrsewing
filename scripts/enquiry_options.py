"""Broad enquiry topics only; dedicated quotation capabilities remain scoped."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def options():return json.loads((ROOT/'_data/enquiry-service-options.json').read_text())['services']
def labels():return {r['id']:r['title']for r in options()}

def customer_client():
 from suit_references import categories,category_label
 import shared_components as shared
 return (ROOT/'_templates/enquiry-submission-guard.js').read_text()+'\n'+shared.menu_script()+'\n'+(ROOT/'_templates/customer-site.js').read_text().replace('/* enquiry-service-labels */{}',json.dumps(labels(),ensure_ascii=False)).replace('/* suit-category-labels */{}',json.dumps({c['id']:category_label(c)for c in categories()}))
