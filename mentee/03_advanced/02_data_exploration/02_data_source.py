# 직접 실행 시 상위 난이도 폴더의 공통 모듈을 import 경로에 최우선 등록하기 위함
import sys

# 파일 경로 계산 시 뒤이어 import할 Path와 충돌을 피하기 위한 별칭 사용
from pathlib import Path as _Path

# - _Path : 현재 스크립트 기준 상위 디렉터리 절대 경로 계산

# 동일 경로 중복 등록 방지 후 맨 앞에 삽입해 공통 모듈 탐색 우선순위 확보
_ROOT = _Path(__file__).resolve().parents[1]
if str(_ROOT) in sys.path:
    sys.path.remove(str(_ROOT))
sys.path.insert(0, str(_ROOT))
# GeoJSON 파싱 및 점검 결과 직렬화 출력을 위함
import json

# 이후 함수 내 경로 처리에서 사용할 표준 경로 클래스 참조
from pathlib import Path

# - Path : 파일 경로 객체 타입 일관성 유지
# 표 형식 원천 데이터(CSV) 적재 및 결측·중복 집계를 위함
import pandas as pd

# - pd : Iris CSV 파싱 및 DataFrame 단위 품질 점검
# 공통 출력 경로를 모듈 내 OUTPUT 이름으로 단순화해 참조하기 위함
from common.support import EXPLORE_OUTPUT as OUTPUT

# - OUTPUT : 점검 결과 실행 폴더가 생성될 상위 기준 경로
# 실습용 공통 경로, 샘플 복사, 실행 폴더 생성 및 결과 저장 유틸리티 재사용 목적
from common.support import (
    ROOT,
    copy_sample,
    run_folder,
    sample,
    sample_catalog,
    write_csv,
    write_json,
)

# - ROOT : 저장소 기준 상대·절대 경로 계산용 루트 디렉터리
# - copy_sample : 원본 보존을 위한 예제 파일 로컬 복사
# - run_folder : 실행 시각 기준 독립 결과 폴더 생성
# - sample : 공통 지원 모듈에서 노출하는 샘플 조회 함수
# - sample_catalog : 샘플 메타데이터 카탈로그 참조용 함수
# - write_csv : 표 형태 결과를 CSV 파일로 저장하는 공통 함수
# - write_json : 점검 요약 결과를 JSON 파일로 저장하는 공통 함수
# 이미지 파일 디코딩, RGB 채널 변환 및 픽셀 값 조회를 위함
from PIL import Image

# - Image : 이미지 메타데이터(크기·채널) 및 중앙 픽셀 추출

"""
실제 원천 데이터(CSV·GeoJSON·이미지·엑셀) 또는 --own 옵션으로 등록한 파일을 읽어
구조·결측·중복·지리 객체·픽셀 정보를 점검하고 JSON으로 기록하는 탐색 모듈
"""

# 첫 행 메타데이터를 제외한 Iris 측정값에 부여할 고정 열 이름 목록
COLS = [
    "sepal_length_cm",
    "sepal_width_cm",
    "petal_length_cm",
    "petal_width_cm",
    "target",
]


def read_iris(path):
    """첫 행 메타데이터를 건너뛰고 고정 열 이름을 지정해 Iris CSV를 DataFrame으로 반환"""
    # BEGIN 20261218-A-02-01
    # 첫 행은 행 수·클래스 정보이며 두 번째 행부터 측정값이므로 헤더 없이 COLS 직접 매핑
    df = pd.read_csv(path, skiprows=1, header=None, names=COLS)
    return df
    # END 20261218-A-02-01


def read_geo(path):
    """GeoJSON 파일을 파싱해 내부 지리 객체(features) 목록만 원본 그대로 반환"""
    # BEGIN 20261218-A-02-02
    # 인코딩 차이와 원본 파일 변형을 방지하려고 바이트 단위로 읽어 JSON 해석
    data = json.loads(path.read_bytes())
    # 호출부에서 길이 확인 및 인덱스 접근을 수행하므로 최상위 사전에서 features만 추출
    return data["features"]
    # END 20261218-A-02-02


