/* Actual progress helpers in isolated fixtures; no DOM, provider or vendor IO. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'..'),source=fs.readFileSync(path.join(root,'_templates/tailoring-request-dialog.js'),'utf8');
const context=vm.createContext({URL,title:{textContent:''},progress:{textContent:''},labels:['Selected designs','Fabric preference','Fabric details']});
vm.runInContext(source.slice(source.indexOf(' function fabricChoice('),source.indexOf(' function close(')),context);
const cases=[];
function fixture(choice,count=6,query=''){
 const doc={defaultView:{MrDesignSelections:{fabricPreference:()=>choice?{choice}:null}},querySelectorAll:selector=>{assert.equal(selector,'[data-quotation-section]');return Array(count).fill({});}};
 const url=new URL('https://local.invalid/request/'+query);
 return{doc,url};
}
for(const[choice,count,expected]of[['advice',6,8],['own',6,8],['now',6,9],['advice',8,10],['now',8,11]]){
 const{doc,url}=fixture(choice,count),actual=context.quotationProgress(doc,url);
 assert.equal(actual.total,expected);assert.equal(actual.introductory,choice==='now'?3:2);
 cases.push({choice,formSections:count,total:actual.total});
}
// Existing shared preference wins over a stale query; legacy links still work.
let{doc,url}=fixture('own',6,'?fabricChoice=now');assert.equal(context.quotationProgress(doc,url).total,8);
({doc,url}=fixture(null,6,'?fabricChoice=now'));assert.equal(context.quotationProgress(doc,url).total,9);
({doc,url}=fixture('unapproved',6));assert.equal(context.fabricChoice(doc,url),null);
context.announceStage(0);assert.equal(context.progress.textContent,'Step 1 · Your Selected Designs');
context.announceStage(1);assert.equal(context.progress.textContent,'Step 2 · Fabric preference');
context.announceStage(2);assert.equal(context.progress.textContent,'Step 3 · Fabric details');
context.announce(4,'Your Order',9);assert.equal(context.progress.textContent,'Step 4 of 9 · Your Order');assert.equal(context.title.textContent,'Your Order');
context.announce(8,'Review Your Request',8);assert.equal(context.progress.textContent,'Step 8 of 8 · Review Your Request');
context.announce(null,'Request Submitted for Review');assert.equal(context.progress.textContent,'Request Submitted for Review');
vm.runInContext(source.slice(source.indexOf(' function quoteSteps('),source.indexOf(' function showQuote(')),context);
context.quoteSteps({getElementById:()=>null,querySelectorAll:()=>[]},{});
assert.equal(context.progress.textContent,'Your Request','An unavailable form must not retain a stale preceding step or claim completion');
console.log(JSON.stringify({status:'PASS',cases,checks:['all three fabric branches','actual future form-section counts','stored preference precedence','legacy query fallback','one preliminary counter','one final review phase','no nested title counter','honest completion label'],realSubmissions:false,realAdvertisingEvents:false}));
