"""One-time local integration; preserves existing catalog/chat screens."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=ROOT/'template.html';s=p.read_text(encoding='utf-8')
if 'id="nav-build"' not in s:
 s=s.replace('<button id="nav-chat"','<button id="nav-build" class="nav-button">만들기</button><button id="nav-chat"',1)
 s=s.replace('<section id="chat-view"', '''<section id="build-view" class="view">
<div class="build-hero"><div><span class="eyebrow">BUILD A PLAYABLE GAME</span><h1>숲 괴수에게서 알 구하기</h1><p>Studio에 Luau 코드를 넣어 첫 게임을 만들어 보세요.<br>알 획득 → 괴수 추격 → 안전 귀환 → 부화 → 강화</p></div><button id="build-package" class="button primary">현재 단계 Studio 파일 받기</button></div>
<p class="build-scope">독립적인 학습용 게임 · 6단계 · 저장·결제 없음 · 기준 코드 제공, Studio 실제 플레이는 확인 예정</p>
<div class="build-layout"><aside class="build-sidebar"><div id="build-steps"></div><div class="build-record-actions"><button id="build-export" class="button light">제작 기록 저장</button><label>기록 불러오기<input id="build-import" type="file" accept=".json,application/json"></label></div><p id="build-save-status" class="tiny-note">체크는 이 브라우저에 보관됩니다.</p></aside>
<article class="build-main"><h2 id="build-stage-title"></h2><p id="build-goal"></p><p id="build-dependencies"></p>
<div class="build-setup"><h3>Studio에서 시작하기</h3><ol><li>위 버튼으로 현재 단계의 <code>.rbxlx</code> 파일을 내려받고 Roblox Studio에서 엽니다.</li><li>왼쪽 위 Play로 실행합니다. 맵은 실행 중 서버가 생성합니다.</li><li>코드를 직접 넣으려면 아래 경로에 Folder와 정확한 Script 종류를 만들고 파일별 Luau를 붙여넣습니다. 기존 코드와 중복 배치하지 마세요.</li></ol><p>Python·API 키·외부 플러그인이 필요하지 않습니다. 파일을 열고 실행하는 작업은 직접 해 주세요.</p></div>
<h3>이번 단계에서 만들 것</h3><ol id="build-tasks"></ol>
<h3>AI에게 줄 프롬프트</h3><p>현재 단계·확인 항목·오류 메모를 반영한 요청문입니다.</p><div class="action-row"><button id="build-copy-prompt" class="button primary">프롬프트 복사</button><button id="build-save-prompt" class="button light">TXT 저장</button></div><pre id="build-prompt"></pre>
<h3>Studio에 넣을 Luau 기준 코드</h3><p class="tiny-note">미리 작성한 참고 구현입니다. 버튼을 누를 때 모델이 생성한 코드가 아닙니다. 각 단계 파일은 Config.Stage로 구현 범위를 제한합니다.</p><div id="build-files"></div>
<h3>직접 실행하고 확인하기</h3><p class="tiny-note">실제 동작을 확인한 항목만 체크하세요. 체크는 사용자 기록이며 자동 검사 결과가 아닙니다.</p><div id="build-tests"></div>
<h3>오류·작업 메모</h3><textarea id="build-error" maxlength="4000" placeholder="Output 오류, 직접 수정한 파일과 재현 방법을 기록하세요."></textarea>
<h3>막혔을 때 먼저 확인</h3><div id="build-hints"></div>
<h3>현재 단계 AI 상담</h3><form id="build-help-form"><textarea id="build-question" maxlength="1600" required placeholder="예: 3단계인데 알을 들어도 괴수가 따라오지 않아. 무엇을 확인해야 해?"></textarea><button id="build-ask" type="submit" class="button primary">이 단계에 대해 질문하기</button></form><div id="build-answer" class="build-answer">모델이 연결되면 현재 단계와 오류 메모를 함께 전달합니다.</div>
<div id="build-sources"></div><div class="stage-navigation"><button id="build-previous" class="button light">이전 단계</button><button id="build-next" class="button primary">다음 단계 보기</button></div></article></div></section>
<section id="chat-view"''',1)
 s=s.replace('/*__CSS__*/','/*__CSS__*/\n/*__BUILD_CSS__*/',1)
 s=s.replace('</body>','<script>/*__BUILD_DATA__*/</script><script>/*__BUILD_JS__*/</script></body>')
 p.write_text(s,encoding='utf-8')
p=ROOT/'app-v06.js';s=p.read_text(encoding='utf-8')
s=s.replace("['home','chat','sources']","['home','build','chat','sources']")
if "$('nav-build').onclick" not in s:s=s.replace("$('nav-home').onclick", "$('nav-build').onclick=()=>navigate('#build');$('nav-home').onclick",1)
p.write_text(s,encoding='utf-8')
p=ROOT/'build.py';s=p.read_text(encoding='utf-8')
if 'from build_project import' not in s:s=s.replace('import base64','import base64\nfrom build_project import project_data,write_packages',1)
if 'write_packages()' not in s:s=s.replace('def build():','def build():\n    write_packages()',1)
if "'/*__BUILD_JS__*/'" not in s:
 s=s.replace("('/*__CSS__*/','style.css')","('/*__BUILD_JS__*/','build-workbench.js'),('/*__BUILD_CSS__*/','build-workbench.css'),('/*__CSS__*/','style.css')",1)
 s=s.replace("page=page.replace('/*__DATA__*/'", "page=page.replace('/*__BUILD_DATA__*/','window.BUILD_PROJECT='+json.dumps(project_data(),ensure_ascii=False).replace('<','\\\\u003c')+';')\n    page=page.replace('/*__DATA__*/'",1)
p.write_text(s,encoding='utf-8')

if __name__=='__main__':print('Integrated build workbench; run build.py next.')
