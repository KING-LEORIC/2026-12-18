# 직접 실행 시 상위 난이도 폴더의 공통 모듈 탐색 경로 확보를 위함
# - sys : 모듈 탐색 경로(sys.path) 조작 및 실행 인자(sys.argv) 조회
import sys

# 스크립트 기준 상위 루트 경로 계산을 위한 경로 클래스 참조
# - _Path : 절대 경로 기준 부모 디렉터리 탐색
from pathlib import Path as _Path

# 동일 경로 중복 등록 방지 및 공통 모듈 최우선 탐색 보장
_ROOT = _Path(__file__).resolve().parents[1]
if str(_ROOT) in sys.path:
    sys.path.remove(str(_ROOT))
sys.path.insert(0, str(_ROOT))

# 실행 모드·HTML·등록 파일 ID 옵션을 CLI에서 받기 위함
# - argparse : --mode, --html, --dataset-id, --html-id 인자 파싱
import argparse

# 숫자로 시작하는 파이프라인 패키지의 collector 모듈을 동적 로드하기 위함
# - import_module : 일반 import로 참조할 수 없는 교시별 모듈 연결
from importlib import import_module

# 파이프라인 실행 결과 폴더 기준 경로를 모듈 내 상수명으로 단순화해 참조하기 위함
# - OUTPUT : 실행별 collection_ 폴더를 생성할 상위 출력 경로
from common.support import PIPELINE_OUTPUT as OUTPUT

# 실행 폴더 생성, 시각 기록 및 Manifest·증빙 CSV 저장 유틸리티 재사용을 위함
# - run_folder : 실행 간 덮어쓰기 방지를 위한 독립 디렉터리 생성
# - utc : 실행 요약 완료 시각 기록용 UTC 타임스탬프 생성
# - write_csv : 소스별 근거 표(catalog_evidence.csv) 저장
# - write_json : Manifest·무결성 검사·실행 요약 JSON 저장
from common.support import run_folder, utc, write_csv, write_json

# 통합 수집 어댑터에서 네 소스(API·웹·파일) 실행 함수 추출
collector = import_module("05_collection_pipeline.collector")
collect_api, collect_web, collect_file = (
    collector.collect_api,
    collector.collect_web,
    collector.collect_file,
)

# 저장된 Manifest의 원천 파일 존재 여부와 SHA-256 해시 일치 검증을 위함
# - validate_manifest : 소스별 무결성 검사 결과 목록 반환
from common.utils.validation import validate_manifest

"""
네 개 원천(날씨·지진·웹·파일) 수집을 순차 실행해 단일 실행 폴더에
Manifest, 근거 CSV, 무결성 검증 결과 및 실행 요약을 기록하는 통합 파이프라인 모듈
"""


def run(mode="reuse", html="provided", dataset_id=None, html_id=None):
    """네 소스 수집을 순서대로 실행하고 Manifest·증빙 CSV·무결성 검증·요약 JSON 저장"""
    folder = run_folder(OUTPUT, "collection_")
    records = []
    # BEGIN 20261218-A-05-02
    # 실패·미실행 기록까지 누락 없이 남기기 위해 날씨·지진 반환 사전을 순서대로 누적
    records.append(collect_api("weather", folder, mode))
    records.append(collect_api("usgs", folder, mode))
    # END 20261218-A-05-02
    records.append(collect_web(folder, html, html_id))
    records.append(collect_file(folder, dataset_id))
    # BEGIN 20261218-A-05-03
    # 후속 검증기(verify_outputs.py) 계약을 맞추기 위해 길이 4 목록 자체를 최상위 JSON으로 저장
    write_json(folder / "collection_manifest.json", records)
    # END 20261218-A-05-03
    # 보고서 작성 시 소스별 상태·파일 경로·해시 근거를 한 행씩 대조하기 위한 CSV 생성
    write_csv(
        folder / "catalog_evidence.csv",
        [
            "source",
            "mode",
            "status",
            "count",
            "source_url",
            "raw_path",
            "sha256",
            "error_type",
        ],
        [
            [
                r.get(k)
                for k in (
                    "source",
                    "mode",
                    "status",
                    "count",
                    "source_url",
                    "raw_path",
                    "sha256",
                    "error_type",
                )
            ]
            for r in records
        ],
    )
    checks = validate_manifest(folder, records)
    write_json(folder / "integrity_checks.json", checks)
    states = [r["status"] for r in records]
    # 전체 성공·부분 성공(partial)·미완료를 명확히 구분해 운영 현황 오판 방지
    summary = (
        "success"
        if all(s in ("success", "empty") for s in states)
        else "partial"
        if any(s in ("success", "empty") for s in states)
        else "incomplete"
    )
    write_json(
        folder / "run_summary.json",
        {
            "run_id": folder.name,
            "mode": mode,
            "status": summary,
            "states": states,
            "finished_at": utc(),
        },
    )
    # 무결성 실패 원천을 정상 실행으로 간주하지 않도록 즉시 예외 발생
    if not all(r["integrity_ok"] for r in checks):
        raise ValueError("원천 무결성 검사 실패 · Manifest 확인")
    print("Run ID:", folder.name, "상태:", summary)
    for r in records:
        print(r["source"], r["status"], r.get("count"), r.get("error_type", ""))
    print(
        "결과보고서:",
        folder / "collection_manifest.json",
        "를 근거로 reports/collection_report.md 작성",
    )
    return folder, records


def main():
    """CLI 인자를 해석해 통합 파이프라인을 실행하고 실패 포함 여부를 종료 코드로 반환"""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--mode", choices=["reuse", "live", "snapshot", "offline"], default="reuse"
    )
    p.add_argument("--html", choices=["provided", "usgs", "own"], default="provided")
    p.add_argument("--dataset-id", help="직접 등록한 파일 ID")
    p.add_argument("--html-id", help="직접 등록한 HTML ID")
    args = p.parse_args()
    _, rows = run(args.mode, args.html, args.dataset_id, args.html_id)
    # 네 소스 중 하나라도 실패하면 자동화 환경에서 감지 가능하도록 종료 코드 1 반환
    return int(any(r["status"] == "failed" for r in rows))


if __name__ == "__main__":
    # 필수 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 지정 과제 ID 구현 상태 확인 후 미완성 실행 차단
    from common.progress import require

    require(
        "20261218-A-04-01",
        "20261218-A-04-02",
        "20261218-A-04-03",
        "20261218-A-05-01",
        "20261218-A-05-02",
        "20261218-A-05-03",
        "20261218-A-05-04",
    )
    # live·snapshot 실행 시에만 3교시 API 구현 완료 여부를 추가 강제
    if any(
        a in ("live", "snapshot", "--mode=live", "--mode=snapshot") for a in sys.argv
    ):
        require(
            "20261218-A-03-01",
            "20261218-A-03-04",
            "20261218-A-03-05",
            "20261218-A-03-02",
            "20261218-A-03-03",
        )
    raise SystemExit(main())

"""
설계 강점 및 구조적 의의:
실행별 격리 폴더 생성, 네 소스 기록의 일관된 Manifest·근거 CSV 저장,
SHA-256 무결성 검증 실패 시 즉시 중단, 상태 요약(success·partial·incomplete) 분리로
파이프라인 재현성과 감사 가능성을 확보한 통합 실행기
"""
