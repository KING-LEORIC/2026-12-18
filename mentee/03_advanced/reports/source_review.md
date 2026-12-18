# 데이터 출처 및 이용조건 검토서 (Source & Usage Review)
- 작성자/검토 시각: [직접 작성] / 2026-12-18
- 작성 시점: 외부 접근 및 수집 전

| 출처 | 수집 방식 | 이용조건 근거 URL | 허용 범위 / 제한 | 결정(승인/조건부/미확인) |
|---|---|---|---|---|
| Open-Meteo | API | https://open-meteo.com/en/terms | 비상업적 무료 API 이용 허용, 출처 표기 필요(CC BY 4.0 기반 모델 출력값, 실측 관측소 자료 아님), 상업적 이용 시 별도 유료 플랜 필요 | 조건부 |
| USGS | API | https://earthquake.usgs.gov/fdsnws/event/1/ | Public Domain(미국 정부 저작물)으로 자유 이용·재배포 가능, 출처 표기 권장, 쿼리 기간·`limit` 등 API 파라미터 제한 준수 | 승인 |
| nginx HTML | 제공 파일 | https://nginx.org/en/download.html | 실습에 제공된 고정 배포본(스냅샷) HTML로, 실시간 웹 응답과 구분해 파싱·검증 실습 용도로만 사용 | 승인 |
| Iris | 제공 파일 | https://archive.ics.uci.edu/dataset/53/iris | CC BY 4.0(공유·변형 허용, 출처 표기 필수; UCI DOI `10.24432/C56C76`, scikit-learn 배포본 안내 병기) | 승인 |
| 직접 조사 데이터 | 미확보 | 미확보 | 저작권·개인정보·재배포 조건 확인 전까지 사용 보류 | 미확인 |

- 자동 웹 방문을 수행할 경우 robots.txt 확인 시각 / 허용 URL / 요청 간격: 미수행
- NAVER 지역 검색은 조회만 수행. 결과 저장·캐싱·학습 변환 및 재배포하지 않음.
- 검토 결과가 미확인이면 자동 수집·공개 배포하지 않습니다.

## Dry Bean · 2교시 확인 기록

UCI 공식 주소와 저자, 라이선스, 원본 변경 여부와 인용 조건을 기록하세요.

| 확인 항목 | 직접 확인한 내용 | 근거 파일·판단 |
|---|---|---|
| 원천·목적 | UCI 공식 주소: `https://archive.ics.uci.edu/dataset/602/dry+bean+dataset` (DOI: `10.24432/C50S4B`) / 저자: `Koklu, M., & Ozkan, I. A. (2020)` (*Computers and Electronics in Agriculture*, 174:105507) / 목적: 콩 형태 특징 16개로 7개 품종(`Class`) 분류 탐색 | `01_structured/excel/dry_bean/Dry_Bean_Dataset.xlsx` · 실습 원천의 출처·저자·인용 정보 공식 확인 |
| 기준·결과 | 라이선스: `CC BY 4.0`(공유·수정 허용, 출처 표기 필수) / 원본 변경 여부: 미변경(SHA-256 `a9efa69741c6c5d95167c962a13da23a456f7e940402a5add12639790e01f714`, 3,043,341 bytes 일치) / 시트: `Dry_Beans_Dataset`(13,611행)과 `Citation_Request`(인용 안내) | `outputs/inspect_gkciy81a/inspection.json` · 원본 해시 대조 통과 및 `Citation_Request` 제외 후 관측표만 집계 확인 |
| 후속 조치 | 원본 Excel 파일은 덮어쓰기 없이 보존하고, 보고서·파생 데이터·모델 결과 공개 시 저자(`Koklu & Ozkan, 2020`), 논문 정보, UCI DOI(`10.24432/C50S4B`) 및 CC BY 4.0 출처를 함께 표기 | `Citation_Request` 시트와 CC BY 4.0 인용 의무 준수 |