def inspect_image(path):
    """이미지를 RGB로 변환해 크기, 채널 수, 중앙 좌표 픽셀 값을 사전으로 반환"""
    # 파일 핸들 누수 방지를 위한 컨텍스트 매니저 사용
    with Image.open(path) as img:
        # 원본 팔레트·RGBA 등 채널 형식 차이를 통일해 3채널 RGB 기준으로 비교하기 위함
        rgb = img.convert("RGB")
        # BEGIN 20261218-A-02-03
        width, height = rgb.size
        # (가로, 세로) 순서의 정수 몫 좌표로 중앙 픽셀 1점을 안전하게 조회
        return {
            "width": width,
            "height": height,
            "channels": len(rgb.getbands()),
            "center_rgb": list(rgb.getpixel((width // 2, height // 2))),
        }
        # END 20261218-A-02-03


def main():
    """CLI 인자에 따라 등록 데이터(--own) 또는 공통 예제 원천 데이터를 점검하고 결과 저장"""
    # CLI 실행 시점에만 인자 파서와 하위 점검 모듈을 지연 import해 모듈 재사용 비용 절감
    import argparse

    # Dry Bean 엑셀 원본 해시 대조 및 관측표 집계를 위함
    from common.dry_bean import inspect_dry_bean

    # 사용자 등록 실제 데이터 로드 및 메타데이터 기반 점검을 위함
    from common.own_data import inspect_registered, load_own
    # - inspect_registered : 등록 메타데이터 기준 파일 구조·품질 검증
    # - load_own : 데이터 ID에 매핑된 실제 파일 경로와 메타데이터 조회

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
            # 재현성 및 출처 추적을 위해 식별자·출처 URL·해시·상대 경로 병합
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
    # 원천 훼손을 막기 위해 작업용 복사본 경로에 예제 파일을 준비한 뒤 점검 수행
    iris, _ = copy_sample("iris", raw / "iris.csv")
    geo, _ = copy_sample("geo", raw / "cities.geojson")
    cat, _ = copy_sample("cat", raw / "chelsea.png")
    df = read_iris(iris)
    features = read_geo(geo)
    # 잘못된 반환 자료형으로 후속 인덱싱에서 모호한 오류가 나지 않도록 즉시 타입 검증
    if not isinstance(features, list):
        raise TypeError(
            "20261218-A-02-02 · 최상위 사전에서 features 목록만 반환하세요."
        )
    image = inspect_image(cat)
    result = {
        "iris": {
            "rows": len(df),
            "columns": list(df.columns),
            # JSON 직렬화 호환을 위해 pandas dtype 객체를 문자열로 변환
            "dtypes": {str(k): str(v) for k, v in df.dtypes.items()},
            # numpy 정수형 직렬화 오류 방지를 위한 Python int 변환
            "missing_cells": int(df.isna().sum().sum()),
            "duplicate_rows": int(df.duplicated().sum()),
        },
        "geojson": {
            "features": len(features),
            # 빈 GeoJSON 목록에서 IndexError를 방지하기 위한 조건부 접근
            "first_geometry": features[0]["geometry"]["type"] if features else None,
        },
        "image": image,
        # 원본·복사본 해시 대조 및 관측표 시트 집계를 공통 모듈에 위임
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
    from common.progress import require

    # 사용자 등록 파일(--own) 점검 모드는 필수 예제 과제 검증을 우회해 유연한 실행 보장
    if "--own" not in sys.argv:
        require("20261218-A-02-01", "20261218-A-02-02", "20261218-A-02-03")
    main()

"""
설계 강점 및 구조적 의의:
원천 파일 복사본 기반 비파괴 탐색, 이종 포맷(CSV·GeoJSON·이미지·엑셀)별 단일 책임 함수 분리,
JSON 직렬화 타입 정규화 및 반환 자료형 조기 검증을 통해 재현성과 안정성을 확보한 데이터 탐색 스크립트
"""
