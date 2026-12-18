# 분석 결과를 JSON 형식으로 직렬화해 파일로 저장하기 위함
import json

# 실행 시 상위 경로의 공통 점검 모듈을 import 경로에 추가하기 위함
import sys

# 이항분포 확률 질량 계산에 필요한 조합 수를 구하기 위함
from math import comb

# - comb : n건 중 i건이 초과하는 경우의 수 계산
# 운영체제와 무관하게 파일 경로를 안전하게 조합·생성하기 위함
from pathlib import Path

# - Path : 현재 스크립트 위치 기준 출력 경로 계산 및 상위 디렉터리 생성
# 표본의 중심 경향성과 산포를 표준 라이브러리로 정확히 산출하기 위함
from statistics import mean, median, stdev

# - mean : 유효 응답 시간의 산술평균 계산
# - median : 이상치에 덜 민감한 중앙값 계산
# - stdev : 표본 표준편차(n-1 자유도 보정) 계산

"""
검색 API 응답 시간 표본을 바탕으로 결측 처리 왜곡, 조건 변경 민감도,
기준 초과에 대한 이항분포 단측 p값을 계산해 출력 및 JSON 파일로 저장하는 모듈
"""

# 실측 로그 대신 사용하는 수업용 응답 시간 표본(ms)과 지연 판정 기준(ms)
SAMPLE = [180, 190, 190, 200, 200, 210, 210, 220, 900]
LIMIT = 300
# 스크립트 실행 위치와 무관하게 동일 위치의 outputs/statistics.json에 저장하기 위함
OUTPUT = Path(__file__).resolve().parent / "outputs" / "statistics.json"


def split_missing(records):
    """결측(None)을 제외한 목록과 0으로 대체한 목록을 각각 생성해 반환"""
    # 숫자 0이 거짓으로 평가돼 누락되는 오류를 방지하려고 is not None으로 명시적 필터링
    observed = [x for x in records if x is not None]
    # 원본 리스트 훼손 방지 및 0 대체 시 평균·분모 왜곡 비교용 새 목록 생성
    filled = [0 if x is None else x for x in records]
    return observed, filled


def summarize(values, limit):
    """유효 응답 시간 목록의 기본 통계량과 기준 초과 건수·비율을 사전으로 반환"""
    # BEGIN 20261218-A-01-01
    n = len(values)
    # 기준값과 정확히 같은 정상 경계값은 지연에서 제외하려고 초과(>) 조건 적용
    slow = sum(x > limit for x in values)
    return {
        "n": n,
        "mean_ms": mean(values),
        "median_ms": median(values),
        "stdev_ms": stdev(values),
        "limit_ms": limit,
        "slow_count": slow,
        # 출력부 반올림에 대비해 원시 비율(0~100) 유지
        "slow_pct": slow / n * 100,
    }
    # END 20261218-A-01-01


def scenarios(values, limit, replacement, other_limit):
    """원본 표본을 보존한 채 값 변경과 기준 변경의 영향을 독립적으로 비교"""
    # BEGIN 20261218-A-01-02
    # 원본 values 훼손 및 이후 changed_limit 계산과의 간섭 방지를 위한 얕은 복사
    edited = values.copy()
    edited[-1] = replacement
    return {
        "baseline": summarize(values, limit),
        "changed_value": summarize(edited, limit),
        # 앞선 값 변경이 섞이지 않도록 원본 values에 새 기준만 독립 적용
        "changed_limit": summarize(values, other_limit),
    }
    # END 20261218-A-01-02


def upper_tail(n, p0, k):
    """개별 초과 확률이 p0인 독립 시행 n건에서 k건 이상 초과할 단측 p값 계산"""
    # BEGIN 20261218-A-01-03
    probability = 0.0
    # k건 이상 누적 확률 산출을 위해 끝값 n을 포함하도록 n + 1까지 순회
    for i in range(k, n + 1):
        probability += comb(n, i) * p0**i * (1 - p0) ** (n - i)
    return probability
    # END 20261218-A-01-03


def missing_effect(records):
    """결측치 제외 방식과 0 대체 방식의 평균·중앙값 차이를 비교해 반환"""
    observed, filled = split_missing(records)
    return {
        "total": len(records),
        "valid": len(observed),
        "missing_count": len(records) - len(observed),
        "excluded_mean_ms": mean(observed),
        "zero_filled_mean_ms": mean(filled),
        "excluded_median_ms": median(observed),
        "zero_filled_median_ms": median(filled),
    }


def analyze():
    """세 가지 시나리오 요약, 결측 영향 비교, 이항분포 p값 결과를 통합 구성"""
    result = scenarios(SAMPLE, LIMIT, replacement=230, other_limit=210)
    # 원본 표본에 미측정 1건을 추가한 별도 실험으로 결측 왜곡 확인
    result["missing"] = missing_effect(SAMPLE + [None])
    n = len(SAMPLE)
    p0 = 0.05
    # JSON 직렬화 시 키 일관성을 유지하고 1~3건 초과 가정을 비교하기 위함
    result["binomial"] = {
        "n": n,
        "p0": p0,
        "upper_tail": {str(k): upper_tail(n, p0, k) for k in (1, 2, 3)},
    }
    return result


def main(output=OUTPUT):
    """분석 결과를 콘솔에 반올림해 출력하고 원본 정밀도 그대로 JSON 파일 저장"""
    result = analyze()
    for key, label in (
        ("baseline", "원래 표본"),
        ("changed_value", "900 → 230 ms"),
        ("changed_limit", "기준 300 → 210 ms"),
    ):
        r = result[key]
        print(f"{label} · {r['n']}건")
        print(
            f"  평균 {r['mean_ms']:.2f} ms, 중앙값 {r['median_ms']:g} ms, "
            f"표본 표준편차 {r['stdev_ms']:.2f} ms"
        )
        print(
            f"  {r['limit_ms']} ms 초과 {r['slow_count']}/{r['n']}건 ({r['slow_pct']:.2f}%)"
        )
    m = result["missing"]
    print(
        f"미측정 추가 · 총 {m['total']}건 중 유효 {m['valid']}건, 결측 {m['missing_count']}건"
    )
    print(
        f"  결측 제외 평균 {m['excluded_mean_ms']:.2f} ms, 0 대체 평균 {m['zero_filled_mean_ms']:.2f} ms"
    )
    for k, p in result["binomial"]["upper_tail"].items():
        print(f"기준 초과 {k}건 이상 · 단측 p값 {p:.4f}")

    # 출력 폴더가 없어도 저장 실패가 나지 않도록 부모 디렉터리 선행 생성
    output.parent.mkdir(parents=True, exist_ok=True)
    # 재계산 정밀도 보존, 한글 가독성 유지, NaN 유입 차단(allow_nan=False)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print("저장 위치", output)
    print("reports/statistics_report.md에 결과와 해석을 기록하세요.")


if __name__ == "__main__":
    # 직접 실행 시에도 상위 폴더의 common.progress 모듈을 찾을 수 있도록 경로 선행 삽입
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from common.progress import require

    # 필수 과제 구간 구현 여부를 먼저 검증해 미완성 실행 방지
    require("20261218-A-01-01", "20261218-A-01-02", "20261218-A-01-03")
    main()

"""
설계 강점 및 구조적 의의:
원본 표본 불변성 유지로 시나리오 간 간섭 방지, 화면 출력 반올림과 저장 정밀도의
명확한 분리, allow_nan=False 옵션을 통한 비정상 수치 직렬화 차단 등 재현성과
데이터 무결성을 충실히 확보한 간결한 분석 스크립트
"""
