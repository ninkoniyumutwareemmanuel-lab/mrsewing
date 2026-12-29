const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const src=fs.readFileSync(path.resolve(__dirname,'../_templates/photo-browser.js'),'utf8');const code=src.slice(src.indexOf('function relatedCandidates('),src.indexOf('\nfunction candidates('));
const run=vm.runInNewContext('('+code+')');
const group=(id,garment,audience,styles=[],rank=0)=>({id,kind:'design',categoryIds:[audience+'-'+garment],galleryRank:rank,relatedMetadata:{garments:[garment],audiences:[audience],styles}});
const current=group('selected','suit','men',['double-breasted','three-piece']);const double=group('same-style','suit','men',['double-breasted'],30);const single=group('other-style','suit','men',['single-breasted','three-piece'],1);const women=group('other-audience','suit','women',['double-breasted']);const shirt=group('other-garment','shirt','men');
assert.equal(Array.from(run(current,[shirt,women,single,double,current]),g=>g.id).join(','),'same-style,other-style');assert.equal(run(current,[shirt,women]).length,0);single.kind='project';assert.equal(run(current,[double,single],true).map(g=>g.id).join(','),'other-style');
assert(src.includes('others=relatedCandidates(g,list,only)'),'Standalone and modal must use the same ranking');assert(src.includes('rememberSelection(current,p)'));const bootstrap=fs.readFileSync(path.resolve(__dirname,'../_templates/quotation-bootstrap.js'),'utf8');assert(bootstrap.includes("selected?.origin === location.pathname"));assert(bootstrap.includes("!location.pathname.startsWith('/services/curtains/')"));
console.log('PASS same garment+audience, exact style first, no mixed filler, actual-work-only, shared modal/standalone and origin-bounded quote selection');

const pd=vm.runInNewContext(src.match(/const publicDesign=(.*?);\n/)[1]);assert.equal(pd({kind:'project',designIds:['MS-277']}),'MS-277');assert.equal(pd({kind:'project',designIds:['MS-1','MS-2']}),undefined);assert.equal(pd({kind:'project',privateReviewOnly:true}),undefined);
console.log('PASS unique verified public project/design match;ambiguous or unmatched private project receives no invented public design ID');
