/* Test generated priority hints against the exact ordered public registry. */
'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),cp=require('node:child_process'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const result=cp.spawnSync(process.env.PYTHON||'python3',['-c','import sys,json;sys.path.insert(0,"scripts");from build_collections import load,public_data,gallery_preloads;d=load()[0];print(json.dumps({"hint":gallery_preloads(d),"designs":[public_data(x) for x in d]}))'],{cwd:root,encoding:'utf8',env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}});
if(result.error)throw Error('Gallery builder subprocess unavailable: '+result.error.code);
assert.equal(result.status,0,String(result.stderr||'').slice(-1000));
const data=JSON.parse(result.stdout);
const source=data.hint.replace(/^<script[^>]*>/,'').replace(/<\/script>$/,'');
function hints(query='',hash=''){
 const links=[];
 vm.runInNewContext(source,{location:{href:'https://example.test/collections/'+query+hash,hash},URL,document:{createElement:()=>({attrs:{},setAttribute(k,v){this.attrs[k]=v;}}),head:{append:link=>links.push(link)}}});
 return links;
}
for(const gender of ['all','men','women']){
 const links=hints(gender==='all'?'':'?gender='+gender);const first=data.designs.find(d=>gender==='all'||d.gender===gender);
 assert.equal(links.length,first?1:0);if(!first)continue;
 assert.equal(links[0].attrs.imagesrcset,first.images[0].avif||first.images[0].srcset);
 assert.equal(links[0].attrs.fetchpriority,'high');assert.equal(links[0].rel,'preload');assert.equal(links[0].as,'image');
 assert(!('href' in links[0]),'No mismatched fallback double download');
}
for(const query of ['?q=navy','?style=double-breasted','?occasion=wedding','?garment=coat','?design=MS-031'])assert.equal(hints(query).length,0);
assert.equal(hints('','#design-MS-031').length,0);assert.equal(hints('?utm_source=google').length,1);
assert.equal(hints('?gender=__proto__')[0].attrs.imagesrcset,hints()[0].attrs.imagesrcset);
console.log('PASS: generated first-image responsive hint matches ordered/gender-correct public registry; advanced/search/legacy contexts do not preload an unrelated photo.');
