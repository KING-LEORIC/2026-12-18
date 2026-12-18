# 재시도 대기 시간 적용을 위한 표준 시간 모듈 참조
# - time : 재요청 전 sleep 호출로 지연 대기 수행
import time

# 외부 API GET 요청 및 네트워크 예외 타입 처리를 위함
# - requests : HTTP GET 호출 및 ConnectionError·Timeout 예외 식별
import requests

# 전 출처 공통 요청 제한 시간 설정 일관성 유지를 위함
# - TIMEOUT : 무한 대기 방지를 위한 GET 요청 타임아웃 상수
from common.config import TIMEOUT

"""
공유망 환경을 고려해 GET 요청을 최대 2회로 제한하고,
네트워크 예외 및 일시적 HTTP 상태 코드에 대해서만 안전하게 재시도하는 공통 정책 모듈
"""


def request_with_retry(url, params, headers, *, get=None, sleep=None):
    """GET 요청을 최대 2회 수행하며 일시적 오류와 짧은 Retry-After 조건에서만 재시도"""
    # 테스트 시 모의 함수 주입을 허용하고 미지정 시 실제 HTTP·대기 함수 사용
    get = get or requests.get
    sleep = sleep or time.sleep
    response = None
    # 공유망 부하와 호출 상한 준수를 위해 최초 시도 포함 최대 2회로 제한
    for attempt in range(2):
        try:
            # 의도치 않은 외부 리다이렉트 추적 방지를 위해 allow_redirects=False 고정
            response = get(
                url,
                params=params,
                headers=headers,
                timeout=TIMEOUT,
                allow_redirects=False,
            )
        except (requests.ConnectionError, requests.Timeout):
            # 마지막 시도에서도 네트워크 오류가 나면 호출부에 예외를 그대로 전파
            if attempt == 1:
                raise
            sleep(1)
            continue
        # BEGIN 20261218-A-03-01
        # 과부하·일시 장애 코드만 재시도 대상으로 한정해 인증 오류(401) 등 불필요한 재요청 차단
        retryable = response.status_code in (429, 502, 503, 504)
        # END 20261218-A-03-01
        # 비재시도 응답이거나 마지막 시도이면 추가 대기 없이 현재 응답 즉시 반환
        if not retryable or attempt == 1:
            return response
        # 숫자 초가 아니거나 5초 초과 대기를 요구하면 현재 실행이 길어지지 않도록 즉시 반환
        value = response.headers.get("Retry-After")
        if value is not None:
            if not value.isdigit() or int(value) > 5:
                return response
            # 0초 즉시 재요청으로 인한 서버 부담을 막기 위한 최소 1초 대기 보장
            delay = max(1, int(value))
        else:
            delay = 2
        sleep(delay)
    return response


"""
설계 강점 및 구조적 의의:
모의 함수 주입(get·sleep)을 통한 단위 테스트 용이성 확보, 일시적 상태 코드 한정 재시도,
Retry-After 상한 제한 및 리다이렉트 차단으로 공유망 안전성과 장애 대응 예측 가능성을 높인 모듈
"""
