#!/usr/bin/env python3
"""Focused curtain build and additive shared discovery; no other page rewrites."""
import argparse,re
from pathlib import Path
from html import escape
from curtains import outputs, related_link
from site_seo import finalize, ROOT
from build_homepage import Section,render as home
from build_clean_urls import clean_document
from phase_two_pages import render_services
from site_shell import destination,link


def discovery(source):
 # Only add the approved destination to existing menus. Do not regenerate other
 # pages' layout, quotation data, metadata, policy, tracking or inline styles.
 header=re.search(r'<header\b[^>]*class="[^"]*homepage-header[^"]*"[^>]*>[\s\S]*?</header>',source)
 if header:
  markup=header[0]
  for tag,attr in [('li',('data-nav-group','services')),('details',('id','what-we-make'))]:
   parser=Section(markup,tag,attr);parser.feed(markup);part=parser.markup
   if not part or 'href="/services/curtains/"' in part:continue
   entry='<li'+(' class="nav-make-direct"' if tag=='details'else '')+'>'+link(destination('curtains'))+'</li>'
   offset=part.rfind('</ul>');assert offset>=0
   markup=markup.replace(part,part[:offset]+entry+part[offset:],1)
  source=source[:header.start()]+markup+source[header.end():]
 parser=Section(source,'section',('id','other-services'));parser.feed(source);part=parser.markup
 if part and 'data-curtains-related' not in part:source=source.replace(part,part[:-10]+related_link()+'</section>',1)
 return source


def generated():
 out={p:finalize(v,p) if p.suffix=='.html' else v for p,v in outputs().items()}
 out[ROOT/'index.html']=finalize(home(),ROOT/'index.html')
 out[ROOT/'services.html']=finalize(render_services(),ROOT/'services.html')
 return out


def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
 for path,value in generated().items():
  if args.check:
   assert path.is_file()and path.read_text()==value,'Stale focused curtain output: '+str(path.relative_to(ROOT))
  else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(value)
 p=ROOT/'services/index.html';value=clean_document('services.html')
 if args.check:assert p.read_text()==value,'Stale Services clean route'
 else:p.write_text(value)
 count=0
 for path in ROOT.rglob('*.html'):
  rel=path.relative_to(ROOT)
  if any(part.startswith('.')or part in {'_templates','_data','docs','tests','scripts','node_modules','artifacts','functions'}for part in rel.parts)or str(rel).startswith('terms-and-conditions'):continue
  text=path.read_text();new=discovery(text)
  if new!=text:
   count+=1
   if args.check:raise AssertionError('Stale shared curtain destination: '+str(rel))
   path.write_text(new)
 from build_public_routes import outputs as public
 p=ROOT/'sitemap.xml';value=public()[p]
 if args.check:assert p.read_text()==value,'Stale curtain sitemap'
 else:p.write_text(value)
 print('PASS: curtain page/assets, Home/Services, additive shared navigation/related discovery and sitemap; refreshed '+str(count)+' existing HTML shells.')

if __name__=='__main__':main()
