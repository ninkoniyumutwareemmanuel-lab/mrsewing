"""Bounded approved Home/directory/draft projection onto guarded owner-private output.

External manifests and draft originals stay outside source/export. No public build
hook,network,active consent change or inferred content publication permission.
"""
from pathlib import Path
from html import escape,unescape
import argparse,csv,json,re,hashlib
from PIL import Image
from commercial_policy import Edits
ROOT=Path(__file__).resolve().parents[1]
BUBU='/clothing/mens-nigerian-bubu-kaftans/'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rebase(source,route):
 # Copied shells used a root base:keep root-relative resources while making
 # hash/skip navigation local to the new page. Never rebase images to its folder.
 def root_reference(m):
  value=m[2]
  return m[1]+('/'+value if value and not value.startswith(('/','#'))and not re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:',value)else value)+'"'
 source=re.sub(r'((?:src|href|action)=")([^"]*)"',root_reference,source)
 def root_srcset(m):
  values=[]
  for item in m[2].split(','):
   bits=item.strip().split()
   if bits and not bits[0].startswith(('/','data:','http:','https:')):bits[0]='/'+bits[0]
   values.append(' '.join(bits))
  return m[1]+', '.join(values)+'"'
 source=re.sub(r'((?:srcset|data-image-srcset)=")([^"]*)"',root_srcset,source)
 source=re.sub(r'(<base\b[^>]*href=")[^"]*',lambda m:m[1]+route,source)
 return re.sub(r'(<a\b(?=[^>]*class="[^"]*skip-link)[^>]*href=")[^"]*',lambda m:m[1]+route+'#main-content',source)
def ensure_bubu_navigation(text):
 def fix(match):
  header=match[0]
  if BUBU not in header:
   header=re.sub(r'(<li><a\b(?=[^>]*href="/clothing/african-menswear/")[^>]*>African &amp; Nigerian-Style Menswear</a></li>)',lambda m:m[1]+'<li><a href="'+BUBU+'">Men’s Nigerian Bubu &amp; Kaftans</a></li>',header,count=1)
  return header
 return re.sub(r'<header\b[\s\S]*?</header>',fix,text,count=1)
def draft_html(markdown):
 # Deliberately render only the proposed document,never internal implementation/legal notes.
 text=markdown.split('## Proposed customer-facing document',1)[1].split('## Implementation and approval notes',1)[0].strip().removesuffix('---').strip();text=text.replace('while Collections and labelled illustrations','while Gallery and labelled illustrations')
 def inline(s):
  s=escape(s);s=re.sub(r'\[([^\]]+)\]\((/[^)]+)\)',r'<a href="\2">\1</a>',s);return re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s)
 blocks=[];toc=[]
 for block in re.split(r'\n\s*\n',text):
  if block.startswith('### '):
   title=block[4:].strip();ident='proposed-'+re.match(r'\d+',title)[0];toc.append((ident,title));blocks.append('<section aria-labelledby="'+ident+'"><h2 id="'+ident+'" tabindex="-1">'+inline(title)+'</h2>')
  else:blocks.append('<p>'+inline(block.replace('\n',' '))+'</p>')
 # Close sections at the next heading and at end without duplicating legal content.
 body=''.join(blocks);body=body.replace('<section aria-labelledby=','</section><section aria-labelledby=')[len('</section>'):]+('</section>'if toc else'')
 return '<main id="main-content" class="home-shell private-general-terms" tabindex="-1"><p class="private-draft-notice" role="note"><strong>PROPOSED PRIVATE REVIEW DRAFT — NOT EFFECTIVE.</strong> Prepared 29 December 2026. Owner approval of exact wording, version and effective date is pending. Existing agreements, consent and effective Terms are unchanged. No legal-compliance certification is claimed.</p><h1>General Terms &amp; Conditions — Proposed Review Draft</h1><p><a href="/terms-and-conditions/">Read the currently applicable agreement</a> · <a href="/privacy-policy/">Privacy Policy</a> · <a href="/refund-policy/">Refund Policy</a></p><nav aria-label="Draft contents"><ol>'+''.join('<li><a href="#'+i+'">'+escape(re.sub(r'^\d+\.\s*','',t))+'</a></li>'for i,t in toc)+'</ol></nav>'+body+'</main>'
