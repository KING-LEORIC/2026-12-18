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

# 숫자로 시작하는 폴더명의 실습 모듈을 동적으로 불러오기 위함
# - importlib : 일반 import 문법으로 참조할 수 없는 교시별 모듈 로드
import importlib

# 공통 API 수집 실행기를 지역 함수명 충돌 없이 참조하기 위함
# - execute_api : 요청·해석·저장·미리보기 생성을 일괄 수행하는 공통 수집기
from common.api_core import collect_api as execute_api

# API 명세 상수 공유를 위한 설정 참조
# - SPECS : 출처별 엔드포인트·파라미터 명세
from common.config import SPECS

# reuse 모드에서 기존 개별 API 수집 결과를 재요청 없이 재사용하기 위함
# - replay : 저장된 원천의 해시 검증 후 이전 수집 기록 재현
from common.support import replay

# 숫자로 시작하는 하위 폴더의 API·웹 수집 모듈 동적 연결
weather = importlib.import_module("03_api_collection.03_weather")
earthquake = importlib.import_module("03_api_collection.03_api_collection")
collect_web = importlib.import_module("04_web_collection.04_web_scraping").collect_web

# 통합 파이프라인 내 파일 수집기 동적 참조를 위함
# - import_module : 숫자로 시작하는 파이프라인 패키지의 하위 함수 로드
from importlib import import_module

"""
3·4·5교시 개별 수집 모듈(날씨·지진·웹·파일)을 통합 파이프라인에 연결하고,
reuse 모드 재사용 분기와 공통 API 수집기 호출을 중재하는 어댑터 모듈
"""

# 공통 파일 수집 함수 재노출로 통합 실행기에서의 단일 진입점 제공
collect_file = import_module("05_collection_pipeline.file_collector").collect_file


def collect_api(name, run_dir, mode):
    """모드에 따라 기존 수집 결과를 재사용하거나 소스별 fetch·parse를 공통 수집기에 연결"""
    # 불필요한 외부 API 재요청 방지를 위해 reuse 모드에서는 기존 검증 원천 재사용
    if mode == "reuse":
        return replay(name, run_dir)
    # 소스 식별자와 실제 수집 모듈 매핑으로 분기 중복 최소화
    modules = {"weather": weather, "usgs": earthquake}
    module = modules[name]
    # BEGIN 20261218-A-05-01
    # 공통 수집기가 호출 시점·예외·저장을 통제하도록 함수 자체를 전달하고 파생 CSV 미리보기 활성화
    return execute_api(name, run_dir, mode, module.fetch, module.parse, preview=True)
    # END 20261218-A-05-01


"""
설계 강점 및 구조적 의의:
동적 import로 교시별 폴더 명명 제약을 해소하고, reuse 재사용 분기와 fetch·parse 의존성 주입으로
개별 수집 로직 변경 없이 통합 파이프라인에 일관 연결하는 어댑터 구조
"""
