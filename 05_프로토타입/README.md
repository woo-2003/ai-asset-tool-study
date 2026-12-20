# 05 프로토타입 — 이벤트와 지표

웹 화면은 `06_웹페이지/`의 `/prototype`이다. 이 폴더는 기획서 9장의 이벤트 형식과, 더미 로그로 지표를 세는 코드만 둔다.

**교육용 합성데이터 — 기능 효과를 주장하지 않음.** 여기 숫자는 기능을 넣으면 더 나아진다는 근거가 아니다.

## 파일

| 파일 | 역할 |
|---|---|
| `events.schema.json` | 이벤트 JSON Schema (draft 2020-12). 웹 앱이 같은 파일을 검사에 쓴다. |
| `make_dummy_log.py` | 팀 200개, 팀당 2~6명, 팀 단위 A/B, 시드 `20261201` |
| `metrics.py` | 주지표·보조·주의 지표, 팀 단위 부트스트랩 2,000회 |
| `check_metrics.py` | 심어 둔 값(주지표 ±0.03)과 스키마 확인 |
| `out/dummy_events.jsonl` | 만든 로그 |
| `out/dummy_truth.json` | 심어 둔 사람 수·비율 |
| `out/metrics.csv` | 그룹별 지표와 B−A 차이, 95% 구간 |
| `out/manual_session.jsonl` | 화면에서 JSON 내려받기로 저장한 로그. 직접 한 번 쓴 뒤에 둔다. |

## 실행

저장소 루트에서:

```powershell
.\.venv\Scripts\python.exe 05_프로토타입\make_dummy_log.py
.\.venv\Scripts\python.exe 05_프로토타입\metrics.py
.\.venv\Scripts\python.exe 05_프로토타입\check_metrics.py
```

## 지표

- 주지표: 첫 `asset_generate` 뒤 30분 안에 `asset_export`가 있는 사람 수 ÷ 그 그룹 사람 수
- 보조: 첫 내보내기까지 생성 횟수(`asset_generate` + `region_regenerate`)의 평균, 되돌리기 비율(`undo` ÷ `variant_select` + `region_regenerate` + `canvas_transform`)
- 주의: 사람당 생성 횟수 B/A. 1.2를 넘으면 `멈추고 검토`. 실패율과 평균 latency도 적는다.
- 차이: B 주지표 − A 주지표. 팀을 복원 추출하는 부트스트랩 2,000회(시드 `20261201`)의 2.5·97.5 백분위.

더미는 A의 30분 안 내보내기 0.35, B 0.43, 내보내기까지 생성 평균 A 6·B 4에 사람 수를 맞춰 심어 둔다. A는 전체 생성만, B는 전체 1번에 나머지를 부분 재생성으로 넣는다.
