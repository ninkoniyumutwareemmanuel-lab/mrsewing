/* Real Chromium referrer/navigation check; all providers/vendors are inert fixtures. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{execFileSync}=require('node:child_process');
function lib(){for(const name of ['playwright','playwright-core','/workspace/tools/phase1/node_modules/playwright-core']){try{return require(name)}catch(e){if(e.code!=='MODULE_NOT_FOUND')throw e}}throw Error('Existing Playwright required');}
const{chromium}=lib(),ROOT=path.resolve(__dirname,'..'),ORIGIN='https://mrsewingfashion.com',OUT=process.env.REVIEW_ARTIFACTS||'/tmp/mrsewing-tracking-receipt';
const generated=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',"import json,sys;sys.path.insert(0,'scripts');from tracking_reporting import reporting_config;from customer_site import enquiry_receipt_page;print(json.dumps({'reporting':reporting_config(),'receipt':enquiry_receipt_page()}))"],{cwd:ROOT,encoding:'utf8',env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}}));
const config=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/advertising-measurement.json')));config.reporting=generated.reporting;
const meta=JSON.parse(fs.readFileSync(path.join(ROOT,'_data/meta-pixel.json')));
const scripts={
 '/__fixture/tracking.js':fs.readFileSync(path.join(ROOT,'_templates/customer-tracking.js'),'utf8').replace('/*customer-tracking-config*/null',JSON.stringify(config)),
 '/__fixture/meta.js':fs.readFileSync(path.join(ROOT,'_templates/meta-event-adapter.js'),'utf8').replace('/*meta-event-config*/null',JSON.stringify(meta)),
 '/__fixture/signals.js':fs.readFileSync(path.join(ROOT,'_templates/enquiry-measurement.js'),'utf8')
};
const tags='<script defer src="/__fixture/meta.js"></script><script defer src="/__fixture/tracking.js"></script><script defer src="/__fixture/signals.js"></script>';
const requestHTML='<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Isolated request fixture</title>'+tags+'</head><body><main><h1>Isolated request</h1><form id="customerRequestForm" data-kind="quotation"><input name="Private fixture" value="NEVER_FORWARD_CUSTOMER_TEXT"><button type="button" id="submit-fixture">Submit synthetic request</button></form><p id="source-status"></p></main><script>document.getElementById("submit-fixture").onclick=async()=>{const r=await fetch("/__fixture/provider",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});const result=await r.json();if(r.ok&&result.success===true){MrEnquiryMeasurement.providerAccepted(document.getElementById("customerRequestForm"),"quotation","custom-tailoring");document.getElementById("source-status").textContent="Provider accepted fixture";}else document.getElementById("source-status").textContent="Not confirmed";};</script></body></html>';
const receiptHTML=generated.receipt.replace(/<script\b[\s\S]*?<\/script>/gi,'').replace('</head>',tags+'</head>');
const publicHTML='<!doctype html><html lang="en"><head><title>Public fixture</title>'+tags+'</head><body><main><h1>Public fixture</h1></main></body></html>';
const report={scope:'Current tracking templates and actual receipt renderer in intercepted Chromium documents; provider responses/SDKs are synthetic, not production receipts',checks:[],errors:[],unexpectedNetwork:[],realSubmissions:false,realAdvertisingEvents:false};
let browser;
(async()=>{fs.mkdirSync(OUT,{recursive:true});browser=await chromium.launch({executablePath:process.env.CHROMIUM_BINARY||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':undefined),args:['--no-sandbox','--disable-background-networking']});
async function setup({accepted=true,success=true}={}){
 const context=await browser.newContext({viewport:{width:390,height:900},reducedMotion:'reduce'}),vendors=[];let providerCalls=0;
 await context.exposeBinding('__fixtureVendor',(_source,value)=>vendors.push(value));
 await context.addInitScript(({accepted})=>{if(localStorage.getItem('mrsewing:measurement-consent:v2')===null&&accepted)localStorage.setItem('mrsewing:measurement-consent:v2',JSON.stringify({version:2,choice:'accepted',scope:'public-activity-v2',revision:'fixture-consent-epoch'}));},{accepted});
 await context.route('**/*',async route=>{
  const req=route.request(),u=new URL(req.url());
  if(u.hostname==='www.googletagmanager.com')return route.fulfill({contentType:'application/javascript',body:`(()=>{const emit=r=>{if(r&&r.event)window.__fixtureVendor({vendor:'google',url:location.pathname,referrer:document.referrer,row:JSON.parse(JSON.stringify(r))});};for(const r of dataLayer)emit(r);const push=dataLayer.push.bind(dataLayer);dataLayer.push=(...rows)=>{for(const r of rows)emit(r);return push(...rows);};window.__fixtureGoogleLoaded=true;})();`});
  if(u.hostname==='connect.facebook.net')return route.fulfill({contentType:'application/javascript',body:`(()=>{const send=(...r)=>window.__fixtureVendor({vendor:'meta',url:location.pathname,referrer:document.referrer,row:r});const q=fbq.queue||[];fbq.callMethod=send;for(const r of q)send(...r);window.__fixtureMetaLoaded=true;})();`});
  if(u.origin!==ORIGIN){report.unexpectedNetwork.push({host:u.hostname,path:u.pathname});return route.abort();}
  if(u.pathname==='/__fixture/provider'){assert.equal(req.method(),'POST');providerCalls++;return route.fulfill({status:success?200:422,contentType:'application/json',body:JSON.stringify({success})});}
  assert.equal(req.method(),'GET','Only the isolated synthetic provider may receive POST');
  if(scripts[u.pathname])return route.fulfill({contentType:'application/javascript',body:scripts[u.pathname]});
  if(u.pathname==='/enquiry-received/')return route.fulfill({contentType:'text/html',headers:{'Referrer-Policy':'no-referrer','Cache-Control':'no-store'},body:receiptHTML});
  if(u.pathname==='/request/')return route.fulfill({contentType:'text/html',body:requestHTML});
  if(u.pathname==='/services/alterations/')return route.fulfill({contentType:'text/html',body:publicHTML});
  const file=path.resolve(ROOT,'.'+u.pathname);
  if(file.startsWith(ROOT+path.sep)&&fs.existsSync(file)&&fs.statSync(file).isFile())return route.fulfill({contentType:u.pathname.endsWith('.js')?'application/javascript':undefined,body:u.pathname.endsWith('.js')?'':fs.readFileSync(file)});
  return route.fulfill({status:204,body:''});
 });
 const page=await context.newPage();page.on('pageerror',e=>report.errors.push(e.message));
 return{context,page,vendors,providerCalls:()=>providerCalls};
}
try{
 const s=await setup();await s.page.goto(ORIGIN+'/request/?fixture=NEVER_FORWARD_URL',{waitUntil:'load'});assert.equal(s.vendors.length,0);
 await s.page.locator('#submit-fixture').click();await s.page.waitForURL(ORIGIN+'/enquiry-received/');await s.page.waitForFunction(()=>window.__fixtureGoogleLoaded&&window.__fixtureMetaLoaded);
 assert.equal(await s.page.evaluate(()=>document.referrer),'');assert.equal(s.providerCalls(),1);await s.page.locator('[data-enquiry-receipt-heading]').filter({hasText:'Request Submitted for Review'}).waitFor();
 const google=s.vendors.filter(r=>r.vendor==='google'&&r.row.event==='quote_request_success'),metaLead=s.vendors.filter(r=>r.vendor==='meta'&&r.row[0]==='track'&&r.row[1]==='Lead');assert.equal(google.length,1);assert.equal(metaLead.length,1);assert.equal(google[0].row.event_id,metaLead[0].row[3].eventID);
 const serviceLabel=generated.reporting.services['custom-tailoring'];
 assert.equal(google[0].row.service_name,serviceLabel);assert.equal(metaLead[0].row[2].service_name,serviceLabel);
 assert.equal(google[0].row.public_page_id,'enquiry-received');assert.equal(metaLead[0].row[2].public_page_id,'enquiry-received');
 assert(s.vendors.every(row=>row.url==='/enquiry-received/'&&row.referrer===''));assert(!JSON.stringify(s.vendors).includes('NEVER_FORWARD'));
 await s.page.screenshot({path:path.join(OUT,'provider-accepted-receipt-390.png')});report.checks.push({name:'actual provider-accepted fixture -> neutral top-level receipt; no private URL/referrer/fields reach inert vendor intent; original ID shared',status:'PASS'});
 const count=s.vendors.length;await s.page.reload({waitUntil:'load'});await s.page.waitForTimeout(150);assert.equal(s.vendors.slice(count).filter(r=>r.vendor==='google'&&r.row.event==='quote_request_success').length,0);assert.equal(s.vendors.slice(count).filter(r=>r.vendor==='meta'&&r.row[0]==='track'&&r.row[1]==='Lead').length,0);
 report.checks.push({name:'receipt refresh keeps acknowledgement without repeating a lead',status:'PASS'});
 await s.page.getByRole('button',{name:'Cookie preferences',exact:true}).click();await s.page.getByRole('button',{name:'Reject',exact:true}).click();const before=s.vendors.length;
 await s.page.evaluate(()=>window.dispatchEvent(new CustomEvent('mrsewing:enquiry-accepted',{detail:{outcome:'provider_accepted',eventId:'after-withdraw-fixture',kind:'quotation',service:'custom-tailoring'}})));await s.page.waitForTimeout(100);
 assert.equal(s.vendors.slice(before).filter(r=>r.vendor==='google'&&/request_success|lead_form_success/.test(r.row.event||'')).length,0);assert.equal(s.vendors.slice(before).filter(r=>r.vendor==='meta'&&['track','trackCustom'].includes(r.row[0])).length,0);
 assert.equal(await s.page.evaluate(()=>['mrsewing:measurement-pending:v1','mrsewing:measurement-receipt:v1','mrsewing:measurement-delivered:v1'].some(k=>sessionStorage.getItem(k)!==null)),false);
 report.checks.push({name:'withdrawal clears pending/receipt/delivery state and stops every subsequent optional conversion',status:'PASS'});await s.context.close();
 for(const options of [{accepted:false},{success:false}]){
  const x=await setup(options);await x.page.goto(ORIGIN+'/request/');await x.page.locator('#submit-fixture').click();await x.page.waitForTimeout(150);assert.equal(new URL(x.page.url()).pathname,'/request/');assert.equal(x.vendors.length,0);assert.equal(await x.page.locator('#source-status').innerText(),options.success===false?'Not confirmed':'Provider accepted fixture');await x.context.close();
 }
 report.checks.push({name:'failed provider/no consent retain honest existing request status without redirects or tracking',status:'PASS'});
 const direct=await setup();await direct.page.goto(ORIGIN+'/enquiry-received/');await direct.page.waitForTimeout(120);assert.equal(direct.vendors.length,0);assert.equal(await direct.page.locator('[data-enquiry-receipt-heading]').innerText(),'Request Status');await direct.context.close();
 const race=await setup();await race.page.goto(ORIGIN+'/request/');await race.page.evaluate(()=>window.addEventListener('mrsewing:enquiry-accepted',()=>localStorage.setItem('mrsewing:measurement-consent:v2',JSON.stringify({version:2,choice:'declined',scope:'public-activity-v2',revision:'fixture-withdrawn'})),{once:true}));await race.page.locator('#submit-fixture').click();await race.page.waitForTimeout(120);assert.equal(new URL(race.page.url()).pathname,'/request/');assert.equal(race.vendors.length,0);await race.context.close();
 report.checks.push({name:'direct receipt never claims submission; withdrawal in the accepted-event/navigation race cancels the handoff',status:'PASS'});
 const embedded=await setup();await embedded.page.goto(ORIGIN+'/services/alterations/');await embedded.page.evaluate(()=>{const f=document.createElement('iframe');f.id='fixture-frame';f.src='/request/';document.body.append(f);});const frame=embedded.page.frameLocator('#fixture-frame');await frame.locator('#submit-fixture').click();await embedded.page.waitForTimeout(150);assert.equal(new URL(embedded.page.url()).pathname,'/services/alterations/');assert.equal(await embedded.page.evaluate(()=>sessionStorage.getItem('mrsewing:measurement-receipt:v1')),null);await embedded.context.close();
 report.checks.push({name:'embedded request keeps the current dialogue/page rather than redirecting it',status:'PASS'});
 assert.deepEqual(report.errors,[]);assert.deepEqual(report.unexpectedNetwork,[]);report.status='PASS';
}catch(error){report.status='FAIL';report.failure={message:error.message,stack:error.stack};process.exitCode=1;}finally{fs.writeFileSync(path.join(OUT,'browser-results.json'),JSON.stringify(report,null,2)+'\n');await browser.close();console.log(JSON.stringify(report,null,2));}
})().catch(e=>{console.error(e);process.exit(1);});
