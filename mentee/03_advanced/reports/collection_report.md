# 데이터 수집 결과보고서 (Data Collection Report)
- 작성자 / 작성일: [직접 작성] / 2026-12-18
- 실행 명령 / Run ID: `python 05_collection_pipeline/run_collection.py --mode reuse` / `collection_i5r20_g3` (전체 상태: `success`)
- 계획서 버전: `v0.1`
- 원천/Manifest 경로: `05_collection_pipeline/outputs/collection_i5r20_g3/collection_manifest.json` (`run_summary.json`, `catalog_evidence.csv`, `integrity_checks.json` 동일 폴더)

## 1. 계획 대비 실행 결과
| 대상 | 실행 방식 | 목표 | 실제 건수 | 상태 | 파일 경로/오류 |
|---|---|---|---:|---|---|
| 날씨 | `reuse` (원천 `live`: `data/raw/api/weather_egdmqu2a`) | 24 | 24 | `success` | `raw/weather_weather_raw.json` (995 bytes, HTTP 200, 오류 없음) |
| 지진 | `reuse` (원천 `live`: `data/raw/api/usgs_d1dpjpxl`) | 최대 10 | 10 | `success` | `raw/usgs_api_raw.json` (7,478 bytes, HTTP 200, 오류 없음) |
| Web | `provided_file` | 제목/링크 | 1 (링크 2) | `success` | `raw/web_raw.html` (615 bytes, `extracted.json`, 오류 없음) |
| Iris | `provided_file` | 150 | 150 | `success` | `raw/iris.csv` (2,734 bytes, 오류 없음) |

## 2. 품질 및 원천 보존
- 필수 구조 / 결측 / 중복 후보:
  - 날씨(`weather`): `missing_cells = 0`, `duplicate_rows = 0`, 미리보기 `preview/weather_weather_preview.csv` 생성 완료
  - 지진(`usgs`): `missing_cells = 0`, `duplicate_rows = 0`, 미리보기 `preview/usgs_usgs_preview.csv` 생성 완료 (상한 10건 도달)
  - Web(`web`): `heading = "Welcome to nginx!"`, `title = "Welcome to nginx!"`, `links_count = 2` (`nginx.org`, `nginx.com`), `paragraphs` 3건 추출 완료
  - Iris(`iris`): `150`행·`5`열, `missing_cells = 0`, `duplicate_rows = 1` (중복 후보 1건 확인)
- 해시 검증 결과: `python 05_collection_pipeline/verify_outputs.py` 실행 결과 `구조/무결성: PASS []` — 네 출처 모두 SHA-256 해시 일치 확인
  - `weather`: `1ac7184a46825ef3a10226c49b0aab16a0ac45375bc45809a0f5b63e2471104c`
  - `usgs`: `803626df69e23ca09b4dc8135644eda057fed6b70a48c2a63a9c0732f2c9110d`
  - `web`: `fb47468a2cd3953c7131431991afcc6a2703f14640520102eea0a685a7e8d6de`
  - `iris`: `f13ffa8fdd56fd8e6c8d16d4081a3fbd3114bcd0aae4256c43205169cd9d1449`
- 수집 결과와 출처 검토의 일치: `source_review.md` 기준과 일치 — Open-Meteo는 비상업적·출처 표기(CC BY 4.0, 예보값) 조건 준수, USGS는 Public Domain 및 기간·`limit=10` 파라미터 준수, nginx HTML은 제공 배포본 스냅샷으로 구분, Iris는 CC BY 4.0 및 출처 안내 유지. 직접 조사 데이터는 미확보 상태로 자동 수집 미수행.

## 3. 문제점 및 조치
- Windows Git 줄바꿈(`CRLF`) 변환으로 `iris.csv`, `cities.geojson`, `nginx_index.html`에서 SHA-256 무결성 오류(`ValueError`)가 발생 → 대상 파일을 `LF(\n)`로 변환해 기대 해시와 일치시키고 저장소에 `git config core.autocrlf false`를 적용해 재발 방지.
- 선택 실습 `fetch_allowed_html.py --approved --pages 1`(`crawl_6hon4cw6`) 실행 시 `https://earthquake.usgs.gov/robots.txt`가 HTTP 200을 반환하지 않아(`ValueError`) 정책 확인 불가로 자동 중단·`failed` 기록됨(선택 실습이며 재수집하지 않음).
- 기본 파이프라인(`collection_i5r20_g3`) 네 출처는 실패 건수 0건이며 모두 재수집 불필요. (직접 조사 데이터·선택 API는 미확보/미수행)

## 4. 후속 전달
- 12/21~23 전처리·품질검사·ETL에는 `05_collection_pipeline/outputs/collection_i5r20_g3/`의 검증된 네 원천(`weather_weather_raw.json`, `usgs_api_raw.json`, `web_raw.html`, `iris.csv`)과 Manifest·무결성 통과 기록을 그대로 전달한다.
- 남은 조치: Iris 중복 후보 1건의 유지·제거 기준 확정, USGS는 `limit=10` 상한 도달을 고려한 전체 기간 재조회 필요 여부 검토, `reports/dataset_catalog.csv` 최종 갱신 및 `python check.py` 전체 5교시 점검 완료.

※ Manifest의 값에 근거하여 작성. Mock 테스트 값은 실제 수집 결과로 보고하지 않습니다.

## Dry Bean · 2교시 확인 기록

inspection.json의 실제 표본 수, 품종 수, 중복 후보 수와 초과분을 적고 원본 복사본의 해시를 대조하세요. 네 출처의 Manifest 결과와 따로 기록하세요.

| 확인 항목 | 직접 확인한 내용 | 근거 파일·판단 |
|---|---|---|
| 원천·목적 | `01_structured/excel/dry_bean/Dry_Bean_Dataset.xlsx` (3,043,341 bytes, SHA-256 `a9efa69741c6c5d95167c962a13da23a456f7e940402a5add12639790e01f714`) / 목적: 콩 형태 특징 16개 기반 7개 품종(`Class`) 분류용 원천 확인 | `02_data_exploration/outputs/inspect_gkciy81a/inspection.json` · 5교시 네 출처 Manifest와 **분리해 별도 보관** |
| 기준·결과 | 관측 시트 `Dry_Beans_Dataset` 표본 수 `13,611`행, 특징 `16`개, 품종(`Class`) `7`개(`DERMASON` 3,546 · `SIRA` 2,636 · `SEKER` 2,027 · `HOROZ` 1,928 · `CALI` 1,630 · `BARBUNYA` 1,322 · `BOMBAY` 522), 결측 셀 `0`, 중복 후보 `136`행(초과분 `68`행), `Citation_Request` 시트 집계 제외 | `outputs/inspect_gkciy81a/inspection.json` · 원본 해시 대조 일치 확인, 인용 시트는 건수 집계에서 배제 |
| 후속 조치 | `data/raw/files/Dry_Bean_Dataset.xlsx`와 `inspection.json`을 12/21까지 별도 보관하고, 5교시 `collection_manifest.json`에는 임의 추가하지 않음. 후속 전처리 단계에서 중복 후보 136행(초과분 68행) 및 클래스 불균형 대응 기준 결정 | 원천 무결성 보존 및 검증 범위(4개 출처 파이프라인 vs Dry Bean 별도 원천) 분리 원칙 유지 |
