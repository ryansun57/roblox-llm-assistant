"""Build a small, explicitly synthetic Korean PD dataset from editable scenarios.

No API key/model call is made. Original drafts are not human-reviewed gold labels.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from collections import Counter

from prepare_data import ROOT, normalize_record, prepare
from train import load_splits, write_json

SOURCES = [
    'https://create.roblox.com/docs/scripting/security/client-server-boundary',
    'https://create.roblox.com/docs/scripting/events/remote',
]
SCOPES = {
    'shop': '세션 소프트 재화로 보급품을 교환하는 최소 예제다. 실제 제작·포획·DataStore·현금 상품 지급은 구현하지 않는다.',
    'cosmetic': '무료 시작 색상의 선택 권한을 검증하는 최소 예제다. 실제 외형 렌더링·유료 소유권·저장은 별도다.',
    'round': '서버 소유 라운드 상태를 조회하는 최소 예제다. 실제 전투·승패·분석 이벤트·보상 지급은 구현하지 않는다.',
    'checkpoint': '순서와 현재 거리를 확인하는 진행 예제다. Workspace에 Checkpoints 폴더와 이름 1, 2, 3인 Anchored Part를 먼저 배치한다. 순간이동 치트 검증·순위·저장은 별도다.',
}


def build(force=False):
    source = ROOT / 'data/curated/scenarios.json'
    scenarios = json.loads(source.read_text(encoding='utf-8'))
    games = {g['universe_id']: g for g in json.loads((ROOT / 'data/raw/roblox_games.json').read_text(encoding='utf-8'))}
    target = ROOT / 'data/processed/all_data.jsonl'
    if target.exists() and not force:
        raise ValueError('all_data.jsonl already exists. Edit scenarios and use --force only to intentionally rebuild all splits.')
    records = []
    for spec in scenarios:
        kind = spec['kind']
        game = games.get(spec.get('universe_id'))
        if spec.get('universe_id') and game is None:
            raise ValueError(f'Missing raw source for {spec["id"]}')
        if game:
            context = (f"관측 스냅샷: {game['collected_at']}; 제목={game['title']}; "
                       f"장르={game.get('genre_l1') or game.get('genre')}; "
                       f"CCU={game['concurrent_players']}; 좋아요={game['likes']}; 싫어요={game['dislikes']}. "
                       '이 스냅샷에는 성장 시계열, 실제 플레이 관찰, D1/D7, 매출이 없다.')
            evidence = f"공개 API의 해당 시점 CCU {game['concurrent_players']:,}와 투표는 관측값이다. "
            evidence += '인기 증가·리텐션·매출은 이 자료로 확정할 수 없다. 아래 루프는 원작 설명이 아니라 신규 기획 가설이다. '
            provenance = {'universe_id': game['universe_id'], 'source_url': game['source_url'], 'collected_at': game['collected_at']}
        else:
            context = '가상 설계 상담 사례다. 질문에 있는 수치는 가정이며 실제 게임 관측값이 아니다.'
            evidence = '실측 자료가 없는 설계 상담이다. 제안의 효과는 검증 전 가설이다. '
            provenance = {'type': 'authored_hypothetical_scenario'}
        server = (ROOT / f'examples/luau/{kind}/Server.server.luau').read_text(encoding='utf-8').strip()
        client = (ROOT / f'examples/luau/{kind}/Client.client.luau').read_text(encoding='utf-8').strip()
        answer = ('[트렌드 및 리텐션 분석]\n' + evidence + spec['analysis'] + '\n\n'
                  '[코어 게임 루프]\n' + spec['loop'] + '\n\n'
                  '[수익화(BM) 구조]\n' + spec['economy'] + ' ' + spec['bm'] +
                  ' 가격과 성과는 실험 전 확정하지 않는다.\n\n'
                  '[서버-클라이언트 Luau 뼈대 코드]\n' + SCOPES[kind] +
                  ' 서버 Script는 ServerScriptService에, 클라이언트 LocalScript는 StarterPlayerScripts에 각각 배치한다. '
                  'RemoteEvent는 서버가 ReplicatedStorage에 만든다. 각 예제는 빈 장소에서 하나씩 실행한다.\n\n'
                  '서버:\n```luau\n' + server + '\n```\n\n클라이언트:\n```luau\n' + client + '\n```\n'
                  'E 키는 PC 테스트용이다. 모바일은 같은 요청을 보내는 터치 UI를 별도 연결한다. '
                  'Studio 다중 클라이언트에서 잘못된 인자·연속 요청·재접속을 테스트해야 한다. '
                  '문법 검사와 실제 Roblox 엔진 실행 검증은 구분한다.')
        row = {'id': spec['id'], 'instruction': spec['question'], 'input': context, 'output': answer,
               'metadata': {'origin': 'assistant_authored_synthetic_bootstrap', 'review_status': 'draft_not_human_approved',
                            'code_kind': kind, 'provenance': provenance, 'reference_docs': SOURCES,
                            'limitations': 'Shared code templates; not a production-quality or independently labeled benchmark.'}}
        normalize_record(row)
        records.append(row)
    if len({r['id'] for r in records}) != len(records):
        raise ValueError('Scenario IDs must be unique')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records), encoding='utf-8')
    report = prepare(target, target.parent)
    splits = load_splits(target.parent)
    summary = {'status': 'draft_built_and_structurally_checked', 'records': len(records),
               'market_snapshot_cases': sum('universe_id' in s for s in scenarios),
               'code_kinds': dict(Counter(s['kind'] for s in scenarios)), 'split_counts': report['counts'],
               'human_review': False, 'roblox_studio_execution': False,
               'benchmark_note': 'Same author and four shared code templates across splits. Rates only measure formatting, not independent capability.',
               'source_file': str(source.relative_to(ROOT))}
    write_json(ROOT / 'outputs/dataset_build_report.json', summary)
    write_json(ROOT / 'data/processed/dataset_card.json', summary)
    review = ['# 초기 데이터셋 검수본', '', 'AI 작성 초안. 사람의 승인이나 Roblox Studio 실행 검증을 받지 않았습니다.',
              'eval은 학습에 들어가지 않는 20개 대화이며 같은 작성자·코드 템플릿을 공유하므로 독립 역량 평가로 해석하지 마세요.', '',
              '수정은 data/curated/scenarios.json 또는 examples/luau/에서 하고 명시적으로 재생성합니다.', '']
    for row in records:
        review += [f'## {row["id"]}', '', row['instruction'], '', row['input'], '', row['output'], '']
    (ROOT / 'outputs/dataset_review.md').write_text('\n'.join(review), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return splits


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force', action='store_true')
    build(parser.parse_args().force)
