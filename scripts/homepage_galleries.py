"""Homepage projections of the existing publication-gated collection/project loaders."""
from html import escape
import math,re

def collection_items(gender):
 from build_collections import load
 from suit_references import categories,audience_designs,model
 designs=load()[0];labels=model()['references'];items=[];seen=set();eligible={}
 for category in categories():
  if category['gender']!=gender:continue
  for ident in category['designIds']:eligible.setdefault(ident,category['title'])
 # Shared publication order precedes the full-family photo projection.
 legacy=audience_designs(gender,designs,homepage=True)
 from universal_quotation import catalogue
 allowed={d['id']for d in catalogue()['designs']if d.get('galleryReference')and ('mens-suits'if gender=='men'else'womens-suits')in d['categoryIds']}
 from build_collections import ordered_designs
 combined={d['id']:d for d in legacy+[d for d in designs if d['id']in allowed]}
 for design in ordered_designs(list(combined.values())):
  for photo_index,photo in enumerate(design['images'][:1]):
   if photo['src'] in seen:continue
   seen.add(photo['src']);items.append({'id':design['id'],'photo':photo,'photoIndex':photo_index,'caption':labels.get(design['id'],{}).get('label') or design['name'],'category':eligible.get(design['id'],'Men’s Suits'if gender=='men'else'Women’s Suits'),'kind':'design'})
 return items

def project_items():
 from build_journey import projects
 from media_sorting import newest_first
 eligible=newest_first(projects())
 return [{'id':p['slug'],'photo':photo,'photoIndex':photo_index,'caption':p['title'],'category':'Completed Mr Sewing project','kind':'project'} for p in eligible for photo_index,photo in enumerate(p['images'])]

def completed_work_rail():
 """One manually browsed Home preview of the approved project photo families.

 Source order and the cover stay with project_items; a photograph never
 becomes another project or a billable design. Nothing is added to a quote.
 """
 from build_journey import project_picture
 from homepage_content import content
 items=project_items()
 if not items:return ''
 copy=content()['recentWork']
 cards=[]
 for item in items:
  photo=project_picture(item['photo'],sizes='(min-width: 1000px) 280px, (min-width: 761px) 30vw, 42vw')
  cards.append('<li class="home-work-tile" data-project="'+escape(item['id'],quote=True)+'" data-public-photo-index="'+str(item['photoIndex'])+'" data-photo-source="'+escape(item['photo']['src'],quote=True)+'"><a href="/our-work/'+escape(item['id'],quote=True)+'/" aria-label="'+escape(item['caption']+': '+item['photo']['alt'],quote=True)+'"><figure>'+photo+'</figure></a></li>')
 return ('<section id="made-by-mr-sewing" class="home-section home-completed-work" aria-labelledby="home-work-title"><div class="home-shell">'
         +'<div class="home-work-intro"><h2 id="home-work-title">'+escape(copy['title'])+'</h2><a class="home-all-projects" href="/our-work/">'+escape(copy['action'])+' <span aria-hidden="true">→</span></a></div>'
         +'<div class="home-work-controls" data-home-work-controls hidden><button type="button" data-work-direction="-1" aria-label="Previous completed-work photographs" aria-controls="home-work-photos"><span aria-hidden="true">←</span></button><button type="button" data-work-direction="1" aria-label="Next completed-work photographs" aria-controls="home-work-photos"><span aria-hidden="true">→</span></button></div>'
         +'<ul id="home-work-photos" class="home-work-rail" tabindex="0" aria-label="Completed Mr Sewing projects" aria-describedby="home-work-instructions">'+''.join(cards)+'</ul>'
         +'<p id="home-work-instructions" class="home-work-instructions home-visually-hidden">Swipe or use the arrow keys to explore completed-work photographs.</p></div></section>')

