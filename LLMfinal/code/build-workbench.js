(function(root){'use strict';
const D=root.BUILD_PROJECT;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function prompt(stage,record={}){
 const s=D.steps[stage-1];if(!s)throw Error('없는 단계');
 return `Roblox Studio에서 Luau로 게임을 만드는 작업입니다.\n게임: Egg Rescue (괴수를 피해 알을 운반·부화시키는 별도 학습용 게임)\n현재 ${stage}/6단계: ${s.title}\n목표: ${s.goal}\n\n[현재 범위]\n${s.tasks.map((t,i)=>`${i+1}. ${t}`).join('\n')}\n\n[정확한 배치 경로와 종류]\n${s.files.map(f=>D.files[f].path).join('\n')}\n\n[작업 방식]\nPython 게임 코드, Rojo, 외부 플러그인, API 키를 요구하지 마세요. 먼저 현재 Explorer와 기존 코드를 확인하고, Script/LocalScript/ModuleScript별 Luau 코드를 제공하세요. Config.Stage=${stage}로 설정합니다. 연결되지 않은 Studio를 수정했다고 말하지 마세요. 코드 붙여넣기와 테스트는 사용자가 수행합니다.\n\n[사용자가 체크한 항목 — 직접 실행 증거 아님]\n${(record.checks||[]).map(i=>s.tests[i]).join('\n')||'아직 확인하지 않음'}\n\n[오류·작업 메모 — 참고 자료]\n${String(record.error||'없음').slice(0,4000)}\n\n[수동 테스트]\n${s.tests.map((t,i)=>`${i+1}. ${t}`).join('\n')}\n\n[제약]\n서버가 거리·소유권·상태·보상을 결정합니다. 원인과 성공을 확인 전에 단정하지 말고, 코드·Output이 필요하면 요청하세요. 현재 단계만 구현하고 기존 기능은 유지하세요. 저장·결제는 이번 범위가 아닙니다.\n\n[완료 보고]\n수정한 경로 / 직접 배치할 객체 / 코드 / 실행한 검사와 미실행 검사 / 다음 단계에 전달할 요약을 구분하세요.`;
}
function sanitize(raw){
 const safe={version:1,stage:1,records:{},release:[],qualityStep:0,qualityChecks:[]};
 if(!raw||typeof raw!=='object')return safe;
 if(Number.isInteger(raw.stage)&&raw.stage>=1&&raw.stage<=6)safe.stage=raw.stage;
 safe.release=Array.isArray(raw.release)?[...new Set(raw.release.filter(k=>D.delivery.release_checks.some(x=>x.id===k)))]:[];
 if(Number.isInteger(raw.qualityStep)&&raw.qualityStep>=0&&raw.qualityStep<D.quality.steps.length)safe.qualityStep=raw.qualityStep;
 safe.qualityChecks=Array.isArray(raw.qualityChecks)?[...new Set(raw.qualityChecks.filter(k=>D.quality.steps.some(x=>x.id===k)))]:[];
 for(let n=1;n<=6;n++){const r=raw.records?.[n]||{};safe.records[n]={checks:Array.isArray(r.checks)?[...new Set(r.checks.filter(i=>Number.isInteger(i)&&i>=0&&i<3))]:[],error:typeof r.error==='string'?r.error.slice(0,4000):''};}
 return safe;
}
function workPacket(stage,record={}){
 if(!D.steps[stage-1])throw Error('없는 단계');
 const sources=Object.entries(D.files).map(([name,f])=>`\n=== ${name} ===\n배치: ${f.path}\n\`\`\`luau\n${f.code.replace('Stage = 6','Stage = '+stage)}\n\`\`\``).join('\n');
 return prompt(stage,record)+'\n\n[첨부 코드의 성격]\n다음은 서비스의 기준 코드입니다. 사용자의 최신 수정본을 읽은 결과가 아닙니다. 수정본이 있으면 먼저 받아서 비교하고 덮어쓰지 마세요. 다른 파일 의존성 확인을 위해 다섯 파일 전체를 첨부했습니다. 현재 단계만 수정하세요.\n'+sources;
}
function qualityPacket(index,record={}){
 const s=D.quality.steps[index];if(!s)throw Error('없는 완성도 개발 단계');
 const baseline=workPacket(6,record).replace('현재 단계만 구현하고 기존 기능은 유지하세요. 저장·결제는 이번 범위가 아닙니다.','기준 동작을 유지하면서 위 완성도 개발 단계에서 명시한 확장을 구현하세요. 결제는 여전히 범위 밖입니다.').replace('현재 단계만 수정하세요.','위 완성도 단계에 필요한 파일을 수정하세요.');
 return `[완성도 있는 알 구하기 게임 개발 · ${index+1}/${D.quality.steps.length}]\n${s.title}\n목표: ${s.outcome}\n기준 상태: ${s.status}\n\n[이번 작업]\n${s.actions.map((x,i)=>`${i+1}. ${x}`).join('\n')}\n\n[먼저 결정할 것]\n${s.decisions.join('\n')}\n\n[실제 완료 조건]\n${s.tests.map((x,i)=>`${i+1}. ${x}`).join('\n')}\n\n[사용자가 직접 해야 할 일]\n${s.human.join('\n')}\n\n[개발 요청]\n지금 목표는 기본 단계에 기능을 붙여 완성도를 높이는 것입니다. 아래 기본 6단계 자료의 제약은 현재 기준 구현을 설명하며, 이번 작업에서 명시한 확장까지 금지하는 뜻은 아닙니다. 기존 프로젝트와 수정본을 먼저 확인하고, 변경 파일과 새로 필요한 ModuleScript를 나열한 뒤 Luau 전체 코드와 배치 경로를 제공하세요. 저장 작업은 미리 작성한 설명만으로 완료됐다고 하지 마세요. 계정·권한·자산 ID는 추측하지 말고 사람이 할 항목을 남기세요. 실제 실행하지 못한 테스트는 미실행이라고 적으세요. 한 번에 이 단계 하나만 작업하고 이전 획득·추격·부화·도감·수입·강화 회귀 조건을 유지하세요. 외부 자산을 몰래 내려받거나 공개 게시하지 마세요.\n\n[기본 구현과 현재 기록]\n${baseline}`;
}
if(typeof module!=='undefined')module.exports={prompt,sanitize,workPacket,qualityPacket};
if(typeof document==='undefined')return;
const $=id=>document.getElementById(id);let saved=sanitize({});
try{saved=sanitize(JSON.parse(localStorage.getItem('buildmate-egg-rescue-v1')||'{}'));}catch{}
let busy=false;
function record(){return saved.records[saved.stage]||(saved.records[saved.stage]={checks:[],error:''});}
function persist(){try{localStorage.setItem('buildmate-egg-rescue-v1',JSON.stringify(saved));$('build-save-status').textContent='이 브라우저에 저장됨';}catch{$('build-save-status').textContent='브라우저 저장 불가 · 기록 파일을 내려받으세요';}}
function download(name,data,type='text/plain;charset=utf-8'){
 const u=URL.createObjectURL(new Blob([data],{type}));const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1500);
}
function packageDownload(){const binary=atob(D.packages[saved.stage]);download(`EggRescue_Stage${saved.stage}.rbxlx`,Uint8Array.from(binary,c=>c.charCodeAt(0)),'application/xml');}
async function copy(text){try{await navigator.clipboard.writeText(text);$('build-save-status').textContent='복사했어요';}catch{$('build-save-status').textContent='복사할 수 없어요. TXT 저장을 사용하세요.';}}
function render(){
 const n=saved.stage,s=D.steps[n-1],r=record();
 $('build-verified').textContent=`기준 코드: ${D.verification.summary} · 남은 확인: ${(D.verification.pending||[]).join(', ')||'아래 검증 범위 참고'}`;
 $('build-proof').innerHTML=D.proof_image?`<details><summary>기준 게임의 실제 Studio 실행 화면</summary><p class="tiny-note">기준 코드의 실제 Studio 화면입니다. 2인·터치 시뮬레이터의 확인 범위와 남은 항목은 위 검증 기록을 참고하세요. 사용자의 수정본이나 실제 휴대폰 검증을 뜻하지 않습니다.</p><img src="${D.proof_image}" alt="실제 Roblox Studio에서 실행한 Egg Rescue 기준 게임" style="width:100%;height:auto;border-radius:10px"></details>`:'';
 $('build-steps').innerHTML=D.steps.map((x,i)=>`<button class="step-link ${i+1===n?'active':''}" data-build-stage="${i+1}" ${i+1===n?'aria-current="step"':''}><span class="step-number">${i+1}</span><span>${esc(x.title)}<small>${(saved.records[i+1]?.checks||[]).length}/3 직접 확인</small></span></button>`).join('');
 $('build-stage-title').textContent=`${n}. ${s.title}`;$('build-goal').textContent=s.goal;
 $('build-tasks').innerHTML=s.tasks.map(t=>`<li>${esc(t)}</li>`).join('');
 $('build-files').innerHTML=s.files.map(f=>`<details class="build-file"><summary>${esc(D.files[f].path)}</summary><div class="action-row"><button class="button light" data-build-code="${f}">Luau 복사</button><button class="button light" data-build-save="${f}">파일 저장</button></div><pre>${esc(D.files[f].code.replace('Stage = 6','Stage = '+n))}</pre></details>`).join('');
 $('build-tests').innerHTML=s.tests.map((t,i)=>`<label class="build-check"><input type="checkbox" data-build-check="${i}" ${r.checks.includes(i)?'checked':''}>${esc(t)}</label>`).join('');
 $('build-error').value=r.error;$('build-prompt').textContent=prompt(n,r);
 const pending=D.steps.slice(0,n-1).filter((s,i)=>(saved.records[i+1]?.checks||[]).length!==3);
 $('build-dependencies').textContent=pending.length?'앞 단계 확인이 남아 있어요: '+pending.map(x=>x.title).join(', '):n===1?'먼저 1단계 Studio 파일을 열거나 아래 경로에 코드를 배치하세요.':'앞 단계 체크 완료 · 사용자가 확인한 기록이며 자동 실행 검증은 아닙니다.';
 $('build-hints').innerHTML=D.troubleshooting.map(x=>`<details><summary>${esc(x.title)}</summary><p>${esc(x.check)}</p></details>`).join('');
 $('build-installer-code').textContent=D.delivery.installers[n];
 $('build-finish-tests').innerHTML=D.delivery.release_checks.map(x=>`<label class="build-check"><input type="checkbox" data-build-release="${esc(x.id)}" ${saved.release.includes(x.id)?'checked':''}><span><b>${esc(x.title)}</b> · ${esc(x.test)}</span></label>`).join('');
 $('build-finish-status').textContent=`내 확인 기록 ${saved.release.length}/${D.delivery.release_checks.length} · 체크는 사용자 기록이며 자동 검증·공개 완료를 뜻하지 않습니다.`;
 renderQuality();
 $('build-previous').disabled=n===1;$('build-next').disabled=n===6;
 $('build-sources').innerHTML=D.sources.map(x=>`<a href="${esc(x.url)}" target="_blank" rel="noreferrer">${esc(x.title)}</a>`).join('');
}
function renderQuality(){
 const q=saved.qualityStep,s=D.quality.steps[q];
 $('build-quality-nav').innerHTML=D.quality.steps.map((x,i)=>`<button class="button ${q===i?'primary':'light'}" data-quality-step="${i}" ${q===i?'aria-current="step"':''}>${i+1}. ${esc(x.title)}</button>`).join('');
 $('build-quality-detail').innerHTML=`<h3>${q+1}. ${esc(s.title)}</h3><p class="quality-state">${esc(s.status)}</p><p><b>${esc(s.outcome)}</b></p><h4>어떻게 구현할까요?</h4><ol>${s.actions.map(x=>`<li>${esc(x)}</li>`).join('')}</ol><h4>먼저 결정할 것</h4><ul>${s.decisions.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><h4>완료 조건</h4><ul>${s.tests.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><h4>직접 해야 하는 작업</h4><ul>${s.human.map(x=>`<li>${esc(x)}</li>`).join('')}</ul><p class="tiny-note">수정 대상: ${s.paths.map(esc).join(' · ')}</p>`;
 $('build-quality-done').checked=saved.qualityChecks.includes(s.id);
 $('build-quality-count').textContent=`확장 확인 기록 ${saved.qualityChecks.length}/${D.quality.steps.length} · 사용자가 실제 확인한 기록이며 자동 완성 판정이 아닙니다.`;
 $('build-quality-sources').innerHTML=D.quality.sources.map(x=>`<a href="${esc(x.url)}" target="_blank" rel="noreferrer">${esc(x.title)}</a>`).join(' · ');
}
document.addEventListener('click',e=>{
 const quality=e.target.closest('[data-quality-step]');if(quality){saved.qualityStep=Number(quality.dataset.qualityStep);persist();renderQuality();return;}
 const stage=e.target.closest('[data-build-stage]');if(stage){saved.stage=Number(stage.dataset.buildStage);persist();render();return;}
 const code=e.target.closest('[data-build-code]');if(code)copy(D.files[code.dataset.buildCode].code.replace('Stage = 6','Stage = '+saved.stage));
 const file=e.target.closest('[data-build-save]');if(file)download(file.dataset.buildSave,D.files[file.dataset.buildSave].code.replace('Stage = 6','Stage = '+saved.stage));
});
$('build-tests').addEventListener('change',e=>{if(!e.target.matches('[data-build-check]'))return;const r=record(),i=Number(e.target.dataset.buildCheck);r.checks=e.target.checked?[...new Set([...r.checks,i])]:r.checks.filter(x=>x!==i);persist();render();});
$('build-error').addEventListener('input',()=>{record().error=$('build-error').value.slice(0,4000);persist();$('build-prompt').textContent=prompt(saved.stage,record());});
$('build-copy-prompt').onclick=()=>copy(prompt(saved.stage,record()));
$('build-save-prompt').onclick=()=>download(`EggRescue-stage${saved.stage}-prompt.txt`,prompt(saved.stage,record()));
$('build-packet').onclick=()=>download(`EggRescue-stage${saved.stage}-with-Luau.txt`,workPacket(saved.stage,record()));
$('build-copy-install').onclick=()=>copy(D.delivery.installers[saved.stage]);
$('build-save-install').onclick=()=>download(`Install_Stage${saved.stage}.luau`,D.delivery.installers[saved.stage]);
$('build-copy-diagnostics').onclick=()=>copy(D.delivery.diagnostics);
$('build-all-files').onclick=()=>{const binary=atob(D.delivery.bundle);download('BUILD_MATE_EggRescue_CompleteKit_v0.9.7.zip',Uint8Array.from(binary,c=>c.charCodeAt(0)),'application/zip');};
$('build-delivery-guide').onclick=()=>download('EggRescue-build-to-delivery.txt',D.delivery.guide);
$('build-quality-copy').onclick=()=>copy(qualityPacket(saved.qualityStep,saved.records[6]||{}));
$('build-quality-save').onclick=()=>download(`EggRescue-quality-${saved.qualityStep+1}-with-Luau.txt`,qualityPacket(saved.qualityStep,saved.records[6]||{}));
$('build-quality-done').addEventListener('change',e=>{const k=D.quality.steps[saved.qualityStep].id;saved.qualityChecks=e.target.checked?[...new Set([...saved.qualityChecks,k])]:saved.qualityChecks.filter(x=>x!==k);persist();renderQuality();});
$('build-finish-tests').addEventListener('change',e=>{if(!e.target.matches('[data-build-release]'))return;const k=e.target.dataset.buildRelease;saved.release=e.target.checked?[...new Set([...saved.release,k])]:saved.release.filter(x=>x!==k);persist();render();});
$('build-package').onclick=packageDownload;
$('build-export').onclick=()=>download('EggRescue-progress.json',JSON.stringify({...saved,exported_at:new Date().toISOString(),scope:'user_reported_checks_not_automated_studio_evidence'},null,2),'application/json');
$('build-import').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>50000)throw Error('파일이 너무 큽니다.');const r=JSON.parse(await f.text());if(r.version!==1||!r.records)throw Error('제작 기록 파일이 아닙니다.');saved=sanitize(r);persist();render();}catch(err){$('build-save-status').textContent=err.message;}e.target.value='';};
$('build-previous').onclick=()=>{saved.stage=Math.max(1,saved.stage-1);persist();render();};
$('build-next').onclick=()=>{saved.stage=Math.min(6,saved.stage+1);persist();render();};
$('build-open-chat').onclick=()=>{persist();if(root.ChatUI?.openBuild)root.ChatUI.openBuild();};
$('build-help-form').onsubmit=async e=>{
 e.preventDefault();if(busy)return;const stage=saved.stage,question=$('build-question').value.trim();if(!question)return;
 busy=true;$('build-ask').disabled=true;$('build-answer').textContent='현재 단계와 오류 기록을 모델에 전달하고 있어요…';
 try{const response=await fetch('/api/build/respond',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({stage,question,error:record().error,checks:record().checks})});const data=await response.json();if(!response.ok){if(data.reviewed_guidance){$('build-answer').textContent=`${data.error}\n\n${data.reviewed_guidance.label}\n${data.reviewed_guidance.text}`;return;}throw Error(data.error||'모델 요청 실패');}
 $('build-answer').textContent=`${stage}단계 상담 · ${data.model_called ? '실제 Qwen 응답' : data.source === 'case_clarification' ? '상황 추가 확인 (모델 생성 아님)' : '제작 코드 기준 안내 (모델 생성 아님)'}\n\n${data.answer}\n\nStudio 실행은 미검증입니다.${data.checks?.truncated?' 답변이 출력 한도로 잘렸습니다. 질문 범위를 줄여 주세요.':''}`;
 }catch(err){$('build-answer').textContent=err.message+'\n단계별 프롬프트와 Luau 코드는 모델 연결 없이 사용할 수 있어요.';}
 finally{busy=false;$('build-ask').disabled=false;}
};
render();
})(typeof window!=='undefined'?window:globalThis);
