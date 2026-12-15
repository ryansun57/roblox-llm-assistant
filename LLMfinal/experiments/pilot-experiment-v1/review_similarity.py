"""Record this section's AI review of lexical flags without claiming expert clearance."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
NOTES={
 'dev20-party-teleport':'파티 이동 부분 실패와 단서 수집은 다른 작업. 공유 표현은 협동·설계 요청 문구다.',
 'dev20-npc-repath':'길찾기 막힘·재탐색 작업이며 준비 투표·근접 공격·이동 이상 탐지의 코드나 질문 복제가 아니다.',
 'dev20-ball-network-owner':'물리 소유권과 득점 권한 문제이며 시장 CCU 스냅샷 주장 검증과 다른 작업이다.',
 'dev20-badge-award':'외부 배지 서비스의 자격·실패 처리다. 근접 타격 판정과는 다른 작업이며 서버 자격 원칙만 공유한다.',
 'dev20-tool-equip':'장비 허용 목록·소유권 작업으로 근접 판정·요청 ID 필터와 다르다. 서버 신뢰 경계 원칙은 공유한다.',
 'dev20-pet-follow':'펫 추종 복제 구조와 이펙트 풀은 다른 구현이다. 클라이언트 시각 효과 최적화라는 공통 원칙은 공유한다.',
 'dev20-branch-choice':'임무 분기 선택의 고정 상태다. 준비 투표·관전·예약·경제 집계 질문과 같은 원형으로 보지 않았다.',
 'dev20-audio-settings':'오디오 그룹·음량 제어이며 준비 투표·관전·분해·이동·예약·실험 배정과 다른 기능이다.',
 'dev20-animation-failure':'공격 애니메이션 실패와 서버 판정을 분리하는 작업. 튜토리얼·웨이브 완료의 답변 복제가 아니다.',
 'dev20-asset-preload':'클라이언트 자산 로드 타임아웃과 로비 준비 투표는 다른 상태·서비스 문제다.',
 'dev20-leaderboard-fetch':'캐시된 전역 랭킹 조회가 핵심. 기존 로드 실패와 저장 서비스 실패 개념은 공유하지만 해당 후보는 제외했다.',
 'dev20-map-vote-weight':'최근 맵 제외와 빈 후보 대체 정책이 핵심이다. 구조·제작과 다른 작업. 일반 추첨 패턴 학습은 공유될 수 있다.',
 'dev20-squad-spawn':'서버 팀별 스폰 위치가 핵심이며 모바일 입력·대화·가격·근접·큐·퀘스트·예약 문제와 다른 작업이다.',
 'dev20-damage-over-time':'생명 주기를 고정한 지속 피해 취소 작업이다. 근접 공격과 전투 원칙, 리스폰 예제와 세대 개념은 공유된다. 독립 능력 증명으로 확대 해석하지 않는다.',
 'dev20-touch-pickup':'Touched 신체 부위 검증·획득 잠금 문제다. 전리품 단일 수령과 공통 멱등 원칙이 있으나 그 후보는 제외했다.',
 'dev20-team-invite':'초대 대상·만료·소비를 한 작업으로 검증한다. 예약·요청 중복 같은 일반 상태 원칙은 공유하므로 완전히 새로운 개념 평가라고 주장하지 않는다.',
 'dev20-interaction-accessibility':'접근성 대체 입력과 서버 조건 분리. 모바일 입력 후보는 별도 미검증으로 제외했다.'
}
def main():
    flags=json.loads((ROOT/'data/similarity_review.json').read_text(encoding='utf-8'))
    rows=[]
    for flag in flags:
        assert flag['eval'] in NOTES
        rows.append({**flag,'reviewer_type':'AI','review_date':'2026-11-23',
            'decision':'no_direct_question_variant_identified_but_shared_patterns_acknowledged',
            'notes':NOTES[flag['eval']],'expert_cleared':False})
    (ROOT/'data/similarity_review_decisions.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(rows)} lexical flags reviewed; expert clearance remains false')

if __name__=='__main__': main()
