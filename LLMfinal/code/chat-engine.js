(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory(require('./guide-core.js'));else root.GuideChat=factory(root.GuideCore);})(globalThis,function(C){
'use strict';
const norm=s=>String(s||'').normalize('NFKC').toLowerCase().replace(/[\s\p{P}\p{S}]/gu,'');
const title=s=>String(s||'').replace(/\[[^\]]*\]/g,'').trim();
const all=data=>[...data.games,...Object.values(data.variants||{})];
const guideId=r=>r.variant==='breakables'?'petcollect':r.guide_slug;
function groupedCatalog(data,query=''){
 const q=norm(query);
 return data.games.map(g=>({slug:g.slug,type:g.type,rows:data.catalog.filter(r=>r.guide_slug===g.slug&&(!q||[r.name,...r.aliases,g.type].some(a=>norm(a).includes(q)))).sort((a,b)=>b.playing-a.playing||a.place_id-b.place_id)})).filter(g=>g.rows.length);
}
function resolve(text,data){
 const q=norm(text),urlText=String(text).match(/(?:https?:\/\/|www\.)[^\s)]+/i);
 if(urlText){let parsed;try{parsed=new URL(urlText[0].startsWith('www.')?'https://'+urlText[0]:urlText[0]);}catch{return {kind:'unknown'};}if(!['www.roblox.com','roblox.com'].includes(parsed.hostname))return {kind:'unknown'};const match=parsed.pathname.match(/^\/(?:[a-z-]+\/)?games\/(\d+)/i);if(!match)return {kind:'unknown'};const r=data.catalog.find(r=>String(r.place_id)===match[1]);return r?{kind:'named',refs:[r]}:{kind:'unknown-url',placeId:match[1]};}
 if(/블루락라이벌|bluelockrivals|petsimulatorx|펫시뮬레이터x|펫시뮬x/.test(q))return {kind:'unknown'};
 let spans=[];
 for(const r of data.catalog)for(const alias of [...r.aliases,title(r.name)]){const a=norm(alias);if(a.length<2)continue;if(/^[a-z0-9]+$/.test(a)&&!new RegExp('(^|[^a-z0-9])'+a.split('').join(' *')+'($|[^a-z0-9])','i').test(String(text).normalize('NFKC')))continue;let at=q.indexOf(a),n=0;while(at>=0&&n++<8){const rest=q.slice(at+a.length);if(!(['피시','피쉬'].includes(a)&&rest&&/^[가-힣]/.test(rest)&&! /^(같|처럼|게임|만들|하고|은|는|을|를|이야|이랑|와|과|비교|알려|추천|어때)/.test(rest)))spans.push({ref:r,a,start:at,end:at+a.length});at=q.indexOf(a,at+1);}}
 spans=spans.filter(s=>!spans.some(t=>t.ref.place_id!==s.ref.place_id&&t.a.length>s.a.length&&t.start<=s.start&&t.end>=s.end));
 const refs=[...new Map(spans.map(s=>[s.ref.place_id,s.ref])).values()];
 if(refs.length)return {kind:refs.length===1?'named':'compare',refs};
 if(/펫키우기|펫시뮬레이터|petsimulator/.test(q)&&/같은|처럼|라는|이란|이름|그게임/.test(q))return {kind:'ambiguous',refs:data.catalog.filter(r=>r.guide_slug==='pets')};
 if(/펫/.test(q)&&/파괴물|몬스터|공격|알까기/.test(q))return {kind:'type',guideId:'petcollect'};
 const keys={pets:[['펫육성',8],['펫수집',8],['펫키우',7],['펫',3],['돌봄',5]],base:[['알수집',8],['알훔',9],['기지경쟁',9],['약탈',7],['알부화',4]],rpg:[['rpg',8],['전투성장',8],['몬스터',6],['퀘스트',5]],round:[['추리',8],['살인자',7],['비공개역할',8]],survival:[['협동생존',9],['생존',5],['캠프',7],['공포',3]],fishing:[['낚시',10],['물고기',6]],farming:[['농장',9],['정원',8],['작물',7],['씨앗',6]],tower:[['타워디펜스',12],['tds',9],['디펜스',8],['웨이브방어',9]],shooter:[['슈팅',10],['fps',10],['총싸움',9],['사격',8]],obby:[['오비',10],['obby',10],['장애물',8],['파쿠르',9],['점프게임',7]]};
 const scores=Object.entries(keys).map(([id,words])=>({id,score:words.reduce((n,[w,v])=>n+(q.includes(w)?v:0),0)})).filter(x=>x.score>0).sort((a,b)=>b.score-a.score);
 if(scores.length)return scores.length>1&&scores[0].score===scores[1].score?{kind:'type-choice',guideIds:scores.slice(0,2).map(s=>s.id)}:{kind:'type',guideId:scores[0].id};
 return {kind:'none'};
}
function contextualGuide(data,id,placeId){const g=all(data).find(g=>g.slug===id);if(!g)return null;const r=data.catalog.find(r=>r.place_id===placeId);return r?{...g,selectedReference:r}:g;}
function reply(text,session,data,state){
 const result=resolve(text,data),q=norm(text),old=session||{},out={kind:'assistant',text:'',actions:[],sources:[]},date=s=>new Intl.DateTimeFormat('ko-KR',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Seoul'}).format(new Date(s))+' KST';
 const choices=refs=>refs.map(r=>({kind:'ask',value:r.aliases[0]+' 같은 게임 만들고 싶어',label:title(r.name)}));
 if(result.kind==='none'&&/인기게임|인기유형|유형목록|유저많은|어떤유형/.test(q)){const refs=[...data.catalog].sort((a,b)=>b.playing-a.playing).slice(0,5);return {...out,text:`제작 가이드는 ${data.games.length}개 유형입니다.\n${data.games.map(g=>'• '+g.type).join('\n')}\n\n등록작 중 관측 접속자가 많은 예시\n${refs.map(r=>`${title(r.name)}: ${r.playing.toLocaleString('ko-KR')}명 (${date(r.observed_utc)})`).join('\n')}\n\n전체 Roblox의 공식 순위가 아닌 등록된 작품의 관측값입니다. 게임 이름이나 유형을 골라 주세요.`,actions:choices(refs),sources:refs.map(r=>({title:r.name,url:r.game_url})),session:old};}
 if(result.kind==='unknown-url')return {...out,text:`주소의 placeId ${result.placeId}는 현재 등록된 ${data.catalog.length}개 게임 자료에서 확인되지 않습니다. 정확한 제목과 핵심 행동을 알려 주세요. 확인하지 않은 이름·현재 접속자 수·유형은 만들어 답하지 않습니다.`,session:old};
 if(result.kind==='unknown'||result.kind==='none'&&/같은게임|같은거|처럼만들|라는게임|게임만들고싶/.test(q))return {...out,text:'그 이름을 현재 게임 자료에서 특정하지 못했습니다. 공식 Roblox 게임 주소나 정확한 영문 제목을 알려 주세요. 또는 “펫 육성 수집 게임”, “낚시 게임”처럼 유형으로 시작할 수 있습니다.',session:old};
 if(result.kind==='ambiguous')return {...out,text:'“펫키우기” 같은 표현만으로 특정 인기 게임 하나를 확인할 수는 없습니다.\nAdopt Me!는 돌봄·입양형, Pet Simulator 99는 펫으로 파괴물을 공략해 코인·알을 모으는 수집형입니다. 어느 게임인지 선택하거나 공식 주소를 보내 주세요. 알이 나온다는 이유만으로 모두 기지 경쟁 유형으로 분류하지 않습니다.',actions:choices(result.refs),session:old};
 if(result.kind==='compare')return {...out,text:'말씀하신 게임은 다음처럼 구분됩니다.\n\n'+result.refs.map(r=>`${title(r.name)} → ${all(data).find(g=>g.slug===guideId(r))?.type}\n핵심: ${r.mechanics.join(' → ')}\n관측 접속자 ${r.playing.toLocaleString('ko-KR')}명 · ${date(r.observed_utc)}`).join('\n\n')+'\n\n기준으로 삼을 게임을 골라 주세요.',actions:choices(result.refs),sources:result.refs.map(r=>({title:r.name,url:r.game_url})),session:old};
 if(result.kind==='type-choice')return {...out,text:'두 제작 유형이 함께 들어 있습니다. 핵심 루프를 먼저 골라 주세요.',actions:result.guideIds.map(id=>({kind:'ask',value:data.games.find(g=>g.slug===id).type+' 게임 만들고 싶어',label:data.games.find(g=>g.slug===id).type})),session:old};
 let id=old.guideId,placeId=old.referencePlaceId,index=old.stepIndex||0,ref,newSelection=false;
 if(result.kind==='named'){ref=result.refs[0];id=guideId(ref);placeId=ref.place_id;newSelection=id!==old.guideId||placeId!==old.referencePlaceId;if(newSelection)index=0;}
 if(result.kind==='type'){id=result.guideId;newSelection=id!==old.guideId;if(newSelection){index=0;placeId=null;}}
 const g=contextualGuide(data,id,placeId);
 if(!g)return {...out,text:`만들고 싶은 게임이나 유형을 말해 주세요. 확인된 게임 ${data.catalog.length}개와 한글 별칭, 제작 유형 ${data.games.length}개에서 찾습니다.\n\n예: “펫 육성 수집 게임 만들고 싶어”, “펫시뮬레이터99처럼 만들래”, “피쉬잇 같은 게임은 어떻게 만들어?”\n정한 뒤에는 “2단계 알려줘”, “이 단계 프롬프트 줘”, “다음 단계”라고 이어갈 수 있습니다.`,actions:[{kind:'ask',value:'펫 육성 수집 게임 만들고 싶어',label:'펫 육성 게임'},{kind:'ask',value:'피쉬잇 같은 게임 만들고 싶어',label:'피쉬잇처럼'}],session:old};
 const number=String(text).match(/(\d{1,2})\s*단계/),next=/다음단계|다음으로|그다음/.test(q)||q==='다음',wantPrompt=/프롬프트|요청문/.test(q);
 if(number){const n=Number(number[1]);if(n<1||n>g.steps.length)return {...out,text:`이 가이드는 ${g.steps.length}단계입니다. 1~${g.steps.length}단계 중에서 골라 주세요.`,session:old};index=n-1;}else if(next)index=Math.min(index+1,g.steps.length-1);else if(/처음부터|첫단계/.test(q))index=0;
 ref=ref||data.catalog.find(r=>r.place_id===placeId);
 const current={guideId:id,referencePlaceId:placeId||null,stepIndex:index},sources=ref?[{title:ref.name,url:ref.game_url}]:[],s=g.steps[index];
 if(/유저|접속자|몇명|인기있/.test(q)){const refs=ref?[ref]:data.catalog.filter(r=>r.guide_slug===(id==='petcollect'?'pets':id));return {...out,text:refs.map(r=>`${title(r.name)}: 관측 접속자 ${r.playing.toLocaleString('ko-KR')}명 (${date(r.observed_utc)})`).join('\n')+'\n\n이는 확인 시각의 공식 API 스냅샷입니다. 현재 순간의 숫자·성장률·리텐션을 뜻하지 않습니다.',sources:refs.map(r=>({title:r.name,url:r.game_url})),session:current};}
 if(/오류|에러|안돼|안되|실패/.test(q))return {...out,text:`${index+1}단계 “${s.title}”의 문제를 좁히겠습니다.\n서버/클라이언트 구분, 재현한 행동, 기대 결과와 실제 결과, Output 오류 전문·관련 파일을 알려 주세요. 아래 요청문은 현재 단계 범위를 유지해 에이전트에게 수정을 맡기는 용도입니다. 원인은 아직 확정하지 않습니다.`,prompt:C.repairPrompt(g,index,state,text),actions:[{kind:'guide',guideId:id,index,label:'현재 단계·기록 열기'}],session:current,sources};
 if(wantPrompt)return {...out,text:`${g.type} · ${index+1}단계 “${s.title}” 요청문입니다.\n현재 설정과 최근 작업 기록을 포함했습니다. 에이전트에 전달한 뒤 조건을 직접 확인하세요.`,prompt:C.prompt(g,index,state),actions:[{kind:'guide',guideId:id,index,label:'해당 단계 열기'}],sources,session:current};
 if(number||next||(/이번단계|뭐부터|첫단계|구체적|자세히|순서/.test(q)&&!newSelection))return {...out,text:`${index+1}/${g.steps.length}단계 · ${s.title}\n\n목표: ${s.goal}\n\n먼저 준비할 것\n${s.prepare.map((x,i)=>`${i+1}. ${x}`).join('\n')}\n\n에이전트 작업\n${s.tasks.map((x,i)=>`${i+1}. ${x}`).join('\n')}\n\n완료 확인\n${s.tests.map(t=>'• '+t.action+' → '+t.expected).join('\n')}\n\n${s.limit}\n이전 작업의 완료 여부는 진행 기록과 Studio에서 확인하세요.`,actions:[{kind:'ask',value:`${index+1}단계 프롬프트 줘`,label:'이 단계 프롬프트'},{kind:'guide',guideId:id,index,label:'단계 화면 열기'}],session:current,sources};
 const named=ref?`“${title(ref.name)}”를 찾았습니다.\n유형: ${g.type}\n핵심: ${ref.mechanics.join(' → ')}\n관측 접속자 ${ref.playing.toLocaleString('ko-KR')}명 · ${date(ref.observed_utc)}\n\n`:'';
 const difference=ref&&ref.place_id!==g.place_id?'같은 큰 유형의 기본 제작 가이드입니다. 선택 작품의 세부 기능이 전부 동일하다는 뜻은 아니며, 차이는 프롬프트의 참고 구조로 전달합니다.\n\n':'';
 return {...out,text:`${named}${difference}${ref?'이 구조를 참고해':'말씀하신 '+g.type+'은 먼저'} ${g.prototype} 규모로 시작합니다.\n\n제작 순서\n${g.steps.map((s,i)=>`${i+1}. ${s.title}`).join('\n')}\n\n첫 작업: ${g.steps[0].goal}\n\n${g.deferred}\n“1단계 자세히” 또는 “1단계 프롬프트 줘”라고 이어서 물어보세요.`,actions:[{kind:'ask',value:'1단계 자세히 알려줘',label:'1단계 자세히'},{kind:'ask',value:'1단계 프롬프트 줘',label:'첫 프롬프트'},{kind:'guide',guideId:id,index:0,label:'전체 가이드'}],sources,session:current};
}
return {norm,resolve,guideId,groupedCatalog,allGuides:all,contextualGuide,reply};
});
