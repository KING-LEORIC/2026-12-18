# 데이터 수집 계획서 (Data Collection Plan)
- 작성자: [직접 작성]
- 작성일 / 버전: 2026-12-18 / v0.1
- 작성 시점: 실습 02, API 호출 전

## 1. 수집 요구사항 및 범위
| 구분 | 계획 |
|---|---|
| 수집 목적 | API 호출 전 서울 날씨·지진·웹/파일 원천 데이터의 수집 범위와 품질 기준을 사전에 정의하고 재현 가능한 원천 보존·검증 체계를 수립하기 위함 |
| 날씨 | Open-Meteo, 서울 위경도(37.5665, 126.9780), forecast_days=1, Asia/Seoul |
| 필수 항목 / 목표 | time, temperature_2m, precipitation / 24 시간행 목표 |
| 지진 | USGS, 2014-01-01~02 UTC, minmagnitude=4, limit=10, time-asc |
| 필수 항목 / 목표 | features의 id, properties, geometry / 최대 10개; 실제 건수는 응답에 따름 |
| Web/File | 제공 nginx HTML 및 Iris CSV; 승인 시 USGS 실제 HTML |
| 저장 | data/raw/api/ 실행별 원천, 교시별 outputs/ 파생/manifest, reports/ 문서 |
| 수집 방식 | 제공 파일 우선 검증 후 API Live 호출(실패·제한 시 승인 Snapshot 활용) |
| 완료 기준 | HTTP 200·유효 JSON/HTML/CSV 형식 확인, 목표 건수 및 필수 항목 충족, 원천 파일 덮어쓰기 없이 보존, SHA-256 해시 기록 완료 |
| 직접 찾은 후보 데이터 | 미확보 (API 호출 전 단계; 추후 공식 출처 URL·라이선스·필수 필드 확인 후 catalog에 추가 예정) |

## 2. 최소 품질관리 계획
| 지표 | 검사 규칙 / 판정 기준 |
|---|---|
| 원본 무결성 | SHA-256 일치, 원천 덮어쓰기 금지 |
| 완전성 | 필수 항목(`time`, `temperature_2m`, `precipitation` / `id`, `properties`, `geometry`) 누락 및 결측(null/NaN) 건수 확인·기록 |
| 유효성 | 열/필드 자료형 일치, 배열 길이 동일 여부, 단위(°C·mm·UTC/KST·ms), 요청 날짜 범위(`2014-01-01~02` 등) 준수 확인 |
| 적시성 | 예보 기준 시각·시간대(`Asia/Seoul`, 지진은 `UTC`) 및 실제 수집 일시(`acquired_at`)를 메타데이터에 기록 |
| 오류 대응 | HTTP 4xx/5xx 오류·204 No Content·Timeout 발생 시 즉시 실패 사유와 응답 코드를 기록하고, 재시도 또는 승인 Snapshot으로 전환 |

## 3. 수집 설계 (간략)
API GET → HTTP/JSON 검사 → 원천 저장 → 파생 CSV → Manifest. HTML 원천 → BeautifulSoup → extracted.json. 실제 수집 결과는 보고서에 기록합니다.

## Dry Bean · 2교시 확인 기록

콩 한 알에서 예측할 항목과 필요한 측정값, 목표 행 수, 인용 시트 제외 기준을 작성하세요.

| 확인 항목 | 직접 확인한 내용 | 근거 파일·판단 |
|---|---|---|
| 원천·목적 | `01_structured/excel/dry_bean/Dry_Bean_Dataset.xlsx`(3,043,341 bytes, SHA-256 `a9efa69741c6c5d95167c962a13da23a456f7e940402a5add12639790e01f714`)에서 콩 한 알의 품종(`Class`, 7개 클래스) 예측을 위해 형태 특징 16개(`Area`~`ShapeFactor4`)를 수집·점검함 | `outputs/inspect_gkciy81a/inspection.json` · 두 시트(`Dry_Beans_Dataset`, `Citation_Request`) 중 인용 안내 문구만 담긴 `Citation_Request`는 학습·집계 대상이 아니므로 제외하고 관측표 `Dry_Beans_Dataset`만 선택 |
| 기준·결과 | 목표/확인 행 수 13,611행, 특징 16개 + 라벨(`Class`) 1개, 결측 셀 0건, 클래스별 분포 `DERMASON`(3,546), `SIRA`(2,636), `SEKER`(2,027), `HOROZ`(1,928), `CALI`(1,630), `BARBUNYA`(1,322), `BOMBAY`(522), 중복 후보 136행(초과 중복 68행) | `outputs/inspect_gkciy81a/inspection.json` · 원본 해시 대조 통과 및 결측 없음 확인; `BOMBAY`(522건)와 `DERMASON`(3,546건) 간 클래스 불균형 및 중복 후보 존재 확인 |
| 후속 조치 | 원본 파일은 그대로 보존하고, 후속 분석·모델링 시 중복 후보 136행(초과 68행)의 실제 중복 여부·처리 기준을 결정하며 클래스 불균형을 고려한 평가 지표(Macro F1 등) 및 분할 전략 적용 | 원천 무결성 유지를 위해 원본 Excel 수정 금지; 중복 제거 및 불균형 대응은 전처리 단계에서 별도 파생본으로 수행하고 `source_review.md`와 `catalog`에 기록 |
