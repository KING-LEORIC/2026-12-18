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

# 이용조건 검토 완료 여부를 CLI 플래그로 강제하기 위함
# - argparse : --approved 명령행 인자 정의 및 파싱
import argparse

# 응답 바이트를 디스크에 먼저 쓰지 않고 메모리에서 ZIP 무결성을 검사하기 위함
# - io : 바이트열을 파일 유사 객체(BytesIO)로 래핑
import io

# 내려받은 압축 파일의 손상 여부와 내부 항목 목록 검증을 위함
# - zipfile : ZipFile 열기, CRC 무결성 검사(testzip), 항목 조회
import zipfile

# 공식 배포 ZIP 파일의 HTTP GET 요청 및 예외 처리를 위함
# - requests : HTTP 요청 수행 및 RequestException 예외 식별
import requests

# 공통 경로, 해시 계산, 실행 폴더 생성 및 파일 저장 유틸리티 재사용을 위함
# - ROOT : 저장소 기준 파일 저장 루트 디렉터리
# - digest : 원본 바이트 SHA-256 해시 계산
# - run_folder : 실행별 격리 다운로드 폴더 생성
# - utc : 수집 시작·취득·종료 시각 기록용 UTC 타임스탬프 생성
# - write_bytes : 원본 ZIP 바이트 무변형 저장
# - write_json : download_manifest.json 기록 저장
from common.support import ROOT, digest, run_folder, utc, write_bytes, write_json

"""
출처 이용조건 승인(--approved) 후 UCI Iris 공식 ZIP 파일을 내려받아
메모리에서 무결성을 검증하고 자동 해제 없이 원본과 Manifest를 보존하는 선택 모듈
"""

# 사전 검토된 UCI 공식 Iris ZIP 배포 URL
URL = "https://archive.ics.uci.edu/static/public/53/iris.zip"


def main():
    """승인 플래그 확인 후 ZIP 다운로드·CRC 검증·원본 보존·매니페스트 기록 수행"""
    p = argparse.ArgumentParser()
    p.add_argument("--approved", action="store_true")
    a = p.parse_args()
    # 출처·라이선스 검토 없이 외부 파일이 자동 수집되는 상황 사전 차단
    if not a.approved:
        p.error("출처 이용조건 검토 후 --approved 필요")
    folder = run_folder(ROOT / "data/raw/files", "iris_zip_")
    row = {"source_url": URL, "status": "failed", "mode": "live", "started_at": utc()}
    try:
        # BEGIN 20261218-A-04-04
        # 무한 대기 방지를 위해 연결 5초·읽기 20초 타임아웃을 두고 다운로드 리디렉션 허용
        r = requests.get(URL, timeout=(5, 20), allow_redirects=True)
        # END 20261218-A-04-04
        # HTTP 4xx/5xx 오류 응답이 정상 ZIP 검증 단계로 넘어가지 않도록 즉시 예외 발생
        r.raise_for_status()
        b = r.content
        # 손상된 압축 파일이 원본으로 저장되지 않도록 메모리에서 CRC·항목 선행 검증
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if z.testzip() is not None:
                raise ValueError("Invalid ZIP")
            names = z.namelist()
        # 압축 자동 해제로 인한 Zip Slip 위험과 원천 변형을 막기 위해 ZIP 원본 그대로 보존
        raw = folder / "iris.zip"
        write_bytes(raw, b)
        row.update(
            status="success",
            raw_path=raw.name,
            sha256=digest(b),
            bytes=len(b),
            entries=names,
            acquired_at=utc(),
        )
    # 네트워크·입출력·손상 ZIP 예외만 포착해 실패 사유를 매니페스트에 일관 기록
    except (requests.RequestException, OSError, ValueError, zipfile.BadZipFile) as exc:
        row["error_type"] = type(exc).__name__
    row["finished_at"] = utc()
    write_json(folder / "download_manifest.json", row)
    print(row["status"], folder)
    # 셸·자동화 스크립트 연동을 위해 실패 시 1, 성공 시 0 종료 코드 반환
    return int(row["status"] == "failed")


if __name__ == "__main__":
    # 선택 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 지정 과제 ID 구현 상태 확인 후 미완성 실행 차단
    from common.progress import require

    require("20261218-A-04-04")
    raise SystemExit(main())

"""
설계 강점 및 구조적 의의:
사전 승인 플래그 강제, 디스크 저장 전 메모리 기반 ZIP 무결성 검사, 자동 해제 배제를 통한
보안·원본 보존 및 실행별 Manifest 기록으로 안전한 외부 파일 수집을 구현한 스크립트
"""