def apply(site,manifest,audit,draft):
 site,manifest,audit,draft=map(lambda p:Path(p).resolve(),[site,manifest,audit,draft]);assert all(not p.is_relative_to(ROOT)for p in[site,manifest,audit,draft]);assert sha(audit)=='73a12b948ec97135e8e58e4c9739beffd108006763c04554daaf3c5473ebe351';assert sha(draft)=='66316f5d7a03d78578dda7f1f10dcac6ef82768fc7ec19d234295d4ca077ca31';assert(site/'robots.txt').read_text()=='User-agent: *\nDisallow: /\n'and"form-action 'none'"in(site/'_headers').read_text()
 data=json.loads((site/'assets/shared-photo-groups.json').read_text());groups=data['groups'];rows=list(csv.DictReader(manifest.open()));dest=site/'assets/owner-private-home-cards';dest.mkdir(exist_ok=True);allowed={Path(r[k]).name for r in rows for k in ['asset','preview']};assert all(p.name in allowed for p in dest.iterdir());illustrations={};references={};account=[]
 def find(path):
  hits=[(g,i)for g in groups for i in g['images']if path in [i['src'],i.get('preview'),i.get('thumb')]]
  if not hits:
   file=site/path.lstrip('/');assert path=='/hero-vip-services.webp'and file.is_file(),('Exact reviewed image missing',path);im=Image.open(file);return dict(src=path,preview=path,width=im.width,height=im.height,alt='Illustrative personal consultation setting with suit mannequin and tailoring accessories.'),dict(id='existing-illustration-'+hashlib.sha256(path.encode()).hexdigest()[:12],kind='illustration',existingIllustration=True)
  g,i=hits[0];return dict(i),g
 for r in rows:
  src=manifest.parent/r['asset'];small=manifest.parent/r['preview'];assert sha(src)==r['asset_sha256']and sha(small)==r['preview_sha256'];assert r['public_release_approved']=='False';sm=dest/small.name;sm.write_bytes(small.read_bytes());im=Image.open(src);assert not im.getexif()and not im.info.get('xmp')
  if r['kind']=='illustration':
   z=dest/src.name;z.write_bytes(src.read_bytes());image=dict(src='/'+z.relative_to(site).as_posix(),preview='/'+z.relative_to(site).as_posix(),thumb='/'+sm.relative_to(site).as_posix(),width=im.width,height=im.height,alt=r['alt'],viewLabel=r['alt'],fit='contain',position='center');g=dict(id='v102-home-illustration-'+r['id'],kind='illustration',name=r['title'],description=r['provenance'],provenanceLabel='AI-assisted illustration · not actual Mr Sewing people,premises or work',route='/',images=[image],categoryIds=[],privateReviewOnly=True,publicReleaseApproved=False);groups.append(g);illustrations[r['id']]=(image,g)
  else:
   matches=[(g,i)for g in groups for i in g['images']if i.get('candidateId')=='HOME-'+r['id']];assert len(matches)==1;g,image=matches[0];references[r['id']]=(dict(image),g)
  image=illustrations[r['id']][0]if r['kind']=='illustration'else references[r['id']][0];image['srcset']='/'+sm.relative_to(site).as_posix()+' 480w, '+image['src']+' 864w';image['preview']='/'+sm.relative_to(site).as_posix();image['thumb']=image['preview']
  account.append(dict(id=r['id'],kind=r['kind'],group=g['id'],assetSHA256=r['asset_sha256'],source=r['source_sha256'],sourcePublicApproval=False))
 # Source photo dictionary overrides are exact paths from the owner audit.
 overrides={
 '/clothing/womens-trousers/':('new','album-276-white'),'/clothing/childrens-occasionwear/':('ai','childrens-occasionwear'),'/clothing/ankara/':('new','album-326-white'),'/clothing/bomber-jackets/':('new','album-158-white'),
 '/uniforms-group-orders/':('path','/assets/owner-private-candidates/67c1931aaaa132e4413f-thumb.webp'),'/clothing/womens-dresses/':('path','/assets/owner-private-candidates/a81eeeeef5fec7ef1b88-thumb.webp'),'/clothing/rwandan-traditional-wear/':('path','/assets/owner-private-candidates/3ed7c1636ca2671d027b-thumb.webp'),'/clothing/womens-kimonos/':('path','/assets/owner-private-candidates/058b7b14200c29dba54b-thumb.webp'),'/clothing/womens-jumpsuits/':('path','/assets/owner-private-candidates/1bbf83a9dfa679e45974-thumb.webp'),
 '/clothing/african-menswear/':('path','/assets/images/pale-yellow-geometric-embroidered-agbada-front-black-studio-320.9be63bd98e.webp'),'/services/wedding-tailoring/':('path','/assets/images/v1-review-19-coordinated-black-tuxedos-with-white-and-yellow-ceremony-dresses-white-studio-320.8a407734d7.webp'),
 '/services/custom-tailoring/':('ai','custom-tailoring'),'/services/express-tailoring/':('ai','express-tailoring'),'/services/mobile-fitting/':('ai','on-site-service')}
 # A single complete outfit reference,not the five-look montage.
 outfit=next(g for g in groups if g['id']=='MS-225');overrides['/clothing/complete-outfits/']=('group','MS-184')
 for route,service,option in[('/services/alterations/','alterations','shortening'),('/services/garment-care/','garment-care','washing-cleaning')]:
  g=next(g for g in groups if g['kind']=='illustration'and service in g['id']and(option in g['id']or service=='garment-care'))
  overrides[route]=('group',g['id'])
 cards=[];cardproof=[];auditrows=list(csv.DictReader(audit.open()));assert len(auditrows)==32;auditrows.append(dict(title='Men’s Nigerian Bubu & Kaftans',route=BUBU,asset=outfit['images'][0]['src']))
 for r in auditrows:
  route=r['route'];typ,key=overrides.get(route,('path',r['asset']));assert(site/route.strip('/')/'index.html').is_file(),route
  if typ=='new':image,g=references[key]
  elif typ=='ai':image,g=illustrations[key]
  elif typ=='group':g=next(g for g in groups if g['id']==key);image=dict(g['images'][0])
  else:image,g=find(key)
  scope='Illustrative service presentation'if g.get('existingIllustration')else'AI-assisted illustration'if g['kind']=='illustration'else'Stock illustration — not completed Mr Sewing work'if g.get('stockIllustration')else'Design inspiration'if g['kind']=='design'else'Owner-private work reference'if g.get('privateReviewOnly')else'Made by Mr Sewing'
  alt=scope+': '+image['alt'];small=image.get('preview',image['src']);ss=image.get('srcset','');cards.append('<li><a data-home-service-choice href="'+escape(route,quote=True)+'"><img src="'+escape(small,quote=True)+'"'+(' srcset="'+escape(ss,quote=True)+'"'if ss else'')+' sizes="(max-width:760px)44vw,(max-width:1100px)30vw,240px" width="'+str(image['width'])+'" height="'+str(image['height'])+'" loading="lazy" decoding="async" data-no-photo-viewer alt="'+escape(alt,quote=True)+'"><strong>'+escape(r['title'])+'</strong><span class="home-highlight-kind">'+escape(scope)+'</span></a></li>');cardproof.append(dict(title=r['title'],route=route,group=g['id'],photo=image['src'],display=small,alt=alt,kind=g['kind'],destinationExists=True))
 home=site/'index.html';text=home.read_text();text=Edits(text,lambda t,a:'<ul class="home-service-choice-grid">'+''.join(cards)+'</ul>'if t=='ul'and'home-service-choice-grid'in a.get('class','')else None).result();home.write_text(text)
 # Add these existing destinations to the actual directory body,not just header links.
 p=site/'services/index.html';s=p.read_text();links='<nav data-v102-additional-directory aria-label="Additional garment and textile services"><ul><li><a href="/services/event-textiles/">Event Textiles &amp; Table Covers</a></li><li><a href="/clothing/made-in-rwanda-shirts/">Made in Rwanda Shirts</a></li><li><a href="/clothing/womens-skirts/">Women’s Skirts</a></li><li><a href="'+BUBU+'">Men’s Nigerian Bubu &amp; Kaftans</a></li></ul></nav>';assert'data-v102-additional-directory'not in s;s=s.replace('</main>',links+'</main>',1);p.write_text(s)
 # Preserve existing header;one reachable child entry beside African Menswear.
 for p in site.rglob('*.html'):
  text=ensure_bubu_navigation(p.read_text())
  if p==site/BUBU.strip('/')/'index.html':text=rebase(text,BUBU)
  p.write_text(text)
 # Related link inside African category's existing content.
 p=site/'clothing/african-menswear/index.html';text=p.read_text();text=text.replace('</main>','<p class="home-shell"><a href="'+BUBU+'">Explore Men’s Nigerian Bubu &amp; Kaftans</a> — loose wide-sleeve references,distinct from Agbada layers and fitted senator styling.</p></main>',1);p.write_text(text)
 # Private draft has no effective date/version activation,no active consent/PDF change.
 route='/review/general-terms-proposed/';p=site/route.strip('/')/'index.html';assert not p.exists();p.parent.mkdir(parents=True);shell=(site/'about/index.html').read_text();s=Edits(shell,lambda t,a:draft_html(draft.read_text())if t=='main'else None).result();s=re.sub(r'<title>.*?</title>','<title>Proposed General Terms — Private Review, Not Effective | Mr Sewing</title>',s);s=re.sub(r'(<link\b[^>]*rel="canonical"[^>]*href=")[^"]+',lambda m:m[1]+'https://mrsewingfashion.com'+route,s);s=re.sub(r'<script[^>]*type="application/ld\+json"[^>]*>.*?</script>','',s,flags=re.S)
 from site_seo import _replace_meta
 for key,value in[('description','Private proposed general terms for owner review;not effective,not a legal-compliance certification.'),('og:title','Proposed General Terms — Not Effective'),('twitter:title','Proposed General Terms — Not Effective'),('og:description','Private draft for review;existing agreements and consent unchanged.'),('twitter:description','Private draft for review;existing agreements and consent unchanged.'),('og:url','https://mrsewingfashion.com'+route)]:s=_replace_meta(s,key,value,property=key.startswith('og:'))
 s=rebase(s,route);s=s.replace('</head>','<style>.private-general-terms{max-width:850px;overflow-wrap:anywhere;padding-bottom:8rem}.private-general-terms h2{scroll-margin-top:8rem}.private-general-terms p{line-height:1.75}.private-draft-notice{border:1px solid #caa64e;padding:1rem}.private-general-terms nav a{display:inline-block;padding:.5rem 0;min-height:32px}</style></head>',1);p.write_text(s)
 for n in ['index.html','services/index.html']:
  p=site/n;s=p.read_text();s=s.replace('</footer>','<p class="private-review-terms-link"><a href="'+route+'">Proposed General Terms — private draft,not effective</a></p></footer>',1);p.write_text(s)
 (site/'assets/shared-photo-groups.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
 result=dict(status='APPLIED_PENDING_BROWSER',homepageCards=cardproof,homeManifestItems=account,newIllustrations=4,designReferencePhotos=8,referenceFamilies=4,privateTermsRoute=route,draftOriginalSHA256=sha(draft),draftCustomerCopyOnly=True,effectiveTermsChanged=False,sourceNoSendGuardPreserved=True)
 (site.parent/'V102_COMPLETION_PROJECTION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('Applied33accuratehomecards,4illustrations/8references,directory/Bubu link,guarded proposedTerms only')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--site',required=True);p.add_argument('--manifest',required=True);p.add_argument('--audit',required=True);p.add_argument('--draft',required=True);a=p.parse_args();apply(a.site,a.manifest,a.audit,a.draft)
