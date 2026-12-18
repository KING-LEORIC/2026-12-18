# 직접 실행 시 상위 난이도 폴더의 공통 모듈 탐색 경로 확보를 위함
# - sys : 모듈 탐색 경로(sys.path) 및 실행 인자(sys.argv) 접근
import sys

# 뒤이어 import할 Path와의 이름 충돌 방지를 위한 별칭 참조
# - _Path : 현재 스크립트 기준 상위 루트 디렉터리 계산
from pathlib import Path as _Path

# 동일 경로 중복 등록 방지 및 공통 모듈 최우선 탐색 보장
_ROOT = _Path(__file__).resolve().parents[1]
if str(_ROOT) in sys.path:
    sys.path.remove(str(_ROOT))
sys.path.insert(0, str(_ROOT))

# GeoJSON 파싱 및 점검 결과 JSON 직렬화 출력을 위함
# - json : 바이트 데이터 JSON 해석 및 콘솔 출력용 문자열 변환
import json

# 파일 경로 객체 일관성 유지를 위한 표준 경로 클래스 참조
# - Path : 경로 객체 타입 참조
from pathlib import Path

# 표 형식 원천 데이터 적재 및 결측·중복 집계를 위함
# - pd : CSV 표 변환 및 DataFrame 단위 품질 점검
import pandas as pd

# 탐색 결과 출력 기준 경로를 모듈 내 상수명으로 단순화해 사용
# - OUTPUT : 실행별 결과 폴더를 생성할 상위 출력 경로
from common.support import EXPLORE_OUTPUT as OUTPUT

# 공통 경로, 원본 보존 복사, 실행 폴더 생성 및 결과 저장 유틸리티 재사용
# - ROOT : 저장소 기준 절대·상대 경로 산출용 루트 경로
# - copy_sample : 원본 파일 훼손 방지용 예제 파일 복사
# - run_folder : 실행 단위 격리 결과 폴더 생성
# - sample : 공통 지원 모듈의 샘플 조회 함수
# - sample_catalog : 샘플 메타데이터 카탈로그 조회 함수
# - write_csv : 표 형태 결과 CSV 저장 함수
# - write_json : 점검 요약 결과 JSON 저장 함수
from common.support import (
    ROOT,
    copy_sample,
    run_folder,
    sample,
    sample_catalog,
    write_csv,
    write_json,
)

# 이미지 디코딩, 색상 채널 통일 및 중앙 픽셀 조회를 위함
# - Image : 이미지 파일 열기, RGB 변환 및 픽셀 값 추출
from PIL import Image

"""
실제 원천 데이터(CSV·GeoJSON·이미지·엑셀) 또는 --own 등록 파일을 읽어
구조·결측·중복·지리 객체·픽셀 정보를 점검하고 JSON으로 기록하는 탐색 모듈
"""

# 첫 행 메타데이터를 제외한 Iris 측정값에 매핑할 고정 열 이름 목록
COLS = [
    "sepal_length_cm",
    "sepal_width_cm",
    "petal_length_cm",
    "petal_width_cm",
    "target",
]


def read_iris(path):
    """첫 행 메타데이터를 제외하고 고정 열 이름을 지정해 Iris CSV를 표로 반환"""
    # BEGIN 20261218-A-02-01
    # 첫 행은 데이터 수가 아닌 메타데이터이며 두 번째 행부터 측정값이므로 헤더 없이 COLS 직접 지정
    df = pd.read_csv(path, skiprows=1, header=None, names=COLS)
    return df
    # END 20261218-A-02-01


def read_geo(path):
    """GeoJSON에서 지리 객체(features) 목록만 원본 구조 그대로 추출해 반환"""
    # BEGIN 20261218-A-02-02
    # 인코딩 차이에 따른 파싱 오류와 원본 변형 방지를 위한 바이트 단위 읽기
    data = json.loads(path.read_bytes())
    # 호출부의 길이 계산 및 인덱스 접근 계약을 맞추기 위해 features 목록만 반환
    return data["features"]
    # END 20261218-A-02-02


