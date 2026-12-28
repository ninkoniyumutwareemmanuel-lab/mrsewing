"""Owner-cleared stock artwork is a reference, never completed work, stock merchandise or endorsement."""
from pathlib import Path
from html import escape
import json
ROOT=Path(__file__).resolve().parents[1]
def records():return json.loads((ROOT/'_data/stock-illustration-staging-2026-12-27.json').read_text())['images']
def curtain_gallery():
 from build_journey import project_picture
 cards=[]
 for p in records():
  if p['category']!='Curtains & Installation':continue
  w,h=p['web_dimensions'];photo={'src':'/'+p['path'],'width':w,'height':h,'alt':p['alt']+' Stock illustration, not a Mr Sewing installation.'}
  cards.append('<figure><a class="stock-illustration-photo" href="/'+escape(p['path'],quote=True)+'" aria-label="Open '+escape(p['title'],quote=True)+'">'+project_picture(photo,sizes='(min-width:1000px)360px,(min-width:700px)45vw,90vw')+'</a><figcaption><strong>'+escape(p['title'])+'</strong><p class="photo-provenance-label">Stock Illustration</p><details class="photo-information"><summary>Photo information &amp; credits</summary><p>Reference, not a completed Mr Sewing installation.</p><small>Photo: '+escape(p['photographer'])+' · <a href="'+escape(p['source_url'],quote=True)+'" rel="noopener">Source</a> · <a href="'+escape(p['license'],quote=True)+'" rel="noopener">License</a></small></details></figcaption></figure>')
 return '<div class="stock-curtain-illustrations" data-stock-curtain-illustrations>'+''.join(cards)+'</div>'
