import {acceptedTerms} from './terms-fixture.mjs';
import assert from 'node:assert/strict';
import {prepareUniversalQuotation} from '../functions/_lib/universal-quotation.js';
import {quotationCatalogue as catalogue} from '../functions/_lib/universal-quotation-data.js';
globalThis.fetch=async()=>{throw Error('No real network transport allowed');};
const design=catalogue.designs.find(d=>d.categoryIds.includes('mens-suits'));
const item={id:'v1-group',kind:'garment',categoryId:'mens-suits',designSource:'catalogue',designId:design.id,quantity:6,fabric:{choice:'advice'},options:{priority:'standard',groupOrder:true},requirements:'Synthetic garment specification'};
const group={organisationName:'Synthetic institution',organisationType:'Academic group',contactRole:'Synthetic coordinator',measurementArrangements:'Sizes assessed individually',garmentSpecifications:'Six gowns;caps separately specified',sizeList:'Synthetic size list',logoRequirements:'Discuss logo permission and method',fabricPreference:'Confirm fabric suitability',sampleReference:'https://example.invalid/sample',location:'Synthetic Kigali',requestedCompletionDate:'2027-06-01',requirements:'No actual order'};
const body=()=>({universalQuotation:{version:1,items:[structuredClone(item)]},fields:{'Full Name':'Synthetic V1 QA','Phone Number':'+250780000000','Email Address':'synthetic@example.invalid',Country:'Rwanda',Location:'Synthetic Kigali'},groupDetails:structuredClone(group),termsAccepted:acceptedTerms,botcheck:'',requestId:crypto.randomUUID()});
const context={host:'127.0.0.1',now:Date.parse('2026-12-28T12:00:00Z')};
const result=prepareUniversalQuotation(body(),context);assert.equal(result.quotation.journey,'group');assert.equal(result.quotation.paymentEnabled,false);
for(const k of ['garmentSpecifications','sizeList','logoRequirements','fabricPreference','sampleReference','location']){assert.equal(result.normalized.group[k],group[k]);assert(result.fields['Group Requirements'].includes(group[k]));assert(!JSON.stringify(result.quotation).includes(group[k]));}
for(const sample of ['javascript:alert(1)','data:text/html,unsafe','ftp://example.invalid/test','https://user:pass@example.invalid/']){const b=body();b.groupDetails.sampleReference=sample;assert.throws(()=>prepareUniversalQuotation(b,context));}
for(const patch of [{sizeList:'x'.repeat(1001)},{sampleReference:'x'.repeat(501)},{forgedPaid:true}]){const b=body();Object.assign(b.groupDetails,patch);assert.throws(()=>prepareUniversalQuotation(b,context));}
console.log('PASS V1 group specifications/sizes/logo/fabric/sample/location reconstruction; unsafe links/oversize/unknown keys rejected; no network or payment');
