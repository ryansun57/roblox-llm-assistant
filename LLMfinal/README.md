# BUILD MATE 최종 제출

Roblox 게임 기획과 제작을 돕는 LLM 서비스입니다. 서비스 버전은 v0.9.7입니다.

- **최종보고서**: [상세 보고서 PDF (20쪽)](report/BUILD_MATE_Final_Report.pdf), [편집 가능한 PPT (23장)](report/BUILD_MATE_Final_Report.pptx)
- **제출 내용**: 보고서, 서비스·게임 코드, 데이터, 실험·검증 기록과 실행 안내를 이 폴더에 함께 정리했습니다.
- **서버 없이 결과 보기**: ZIP 다운로드 후 [START_DEMO.html](START_DEMO.html) 열기. 캡처와 영상 안내이며 실행 중인 LLM이 아닙니다.
- **시연 영상**: [66초 MP4](presentation/BUILD_MATE_Short_Demo.mp4). 실제 캡처 편집본, 무음·자막.
- **실행**: [재현 안내](REPRODUCE.md). 기본 게임은 Roblox Studio만으로 실행할 수 있습니다.
- **게임 파일**: [EggRescue_Stage6.rbxlx](code/game-kit/egg-rescue/studio/EggRescue_Stage6.rbxlx)
- **서비스**: `python code/chat_server.py --no-browser` 후 `http://127.0.0.1:8870/#build`
- **검증**: [현재 코드 실행 증거](code/data/build_verification.json), [최종 회귀 검사](evidence/egg-rescue-20261214/regression-final.txt)
- **변경 사항**: [중간 발표 이후 변경](presentation/FINAL_CHANGES.md)

## 구현 범위

10개 제작 유형·50개 참고 게임·기본 90단계 안내·기획 상담·6단계 Luau 제작 묶음을 제공합니다. 실제 게임은 알 획득→괴수 추격→귀환→부화→펫 도감·온라인 수입→강화·목표 보상으로 구성됩니다.

현재 게임은 세션 전용입니다. 저장 확장 모듈은 가짜 저장소 검사를 마쳤지만 기본 게임에는 적용하지 않았습니다. 실제 휴대폰·게시 서버 저장·네트워크 단절은 미검증입니다. LLM 상담은 외부 모델 환경이 필요하며 가중치·비밀번호·학교 서버 주소는 포함하지 않았습니다.

## 모델과 실험

기존 Qwen2.5-Coder 3B base와 Qwen3 4B 후보 비교, 규칙 해석 및 상담 SFT/QLoRA 실험의 코드·자료·평가를 experiments에 포함했습니다. 후보는 출력 길이 일부 개선에도 기술 오류가 남아 배포를 보류했습니다. 형식·잘림·loss·분류 점수·Studio 실행은 서로 다른 지표입니다.

자동 검사 수는 모델 정확도가 아닙니다. 118개 Python 검사와 포함된 27조건 Luau 저장 모의 검사를 중복 합산하지 않습니다. 추가 모델 학습은 마지막 서비스 수정에서 수행하지 않았습니다.

## 데이터와 권리

Roblox 게임 공개 정보·이미지 및 공식 문서는 각 권리자에게 권리가 있습니다. 원본 게임 비공개 소스·리텐션·매출은 사용하지 않았습니다. 인기 수치는 관측 시점의 스냅샷입니다. `data/DATA_PROVENANCE.md`를 확인하세요. 코드·작성 예시는 AI 도구의 도움을 받아 개발했으며 외부 코드의 무단 복사를 주장하지 않습니다.

DELIVERY_STATUS.json이 로컬 준비/원격 반영 여부를 구분합니다. GitHub 폴더를 보는 것과 과제 제출 버튼을 누르는 것은 별개입니다.
