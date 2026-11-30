/* Exercise the real enhancer with an inert DOM; no browser or network required. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
class Element{
 constructor(tag='div',attrs={}){this.tagName=tag;this.attrs={...attrs};this.dataset={};this.children=[];this.style={};this.hidden=false;this.listeners={};this.value='';this.textContent='';for(const[k,v]of Object.entries(attrs))this.setAttribute(k,v);}
 setAttribute(k,v){this.attrs[k]=String(v);if(k.startsWith('data-'))this.dataset[k.slice(5)]=String(v);}
 removeAttribute(k){delete this.attrs[k];}
 append(...nodes){for(const n of nodes){if(n.tagName==='#fragment'){this.append(...[...n.children]);continue;}this.insertBefore(n,null);}}
 insertBefore(node,before){node.remove();node.parent=this;const i=before?this.children.indexOf(before):-1;this.children.splice(i<0?this.children.length:i,0,node);}
 remove(){if(this.parent){this.parent.children.splice(this.parent.children.indexOf(this),1);this.parent=null;}}
 querySelector(tag){if(this.tagName===tag)return this;for(const n of this.children){const result=n.querySelector(tag);if(result)return result;}return null;}
 addEventListener(k,fn){this.listeners[k]=fn;}
 focus(){this.focused=true;}
}
function setup(query=''){
 const designs=Array.from({length:15},(_,n)=>({id:'MS-'+(n+1),name:'Design '+n,description:'formal jacket',gender:n%2?'women':'men',garmentType:'suit',styles:[n%2?'double-breasted':'single-breasted'],occasions:['wedding'],colors:['ivory'],url:'/design/'+n+'/',images:[{thumb:'/photo'+n+'.webp',srcset:'/photo'+n+'.webp 480w',avif:'/photo'+n+'.avif 480w',width:1200,height:1500,alt:'Design '+n,position:'50% 0%'}]}));
 const ids={};for(const name of ['showroom-data','design-grid','gallery-status','gallery-empty','load-more','style-filter','occasion-filter','design-search','clear-filters','empty-clear','empty-enquiry'])ids[name]=new Element();
 ids['showroom-data'].textContent=JSON.stringify({designs,defaultGender:'all'});
 for(const name of ['style-filter','occasion-filter'])ids[name].options=[{value:''},{value:name==='style-filter'?'single-breasted':'wedding'}];
 const ssr=[];for(const d of designs){const article=new Element('article',{'data-id':d.id}),a=new Element('a',{href:d.url}),img=new Element('img',{src:d.images[0].thumb,'data-loaded':'server'});img.loading=ssr.length<4?'eager':'lazy';a.append(img);article.append(a);ids['design-grid'].append(article);ssr.push(article);}
 ids['gallery-empty'].append(new Element('p'));
 const controls=new Element(),summary=new Element('summary'),globals={},location={href:'https://example.test/collections/'+query,origin:'https://example.test',hash:''};
 const doc={getElementById:k=>ids[k],createElement:tag=>new Element(tag),createDocumentFragment:()=>new Element('#fragment'),querySelector:q=>q==='.show-controls'?controls:summary,querySelectorAll:()=>[]};
 const context={document:doc,location,URL,encodeURIComponent,history:{pushState:(_,__,u)=>{location.href=String(u);}},addEventListener:(k,fn)=>{globals[k]=fn;},setTimeout:fn=>{fn();return 1;},clearTimeout:()=>{}};
 vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../assets/collections-v3.js'),'utf8'),context);
 return{ids,ssr,designs,controls,globals,location};
}
const first=setup();assert.equal(first.ids['design-grid'].children.length,12);
for(let n=0;n<12;n++)assert.equal(first.ids['design-grid'].children[n],first.ssr[n],'SSR identity/decoding state must survive');
assert.equal(first.ssr[0].querySelector('img').attrs.fetchpriority,'high');
for(let n=0;n<12;n++)assert.equal(first.ssr[n].querySelector('img').loading,n<4?'eager':'lazy');
assert.equal(first.ids['load-more'].hidden,false);first.ids['load-more'].listeners.click();assert.equal(first.ids['design-grid'].children.length,15);
first.ids['style-filter'].value='single-breasted';first.ids['style-filter'].listeners.change();
assert(first.ids['design-grid'].children.every(n=>Number(n.dataset.id.split('-')[1])%2===1));
first.ids['clear-filters'].listeners.click();assert.equal(first.ids['design-grid'].children[0],first.ssr[0]);
const women=setup('?gender=women');assert(women.ids['design-grid'].children.every(n=>Number(n.dataset.id.split('-')[1])%2===0));
assert.equal(women.ids['design-grid'].children[0].querySelector('img').attrs.fetchpriority,'high');
women.ids['design-search'].value='Design 9';women.ids['design-search'].listeners.input();assert.equal(women.ids['design-grid'].children.length,1);assert.equal(women.ids['design-grid'].children[0].dataset.id,'MS-10');
console.log('PASS: real gallery enhancer reuses SSR nodes/loaded state, first-visible eager/high priority, pagination, filtered entry, search and reset; zero network.');
