const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.BUILD_PROJECT=JSON.parse(fs.readFileSync(__dirname+'/data/build_project.json','utf8'));
const {prompt,sanitize,workPacket,qualityPacket}=require('./build-workbench.js');
let r=sanitize({stage:99,records:{3:{checks:[0,0,2,-1,true,99],error:'x'.repeat(6000)}}});
assert.equal(r.stage,1);assert.deepEqual(r.records[3].checks,[0,2]);assert.equal(r.records[3].error.length,4000);
const p=prompt(3,{checks:[1],error:'Output: test error'});
assert.ok(p.includes('Config.Stage=3'));assert.ok(p.includes('LocalScript')||p.includes('ModuleScript'));assert.ok(p.includes('Output: test error'));
assert.ok(p.includes('직접 실행 증거 아님'));assert.ok(p.includes('괴수'));
for(let i=1;i<=6;i++){assert.ok(prompt(i).includes(`${i}/6`));assert.ok(BUILD_PROJECT.packages[i]);}
const packet=workPacket(4,{error:'Output: carry failed'});
assert.ok(packet.includes('Output: carry failed'));
for(const [name,file] of Object.entries(BUILD_PROJECT.files)){assert.ok(packet.includes(name));assert.ok(packet.includes(file.code.replace('Stage = 6','Stage = 4')));}
assert.ok(packet.includes('최신 수정본'));
for(let i=0;i<BUILD_PROJECT.quality.steps.length;i++){
 const q=qualityPacket(i,{error:'quality-error'});
 assert.ok(q.includes('quality-error')&&q.includes(BUILD_PROJECT.quality.steps[i].outcome));
 assert.ok(q.includes('실행하지 못한 테스트는 미실행'));
 assert.ok(!q.includes('저장·결제는 이번 범위가 아닙니다.'));
 for(const x of BUILD_PROJECT.quality.steps[i].tests)assert.ok(q.includes(x));
}
assert.deepEqual(sanitize({qualityChecks:['saving','fake','saving'],qualityStep:99}).qualityChecks,['saving']);
assert.deepEqual(sanitize({release:['pickup','pickup','unknown',true]}).release,['pickup']);
assert.deepEqual(sanitize({stage:5,records:{5:{checks:[1],error:'mine'}}}).records[5],{checks:[1],error:'mine'});
const html=fs.readFileSync(__dirname+'/index.html','utf8');assert.ok(html.includes('id="nav-build"'));assert.ok(!html.includes('/*__BUILD_'));
const source=fs.readFileSync(__dirname+'/template.html','utf8');const ids=[...source.matchAll(/\bid="([^"]+)"/g)].map(x=>x[1]);assert.equal(new Set(ids).size,ids.length);
for(const m of fs.readFileSync(__dirname+'/build-workbench.js','utf8').matchAll(/\$\('([^']+)'\)/g))assert.ok(ids.includes(m[1]),m[1]);
// Every embedded script parses; execution requires a real DOM.
for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(m[1]);
// Run the actual workbench controller against a small DOM fixture.
// Exercises stage navigation, code downloads, progress persistence; no browser/Studio claim.
const elements=Object.fromEntries(ids.map(id=>[id,{textContent:'',innerHTML:'',value:'',listeners:{},addEventListener(k,f){this.listeners[k]=f;}}]));
const storage=new Map(),events={},downloads=[];let lastBlob;
const doc={getElementById:id=>{assert.ok(elements[id],id);return elements[id];},addEventListener:(k,f)=>events[k]=f,createElement:()=>({click(){downloads.push({name:this.download,blob:lastBlob});}})};
const ctx={window:{BUILD_PROJECT},document:doc,localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},
 Blob,URL:{createObjectURL:b=>{lastBlob=b;return 'blob:fixture';},revokeObjectURL(){}},atob,setTimeout(){},navigator:{clipboard:{writeText:async()=>{}}},console};
vm.runInNewContext(fs.readFileSync(__dirname+'/build-workbench.js','utf8'),ctx);
assert.ok(elements['build-stage-title'].textContent.startsWith('1.'));
events.click({target:{closest:selector=>selector==='[data-build-stage]'?{dataset:{buildStage:'6'}}:null}});
assert.ok(elements['build-stage-title'].textContent.startsWith('6.'));
assert.ok(elements['build-installer-code'].textContent.includes('Stage = 6'));
elements['build-all-files'].onclick();assert.ok(downloads.pop().name.endsWith('.zip'));
elements['build-packet'].onclick();assert.ok(downloads.pop().name.includes('stage6-with-Luau'));
elements['build-finish-tests'].listeners.change({target:{matches:()=>true,dataset:{buildRelease:'goal'},checked:true}});
assert.deepEqual(JSON.parse(storage.get('buildmate-egg-rescue-v1')).release,['goal']);
assert.ok(elements['build-finish-status'].textContent.includes('1/12'));
events.click({target:{closest:selector=>selector==='[data-quality-step]'?{dataset:{qualityStep:'3'}}:null}});
assert.ok(elements['build-quality-detail'].innerHTML.includes('진행 저장'));
elements['build-quality-save'].onclick();assert.ok(downloads.pop().name.includes('quality-4'));
elements['build-quality-done'].listeners.change({target:{checked:true}});
assert.deepEqual(JSON.parse(storage.get('buildmate-egg-rescue-v1')).qualityChecks,['saving']);
console.log('PASS build workbench: stage prompts, input validation, embedded JS syntax, DOM contracts');
