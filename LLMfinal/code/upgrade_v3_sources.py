"""One-time mechanical integration for long inline template/source lines."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def change(file,old,new,count=1):
    p=ROOT/file;text=p.read_text(encoding='utf-8')
    if new in text and old not in text:return
    if text.count(old)!=count:raise ValueError(f'Expected {count} occurrences in {file}: {old[:70]}')
    p.write_text(text.replace(old,new),encoding='utf-8')

chat='''<section id="chat-view" class="view"><div class="page-heading chat-heading"><div><span class="eyebrow">FIND YOUR GAME. PLAN YOUR BUILD.</span><h1>어떤 게임을 만들고 싶나요?</h1><p>유형이나 실제 게임 이름으로 물어보고, 단계와 프롬프트를 이어서 확인하세요.</p></div><span class="snapshot-chip">등록 게임·가이드 검색으로 답하는 대화</span></div><div class="chat-layout"><div class="chat-panel"><div class="chat-top"><span id="chat-context"></span><div><button id="chat-new" class="text-button">새 게임으로 대화</button><button id="chat-export" class="text-button">대화 TXT 저장</button></div></div><div id="chat-messages" class="chat-messages" aria-live="polite"></div><form id="chat-form"><label for="chat-input">게임 이름이나 제작 질문</label><div class="chat-compose"><textarea id="chat-input" rows="2" maxlength="1500" placeholder="예: 펫시뮬레이터99 같은 게임 만들고 싶어 / 다음 단계 프롬프트 줘"></textarea><button class="button primary" type="submit">보내기</button></div><p class="tiny-note">Enter로 보내기 · Shift+Enter로 줄 바꿈 · 모호한 게임 이름은 후보나 주소를 확인합니다.</p></form></div><aside class="catalog-panel"><h2>이름으로 찾을 수 있는 게임</h2><input id="catalog-query" type="search" aria-label="등록 게임 이름 검색" placeholder="한글·영문 이름 검색"><p id="catalog-count" class="tiny-note"></p><div id="catalog-list"></div><p class="tiny-note">접속자 수는 공식 API의 확인 시각 기준입니다. 소규모 참고작도 이름 인식 목록에 포함합니다.</p></aside></div></section>\n'''

def main():
    change('template.html','<button id="nav-progress"','<button id="nav-chat" class="nav-button">대화로 찾기</button><button id="nav-progress"')
    change('template.html','<section id="progress-view"',chat+'<section id="progress-view"')
    change('template.html','FIVE WAYS TO START','TEN WAYS TO START')
    change('template.html','지금 인기작에서 고른 5가지 제작 유형','지금 인기작에서 고른 10가지 제작 유형')
    change('template.html','5개 인기작의 공식 관측 자료·이미지','10개 제작 유형과 확인된 실제 게임 목록·공식 관측 자료·이미지')
    change('template.html','</style></head>','</style></head>')
    change('template.html','<script>/*__APP__*/</script>','<script>/*__CHAT__*/</script><script>/*__APP__*/</script><script>/*__CHAT_UI__*/</script>')
    change('template.html','<span>v0.2</span>','<span>v0.3</span>')
    change('app.js','C=window.GuideCore,$=','C=window.GuideCore,ALL=[...D.games,...Object.values(D.variants||{})],$=')
    change('app.js','C.validateImport(JSON.parse(raw),D.games)','C.validateImport(JSON.parse(raw),ALL)')
    change('app.js','C.validateImport(JSON.parse(await file.text()),D.games)','C.validateImport(JSON.parse(await file.text()),ALL)')
    change('app.js',"['home','progress','help'].includes(view)","['home','progress','help','chat'].includes(view)")
    change('app.js',"const g=D.games.find(g=>g.slug===parts[1])","const g=window.ChatUI?.guide(parts[1])||ALL.find(g=>g.slug===parts[1])")
    change('app.js',"if(active==='progress')renderProgress();","$('nav-chat').classList.toggle('active',active==='chat');if(active==='chat')window.ChatUI?.render();if(active==='progress')renderProgress();")
    change('app.js',"$('nav-home').onclick=()=>navigate('#home');","$('nav-chat').onclick=()=>navigate('#chat');$('nav-home').onclick=()=>navigate('#home');")
    change('app.js',"$('progress-cards').innerHTML=D.games.map","$('progress-cards').innerHTML=ALL.map")
    change('app.js','const g=D.games.find(g=>g.slug===resume.dataset.resume)','const g=ALL.find(g=>g.slug===resume.dataset.resume)')
    change('app.js',"window.addEventListener('hashchange',route);","window.BuildMateApp={navigate,refresh:route,getState:()=>state,copy,download};window.addEventListener('hashchange',route);")
    change('app.js',"$('guide-breadcrumb-name').textContent=game.type;","$('guide-breadcrumb-name').textContent=game.type+(game.selectedReference?' / '+game.selectedReference.aliases[0]:'');")
    # Append known real titles outside the main card button to keep valid interactive markup.
    p=ROOT/'app.js';text=p.read_text(encoding='utf-8');a=text.index('function renderHome()');b=text.index('function selectTab',a);part=text[a:b]
    if 'known-games' not in part:
        part=part.replace('</div></article>','</div><div class="known-games">${D.catalog.filter(r=>r.guide_slug===g.slug).map(r=>`<button data-chat-example="${esc(r.aliases[0]+\' 같은 게임 만들고 싶어\')}">${esc(r.aliases[0])}</button>`).join(\'\')}</div></article>')
        text=text[:a]+part+text[b:];p.write_text(text,encoding='utf-8')
    print('v0.3 integration applied.')

if __name__=='__main__':main()
