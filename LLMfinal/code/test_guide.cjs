const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const C=require('./guide-core.js'),D=JSON.parse(fs.readFileSync(__dirname+'/data/guides.json','utf8'));
const empty=()=>({schema_version:2,settings:{name:'',workflow:'chat',experience:'beginner',context:''},progress:{}});
test('ten real sourced cards have distinct roadmaps and all 90 steps are actionable',()=>{
 assert.equal(D.games.length,10);assert.equal(D.games.reduce((n,g)=>n+g.steps.length,0),90);
 assert.equal(new Set(D.games.map(g=>g.slug)).size,10);
 for(const g of D.games){assert.ok(g.playing>0);assert.ok(g.image_data.startsWith('data:image/png;base64,'));assert.ok(g.game_url.startsWith('https://www.roblox.com/games/'));assert.ok(!Number.isNaN(Date.parse(g.observed_utc)));
  assert.equal(new Set(g.steps.map(s=>s.id)).size,g.steps.length);
  for(const s of g.steps){assert.ok(s.prepare.length>=2);assert.ok(s.files.length>=2);assert.ok(s.tasks.length>=3);assert.ok(s.tests.length>=3);assert.ok(s.tests.every(t=>t.action.length>4&&t.expected.length>4));assert.ok(s.limit&&s.tip);}
 }
});
test('every stage produces a complete, stage-specific prompt with authority and acceptance conditions',()=>{
 for(const g of D.games)for(let i=0;i<g.steps.length;i++){
  const p=C.prompt(g,i,empty()),s=g.steps[i];assert.ok(p.length>1800);assert.match(p,/검증할 조건/);assert.match(p,/서버가 소유권/);assert.ok(p.includes(s.title));assert.ok(p.includes(s.tasks[0]));assert.ok(p.includes(s.tests[0].expected));assert.match(p,/미실행/);assert.match(p,/다른 단계의 기능까지 한 번에 구현하지/);
 }
});
test('chat and file-agent workflows give different application instructions',()=>{
 const g=D.games.find(g=>g.slug==='pets'),s=empty();const p=C.prompt(g,2,s);assert.match(p,/파일을 수정했다고 말하지 마세요/);
 s.settings={name:'내 펫 마을',workflow:'files',experience:'basic',context:'Rojo 없음. PetGame 폴더만 있음.'};const q=C.prompt(g,2,s);
 assert.match(q,/내 펫 마을/);assert.match(q,/먼저 연결된 실제 프로젝트/);assert.match(q,/Rojo 없음/);assert.notEqual(p,q);
});
test('previous output is carried forward and missing work is not claimed complete',()=>{
 const g=D.games.find(g=>g.slug==='pets'),s=empty();s.progress.pets={structure:{checks:[0,1,2],notes:'Bootstrap만 만들었고 RemoteEvent 이름을 고정함.',completed:true}};
 const p=C.prompt(g,2,s);assert.match(p,/Bootstrap만 만들었고/);assert.match(p,/사용자가 확인 완료/);assert.match(p,/아직 완료 확인 안 됨/);
});
test('different genres retain their actual mechanics instead of the same generic tasks',()=>{
 const pets=D.games.find(g=>g.slug==='pets'),rpg=D.games.find(g=>g.slug==='rpg'),round=D.games.find(g=>g.slug==='round');
 assert.match(C.prompt(pets,4,empty()),/careCycleId/);assert.match(C.prompt(rpg,3,empty()),/lifeId/);assert.match(C.prompt(round,3,empty()),/전체 역할표/);
 assert.ok(!C.prompt(pets,4,empty()).includes('퀘스트 수락'));
});
test('failure prompt keeps scope and concrete failure evidence',()=>{
 const g=D.games[0],p=C.repairPrompt(g,2,empty(),'서버: line 17 nil value, 두 명 접속 후 발생');assert.match(p,/line 17 nil value/);assert.match(p,/이번 요청은 위 단계의 오류 수정/);assert.match(p,/검증 조건을 삭제해서 통과 처리하지/);
});
test('progress import sanitizes unknown steps and cannot mark unchecked work complete',()=>{
 const g=D.games[0],step=g.steps[0],raw={schema_version:2,settings:{name:'이어서 작업',workflow:'files'},progress:{[g.slug]:{[step.id]:{completed:true,checks:[0,0,999,-1,'1'],notes:'메모'},unknown:{completed:true}}}};
 const next=C.validateImport(raw,D.games);assert.equal(next.progress[g.slug][step.id].completed,false);assert.deepEqual(next.progress[g.slug][step.id].checks,[0]);assert.equal(next.progress[g.slug].unknown,undefined);assert.equal(next.settings.workflow,'files');
 raw.progress[g.slug][step.id].checks=step.tests.map((_,i)=>i);const valid=C.validateImport(raw,D.games);assert.equal(valid.progress[g.slug][step.id].completed,true);assert.equal(C.progress(valid,g).done,1);
 assert.throws(()=>C.validateImport({version:'old',progress:{}},D.games));
});
test('full guide export includes every stage and actual snapshot information',()=>{
 const g=D.games[0],text=C.exportGuide(g,empty());assert.ok(text.includes(String(g.playing)));for(const s of g.steps)assert.ok(text.includes(s.title));assert.match(text,/실제 게임에서 실행 검증했다는 뜻은 아닙니다/);
});
