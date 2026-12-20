/* Actual helper in synthetic VM sessions. No provider, browser storage or network. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),{webcrypto}=require('node:crypto');
const source=fs.readFileSync(path.join(__dirname,'../_templates/enquiry-submission-guard.js'),'utf8');
const key='synthetic-owned-enquiry-pending';
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const clone=value=>JSON.parse(JSON.stringify(value));
const privateBody={fields:{'Full Name':'Synthetic Private Customer','Phone Number':'+250780000000','Email Address':'private@example.invalid','Customer Message':'Synthetic private requirements'},termsAccepted:true,botcheck:''};
function session({initial,fallback=false,denied=false}={}){
 const values=new Map(Object.entries(initial||{}));
 const storage={getItem(name){if(denied)throw Error('Synthetic denied storage');return values.get(name)||null;},setItem(name,value){if(denied)throw Error('Synthetic denied storage');values.set(name,String(value));},removeItem(name){if(denied)throw Error('Synthetic denied storage');values.delete(name);}};
 function load(){
  const window={},crypto=fallback?{getRandomValues:webcrypto.getRandomValues.bind(webcrypto)}:webcrypto;
  const context=vm.createContext({window,crypto,Uint8Array,sessionStorage:storage});
  vm.runInContext(source,context,{filename:'enquiry-submission-guard.js'});
  const factory=window.MrEnquirySubmission;
  assert.equal(typeof factory,'function');
  vm.runInContext(source,context,{filename:'enquiry-submission-guard-repeat.js'});
  assert.equal(window.MrEnquirySubmission,factory,'Repeated script registration must preserve the existing factory.');
  return window.MrEnquirySubmission(key);
 }
 return{values,load};
}
const checks=[];
checks.push('Repeated helper registration preserves the existing global factory');
{
 const tab=session(),guard=tab.load(),original=clone(privateBody),first=guard.body(privateBody);
 assert.match(first.requestId,uuid);assert.deepEqual(privateBody,original,'Token attachment must not mutate the customer body.');
 assert.equal(guard.body(clone(privateBody)).requestId,first.requestId,'Repeated unchanged requirements reuse their UUID.');
 guard.mark();assert(guard.locked);assert.equal(tab.values.size,1);
 const saved=JSON.parse(tab.values.get(key));assert.deepEqual(Object.keys(saved),['requestId']);assert.equal(saved.requestId,first.requestId);
 assert(!JSON.stringify([...tab.values]).includes('Synthetic Private Customer'));assert(!JSON.stringify([...tab.values]).includes('private@example.invalid'));assert(!JSON.stringify([...tab.values]).includes('Synthetic private requirements'));
 const restored=tab.load();assert(restored.locked,'An interrupted attempt remains blocked after a fresh helper/page instance.');assert.match(restored.notice(),/Contact Customer Support/);assert(restored.notice().includes(first.requestId),'A lost acknowledgement still exposes the client token for follow-up.');
 const supportReference='MSQ-20261212-123E4567-E89B-42D3-A456-426614174000';restored.mark(supportReference);
 const withReference=JSON.parse(tab.values.get(key));assert.deepEqual(Object.keys(withReference).sort(),['reference','requestId']);assert.equal(withReference.reference,supportReference);
 const reopened=tab.load();assert(reopened.locked);assert(reopened.notice().includes(supportReference));assert.equal(JSON.parse(tab.values.get(key)).requestId,first.requestId);
 reopened.clear();assert(!reopened.locked);assert.equal(tab.values.size,0);assert(!tab.load().locked);
 checks.push('Stable UUID, no input mutation, token-only storage, interrupted reload lock, client/server follow-up references and clear');
}
{
 const guard=session().load(),first=guard.body(privateBody),changed=clone(privateBody);changed.fields['Customer Message']='Synthetic changed requirements';
 assert.notEqual(guard.body(changed).requestId,first.requestId,'Changed requirements receive a new UUID.');
 const retry=guard.body(changed).requestId;guard.mark();guard.clear();assert.equal(guard.body(clone(changed)).requestId,retry,'A confirmed rejection can clear the lock without replacing an unchanged UUID.');
 for(const code of ['SUBMISSION_REJECTED','SUBMISSION_NOT_SENT'])assert.equal(guard.retryable({success:false,code,retryAllowed:true,operatorFollowUp:false}),true);
 for(const result of [undefined,null,{},true,{retryAllowed:true},{code:'SUBMISSION_UNCERTAIN',retryAllowed:true},{code:'REQUEST_REFERENCE_CONFLICT',retryAllowed:true},{code:'SUBMISSION_REJECTED',retryAllowed:false},{code:'SUBMISSION_NOT_SENT',retryAllowed:'true'},{success:false,code:'SUBMISSION_REJECTED',retryAllowed:true},{success:true,code:'SUBMISSION_REJECTED',retryAllowed:true,operatorFollowUp:false},{success:false,code:'SUBMISSION_REJECTED',retryAllowed:true,operatorFollowUp:true}])assert.equal(guard.retryable(result),false);
 checks.push('Changed requirements renew UUID; definite rejection keeps same-body UUID; retry allowlist rejects uncertainty/conflict/coercion');
}
{
 const guard=session().load(),reference='MSQ-20261212-123E4567-E89B-42D3-A456-426614174000';
 assert.equal(typeof guard.accepted,'function','Owned acceptance must validate its correlation reference.');
 assert.equal(guard.accepted({success:true,reference}),true);
 assert.equal(guard.accepted({success:true,reference:reference.toLowerCase()}),true);
 for(const result of [undefined,null,{},true,{success:true},{success:'true',reference},{success:false,reference},{success:true,reference:null},{success:true,reference:123},{success:true,reference:''},{success:true,reference:'private@example.invalid'},{success:true,reference:'MSQ-SYNTHETIC'},{success:true,reference:'MSQ-20261212-123E4567-E89B-12D3-A456-426614174000'},{success:true,reference:'MSQ-unsafe\nreference'},{success:true,reference:'X'.repeat(81)}])assert.equal(guard.accepted(result),false,'Malformed acceptance is uncertain: '+JSON.stringify(result));
 checks.push('Acceptance requires explicit success and a bounded customer-safe correlation reference');
}
{
 const id=webcrypto.randomUUID();
 for(const stored of ['invalid JSON','null','{}','[]',JSON.stringify({requestId:'invalid',reference:'MSQ-SYNTHETIC'}),JSON.stringify({requestId:[id]}),JSON.stringify({requestId:id,reference:123}),JSON.stringify({requestId:id,reference:'private@example.invalid'}),JSON.stringify({requestId:id,reference:'X'.repeat(81)})]){
  const guard=session({initial:{[key]:stored}}).load();assert(!guard.locked,'An invalid saved record must not create a false pending attempt.');assert.match(guard.body(privateBody).requestId,uuid);
 }
 const untrusted=session({initial:{[key]:JSON.stringify({requestId:id,fields:privateBody.fields})}}),restored=untrusted.load();assert(restored.locked);restored.mark('private@example.invalid');
 assert.deepEqual(JSON.parse(untrusted.values.get(key)),{requestId:id},'Unsupported stored fields and untrusted references must never be retained in a pending record.');
 const denied=session({denied:true}),guard=denied.load();guard.body(privateBody);guard.mark();assert(guard.locked,'Storage rejection must preserve the current page lock.');guard.clear();assert(!guard.locked);
 checks.push('Malformed/invalid pending records are ignored safely; unavailable storage preserves the in-memory lock without throwing');
}
{
 const tab=session({fallback:true}),guard=tab.load(),first=guard.body(privateBody);assert.match(first.requestId,uuid);
 const changed=clone(privateBody);changed.fields['Full Name']='Synthetic Fallback Customer';const second=guard.body(changed);assert.match(second.requestId,uuid);assert.notEqual(second.requestId,first.requestId);guard.mark();assert(tab.load().locked);
 checks.push('getRandomValues fallback generates independent UUID v4 tokens and supports reload locking');
}
{
 const tab=session(),guard=tab.load(),fields=clone(privateBody.fields),original=clone(fields),first=guard.providerBody(fields);
 assert.match(first['Request Token'],uuid);assert.deepEqual(fields,original,'Direct-provider correlation must not mutate business fields.');
 assert.deepEqual(Object.keys(first).sort(),[...Object.keys(fields),'Request Token'].sort(),'Direct-provider bodies add only their correlation token.');
 assert.equal(first.requestId,undefined,'Direct-provider fields must not acquire the selected API requestId envelope.');
 for(const [name,value]of Object.entries(fields))assert.equal(first[name],value);
 assert.equal(guard.providerBody(clone(fields))['Request Token'],first['Request Token'],'An unchanged direct-provider retry reuses its token.');
 guard.mark();assert(guard.locked);assert.deepEqual(JSON.parse(tab.values.get(key)),{requestId:first['Request Token']});assert(tab.load().locked);
 guard.clear();assert.equal(guard.providerBody(clone(fields))['Request Token'],first['Request Token'],'Clearing a definite direct-provider rejection keeps the request token.');
 fields['Customer Message']='Synthetic revised direct enquiry';assert.notEqual(guard.providerBody(fields)['Request Token'],first['Request Token']);
 assert(!JSON.stringify([...tab.values]).includes('Synthetic Private Customer'));assert(!JSON.stringify([...tab.values]).includes('private@example.invalid'));
 checks.push('Direct-provider bodies preserve business fields, add only a stable UUID Request Token, renew on changes and use the same token-only pending lock');
}
{
 const guard=session().load(),response=status=>({status,ok:status>=200&&status<300});
 for(const status of [200,201,202,204,299])assert.equal(guard.providerOutcome(response(status),{success:true}),'accepted','2xx explicit acceptance: '+status);
 for(const status of [200,201,204,299,300,301,400,401,403,422,429,499])assert.equal(guard.providerOutcome(response(status),{success:false}),'rejected','Explicit safe rejection: '+status);
 for(const status of [0,100,199,500,502,503,599])for(const success of [true,false])assert.equal(guard.providerOutcome(response(status),{success}),'uncertain','Unsafe status cannot establish acceptance/rejection: '+status);
 for(const status of [300,301,400,401,429,499])assert.equal(guard.providerOutcome(response(status),{success:true}),'uncertain','Contradictory non-2xx acceptance stays uncertain: '+status);
 for(const value of [undefined,null,{},[],true,false,0,1,'true','false',{success:'true'},{success:'false'},{success:0},{success:1},{success:null}])for(const status of [200,400,503])assert.equal(guard.providerOutcome(response(status),value),'uncertain','Missing/nonboolean acknowledgement stays uncertain: '+JSON.stringify(value));
 checks.push('Direct-provider outcomes accept only 2xx boolean true, allow explicit 200–499 false rejection, and lock contradictory/5xx/missing/malformed acknowledgements');
}
console.log(JSON.stringify({status:'PASS',scope:'Actual maintained helper in synthetic VM sessions; callback/browser delivery paths are covered separately',checks,realProviderCalls:0,realEmails:0,limitation:'Session storage unavailable or a new tab/session cannot guarantee a restored lock; no durable cross-isolate deduplication is implied.'},null,2));
