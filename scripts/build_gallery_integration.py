"""Bounded manifest gallery projection; preserve existing page shells and other batches."""
import argparse,json,re
from pathlib import Path
from build_collections import ROOT,load,render,render_design,design_route,public_data,json_script
from commercial_policy import Edits
from phase_two_pages import render_category
from universal_quotation import catalogue,outputs as quotation_outputs
from shared_review_ui import outputs as shared_outputs
from site_seo import finalize

def section(source,choose):
 parser=Edits(source,lambda t,a:'' if t=='section' and choose(a)else None)
 assert len(parser.changes)==1,'Expected one existing gallery section'
 start,end,_=parser.changes[0];return source[start:end],start,end

def gallery_category_links(source):
 # Local garment links use garment identity, not a gender-only filter that now includes shirts/blazers.
 for audience in ('men','women'):
  source=source.replace('href="/collections/?gender='+audience+'"','href="/collections/?galleryCategory='+audience+'s-suits"')
 return source

def outputs(design_ids=None):
 designs,inventory=load();model=catalogue();out={}
 # Reuse authoritative same-garment aliases; keep all historical detail URLs.
 designs=[d for d in designs if d['id'] not in model['designAliases']]
 # Replace only gallery sections in existing approved category shells, not their content/nav/metadata.
 for c in model['categories']:
  files=[ROOT/c['route'].strip('/')/'index.html']
  if c['id']in ('mens-suits','womens-suits'):files.append(ROOT/('mensuits.html'if c['id']=='mens-suits'else'womensuits.html'))
  if not any(d.get('galleryReference')and d['id']in c['designIds']for d in model['designs']):continue
  new,_,_=section(render_category(c,model),lambda a:a.get('id')=='designs')
  for p in files:
   old=p.read_text();_,a,b=section(old,lambda a:a.get('id')=='designs');out[p]=old[:a]+new+old[b:]
 # Existing Outfits/showroom route, existing filtering controller and sections.
 raw=render('collections.html','all','Design References',designs);new,_,_=section(raw,lambda a:'show-browser'in a.get('class',''))
 categories={d['id']:d['categoryIds'] for d in model['designs']}
 payload=json_script({'designs':[{**public_data(d),'categoryIds':categories.get(d['id'],[])}for d in designs],'defaultGender':'all'})
 from html import escape
 category_filter='<label for="category-filter">Garment category<select id="category-filter"><option value="">All garment categories</option>'+''.join('<option value="'+c['id']+'">'+escape(c['name'])+'</option>'for c in model['categories']if c['designIds'])+'</select></label>'
 new=new.replace('<div class="show-filter-options">','<div class="show-filter-options">'+category_filter,1)
 for p in [ROOT/'collections.html',ROOT/'collections/index.html']:
  old=p.read_text();_,a,b=section(old,lambda a:'show-browser'in a.get('class',''));s=old[:a]+new+old[b:]
  s=re.sub(r'(<script id="showroom-data" type="application/json">).*?(</script>)',lambda m:m[1]+payload+m[2],s,flags=re.S)
  # Owner freezes existing structured data; visual intake order may differ (Dot-led SEO follow-up).
  out[p]=gallery_category_links(s)
 # New details use the same established template and native quote flow. Existing detail routes untouched.
 for d in designs:
  if d.get('galleryReference')and(design_ids is None or d['id']in design_ids):
   p=ROOT/design_route(d).strip('/')/'index.html';text=finalize(render_design(d,designs),p)
   if p.exists():
    existing=p.read_text()
    # Dot-led SEO is frozen even when approved visible variant descriptions change.
    for pattern in [r'<title\b[^>]*>.*?</title>',r'<meta\b[^>]*>',r'<link\b[^>]*rel="canonical"[^>]*>',r'<script type="application/ld\+json">.*?</script>']:
     prior=re.findall(pattern,existing,re.S);current=re.findall(pattern,text,re.S);assert len(prior)==len(current),'Metadata shape requires explicit review: '+str(p)
     values=iter(prior);text=re.sub(pattern,lambda m:next(values),text,flags=re.S)
   out[p]=text
 out.update(quotation_outputs())
 shared=shared_outputs();out[ROOT/'assets/shared-photo-groups.json']=shared[ROOT/'assets/shared-photo-groups.json']
 # Existing sitemap files remain frozen under the owner's visual-only scope.
 return out

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
 # Reuse the existing publication-gated request reference projection, without rebuilding forms.
 from selected_designs import design_media
 refs={ident:{'name':d['name'],'image':d['image'],'route':d['route'],'audience':d['category'],'images':d['images']}for ident,d in design_media().items()}
 # Preserve existing records/legacy fields; add only newly approved identities.
 path=ROOT/'_data/request-reference-allowlist.json';existing=json.loads(path.read_text());existing.update({i:d for i,d in refs.items()if i not in existing})
 text=json.dumps(existing,ensure_ascii=False,indent=2)+'\n'
 if args.check:assert path.read_text()==text,'Stale reference allowlist'
 else:path.write_text(text)
 out=outputs()
 for p,s in out.items():
  if args.check:assert p.exists()and p.read_text()==s,'Stale gallery output '+str(p.relative_to(ROOT))
  else:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
 print('PASS bounded gallery projection',len(out),'outputs; existing shells and genuine project pages retained')
if __name__=='__main__':main()
