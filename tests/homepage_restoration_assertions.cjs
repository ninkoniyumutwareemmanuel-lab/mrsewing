/* Shared browser assertions for owner 4 December S03–S05/S07/S10/S26.
 * Main d690's eleven-section identity supersedes the later seven-section Home.
 * Category publication, real-work rights and original motion remain separate
 * assertions; this helper never treats screenshots as visual acceptance. */
'use strict';
const assert=require('node:assert/strict');
const catalogue=require('../assets/universal-quotation-catalogue.json');
const videoRecords=require('../_data/media-video-records.json').videos;
const {execFileSync}=require('node:child_process'),path=require('node:path');
const approvedHomePhotos=JSON.parse(execFileSync(process.env.PYTHON||'python3',['-c',"import json,sys;sys.path.insert(0,'scripts');from homepage_galleries import collection_items;print(json.dumps({g:[{'id':i['id'],'photo':i['photo']['src'],'fit':i['photo'].get('fit')} for i in collection_items(g)] for g in ['men','women']}))"],{cwd:path.resolve(__dirname,'..'),encoding:'utf8',env:{...process.env,PYTHONDONTWRITEBYTECODE:'1'}}));
const sectionIds=['hero','services','customer-information','tailoring-process','suit-collections','tailoring-benefits','order-options','customer-programs','tailoring-final','payment-methods','customer-support'];
const headings=['Professional Tailoring & Custom-Made Clothing','Professional Tailoring & Personal Service','Plan Your Tailoring Order with Confidence','Your Tailoring Journey','Explore Our Suit Collections','Why Choose Mr Sewing Fashion?','Explore Your Order Options','Customer Benefits & Information',"Let's Discuss Your Custom-Made Outfit",'Payment Methods','Customer Support'];
const normalize=value=>value.replace(/\s+/g,' ').trim();
async function structure(page){
 assert.equal(await page.locator('main h1').count(),1);
 assert.equal(normalize(await page.locator('main h1').innerText()),headings[0]);
 assert.deepEqual(await page.locator('main section').evaluateAll(nodes=>nodes.filter(n=>!n.parentElement.closest('main section')&&!n.closest('dialog')).map(n=>n.id||n.dataset.phaseSection)),sectionIds,'Original Main eleven substantive sections and order');
 const titles=await page.locator('main section').evaluateAll(nodes=>nodes.filter(n=>!n.parentElement.closest('main section')&&!n.closest('dialog')).map(n=>n.querySelector('h1,h2')?.textContent.replace(/\s+/g,' ').trim()));
 assert.deepEqual(titles,headings);
 assert.deepEqual(await page.locator('#services .tailoring-primary-card').evaluateAll(nodes=>nodes.map(n=>n.dataset.serviceCard)),['custom-tailoring','alterations','garment-care','mobile-fitting']);
 const videos=page.locator('#services .tailoring-photo-duo video[data-tailoring-loop]');
 assert.equal(await videos.count(),2,'Both original Main approved silent suit-video cards retained');
 for(const [index,record]of videoRecords.entries()){
  const video=videos.nth(index);assert.equal(record.publicationStatus,'published');
  assert.equal(await video.locator('source').getAttribute('src'),record.playback.assetPath);
  assert.equal(await video.getAttribute('poster'),record.playback.posterPath);
  assert(await video.evaluate(n=>n.muted&&n.defaultMuted&&n.loop&&n.playsInline));
  assert.equal(await video.getAttribute('preload'),'none');assert.equal(await video.getAttribute('autoplay'),null);
  assert.equal(await video.getAttribute('role'),'button');assert.equal(await video.getAttribute('tabindex'),'0');assert(await video.getAttribute('aria-label'));
 }
 const feature=page.locator('#services .tailoring-feature-photo img');assert.equal(await feature.count(),1);
 assert.equal(await feature.evaluate(n=>getComputedStyle(n).objectFit),'contain','Original full editorial photograph remains visible');
 assert(await feature.getAttribute('alt'));
 const categories=await page.locator('[data-home-clothing-category]').evaluateAll(nodes=>nodes.map(n=>({id:n.dataset.homeClothingCategory,route:n.getAttribute('href')})));
 assert.deepEqual(categories,catalogue.categories.map(c=>({id:c.id,route:c.route})));assert.equal(categories.length,9);
 assert.equal(await page.locator('#suit-collections [data-moving-gallery]').count(),2);
 for(const [gender,title]of [['men',"Men's Suits"],['women',"Women's Suits"]]){
  const gallery=page.locator('[data-moving-gallery][data-gallery-title="'+title+'"]');
  const cards=gallery.locator('.moving-gallery-card:not([aria-hidden="true"])');
  const actual=await cards.evaluateAll(nodes=>nodes.map(n=>({id:n.dataset.reference,photo:n.dataset.photoSource})));
  assert.deepEqual(actual,approvedHomePhotos[gender].map(({id,photo})=>({id,photo})),'Existing approved homepage preview exclusions, photo/verified-angle relationships and newest ordering preserved');
  assert.equal(actual.length,new Set(actual.map(n=>n.photo)).size,'Animation copies are excluded from accessible photographs; verified angles remain photographs, not extra billable designs');
  if(gender==='women')assert.deepEqual(actual.slice(0,3).map(n=>n.id),['MS-174','MS-175','MS-176']);
  for(const image of await cards.locator('img').all()){
   assert(await image.getAttribute('alt'),'Meaningful reference photograph alt');
   assert(await image.getAttribute('width'));assert(await image.getAttribute('height'));
   const photo=await image.evaluate(n=>({id:n.closest('[data-reference]').dataset.reference,src:n.closest('[data-photo-source]').dataset.photoSource}));
   const approved=approvedHomePhotos[gender].find(row=>row.id===photo.id&&row.photo===photo.src);assert(approved);
   const expectedFit=approved.fit||(['MS-147','MS-148','MS-149','MS-150','MS-151'].includes(photo.id)?'contain':'cover');
   assert.equal(await image.evaluate(n=>getComputedStyle(n).objectFit),expectedFit,'Approved per-photo framing takes precedence over unchanged original Main gallery defaults');
  }
  assert.equal(await gallery.locator('a,[data-quotation-design]').count(),0,'Photograph motion is separate from explicit quotation additions');
 }
 assert.equal(await page.locator('main video').count(),2,'Only the two original approved silent playback assets are restored');
 assert.equal(await page.locator('#customer-support form#supportForm').count(),1,'Original full support form retained');
 assert.equal(await page.locator('.hero-actions a').count(),3);
 assert.deepEqual((await page.locator('.hero-actions a').allTextContents()).map(normalize),['Send Your Design on WhatsApp','Explore Clothing Designs','Tailoring & Clothing Services']);
 assert(await page.locator('.hero-actions [data-whatsapp-modal]').count()===1,'Original design-contact action keeps explicit consent handoff');
 assert(await page.locator('a[href="/our-work/"]').count()>0,'Verified completed work remains reachable through its authoritative destination');
}
async function motion(page,reduced=false){
 await page.waitForSelector('html[data-galleries-ready]');
 const galleries=page.locator('#suit-collections [data-moving-gallery]');
 assert.equal(await galleries.count(),2);
 for(let i=0;i<2;i++){
  const gallery=galleries.nth(i),track=gallery.locator('.moving-gallery-track'),control=gallery.locator('[data-gallery-motion-control]');
  const before=await gallery.locator('.moving-gallery-card:not([aria-hidden="true"])').evaluateAll(nodes=>nodes.map(n=>n.dataset.reference));
  await gallery.scrollIntoViewIfNeeded();
  if(reduced){assert.equal(await track.evaluate(n=>getComputedStyle(n).animationName),'none','Reduced motion disables photograph travel');}
  else {
   await gallery.focus();await page.keyboard.press('Tab');assert(await control.evaluate(n=>n===document.activeElement),'Original motion control is reachable from its gallery by keyboard');
   if(await gallery.getAttribute('data-gallery-paused')==='true')await page.keyboard.press('Enter');
   assert.equal(await gallery.getAttribute('data-gallery-paused'),'false','Start explicit motion-control checks from resumed state');
   assert.equal(await track.evaluate(n=>getComputedStyle(n).animationName),i===0?'gallery-drift':'gallery-drift-right','Original opposite travelling directions retained');
   await page.keyboard.press('Enter');assert.equal(await gallery.getAttribute('data-gallery-paused'),'true');assert.equal(await control.getAttribute('aria-pressed'),'true');
   assert.equal(await track.evaluate(n=>getComputedStyle(n).animationPlayState),'paused');
   await page.keyboard.press('Enter');assert.equal(await gallery.getAttribute('data-gallery-paused'),'false');assert.equal(await control.getAttribute('aria-pressed'),'false');
   await gallery.focus();await page.keyboard.press('Enter');assert.equal(await gallery.getAttribute('data-gallery-paused'),'true');
   await page.keyboard.press('Space');assert.equal(await gallery.getAttribute('data-gallery-paused'),'false');
  }
  assert.deepEqual(await gallery.locator('.moving-gallery-card:not([aria-hidden="true"])').evaluateAll(nodes=>nodes.map(n=>n.dataset.reference)),before,'Motion controls preserve authoritative publication order');
 }
 if(reduced)assert(await page.locator('#services video[data-tailoring-loop]').evaluateAll(nodes=>nodes.every(n=>n.paused)),'Reduced motion keeps both approved video posters static');
 await page.keyboard.press('Escape');
 assert.deepEqual(await galleries.evaluateAll(nodes=>nodes.map(n=>n.dataset.galleryPaused)),['true','true'],'Escape pauses both original galleries');
}
module.exports={sectionIds,headings,structure,motion};
