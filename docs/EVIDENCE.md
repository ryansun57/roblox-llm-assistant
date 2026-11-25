# 보고서·발표용 근거 색인

| 자료 | 위치 | 해석 범위 |
|---|---|---|
| 기능 점검과 미해결 문제 | `../roblox-build-guide/evidence/site-audit-20261125/AUDIT.md` | 실제 소수 질문 점검과 자동 계약 검사를 구분 |
| 실제 답변 전후 기록 | `../roblox-build-guide/evidence/site-audit-20261125/` | before-trend, initial/intermediate/live-probes JSON. HTTP 200이 정답이라는 뜻은 아님 |
| LoRA 오답 분석 | `../roblox-build-guide/evidence/egg-lora-v1/ERROR_ANALYSIS.md` | 후보 선택·적용 보류 이유 |
| 원격 학습 결과 원문 | `../roblox-build-guide/evidence/egg-lora-v1/server/outputs/` | round-01/02의 manifest, 평가, loss history |
| 최종 고정 평가 | `../roblox-build-guide/evidence/egg-lora-v1/server/outputs/round-01/final_eval.json` | 같은 20개 질문에 대한 기본/후보 비교 |
| 화면 기록 | `../roblox-build-guide/screenshots/v08/` | 당시 화면. 현재 모든 기능 성공을 뜻하지 않음 |
| 교사 예시 | `../egg-rule-lora-v1/data/teacher_cases.jsonl` | AI 작성 질문 90개. 실제 유저 로그가 아님 |
| 원래 기준 자료 | `../archive/` | 이전 실험의 코드와 자료. 현재 성능과 혼합하지 않음 |

보고서에 쓸 수 있는 결론: Qwen 분류와 규칙 DB를 결합했고, QLoRA 실험의 고정 평가가 3/20에서 13/20으로 개선됐으나 도입 기준 미달로 보류했다. 구조·출력 검사로 일부 오류 표시를 줄였지만 자유 생성의 사실성·모든 분류 정확도·Studio 실행 성공을 해결하지 못했다.

이 저장소 자체가 최종 보고서나 제출 완료 증빙은 아니다. 최종 코드·보고서·시연 자료는 마감 전에 갱신해야 한다.
