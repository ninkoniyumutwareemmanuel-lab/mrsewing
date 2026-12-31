/* Exact registered document acceptance. Never infer consent from a boolean,
 * current deployment, free text, or an unregistered URL. No customer storage. */
import {effectiveTerms,historicalTerms} from './terms-consent-data.js';
const review=()=>Object.assign(Error('Your agreement version could not be confirmed. Nothing was sent. Keep your entries, reload the current page, read its Terms and explicitly agree again.'),{status:400,code:'TERMS_REVIEW_REQUIRED'});
export function agreementForAcceptedIdentity(id,sha256){
 return [effectiveTerms,...historicalTerms].find(x=>x.id===id&&x.sha256===sha256)||null;
}
export function resolveAcceptedTerms(value,rawFields){
 if(!value||typeof value!=='object'||Array.isArray(value)||Object.keys(value).length!==3||Object.keys(value).some(k=>!['accepted','id','sha256'].includes(k))||value.accepted!==true||typeof value.id!=='string'||typeof value.sha256!=='string')throw review();
 const doc=agreementForAcceptedIdentity(value.id,value.sha256);if(!doc)throw review();
 const fields=termsFields(doc);
 if(rawFields&&Object.entries(fields).some(([k,v])=>Object.hasOwn(rawFields,k)&&rawFields[k]!==v))throw review();
 return doc;
}
export function termsFields(doc){return {'Terms Version':doc.id,'Terms Document Type':doc.kind,'Terms Document Route':doc.immutableRoute||doc.archiveRoute||doc.route,'Terms Document SHA256':doc.sha256};}
export function applyEffectiveTerms(fields,acceptance){
 const doc=resolveAcceptedTerms(acceptance,fields);Object.assign(fields,termsFields(doc));return fields;
}
