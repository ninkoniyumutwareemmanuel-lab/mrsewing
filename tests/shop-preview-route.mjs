import fs from 'node:fs';import assert from 'node:assert/strict';
const imp=p=>import('data:text/javascript;base64,'+fs.readFileSync(p).toString('base64'));
const{pages}=await imp('functions/_lib/shop-preview-pages.js'),{handlePreview}=await imp('functions/_lib/shop-preview-handler.js');
const legacy=JSON.parse(fs.readFileSync('_data/shop-public-enquiries.json')).products.length;
const references=JSON.parse(fs.readFileSync('_data/collection-designs.json')).designs.filter(d=>d.shopEnquiry?.enabled===true);
assert.equal(legacy,26,'current fingerprint-approved enquiry displays; not stock or sale publication');
for(const id of ['MS-174','MS-175','MS-176'])assert(references.some(d=>d.id===id),'Preserve approved women’s reference '+id);
assert.equal(new Set(references.map(d=>d.id)).size,references.length,'One canonical entry per design');
for(const design of references){
 assert.equal(design.published,true);assert.equal(design.rightsStatus,'approved');
 assert.equal(design.shopEnquiry.approval?.approved,true);
 assert.equal(design.shopEnquiry.availability,'Available on Backorder');
}
const expected=legacy+references.length;
const next=()=>new Response('normal published-only shop',{status:404});
for(const host of ['mrsewing-staging.pages.dev','abc.mrsewing-staging.pages.dev']){
 const r=await handlePreview({request:new Request('https://'+host+'/shop/'),next},pages);assert.equal(r.status,200);const text=await r.text();assert.equal((text.match(/class="product-card draft-card"/g)||[]).length,expected);assert.match(r.headers.get('X-Robots-Tag'),/noindex/);assert.equal(r.headers.get('Cache-Control'),'no-store');
 for(const route of Object.keys(pages)){const q=await handlePreview({request:new Request('https://'+host+route),next},pages);assert.equal(q.status,200);}
}
for(const host of ['mrsewingfashion.com','www.mrsewingfashion.com','evil-mrsewing-staging.pages.dev','mrsewing-staging.pages.dev.evil.com','other.pages.dev']){const r=await handlePreview({request:new Request('https://'+host+'/shop/'),next},pages);assert.equal(await r.text(),'normal published-only shop');}
assert.equal((await handlePreview({request:new Request('https://mrsewing-staging.pages.dev/shop/cart/'),next},pages)).status,404);
assert.equal((await handlePreview({request:new Request('https://mrsewing-staging.pages.dev/shop/',{method:'POST'}),next},pages)).status,404);
console.log('PASS server route: '+expected+' approved legacy/reference enquiry cards, '+Object.keys(pages).length+' preview routes, 2 staging hosts;5 nonstaging hosts fall through;cart/POST unchanged;noindex/no-store');
