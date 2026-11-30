/* Test real automatic/manual playback scheduling with inert media transports. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
async function setup({saveData=false,reduced=false}={}){
 const source=fs.readFileSync(path.join(__dirname,'../_templates/homepage-corrective.js'),'utf8').split('/* R64:')[1];
 const windowEvents={},documentEvents={},frames=[],idle=[];let observer,decode;
 const connection={saveData,addEventListener:(k,fn)=>{connection.change=fn;}},reduce={matches:reduced,addEventListener:(k,fn)=>{reduce.change=fn;}};
 const videos=Array.from({length:2},()=>({paused:true,attrs:{},dataset:{videoTitle:'Suit reference'},events:{},calls:0,play(){this.calls++;this.paused=false;this.events.play?.();return Promise.resolve();},pause(){this.paused=true;this.events.pause?.();},setAttribute(k,v){this.attrs[k]=v;},addEventListener(k,fn){this.events[k]=fn;}}));
 const document={hidden:false,readyState:'loading',querySelectorAll:()=>videos,querySelector:()=>({decode:()=>new Promise(r=>{decode=r;})}),addEventListener:(k,fn)=>{documentEvents[k]=fn;}};
 const window={matchMedia:()=>reduce,addEventListener:(k,fn)=>{windowEvents[k]=fn;},requestIdleCallback:fn=>{idle.push(fn);return 1;}};
 const context={window,document,navigator:{connection},WeakSet,WeakMap,Promise,requestAnimationFrame:fn=>frames.push(fn),setTimeout:fn=>frames.push(fn),IntersectionObserver:class{constructor(cb){observer=cb;}observe(){} }};
 window.IntersectionObserver=context.IntersectionObserver;
 vm.runInNewContext('/* R64:'+source,context);
 observer(videos.map((target,i)=>({target,isIntersecting:i===0,intersectionRatio:i===0?.8:0})));
 const ready=async()=>{windowEvents.load();decode();await new Promise(resolve=>setImmediate(resolve));while(frames.length)frames.shift()();assert.equal(videos[0].calls,0,'Idle callback is the automatic boundary');idle.shift()();await Promise.resolve();};
 return{videos,ready,connection,reduce,windowEvents,documentEvents,document};
}
(async()=>{
 const a=await setup();assert.equal(a.videos[0].calls,0);await a.ready();assert.equal(a.videos[0].calls,1);assert.equal(a.videos[1].calls,0);
 assert(a.videos[0].muted&&a.videos[0].loop&&a.videos[0].playsInline);a.videos[0].events.click();assert(a.videos[0].paused);a.documentEvents.visibilitychange();assert(a.videos[0].paused,'Explicit pause persists');
 const b=await setup({saveData:true});await b.ready();assert.equal(b.videos[0].calls,0);b.videos[0].events.keydown({key:'Enter',preventDefault(){}});assert.equal(b.videos[0].calls,1,'Save-Data keeps explicit play');
 const c=await setup({reduced:true});await c.ready();assert.equal(c.videos[0].calls,0);c.videos[0].events.click();assert.equal(c.videos[0].calls,1,'Reduced motion keeps explicit play');
 const d=await setup();d.videos[0].events.click();assert.equal(d.videos[0].calls,1,'Manual play never waits for load/hero/idle');d.document.hidden=true;d.documentEvents.visibilitychange();assert(d.videos[0].paused);
 console.log('PASS: real video controller waits for hero paint/idle, preserves silent visible autoplay/manual play/pause, reduced motion, Save-Data and background pause; no media downloaded.');
})().catch(e=>{console.error(e);process.exitCode=1;});
