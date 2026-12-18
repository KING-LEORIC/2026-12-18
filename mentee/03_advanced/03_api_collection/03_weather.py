# 직접 실행 시 상위 난이도 폴더의 공통 모듈 탐색 경로 확보를 위함
# - sys : 모듈 탐색 경로(sys.path) 조작
import sys

# 스크립트 기준 상위 루트 경로 계산을 위한 경로 클래스 참조
# - _Path : 절대 경로 기준 부모 디렉터리 탐색
from pathlib import Path as _Path

# 동일 경로 중복 등록 방지 및 공통 모듈 최우선 탐색 보장
_ROOT = _Path(__file__).resolve().parents[1]
if str(_ROOT) in sys.path:
    sys.path.remove(str(_ROOT))
sys.path.insert(0, str(_ROOT))

# HTTP 요청 처리 관련 표준 외부 라이브러리 참조 유지
# - requests : HTTP 응답·예외 타입 호환 환경 구성
import requests

# 공통 API 수집 실행 및 개별 출처 실행기 재사용을 위함
# - collect_api : 공통 API 수집 오케스트레이션 함수 참조
# - individual : 단일 출처 수집·검증·미리보기 실행 함수
from common.api_core import collect_api, individual

# API 명세와 타임아웃 설정 상수 공유를 위함
# - SPECS : 출처별 엔드포인트 및 파라미터 명세 참조
# - TIMEOUT : 공통 HTTP 요청 제한 시간 설정 참조
from common.config import SPECS, TIMEOUT

# 실행 모드(--mode) 명령행 인자 파서 일관성 유지를 위함
# - mode_parser : CLI 실행 모드 옵션 정의 및 파서 생성
from common.support import mode_parser

# 날씨·지진 API 간 동일한 재시도·백오프 HTTP 정책 적용을 위함
# - request_with_retry : 재시도·타임아웃 정책이 포함된 GET 요청 수행
from common.utils.http_policy import request_with_retry

"""
Open-Meteo 시간별 예보 API를 공통 재시도 정책으로 조회하고
hourly 배열 길이·단위·시간대를 검증해 표 형태(열 이름, 행 목록)로 반환하는 수집 모듈
"""

# 공통 수집기에서 Open-Meteo 날씨 명세를 식별하기 위한 출처 키
NAME = "weather"


def fetch(url, params, headers):
    """공통 재시도 정책으로 날씨 API 요청을 보내고 응답 객체를 가공 없이 그대로 반환"""
    # BEGIN 20261218-A-03-04
    # 중복 재시도 루프를 피하고 상태 코드·본문 해석은 상위 수집기에 맡기기 위한 직접 위임
    return request_with_retry(url, params, headers)
    # END 20261218-A-03-04


def parse(data):
    """시간별 예보 응답에서 동일 시각의 기온·강수량 배열을 검증해 행 목록으로 반환"""
    # BEGIN 20261218-A-03-05
    # 필수 키 누락을 기본값으로 은폐하지 않도록 직접 인덱싱으로 배열 추출
    hourly = data["hourly"]
    times = hourly["time"]
    temp = hourly["temperature_2m"]
    rain = hourly["precipitation"]
    # END 20261218-A-03-05
    # 배열 타입 불일치나 길이 어긋남으로 시각과 수치가 밀리는 정합성 오류 조기 차단
    if not all(isinstance(a, list) for a in (times, temp, rain)) or not (
        len(times) == len(temp) == len(rain)
    ):
        raise ValueError("Hourly arrays must have the same length")
    # 화씨·인치 등 의도치 않은 단위 혼입으로 인한 분석 왜곡 방지
    units = data.get("hourly_units", {})
    if units.get("temperature_2m") != "°C" or units.get("precipitation") != "mm":
        raise ValueError("Unexpected weather units")
    # UTC 등 다른 시간대 응답이 서울 현지 시각으로 오인되는 문제 방지
    if data.get("timezone") != "Asia/Seoul":
        raise ValueError("Unexpected timezone")
    # 길이가 달라도 조용히 잘라내는 실수를 막기 위해 strict=True 적용
    return ["time_local", "temperature_c", "precipitation_mm"], list(
        zip(times, temp, rain, strict=True)
    )


def main():
    """실행 모드 인자를 해석해 날씨 예보 수집을 수행하고 실패 여부를 종료 코드로 반환"""
    args = mode_parser(__doc__).parse_args()
    row = individual(NAME, args.mode, fetch, parse, preview=True)
    # 라이선스(CC BY 4.0) 출처 표기 및 실측값 오인 방지 안내 출력
    print("Open-Meteo / CC BY 4.0 / 예보, 실측 관측값 아님")
    # 셸·자동화 스크립트에서 실패 상태를 판별할 수 있도록 0/1 종료 코드 변환
    return int(row["status"] == "failed")


if __name__ == "__main__":
    # 필수 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 지정 과제 ID 구현 상태 확인 후 미완성 실행 차단
    from common.progress import require

    require("20261218-A-03-01", "20261218-A-03-04", "20261218-A-03-05")
    raise SystemExit(main())

"""
설계 강점 및 구조적 의의:
공통 HTTP 재시도 정책 위임으로 호출 상한과 장애 대응을 일관화하고, 배열 길이·단위·시간대
선행 검증 및 zip(..., strict=True)를 결합해 시계열 데이터 오염을 원천 차단한 수집 스크립트
"""
