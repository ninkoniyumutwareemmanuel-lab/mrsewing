"""Only the confirmed support-topic alias defect, with idempotent projection."""
from pathlib import Path
from html.parser import HTMLParser
from html import unescape
import sys,re
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'));from v103_corrections import decorate
for rel in ['index.html','_templates/homepage-sections.html','_templates/homepage-quotation.html']:
 s=(R/rel).read_text()
 for m in re.finditer(r'<select\b(?=[^>]*id="(?:supportTopic|quoteService)")[^>]*>.*?</select>',s,re.S):
  choices=[unescape(re.sub('<[^>]+>','',o)).strip()for o in re.findall(r'<option\b[^>]*>.*?</option>',m[0],re.S)]
  assert choices.count('Wedding & Ceremony Tailoring')==1,(rel,choices)
  assert not any(x in choices for x in ['Wedding Tailoring','Wedding & Civil Wedding Tailoring'])
  assert len(choices)==len(set(choices)),(rel,choices)
  assert all(any(key in x for x in choices)for key in ['Custom Tailoring','Alterations','Garment Care','Curtains','Uniforms','Event Textiles','Graduation','VIP','Express'])
 # Apply only this specific select projection repeatedly; all existing intake attributes retained.
 old=re.findall(r'<select\b(?=[^>]*id="(?:supportTopic|quoteService)")[^>]*>.*?</select>',s,re.S)
 new=re.findall(r'<select\b(?=[^>]*id="(?:supportTopic|quoteService)")[^>]*>.*?</select>',decorate(decorate(s,R/rel),R/rel),re.S)
 assert old==new,rel
print('PASS canonical wedding topic once;all other actual service options/intake preserved;repeated generator projection idempotent')
