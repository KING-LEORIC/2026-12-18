# 직접 실행 시 상위 난이도 폴더의 공통 모듈 탐색 경로 확보를 위함
# - sys : 모듈 탐색 경로(sys.path) 조작
import sys

# 스크립트 기준 상위 루트 경로를 계산하기 위한 경로 클래스 참조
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
USGS 지진 관측 GeoJSON API를 공통 재시도 정책으로 조회하고
features 목록을 검증·평탄화해 표 형태(열 이름, 행 목록)로 반환하는 수집 모듈
"""

# 공통 수집기에서 USGS 명세를 식별하기 위한 출처 키
NAME = "usgs"


def fetch(url, params, headers):
    """공통 재시도 정책으로 USGS 요청을 보내고 응답 객체를 가공 없이 그대로 반환"""
    # BEGIN 20261218-A-03-02
    # 204(본문 없음)도 정상 응답으로 상위 수집기가 처리하도록 재시도 함수 결과 직접 반환
    return request_with_retry(url, params, headers)
    # END 20261218-A-03-02


def parse(data):
    """GeoJSON 응답에서 지진 이벤트 목록을 검증·추출해 CSV 변환용 열과 행으로 반환"""
    # BEGIN 20261218-A-03-03
    # 필수 키 누락을 빈 목록으로 은폐하지 않도록 직접 인덱싱으로 조회
    features = data["features"]
    # END 20261218-A-03-03
    # 비정상 응답 타입이 후속 반복문에서 모호한 오류로 번지는 상황 조기 차단
    if not isinstance(features, list):
        raise ValueError("features must be a list")
    rows = []
    for item in features:
        p = item["properties"]
        coords = item["geometry"]["coordinates"]
        # 경도·위도·깊이 3축 좌표 누락 시 잘못된 행 적재 방지
        if not isinstance(coords, list) or len(coords) < 3:
            raise ValueError("Expected lon,lat,depth")
        # 선택 속성(mag·place·time)은 누락 시 None으로 안전 수집하고 좌표는 경도·위도·깊이 순 배치
        rows.append(
            [
                item["id"],
                p.get("mag"),
                p.get("place"),
                p.get("time"),
                coords[0],
                coords[1],
                coords[2],
            ]
        )
    return [
        "id",
        "mag",
        "place",
        "time_epoch_ms",
        "longitude",
        "latitude",
        "depth_km",
    ], rows


def main():
    """실행 모드 인자를 해석해 USGS 수집을 수행하고 실패 여부를 종료 코드로 반환"""
    args = mode_parser(__doc__).parse_args()
    row = individual(NAME, args.mode, fetch, parse, preview=True)
    # 204(0건)와 limit 상한(10건) 해석 혼동 방지용 안내 출력
    print("USGS 관측 결과; 204=0건, 10건은 상한")
    # 셸·자동화 스크립트에서 실패 상태를 판별할 수 있도록 0/1 종료 코드 변환
    return int(row["status"] == "failed")


if __name__ == "__main__":
    # 필수 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 지정 과제 ID 구현 상태 확인 후 미완성 실행 차단
    from common.progress import require

    require("20261218-A-03-01", "20261218-A-03-02", "20261218-A-03-03")
    raise SystemExit(main())

"""
설계 강점 및 구조적 의의:
공통 HTTP 재시도 정책 위임으로 출처 간 일관된 장애 대응 확보, 필수 키 누락과 빈 목록(204·0건)의
명확한 분리, 좌표 길이 선행 검증으로 데이터 품질 저하를 사전에 차단한 수집 스크립트
"""