def inspect_image(path):
    """이미지를 RGB로 통일해 크기·채널 수·중앙 픽셀 값을 사전으로 반환"""
    # 파일 핸들 누수 방지를 위한 컨텍스트 매니저 사용
    with Image.open(path) as img:
        # 원본 팔레트·RGBA 등 채널 형식 차이를 제거해 3채널 RGB 기준 비교 보장
        rgb = img.convert("RGB")
        # BEGIN 20261218-A-02-03
        width, height = rgb.size
        # (가로, 세로) 정수 몫 좌표로 중앙 픽셀 1점의 RGB 값 안전 추출
        return {
            "width": width,
            "height": height,
            "channels": len(rgb.getbands()),
            "center_rgb": list(rgb.getpixel((width // 2, height // 2))),
        }
        # END 20261218-A-02-03


def main():
    """CLI 옵션에 따라 등록 데이터(--own) 또는 공통 예제를 점검하고 JSON 저장"""
    # CLI 실행 시점에만 필요한 인자 파서 지연 로드로 모듈 import 비용 절감
    # - argparse : --own 명령행 인자 정의 및 파싱
    import argparse

    # Dry Bean 엑셀 원본 해시 대조 및 관측표 시트 집계를 위함
    # - inspect_dry_bean : Dry Bean 원본 무결성 대조 및 요약 반환
    from common.dry_bean import inspect_dry_bean

    # 사용자 등록 실제 파일 로드 및 메타데이터 기반 점검을 위함
    # - inspect_registered : 등록 메타데이터 기준 파일 구조·품질 점검
    # - load_own : 데이터 ID에 매핑된 실제 파일 경로와 메타데이터 조회
    from common.own_data import inspect_registered, load_own

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--own",
        nargs="+",
        metavar="ID",
        help="등록한 실제 파일 ID (한 개 이상). 생략하면 공통 예제.",
    )
    args = p.parse_args()
    # --own 지정 시 공통 예제 대신 사용자 등록 파일만 독립 점검 후 조기 종료
    if args.own:
        folder = run_folder(OUTPUT, "inspect_own_")
        results = []
        for name in args.own:
            path, meta = load_own(name)
            result = inspect_registered(path, meta)
            # 재현성 및 출처 추적을 위한 식별자·출처 URL·해시·상대 경로 병합
            result.update(
                dataset_id=name,
                source_url=meta["source_url"],
                sha256=meta["sha256"],
                local_path=path.relative_to(ROOT).as_posix(),
            )
            results.append(result)
        write_json(folder / "inspection.json", results)
        print(json.dumps(results, ensure_ascii=False, indent=2))
        print("결과:", folder)
        return
    raw = ROOT / "data/raw/files"
    # 원천 파일 훼손 방지를 위해 복사본 경로로 예제 파일 준비 후 탐색 수행
    iris, _ = copy_sample("iris", raw / "iris.csv")
    geo, _ = copy_sample("geo", raw / "cities.geojson")
    cat, _ = copy_sample("cat", raw / "chelsea.png")
    df = read_iris(iris)
    features = read_geo(geo)
    # 반환 타입 오류로 후속 인덱싱에서 모호한 예외가 나는 상황 조기 차단
    if not isinstance(features, list):
        raise TypeError(
            "20261218-A-02-02 · 최상위 사전에서 features 목록만 반환하세요."
        )
    image = inspect_image(cat)
    result = {
        "iris": {
            "rows": len(df),
            "columns": list(df.columns),
            # JSON 직렬화 호환을 위한 pandas dtype 문자열 변환
            "dtypes": {str(k): str(v) for k, v in df.dtypes.items()},
            # numpy 정수형 직렬화 오류 방지를 위한 Python 기본 int 변환
            "missing_cells": int(df.isna().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
        },
        "geojson": {
            "features": len(features),
            # 빈 GeoJSON 목록 접근 시 IndexError 방지를 위한 조건부 추출
            "first_geometry": features[0]["geometry"]["type"] if features else None,
        },
        "image": image,
        # 원본·복사본 해시 대조 및 관측표 시트 집계 로직 공통 모듈 위임
        "dry_bean": inspect_dry_bean(),
    }
    folder = run_folder(OUTPUT, "inspect_")
    write_json(folder / "inspection.json", result)
    print(df.head().to_string(index=False))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("결과:", folder)
    print(
        "reports/data_collection_plan.md 및 source_review.md의 빈칸을 채우고 catalog에 실제 파일 정보를 기록하세요."
    )


if __name__ == "__main__":
    # 필수 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 실행 전 지정된 과제 ID 구현 상태 확인
    from common.progress import require

    # 사용자 등록 파일(--own) 점검 모드는 예제 과제 검증 우회로 독립 실행 보장
    if "--own" not in sys.argv:
        require("20261218-A-02-01", "20261218-A-02-02", "20261218-A-02-03")
    main()

"""
설계 강점 및 구조적 의의:
원천 복사본 기반 비파괴 탐색, 이종 포맷(CSV·GeoJSON·이미지·엑셀)별 단일 책임 함수 분리,
JSON 직렬화 타입 정규화 및 반환 자료형 조기 검증을 통한 재현성과 안정성 확보
"""
