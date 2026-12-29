"""Broad enquiry topics only; dedicated quotation capabilities remain scoped."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def options():return json.loads((ROOT/'_data/enquiry-service-options.json').read_text())['services']
def labels():return {r['id']:r['title']for r in options()}
