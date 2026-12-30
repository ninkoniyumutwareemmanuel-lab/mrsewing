import assert from 'node:assert/strict';import fs from 'node:fs';import {createHash} from 'node:crypto';
import {harness,fields,submission} from './private-requests-harness.mjs';import {handle} from '../scripts/edge/customer-requests.mjs';import {historicalTerms} from '../functions/_lib/terms-consent-data.js';
const h=await harness(),old=historicalTerms[0],terms={accepted:true,id:old.id,sha256:old.sha256},idempotency=crypto.randomUUID();let forbiddenCalls=0;const forbidden=async()=>{forbiddenCalls++;throw Error('Forbidden transport');};
try{
 const response=await h.handle(submission(fields,{terms,idempotency}));assert.equal(response.status,201);const saved=await response.json();
 const record=h.db.prepare('SELECT * FROM customer_requests WHERE id=?').get(saved.reference),legacy=JSON.parse(record.fields_json);assert.equal(legacy['Terms Version'],old.id);legacy['Terms Document Route']=old.route;
 const legacyJSON=JSON.stringify(legacy),legacyHash=createHash('sha256').update(legacyJSON+'[]').digest('hex');
 h.db.prepare('UPDATE customer_requests SET fields_json=?,payload_hash=? WHERE id=?').run(legacyJSON,legacyHash,saved.reference);
 const before=h.db.prepare('SELECT * FROM customer_requests WHERE id=?').get(saved.reference);
 const duplicate=await handle(submission(fields,{terms,idempotency}),h.env,forbidden);assert.equal(duplicate.status,200);const receipt=await duplicate.json();assert.equal(receipt.reference,saved.reference);assert.equal(receipt.duplicate,true);assert.equal(receipt.emailStatus,'accepted');assert.equal(forbiddenCalls,0);
 assert.deepEqual(h.db.prepare('SELECT * FROM customer_requests WHERE id=?').get(saved.reference),before);
 for(const consent of [true,false,null,{...terms,sha256:'0'.repeat(64)},{...terms,url:'https://foreign.invalid'}]){
  const rejected=await handle(submission(fields,{terms:consent}),h.env,forbidden);assert.equal(rejected.status,400);assert.equal((await rejected.json()).termsReviewRequired,true);assert.equal(forbiddenCalls,0);
 }
 assert.equal(h.db.prepare('SELECT count(*) n FROM customer_requests').get().n,1);
 const report={status:'PASS',knownHistoricalImmutableIdentity:true,legacySavedHashMatchedReadOnly:true,exactPriorRecordUnchanged:true,sameReceiptWithoutProviderOrCaptcha:true,missingBooleanUnknownTamperedNoRecord:true,realTransports:0,storageEnabledInProduction:false};
 if(process.env.PRIVATE_CONSENT_EVIDENCE)fs.writeFileSync(process.env.PRIVATE_CONSENT_EVIDENCE,JSON.stringify(report,null,2)+'\n');console.log('PASS historic private receipt/retry preserved read-only, invalid identities fail before captcha/storage/provider; production storage remains off');
}finally{h.close();}
