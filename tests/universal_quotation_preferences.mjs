import {acceptedTerms} from './terms-fixture.mjs';
/* Isolated schema/provider-field checks. No external transport is permitted. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {customizationFields,validateConfiguration,summarizeQuotation,recoverableQuotation} from '../scripts/edge/universal-quotation-engine.mjs';
import {prepareUniversalQuotation} from '../functions/_lib/universal-quotation.js';
import {quotationCatalogue as catalogue} from '../functions/_lib/universal-quotation-data.js';

globalThis.fetch=async()=>{throw Error('External transports are forbidden.');};
const clone=value=>structuredClone(value);
const garment=(categoryId='mens-shirts',patch={})=>({id:'g1',kind:'garment',categoryId,designSource:'advice',quantity:1,fabric:{choice:'advice'},...patch});
const valid=item=>{const result=validateConfiguration(item,catalogue,{submission:true});assert.equal(result.valid,true,result.errors.join('; '));return result.value;};
const invalid=item=>assert.equal(validateConfiguration(item,catalogue,{submission:true}).valid,false,JSON.stringify(item));
// V1.04 owner explicitly requires fastening and piece-count as separate, bounded axes.
const expected={
 'mens-shirts':['collar','cuff','sleeve','fit'],
 'womens-shirts-blouses':['collar','cuff','sleeve','fit','neckline','silhouette'],
 'mens-trousers':['fit','waist','leg','pleats'],
 'womens-trousers':['fit','waist','leg','pleats'],
 'mens-suits':['fit','lapel','fastening','suitPieces'],
 'womens-suits':['fit','lapel','fastening','neckline','silhouette','suitPieces'],
 'jackets-separates':['fit','lapel','fastening'],
 'complete-outfits':[], 'uniforms-group-orders':[]
};
for(const [categoryId,ids]of Object.entries(expected)){
 const fields=customizationFields(categoryId,catalogue);assert.deepEqual(fields.map(row=>row.id),ids);
 for(const field of fields)for(const choice of field.choices)valid(garment(categoryId,{customization:{[field.id]:choice.id}}));
 invalid(garment(categoryId,{customization:{price:'free'}}));
 if(fields.length)for(const choice of ['unknown','',true,[],{},null])invalid(garment(categoryId,{customization:{[fields[0].id]:choice}}));
}
assert.deepEqual(customizationFields('unregistered',catalogue),[]);
const copied=customizationFields('mens-shirts',catalogue);copied[0].choices.push({id:'forged',name:'Forged'});
invalid(garment('mens-shirts',{customization:{collar:'forged'}}));
invalid(garment('mens-trousers',{customization:{collar:'classic'}}));
invalid(garment('mens-shirts',{customization:{neckline:'round'}}));
for(const kind of ['alterations','garment-care','onsite']){
 const service={id:'service',kind,quantity:1,categoryId:'shirt',options:{workCodes:['shortening'],careCodes:['cleaning']}};
 invalid({...service,customization:{fit:'slim'}});invalid({...service,components:[]});
}

const shirt=garment('womens-shirts-blouses',{customization:{collar:'classic',cuff:'button',sleeve:'long',fit:'slim',neckline:'v-neck',silhouette:'fitted'}});
const component={categoryId:'mens-trousers',quantity:2,fabric:{choice:'select',id:catalogue.fabrics[0].id,colourId:'black',patternId:'plain'},customization:{fit:'regular',waist:'mid',leg:'straight'},requirements:'PRIVATE COMPONENT requirements'};
const outfit=garment('complete-outfits',{id:'outfit1',quantity:8,components:[component,{categoryId:'womens-shirts-blouses',quantity:1,fabric:{choice:'own'},customization:{neckline:'round'},requirements:'PRIVATE BLOUSE requirements'}],requirements:'PRIVATE OUTFIT requirements'});
valid(outfit);valid(shirt);
for(const components of [null,{},'shirt',Array(13).fill(component),[{...component,categoryId:'complete-outfits'}],[{...component,categoryId:'uniforms-group-orders'}],[{...component,price:0}],[{...component,quantity:'2'}],[{...component,quantity:0}],[{...component,requirements:'x'.repeat(1001)}],[{...component,fabric:{choice:'select',id:'forged'}}],[{...component,fabric:{choice:'advice',colourId:'black'}}],[{...component,customization:{sleeve:'short'}}]])invalid({...outfit,components});
invalid({...shirt,components:[component]});
for(const item of [shirt,outfit]){
 const recovered=recoverableQuotation([{...item,id:'PRIVATEPHONE250780000000',requirements:'PRIVATE GARMENT'}],catalogue);
 assert.equal(recovered.length,1);assert.equal(recovered[0].id,'i1');assert(!JSON.stringify(recovered).includes('PRIVATE'));
 assert.deepEqual(recovered[0].customization,item.customization);
 if(item.components){assert.deepEqual(recovered[0].components[0].customization,component.customization);assert.equal(recovered[0].components[0].fabric.colourId,'black');assert.equal(recovered[0].components[0].quantity,2);}
}
assert.equal(recoverableQuotation([{...shirt,customization:{fit:'PRIVATE'}}],catalogue).length,0);
assert.equal(recoverableQuotation([{...outfit,components:[{...component,categoryId:'PRIVATE'}]}],catalogue).length,0);

for(const count of [1,5,9999]){
 const summary=summarizeQuotation([{...outfit,quantity:count}],catalogue);assert.equal(summary.valid,true);assert.equal(summary.journey,'assessment');assert.equal(summary.garmentQuantity,null);assert.equal(summary.knownGarmentQuantity,0);assert.equal(summary.manufacturedCountRequiresAssessment,true);assert.equal(summary.discount,0);assert.equal(summary.amount,null);
}
for(const quantity of [1,5,6]){
 const summary=summarizeQuotation([outfit,garment('mens-trousers',{id:'ordinary',quantity})],catalogue);
 assert.equal(summary.knownGarmentQuantity,quantity);assert.equal(summary.garmentQuantity,null);assert.equal(summary.journey,quantity>5?'group':'assessment');assert.equal(summary.items.length,2);
}
assert.equal(summarizeQuotation([{...outfit,options:{groupOrder:true}}],catalogue).journey,'group');
assert.equal(summarizeQuotation([garment('mens-trousers',{quantity:6})],catalogue).journey,'group');
const design=catalogue.designs.find(row=>row.categoryIds.includes('mens-suits'));
const priced=garment('mens-suits',{designSource:'catalogue',designId:design.id,quantity:2,fabric:{choice:'select',id:catalogue.fabrics[0].id,patternId:'plain',colourId:'black'}});
const fixture=clone(catalogue);fixture.rules.taxTreatment='confirmed-included';fixture.designs.find(row=>row.id===design.id).quantityDiscountEligible=true;
Object.assign(fixture.fabrics[0],{quantityDiscountEligible:true,verifiedCommercialMetadata:{approvalStatus:'approved',approvalReference:'isolated-private-test-only',regularPlain:true,appearance:'plain-solid'}});
fixture.rules.prices=[{kind:'garment',designId:design.id,fabricId:fixture.fabrics[0].id,priority:'standard',patternId:'plain',unitPrice:100000,approvalStatus:'approved',approvalReference:'isolated-private-test-only',quantityDiscountEligible:true}];
// The approved central policy holds automatic discounts. This old assertion
// previously expected a removed staging experiment to be active by default.
assert.equal(summarizeQuotation([priced],fixture).discount,0);
const isolatedDiscountFixture=clone(fixture);
isolatedDiscountFixture.rules.stagingOnly=true;
isolatedDiscountFixture.rules.quantityDiscounts=[{minimum:2,maximum:3,percent:5}];
assert.equal(summarizeQuotation([priced],isolatedDiscountFixture,{staging:true}).discount,10000);
assert.equal(summarizeQuotation([priced,outfit],isolatedDiscountFixture,{staging:true}).discount,0);
assert.equal(summarizeQuotation([priced,outfit],fixture).discount,0);
assert.equal(summarizeQuotation([{...priced,customization:{fit:'slim'}}],fixture).knownSubtotal,0);
assert.deepEqual(catalogue.rules.prices,[]);

const fields={'Full Name':'Synthetic Preferences QA','Phone Number':'+250780000000','Email Address':'synthetic@example.invalid',Country:'Rwanda',Location:'Synthetic Kigali'};
const body=items=>({universalQuotation:{version:1,items},fields,termsAccepted:acceptedTerms,botcheck:'',requestId:crypto.randomUUID()});
const prepared=prepareUniversalQuotation(body([shirt,outfit]),{host:'127.0.0.1'});
assert.equal(prepared.quotation.journey,'assessment');assert.equal(prepared.quotation.garmentQuantity,null);assert.equal(prepared.quotation.knownGarmentQuantity,1);
assert.equal(prepared.fields['Newly Manufactured Garments'],'Manufactured count requires staff assessment');assert.match(prepared.fields['Total Garments'],/Staff assessment required/);assert.match(prepared.fields['Quotation Journey'],/individual outfit/);assert(!prepared.fields['Group Requirements']);
for(const value of ['Collar preference: Classic collar','Neckline preference: V neckline','PRIVATE COMPONENT requirements','PRIVATE BLOUSE requirements','Component colour preference: Black [black]','Component quotation and billable manufactured garment count require staff assessment'])assert(prepared.fields['Quotation Selection Matrix'].includes(value),value);
assert(!JSON.stringify(prepared.quotation).includes('PRIVATE'));assert(!JSON.stringify(prepared.quotation).includes('slim'));
for(const item of [{...shirt,customization:{fit:'forged'}},{...outfit,components:[{...component,discount:100}]}])assert.throws(()=>prepareUniversalQuotation(body([item]),{host:'127.0.0.1'}));
assert.throws(()=>prepareUniversalQuotation(body([{...outfit,options:{groupOrder:true}}]),{host:'127.0.0.1'}),/group name/);
const ui=readFileSync(new URL('../_templates/universal-quotation.js',import.meta.url),'utf8');
const payment=ui.slice(ui.indexOf('function showSuccess(result)'));
assert(payment.includes("['Bank Transfer', 'MobileMoney', 'MoMo Merchant Code']"));
assert(payment.includes('method.disabled = true'));assert(payment.includes('proof.disabled = true'));assert(payment.includes('privateArea(box)'));
assert(payment.includes("'For accepted enquiry reference ' + result.reference"));assert(payment.includes('after verified payment instructions and actual payment'));assert(payment.includes('Do not send PINs or passwords'));assert(payment.includes('staff must verify actual receipt'));
// V20 owner wording removed repeated My Quotation controls. Explicit saving
// still retains exactly the same validated selection/recovery behavior.
assert(!ui.includes('Add to My Quotation — Add Only'));assert(ui.includes("'Save selection'"));
console.log('PASS bounded category preferences, strict component schemas, manual outfit count/pricing gate, ordinary/group preservation, safe recovery and private provider-field handover; no real transports.');
