"""Bounded owner-approved Gallery wording, year range and FAQ order projection."""
import re
from pathlib import Path
from commercial_policy import Edits
ROOT=Path(__file__).resolve().parents[1]
FAQ_IDS=['tailoring-timing','measure-options','online-measurements','production-start','cotton-prices','measure-prepare','delivery-arrangements','own-fabric']
def decorate(source,path):
 if any(x in Path(path).parts for x in ['terms-and-conditions','privacy-policy','refund-policy','staff']):return source
 for a,b in [('Explore Our Outfits','Explore Gallery'),('Explore our outfits','Explore Gallery'),('Explore Outfits','Explore Gallery'),('Outfits —','Gallery —'),('>Outfits<','>Gallery<'),('Outfits contains','Gallery contains'),('"name":"Outfits"','"name":"Gallery"'),('"name": "Outfits"','"name": "Gallery"')]:source=source.replace(a,b)
 # Owner replaces the Home browsing menu detour with the existing Gallery.
 def hero(m):return re.sub(r'\sdata-nav-open="what-we-make"','',m[0]).replace('href="/#what-we-make"','href="/collections/"').replace('Explore Clothing Designs','Explore Gallery')
 source=re.sub(r'<a\b[^>]*>Explore Clothing Designs</a>',hero,source)
 # Preserve owner identity and static2026 fallback; runtime updates only this year span.
 source=re.sub(r'(?P<prefix>&copy;\s*|©\s*)2026(?=\s+NINKONIYUMUTWARE)',lambda m:m['prefix']+'<span data-copyright-year data-start-year="2026">2026</span>',source)
 if 'id="custom-tailoring-faqs"'in source:
  from service_homepages import faq_section
  replacement=faq_section(FAQ_IDS,'Custom Tailoring FAQs','custom-tailoring-faqs')
  source=Edits(source,lambda tag,a:replacement if tag=='section'and (a.get('id')=='custom-tailoring-faqs'or a.get('aria-labelledby')=='custom-tailoring-faqs')else None).result()
 return source
