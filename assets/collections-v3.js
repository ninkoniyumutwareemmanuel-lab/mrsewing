/* Collections V3: local filtering and static links; no storage or customer data. */
(() => {
  'use strict';
  const payload=JSON.parse(document.getElementById('showroom-data').textContent), designs=payload.designs;
  const $=id=>document.getElementById(id);let params=new URL(location.href).searchParams;
  const legacy=params.get('design') || (/^#design-(MS-\d+)$/.exec(location.hash)||[])[1];
  if(legacy){const d=designs.find(d=>d.id===legacy);if(d){const target=new URL(d.url,location.origin);target.search=location.search;target.hash=location.hash;location.replace(target.href);return;}}
  const normalize=s=>String(s).normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const compact=s=>normalize(s).replace(/[^a-z0-9]/g,'');
  // One immutable search index and one card per design. Keep the server's
  // first paint rather than replacing eager images while their requests load.
  const words=new Map(designs.map(d=>[d.id,normalize([d.id,d.name,d.gender==='unclassified'?'':d.gender,d.description,d.garmentType,...d.styles,...d.occasions,...d.colors].join(' ')).split(/[^a-z0-9]+/)]));
  const cards=new Map([...$('design-grid').children].map(node=>[node.dataset.id,node]));
  let garment=(params.get('garment')||'').slice(0,40);
  let gender=payload.defaultGender==='all'&&['all','men','women'].includes(params.get('gender'))?params.get('gender'):payload.defaultGender;
  let category=(params.get('galleryCategory')||'').slice(0,60);
  let state={q:(params.get('q')||'').slice(0,160),style:params.get('style')||'',occasion:params.get('occasion')||''},shown=12,matches=[];
  const el=(tag,text,attrs={})=>{const e=document.createElement(tag);if(text!==null)e.textContent=text;for(const [k,v]of Object.entries(attrs))e.setAttribute(k,v);return e;};
  function card(d){
    if(cards.has(d.id))return cards.get(d.id);
    const a=el('a',null,{class:'design-preview view-details-btn',href:d.url,'data-quotation-view':d.id}),i=d.images[0],p=el('picture',null);
    const sizes='(min-width: 1100px) 280px, (min-width: 600px) 30vw, calc((100vw - 52px) / 2)';
    if(i.avif)p.append(el('source',null,{type:'image/avif',srcset:i.avif,sizes}));
    const img=el('img',null,{'data-image-src':i.src,src:i.thumb,srcset:i.srcset,sizes,alt:i.alt,width:i.width,height:i.height,loading:'lazy',decoding:'async'});img.style.objectPosition=i.position;if(i.fit==='contain'){img.style.objectFit='contain';img.style.backgroundColor='#000';}p.append(img);
    a.append(p,el('span',d.name,{class:'show-card-copy'}),el('span',d.workmanship||'Design Inspiration',{class:'show-workmanship'}));const article=el('article',null,{class:'show-card','data-id':d.id});article.append(a,el('p','Made to order · quotation required',{class:'show-quotation-status'}));if(d.galleryReference)article.append(el('a','Design details',{class:'show-design-details',href:d.url}));if(!d.galleryReference)article.append(el('button','Request This Design',{type:'button',class:'home-button','data-quotation-design':d.id}));cards.set(d.id,article);return article;
  }
  function render(append=false){
    if(!append){shown=12;const q=compact(state.q),tokens=normalize(state.q).split(/[^a-z0-9]+/).filter(Boolean);matches=designs.filter(d=>(gender==='all'||d.gender===gender)&&(!garment||String(d.garmentType||'').toLowerCase()===garment.toLowerCase())&&(!category||(d.categoryIds||[]).includes(category))&&(!state.style||d.styles.includes(state.style))&&(!state.occasion||d.occasions.includes(state.occasion))&&(!q||compact(d.id)===q||tokens.every(t=>words.get(d.id).some(word=>word.startsWith(t)))));}
    const grid=$('design-grid'),visible=matches.slice(0,shown),wanted=new Set(visible.map(d=>d.id));
    // Remove only cards outside this page/filter, then move only out-of-order
    // nodes. The first visible photographs retain their loaded/decoding state.
    for(const node of [...grid.children])if(!wanted.has(node.dataset.id))node.remove();
    visible.forEach((d,index)=>{
      const node=card(d),img=node.querySelector('img');
      if(img){img.loading=index<4?'eager':'lazy';if(index===0)img.setAttribute('fetchpriority','high');else img.removeAttribute('fetchpriority');}
      if(grid.children[index]!==node)grid.insertBefore(node,grid.children[index]||null);
    });
    $('gallery-status').textContent=`${matches.length} designs · Showing ${Math.min(shown,matches.length)}`;
    document.querySelectorAll('.show-collection-links a').forEach(a=>{const u=new URL(a.href),value=u.searchParams.get('gender')||'all',type=u.searchParams.get('garment')||'',family=u.searchParams.get('galleryCategory')||'';if(family?family===category:!category&&value===gender&&type===garment)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
    const active=[category,state.style,state.occasion].filter(Boolean).length;document.querySelector('.show-filter-panel summary').textContent='Filters'+(active?' ('+active+')':'');
    if(legacy&&!designs.some(d=>d.id===legacy))$('gallery-status').textContent='This design is unavailable. Explore the collection below.';
    $('gallery-empty').hidden=matches.length>0;$('load-more').hidden=shown>=matches.length;
    if(!matches.length){const occasion=state.occasion.replace(/-/g,' ');$('gallery-empty').querySelector('p').textContent=occasion?'No verified '+occasion+' designs match this selection yet. Discuss your occasion with Mr Sewing or reset the filters.':'Try another search or explore the collection.';$('empty-enquiry').href='https://wa.me/250787411501?text='+encodeURIComponent('Hello Mr Sewing! I would like to discuss '+(occasion||'a tailoring design')+'.\n'+location.href);}
  }
  function apply(){const u=new URL(location.href);if(category)u.searchParams.set('galleryCategory',category);else u.searchParams.delete('galleryCategory');if(gender===payload.defaultGender)u.searchParams.delete('gender');if(!garment)u.searchParams.delete('garment');for(const [k,v]of Object.entries(state)){if(v)u.searchParams.set(k,v);else u.searchParams.delete(k);}if(u.href!==location.href)history.pushState(null,'',u);render();}
  for(const [key,id]of [['style','style-filter'],['occasion','occasion-filter']]){if(![...$(id).options].some(o=>o.value===state[key]))state[key]='';$(id).value=state[key];$(id).addEventListener('change',()=>{state[key]=$(id).value;apply();});}
  if($('category-filter')){$('category-filter').value=category;$('category-filter').addEventListener('change',()=>{category=$('category-filter').value;apply();});}
  $('design-search').value=state.q;let timer;$('design-search').addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(()=>{state.q=$('design-search').value;apply();},120);});
  function reset(){clearTimeout(timer);gender=payload.defaultGender;garment='';category='';if($('category-filter'))$('category-filter').value='';state={q:'',style:'',occasion:''};for(const id of ['design-search','style-filter','occasion-filter'])$(id).value='';apply();}
  $('clear-filters').addEventListener('click',reset);$('empty-clear').addEventListener('click',()=>{reset();$('design-search').focus();});
  $('load-more').addEventListener('click',()=>{const count=$('design-grid').children.length;shown+=12;render(true);$('design-grid').children[count]?.querySelector('a').focus({preventScroll:true});});
  addEventListener('popstate',()=>{clearTimeout(timer);params=new URL(location.href).searchParams;category=(params.get('galleryCategory')||'').slice(0,60);if($('category-filter'))$('category-filter').value=category;garment=(params.get('garment')||'').slice(0,40);gender=payload.defaultGender==='all'&&['all','men','women'].includes(params.get('gender'))?params.get('gender'):payload.defaultGender;state={q:(params.get('q')||'').slice(0,160),style:params.get('style')||'',occasion:params.get('occasion')||''};$('design-search').value=state.q;for(const [key,id]of [['style','style-filter'],['occasion','occasion-filter']]){if(![...$(id).options].some(o=>o.value===state[key]))state[key]='';$(id).value=state[key];}render();});
  // Static HTML contains every approved card for no-JS access. Enhance it only
  // after controls are ready, then use the same ordered source for every page.
  document.querySelector('.show-controls').hidden=false;render();
})();
