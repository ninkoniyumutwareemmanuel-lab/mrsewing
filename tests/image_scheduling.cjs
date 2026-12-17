/* Exercise real scheduling, source selection order, intent, clone and fallback with an inert DOM. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const PLACEHOLDER='data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=';
class Node{
 constructor(tag,attrs={}){this.tag=tag;this.attrs={...attrs};this.children=[];this.events={};this.operations=[];this.complete=true;this.naturalWidth=1;this.currentSrc=PLACEHOLDER;}
 matches(selector){if(selector==='[data-moving-gallery],[data-phase-gallery]')return this.hasAttribute('data-moving-gallery')||this.hasAttribute('data-phase-gallery');return selector==='img[data-image-scheduled]'&&this.tag==='img'&&this.hasAttribute('data-image-scheduled');}
 hasAttribute(k){return Object.hasOwn(this.attrs,k);}
 getAttribute(k){return this.attrs[k]??null;}
 setAttribute(k,v){this.operations.push([k,v]);this.attrs[k]=String(v);if(this.tag==='img'&&(k==='src'||k==='srcset')){this.complete=false;this.naturalWidth=0;}}
 removeAttribute(k){delete this.attrs[k];}
 append(child){this.children.push(child);child.parent=this;}
 querySelectorAll(selector){return this.children.flatMap(child=>[...(selector==='source[data-image-srcset]'?(child.tag==='source'&&child.hasAttribute('data-image-srcset')?[child]:[]):child.matches(selector)?[child]:[]),...child.querySelectorAll(selector)]);}
 closest(selector){if(selector==='picture')return this.tag==='picture'?this:this.parent?.closest(selector);if(selector==='[data-moving-gallery],[data-phase-gallery]')return this.matches(selector)?this:this.parent?.closest(selector);return this.intentRoot||this.parent?.closest(selector)||null;}
 addEventListener(k,fn){(this.events[k]??=[]).push(fn);}
 removeEventListener(k,fn){this.events[k]=(this.events[k]||[]).filter(item=>item!==fn);}
 dispatchEvent(event){for(const fn of [...(this.events[event.type]||[])])fn(event);}
}
function setup(withObserver=true){
 const document=new Node('document'),html=new Node('html'),picture=new Node('picture'),source=new Node('source',{'data-image-srcset':'/photo.avif 480w, /photo-large.avif 960w',sizes:'45vw',type:'image/avif'}),img=new Node('img',{'data-image-scheduled':'','data-image-pending':'','data-image-src':'/original.jpg','data-image-srcset':'/photo.webp 480w, /photo-large.webp 960w',src:PLACEHOLDER,sizes:'45vw',width:'1200',height:'1500',alt:'Approved photograph',fetchpriority:'low'});
 document.documentElement=html;document.append(html);html.append(picture);picture.append(source);picture.append(img);
 const observers=[],mutations=[];
 const window={};
 class IO{constructor(callback,options){this.callback=callback;this.options=options;this.observed=[];this.unobserved=[];observers.push(this);}observe(n){this.observed.push(n);}unobserve(n){this.unobserved.push(n);}}
 class MO{constructor(callback){this.callback=callback;mutations.push(this);}observe(){}}
 if(withObserver)window.IntersectionObserver=IO;
 window.MutationObserver=MO;
 const context={window,document,IntersectionObserver:IO,MutationObserver:MO,WeakSet,CustomEvent:class{constructor(type,options){this.type=type;Object.assign(this,options);}}};
 const script=fs.readFileSync(path.join(__dirname,'../_templates/image-scheduling.js'),'utf8');
 vm.runInNewContext(script,context);
 return{document,html,picture,source,img,window,observers,mutations,context,script};
}
const s=setup();assert.equal(s.img.attrs.src,PLACEHOLDER,'below fold has no photograph request');assert.equal(s.source.attrs.srcset,undefined);assert.equal(s.observers[0].options.rootMargin,'120px 120px');assert.equal(s.observers[0].observed[0],s.img);
s.observers[0].callback([{target:s.img,isIntersecting:false}]);assert.equal(s.img.attrs.src,PLACEHOLDER);
s.observers[0].callback([{target:s.img,isIntersecting:true}]);assert.equal(s.source.attrs.srcset,'/photo.avif 480w, /photo-large.avif 960w');assert.equal(s.img.attrs.src,'/original.jpg');assert.equal(s.img.attrs.srcset,'/photo.webp 480w, /photo-large.webp 960w');assert.equal(s.img.loading,'eager');assert.equal(s.img.attrs.fetchpriority,'low');assert.equal(s.img.attrs.sizes,'45vw');assert.deepEqual(s.img.operations.map(([k])=>k),['srcset','src']);assert(s.img.hasAttribute('data-image-pending'));
let readyEvents=0;s.img.addEventListener('mr:image-ready',()=>readyEvents++);s.window.MrImageScheduling.reveal(s.picture);assert.equal(s.img.events.load.length,1,'intersection and repeated intent share one load callback');
s.img.complete=true;s.img.naturalWidth=1;s.img.currentSrc=PLACEHOLDER;s.img.dispatchEvent({type:'load'});assert(s.img.hasAttribute('data-image-pending'),'placeholder load cannot be an impression');
s.img.naturalWidth=480;s.img.currentSrc='https://example.test/photo.avif';s.img.dispatchEvent({type:'load'});assert(!s.img.hasAttribute('data-image-pending'));assert(!s.img.hasAttribute('data-image-scheduled'));assert.equal(readyEvents,1);
const intent=setup();intent.img.intentRoot=intent.picture;intent.document.dispatchEvent({type:'click',target:intent.img});assert.equal(intent.img.attrs.src,'/original.jpg','capture intent restores source before existing viewer listeners');
const clone=new Node('img',{'data-image-scheduled':'','data-image-pending':'',src:'/original.jpg'});clone.complete=true;clone.naturalWidth=480;clone.currentSrc='https://example.test/original.jpg';intent.html.append(clone);intent.mutations[0].callback([{addedNodes:[clone]}]);intent.window.MrImageScheduling.reveal(clone);assert(!clone.hasAttribute('data-image-pending'),'cloned loaded pictures cannot remain pending');
const loop=setup(),gallery=new Node('div',{'data-moving-gallery':''}),first=new Node('img',{'data-image-scheduled':'','data-image-pending':'','data-image-src':'/loop-1.jpg',src:PLACEHOLDER}),incoming=new Node('img',{'data-image-scheduled':'','data-image-pending':'','data-image-src':'/loop-2.jpg',src:PLACEHOLDER});gallery.append(first);gallery.append(incoming);loop.html.append(gallery);loop.mutations[0].callback([{addedNodes:[gallery]}]);assert.equal(loop.observers[0].observed.filter(n=>n===gallery).length,1);assert(!loop.observers[0].observed.includes(incoming),'clipped horizontal frames use their gallery boundary');assert.equal(incoming.attrs.src,PLACEHOLDER);loop.observers[0].callback([{target:gallery,isIntersecting:true}]);assert.equal(first.attrs.src,'/loop-1.jpg');assert.equal(incoming.attrs.src,'/loop-2.jpg','incoming frames load before crossing the clipped moving edge');
const fallback=setup(false);assert.equal(fallback.img.attrs.src,'/original.jpg','unsupported IO preserves all photography');
const count=s.observers.length;vm.runInNewContext(s.script,s.context);assert.equal(s.observers.length,count,'repeated script execution installs no extra observers');
console.log('PASS image scheduling: explicit intersection, original candidates/quality/priority, placeholder exclusion, intent hydration, cloned pictures, fallback and one initialization; zero network.');
