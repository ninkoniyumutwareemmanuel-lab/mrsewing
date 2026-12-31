/* No provider transport: multi-piece enquiries cannot invent billable counts. */
import assert from 'node:assert/strict';
import {summarizeQuotation,recoverableQuotation} from '../scripts/edge/universal-quotation-engine.mjs';
import {quotationCatalogue as catalogue} from '../functions/_lib/universal-quotation-data.js';
globalThis.fetch=async()=>{throw Error('No external transport in this test');};
const item=(categoryId,quantity=6)=>({id:categoryId,kind:'garment',categoryId,quantity,designSource:'advice',fabric:{choice:'advice'},options:{priority:'standard'}});
for(const category of ['african-menswear','ankara','childrens-occasionwear','rwandan-traditional-wear','womens-kimonos','graduation-gowns-caps']){
 const selected=item(category),quote=summarizeQuotation([selected],catalogue);
 assert(quote.valid);assert.equal(quote.garmentQuantity,null);assert.equal(quote.manufacturedCountRequiresAssessment,true);assert.equal(quote.knownGarmentQuantity,0);assert.equal(quote.journey,'assessment');assert.equal(quote.discount,0);assert.equal(quote.amount,null);
 const restored=recoverableQuotation([selected],catalogue);assert.equal(restored[0].quantity,6);assert.equal(restored[0].categoryId,category);
 assert.equal(summarizeQuotation([{...selected,options:{groupOrder:true}}],catalogue).journey,'group');
}
assert.equal(summarizeQuotation([item('mens-shirts')],catalogue).journey,'group');
assert.equal(summarizeQuotation([item('womens-dresses',2)],catalogue).knownGarmentQuantity,2);
console.log('PASS six multi-piece categories held for staff count, explicit group routing, safe recovery and ordinary single-garment preservation; zero sends.');
