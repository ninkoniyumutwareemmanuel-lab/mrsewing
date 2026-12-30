import {acceptedTerms} from './terms-fixture.mjs';
/* V1.03.1: strict catalogue-owned photo recovery; no persistence of free text. */
import assert from 'node:assert/strict';
import {validateConfiguration,recoverableQuotation} from '../scripts/edge/universal-quotation-engine.mjs';
import {quotationCatalogue as catalogue} from '../functions/_lib/universal-quotation-data.js';
import {prepareUniversalQuotation} from '../functions/_lib/universal-quotation.js';
const d=catalogue.designs.find(x=>x.id==='MS-273');assert(d.images.length>=2);
const item={id:'private_customer_id_0000',kind:'garment',categoryId:'mens-shirts',designSource:'catalogue',designId:d.id,quantity:1,fabric:{choice:'advice'},cataloguePhoto:{designId:d.id,index:1},requirements:'PRIVATE NAME PHONE ADDRESS NOTE',options:{priority:'standard'}};
const valid=x=>{const r=validateConfiguration(x,catalogue);assert.equal(r.valid,true,JSON.stringify(r.errors));return r.value;};
const bad=x=>{assert.equal(validateConfiguration(x,catalogue).valid,false,JSON.stringify(x));assert.deepEqual(recoverableQuotation([x],catalogue),[]);};
valid(item);
const another={...item,id:'other',cataloguePhoto:{designId:d.id,index:0}};
const recovered=recoverableQuotation([item,another],catalogue);assert.equal(recovered.length,2);assert.deepEqual(recovered.map(x=>x.cataloguePhoto.index),[1,0]);assert.deepEqual(recovered.map(x=>x.id),['i1','i2']);assert.deepEqual(recoverableQuotation(JSON.parse(JSON.stringify(recovered)),catalogue),recovered);const raw=JSON.stringify(recovered);for(const banned of ['PRIVATE','requirements','NAME','PHONE','ADDRESS','private_customer','http','Selected design photograph'])assert(!raw.includes(banned));
for(const cataloguePhoto of [null,[],{},'https://example.invalid/photo',1,{designId:d.id,index:-1},{designId:d.id,index:d.images.length},{designId:d.id,index:1.5},{designId:d.id,index:'1'},{designId:d.id,index:true},{designId:d.id,index:Infinity},{designId:'MS-277',index:1},{designId:d.id,index:1,url:d.images[1].src},{designId:d.id,index:1,src:'https://example.invalid/personal'},{designId:d.id,index:1,requirements:'PRIVATE'},JSON.parse('{"designId":"MS-273","index":1,"__proto__":{}}')])bad({...item,cataloguePhoto});
for(const kind of ['alterations','garment-care','onsite'])bad({...item,kind});
for(const designSource of ['customer','advice']){const x={...item,designSource};delete x.designId;bad(x);}
const wrongCategory={...item,categoryId:'womens-skirts'};bad(wrongCategory);
for(const key of ['photoIndex','photoURL','selectedPhoto','cataloguePhotoURL'])assert.equal(validateConfiguration({...item,[key]:'https://example.invalid/PRIVATE'},catalogue).valid,false,'Strict item allowlist preserved');
const changed=structuredClone(catalogue);changed.designs.find(x=>x.id===d.id).images.splice(1);assert.equal(validateConfiguration(item,changed).valid,false,'No stale/out-of-range view');const held=structuredClone(catalogue);held.designs.find(x=>x.id===d.id).reviewOnly=true;assert.equal(validateConfiguration(item,held).valid,false,'Review fixture cannot become approved photo reference');
// Existing recovery records without a selected view remain valid and do not invent one.
const legacy={...item};delete legacy.cataloguePhoto;assert(!('cataloguePhoto'in recoverableQuotation([legacy],catalogue)[0]));
// Readback uses neutral categorical data only; user text remains transient.
const url=new URL(d.route,'https://mrsewingfashion.com');url.searchParams.set('viewPhoto',d.images[1].src);
const body={universalQuotation:{version:1,items:recovered},fields:{'Full Name':'Synthetic QA','Phone Number':'+250780000000',Country:'Rwanda',Location:'Synthetic Kigali'},termsAccepted:acceptedTerms,botcheck:'',requestId:crypto.randomUUID()};
const prepared=prepareUniversalQuotation(body,{host:'http://127.0.0.1:8010',now:Date.parse('2026-12-29T12:00:00Z')});assert(prepared.fields['Quotation Selection Matrix'].includes('Selected design photograph: '+url.href));
for(const cataloguePhoto of [{designId:d.id,index:999},{designId:'MS-277',index:0},{designId:d.id,index:1,url:'https://example.invalid'}])assert.throws(()=>prepareUniversalQuotation({...body,universalQuotation:{version:1,items:[{...item,cataloguePhoto}]}},{host:'http://127.0.0.1:8010',now:Date.now()}));
console.log('PASS per-item source-bound photo indices,full JSON recovery,old record compatibility,privacy,forged/foreign/held/obsolete/URL rejection,strict schema and mocked backend canonical link; no external sends');
