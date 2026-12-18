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

# CLI 실행 시 HTML 원천 선택 옵션을 해석하기 위함
# - argparse : --html 및 --html-id 명령행 인자 파싱
import argparse

# 상대 경로 링크를 기준 URL 기반 절대 주소로 결합하기 위함
# - urljoin : base_url과 원본 href를 조합해 absolute_url 생성
from urllib.parse import urljoin

# HTML 문서를 DOM 트리로 파싱하고 CSS 선택자로 요소를 추출하기 위함
# - BeautifulSoup : 제목·링크·본문 문단 탐색 및 공백 정리 텍스트 추출
from bs4 import BeautifulSoup

# 공통 경로, 파일 입출력, 해시 검증 및 실행 폴더 유틸리티 재사용을 위함
# - ROOT : 저장소 기준 절대·상대 경로 산출용 루트 디렉터리
# - copy_sample : 원본 보존을 위한 제공 HTML 로컬 복사
# - digest : 스냅샷 HTML 무결성 검증용 SHA-256 계산
# - read_json : 출처 메타데이터(.source.json) 읽기
# - run_folder : 실행별 격리 결과 폴더 생성
# - safe_relative : 공통 지원 모듈의 안전 상대 경로 유틸리티 참조
# - utc : 수집 시작·종료 시각 기록용 UTC 타임스탬프 생성
# - write_bytes : 원천 HTML 바이트 원본 보존 저장
# - write_json : 추출 결과 및 수집 기록 JSON 저장
from common.support import (
    ROOT,
    copy_sample,
    digest,
    read_json,
    run_folder,
    safe_relative,
    utc,
    write_bytes,
    write_json,
)

# 웹 수집 결과 출력 기준 경로를 모듈 내 상수명으로 단순화해 참조하기 위함
# - OUTPUT : 실행별 웹 수집 폴더를 생성할 상위 출력 경로
from common.support import WEB_OUTPUT as OUTPUT

"""
제공·스냅샷·등록 HTML 원천의 출처·무결성을 확인한 뒤 제목(h1·title), 링크(href·absolute_url),
본문 문단을 추출해 원천 사본과 extracted.json, collection_record.json을 저장하는 모듈
"""

# USGS 스냅샷 HTML의 승인 출처 검증에 사용하는 기준 URL
USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/"


def source_html(choice, html_id=None):
    """선택한 모드(own·provided·usgs)에 따라 HTML 경로와 검증된 메타데이터 반환"""
    if choice == "own":
        # 사용자 등록 데이터 로드는 own 모드 선택 시에만 지연 참조해 불필요한 의존성 절감
        # - load_own : 등록 ID에 매핑된 원본 파일 경로와 메타데이터 조회
        from common.own_data import load_own

        path, meta = load_own(html_id or "")
        # CSV·JSON 등 다른 형식 파일이 HTML 파서로 유입되는 오류 조기 차단
        if meta["format"] != "html":
            raise ValueError("등록한 HTML ID를 지정하세요.")
        return path, {
            "source_url": meta["source_url"],
            "sha256": meta["sha256"],
            "mode": "registered_file",
            "license": meta["license"],
            "source_acquired_at": meta["acquired_at"],
            "dataset_id": meta["dataset_id"],
        }

    # 로컬 제공본은 원천 훼손 방지를 위해 복사본 경로로 전달
    if choice == "provided":
        path, meta = copy_sample("html", ROOT / "data/raw/web/nginx_index.html")
        return path, {
            "source_url": meta["source_url"],
            "sha256": meta["sha256"],
            "mode": "provided_file",
            "license": meta["license"],
            "provenance": meta["provenance"],
            "source_acquired_at": None,
        }
    # USGS 스냅샷은 승인 여부·취득 시각·출처 URL·SHA-256 해시를 모두 검증해 무결성 보장
    path = ROOT / "data/raw/web/usgs_api_docs.html"
    meta = read_json(path.with_suffix(".source.json"))
    if (
        meta.get("approved") is not True
        or not meta.get("acquired_at")
        or meta.get("source_url") != USGS_URL
        or digest(path.read_bytes()) != meta.get("sha256")
    ):
        raise ValueError("승인된 원천 HTML과 출처 메타데이터가 필요합니다.")
    return path, {
        "source_url": meta["source_url"],
        "sha256": meta["sha256"],
        "mode": "snapshot_html",
        "license": meta.get("license"),
        "source_acquired_at": meta["acquired_at"],
    }