def gallery(items,name):
 from build_collections import picture
 from build_journey import project_picture
 if not items:return '<p>Approved photographs are being prepared. Explore the page below or discuss your preferences with our team.</p>'
 # Each identical half covers even the narrowest card width across the content shell.
 copies=max(1,math.ceil(1440/(174*len(items))));tiles=items*copies;groups=[]
 for group in range(2):
  cards=[]
  for n,item in enumerate(tiles):
   duplicate=bool(group or n>=len(items));photo=item['photo'];html=picture(photo) if item['kind']=='design' else project_picture(photo,sizes='(max-width:600px) 174px,260px')
   html=re.sub(r'sizes="[^"]*"','sizes="(max-width:600px) 174px,260px"',html)
   cards.append('<figure class="moving-gallery-card" data-photo-source="'+escape(photo['src'],quote=True)+'" data-reference="'+escape(item['id'],quote=True)+'" data-public-photo-index="'+str(item['photoIndex'])+'"'+(' aria-hidden="true"' if duplicate else '')+'>'+html+'<figcaption>'+escape(item['caption'])+'</figcaption></figure>')
  groups.append('<div class="moving-gallery-group"'+(' aria-hidden="true"' if group else '')+'>'+''.join(cards)+'</div>')
 return '<div class="moving-gallery" data-moving-gallery data-gallery-title="'+escape(name,quote=True)+'" role="region" tabindex="0" aria-keyshortcuts="Enter Space Escape" aria-label="'+escape(name,quote=True)+' photograph gallery"><button type="button" class="gallery-motion-control" data-gallery-motion-control aria-pressed="false">Pause moving photographs</button><div class="moving-gallery-track" style="--gallery-duration:'+str(len(tiles)*10)+'s">'+''.join(groups)+'</div></div>'

def suit_section():
 result='<section id="suit-collections" class="home-section suit-collections"><div class="home-shell"><div class="section-heading centered"><p class="home-eyebrow">Find your inspiration</p><h2>Explore Our <em>Suit Collections</em></h2><p>Discover men\'s and women\'s suit styles and find inspiration for your next outfit.</p></div>'
 for gender,title in [('men',"Men's Suits"),('women',"Women's Suits")]:
  text="Explore men's suits in Kigali, from single-breasted styles to three-piece tailoring and formalwear." if gender=='men' else "Find inspiration for women's suits in Kigali, including tailored trousers, skirt suits and three-piece styles."
  enquiry=''
  if gender=='women':
   from clothing_categories import reference_enquiry_prompt
   enquiry='<p class="reference-enquiry-prompt">'+escape(reference_enquiry_prompt())+'</p>'
  result+='<section class="collection-preview" aria-labelledby="'+gender+'-gallery-heading"><h3 id="'+gender+'-gallery-heading">'+escape(title)+'</h3><p>'+text+'</p>'+gallery(collection_items(gender),title)+enquiry+'<div class="section-action"><a class="home-button home-button-gold" href="/collections/?gender='+gender+'">View All '+escape(title)+'</a></div></section>'
 return result+'</div></section>'
def moments_gallery():
 return gallery(project_items(),'Completed Mr Sewing tailoring projects')+'<div class="section-action"><a class="home-button home-button-gold" href="/our-work/">Explore Our Work</a></div>'

def recent_work():
 """A compact proof preview from the same eligible project families, not references."""
 from build_journey import projects,project_picture
 from media_sorting import newest_first
 from homepage_content import content,heading
 copy=content()['recentWork']
 items=newest_first(projects())[:2]
 if not items:return ''
 cards=[]
 for project in items:
  photo=project_picture(project['images'][0],sizes='(min-width: 900px) 560px, 50vw')
  cards.append('<a class="home-work-card" href="/our-work/'+escape(project['slug'],quote=True)+'/"><figure>'+photo+'<figcaption><span>'+escape(copy['title'])+'</span><strong>'+escape(project['title'])+'</strong></figcaption></figure></a>')
 return '<section class="home-section home-work-preview" aria-labelledby="home-work-title"><div class="home-shell">'+heading(copy,'home-work-title')+'<div class="home-work-grid">'+''.join(cards)+'</div><div class="section-action"><a class="tailor-text-link" href="/our-work/">'+escape(copy['action'])+' →</a></div></div></section>'


def shop_category_section():
 from shop_release_hold import settings
 if not settings()['publicNavigation']:return ''
 from public_enquiries import approved,design_references
 from build_commerce import photo
 from shop_catalog import category_route,ordered
 products=ordered(approved()+design_references());cards=[]
 for category in ["Men's Suits","Women's Suits"]:
  candidates=[p for p in products if p['category']==category]
  if not candidates:continue
  p=candidates[0]
  cards.append('<a class="home-shop-category" href="'+category_route(category)+'">'+photo(p['images'][0])+'<h3>'+escape(category)+'</h3><span>Explore in the Shop →</span></a>')
 return '<section class="home-section home-shop-categories" aria-labelledby="home-shop-title"><div class="home-shell"><div class="section-heading centered"><p class="home-eyebrow">Mr Sewing Shop</p><h2 id="home-shop-title">Shop Suit Styles</h2><p>Explore photographs and enquire with our team. Availability and quotation require confirmation.</p></div><div class="home-shop-category-grid">'+''.join(cards)+'</div></div></section>'