def extract(content, base_url):
    """HTML 바이트에서 첫 h1 제목, 상위 5개 링크(원본·절대 URL), title, 문단 요약 추출"""
    soup = BeautifulSoup(content, "html.parser")
    # BEGIN 20261218-A-04-01
    # title 태그와 구분되는 본문 대표 제목(h1) 요소 1개만 탐색하며 미존재 시 None 유지
    heading = soup.select_one("h1")
    # END 20261218-A-04-01
    # BEGIN 20261218-A-04-02
    # 이동 주소가 없는 앵커(a)는 제외하고 문서 순서 기준 최대 5개의 원본 href만 추출
    links = [
        {"text": a.get_text(" ", strip=True), "href": a.get("href")}
        for a in soup.select("a[href]")[:5]
    ]
    # END 20261218-A-04-02
    result = {
        "heading": heading.get_text(" ", strip=True) if heading else None,
        "links": links,
    }
    # BEGIN 20261218-A-04-03
    # 원본 상대 경로(href)를 보존한 채 기준 URL과 결합한 absolute_url 병기
    for link in links:
        link["absolute_url"] = urljoin(base_url, link["href"])
    # title 요소 누락 문서에서도 예외 없이 안전하게 None 기록
    result["title"] = soup.title.get_text(" ", strip=True) if soup.title else None
    # 본문 핵심 맥락 파악을 위해 앞선 최대 3개 문단의 공백 정리 텍스트만 추출
    result["paragraphs"] = [p.get_text(" ", strip=True) for p in soup.select("p")[:3]]
    # END 20261218-A-04-03
    return result


def collect_web(run_dir, choice="provided", html_id=None):
    """원천 HTML 저장·파싱·기록 생성을 수행하고 실패 시 예외 타입을 기록해 행 반환"""
    row = {
        "source": "web",
        "mode": {
            "provided": "provided_file",
            "usgs": "snapshot_html",
            "own": "registered_file",
        }.get(choice, "unknown"),
        "started_at": utc(),
        "status": "failed",
        "count": None,
    }
    try:
        src, meta = source_html(choice, html_id)
        content = src.read_bytes()
        row.update(meta)
        # 추후 재파싱·무결성 감사를 위해 원천 HTML을 바이트 그대로 보존
        raw = run_dir / "raw" / "web_raw.html"
        write_bytes(raw, content)
        row.update(raw_path=raw.relative_to(run_dir).as_posix(), bytes=len(content))
        result = extract(content, meta["source_url"])
        dest = run_dir / "extracted.json"
        write_json(dest, result)
        # h1 제목 존재 여부로 success·empty 및 count(1/0)를 명확히 구분
        row.update(
            status="success" if result["heading"] else "empty",
            count=1 if result["heading"] else 0,
            links_count=len(result["links"]),
            preview_path=dest.relative_to(run_dir).as_posix(),
        )
        print(result)
    # 예상 가능한 입출력·파싱·메타데이터 오류만 포착해 상태 기록 유지
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        row.update(status="failed", error_type=type(exc).__name__)
    row["finished_at"] = utc()
    return row


def main():
    """CLI 인자를 해석해 웹 HTML 수집을 실행하고 실패 여부를 종료 코드로 반환"""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--html", choices=["provided", "usgs", "own"], default="provided")
    p.add_argument("--html-id")
    args = p.parse_args()
    folder = run_folder(OUTPUT, "web_")
    row = collect_web(folder, args.html, args.html_id)
    write_json(folder / "collection_record.json", row)
    print(row["status"], folder)
    # 자동화·셸 스크립트 연동을 위해 실패 시 1, 성공·빈 결과 시 0 반환
    return int(row["status"] == "failed")


if __name__ == "__main__":
    # 필수 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 지정 과제 ID 구현 상태 확인 후 미완성 실행 차단
    from common.progress import require

    require("20261218-A-04-01", "20261218-A-04-02", "20261218-A-04-03")
    raise SystemExit(main())

"""
설계 강점 및 구조적 의의:
원천 모드별 출처·해시 사전 검증, 원본 HTML 바이트 보존, 원본 href와 absolute_url의 병기 저장,
예상 예외 한정 포착을 통한 일관된 실패 기록으로 재현성과 안전성을 확보한 HTML 추출 모듈
"""
