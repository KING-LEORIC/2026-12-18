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

# 승인 플래그, 수집 페이지 수, 최소 지연 시간을 CLI 옵션으로 강제하기 위함
# - argparse : --approved, --pages, --min-delay 명령행 인자 파싱
import argparse

# 대상 서버 부하 방지를 위한 요청 간 지연 대기 적용을 위함
# - time : robots.txt 크롤 딜레이 또는 최소 지연 시간만큼 sleep 호출
import time

# 상대 링크 결합 및 쿼리·조각 제거 정규화를 위함
# - urljoin : 기준 주소(base)와 href를 결합해 절대 URL 생성
# - urlsplit : scheme·netloc·path 구성요소 분리 검증
# - urlunsplit : query·fragment를 비운 정규화 URL 재조립
from urllib.parse import urljoin, urlsplit, urlunsplit

# 자동 수집 전 대상 도메인의 robots.txt 허용 여부 검증을 위함
# - RobotFileParser : robots.txt 규칙 파싱 및 can_fetch·crawl_delay 조회
from urllib.robotparser import RobotFileParser

# robots.txt 및 승인 범위 내 HTML 페이지 GET 요청과 예외 처리를 위함
# - requests : HTTP 요청 수행 및 RequestException 예외 식별
import requests

# 수집한 HTML 본문에서 href 속성을 가진 링크 요소를 추출하기 위함
# - BeautifulSoup : HTML 파싱 및 CSS 선택자(a[href]) 탐색
from bs4 import BeautifulSoup

# 공통 경로, 해시 계산, 실행 폴더 생성 및 파일 저장 유틸리티 재사용을 위함
# - ROOT : 저장소 기준 파일 저장 루트 디렉터리
# - digest : HTML 원천 무결성 기록용 SHA-256 해시 계산
# - run_folder : 실행별 격리 크롤링 폴더 생성
# - utc : 수집 시작·취득·종료 시각 기록용 UTC 타임스탬프 생성
# - write_bytes : 원본 HTML 바이트 무변형 저장
# - write_json : crawl_manifest.json 및 .source.json 저장
from common.support import ROOT, digest, run_folder, utc, write_bytes, write_json

# 웹 수집 결과 출력 기준 경로를 모듈 내 상수명으로 단순화해 참조하기 위함
# - OUTPUT : 실행별 웹 수집 폴더를 생성할 상위 출력 경로
from common.support import WEB_OUTPUT as OUTPUT

"""
사전 승인(--approved) 및 robots.txt 확인 후 허용된 USGS 경로 내에서만
최대 2개 HTML 페이지를 지연 수집하고 원본·해시·Manifest를 기록하는 선택 모듈
"""

# 허용 범위 검증과 탐색 출발점으로 사용하는 USGS API 문서 기준 URL
SEED = "https://earthquake.usgs.gov/fdsnws/event/1/"
# robots.txt 규칙 판별 및 서버 식별을 위한 고정 User-Agent 문자열
AGENT = "ClassDataCollection/1.0"


def allowed_candidates(body, base):
    """HTML 링크를 정규화한 뒤 허용 도메인·경로·중복 조건을 통과한 후보 URL 목록 반환"""
    soup = BeautifulSoup(body, "html.parser")
    urls = []
    for a in soup.select("a[href]"):
        # BEGIN 20261218-A-04-05
        # 상대·프래그먼트 링크를 절대 주소로 통일한 뒤 구성요소 분리
        parsed = urlsplit(urljoin(base, a["href"]))
        # 쿼리·해시(#)만 다른 동일 페이지의 중복 방문 방지를 위한 정규화
        url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))
        # END 20261218-A-04-05
        # 외부 도메인·하위 비허용 경로 이탈과 시작 페이지 재방문 차단
        if (
            parsed.scheme == "https"
            and parsed.netloc == "earthquake.usgs.gov"
            and parsed.path.startswith("/fdsnws/event/1/")
            and parsed.path.endswith("/")
            and url not in urls
            and url != base
        ):
            urls.append(url)
    return urls


def main():
    """승인·robots 정책 검증 후 허용 범위 HTML을 최대 2페이지 수집하고 Manifest 저장"""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--approved", action="store_true")
    p.add_argument("--pages", type=int, choices=[1, 2], default=1)
    p.add_argument("--min-delay", type=float, default=2)
    a = p.parse_args()
    # 약관·robots·링크 범위 사전 검토 없는 무단 자동 수집 차단
    if not a.approved:
        p.error("출처·약관·robots·링크 범위 검토 전 자동 수집 금지")
    # 과도한 연속 요청으로 서버에 부담을 주지 않도록 최소 1초 지연 강제
    if a.min_delay < 1:
        p.error("최소 1초 이상")
    run = run_folder(OUTPUT, "crawl_")
    records = []
    headers = {"User-Agent": AGENT}
    try:
        # 의도치 않은 리다이렉트 추적 방지 및 최신 크롤 정책 확보를 위한 robots.txt 선행 조회
        robots = requests.get(
            "https://earthquake.usgs.gov/robots.txt",
            headers=headers,
            timeout=(5, 20),
            allow_redirects=False,
        )
        # 정책 확인 불가 상태에서 임의 크롤링을 강행하지 않도록 즉시 중단
        if robots.status_code != 200:
            raise ValueError("robots policy unavailable")
        rp = RobotFileParser()
        rp.parse(robots.text.splitlines())
        # 사용자 최소 지연과 robots.txt crawl-delay 중 더 보수적인 값 채택
        delay = max(a.min_delay, rp.crawl_delay(AGENT) or rp.crawl_delay("*") or 1)
        queue = [SEED]
        visited = set()
        while queue and len(records) < a.pages:
            url = queue.pop(0)
            # 동일 URL 중복 요청 방지를 위한 방문 집합 선행 확인
            if url in visited:
                continue
            visited.add(url)
            row = {
                "source_url": url,
                "status": "failed",
                "mode": "live",
                "started_at": utc(),
            }
            try:
                # 개별 경로별 robots.txt 허용 여부를 매 요청 직전 재검증
                if not rp.can_fetch(AGENT, url):
                    raise ValueError("RobotsDenied")
                time.sleep(delay)
                r = requests.get(
                    url, headers=headers, timeout=(5, 20), allow_redirects=False
                )
                row["http_status"] = r.status_code
                r.raise_for_status()
                # HTML이 아닌 리소스나 비정상 상태 코드가 원천 HTML로 저장되는 오류 차단
                if (
                    r.status_code != 200
                    or "html" not in r.headers.get("Content-Type", "").lower()
                ):
                    raise ValueError("Expected HTML")
                content = r.content
                dest = run / f"page_{len(records) + 1:02d}.html"
                write_bytes(dest, content)
                row.update(
                    status="success",
                    raw_path=dest.name,
                    sha256=digest(content),
                    acquired_at=utc(),
                )
                # 이미 방문했거나 큐에 대기 중인 URL을 제외해 불필요한 탐색 확장 방지
                queue.extend(
                    u
                    for u in allowed_candidates(content, url)
                    if u not in visited and u not in queue
                )
                # 기존 등록된 USGS 원천 덮어쓰기를 방지하며 최초 1회만 추출 실습용 원천 등록
                if url == SEED:
                    target = ROOT / "data/raw/web/usgs_api_docs.html"
                    meta = target.with_suffix(".source.json")
                    if not target.exists() and not meta.exists():
                        write_bytes(target, content)
                        write_json(
                            meta,
                            {
                                "source_url": SEED,
                                "sha256": digest(content),
                                "acquired_at": row["acquired_at"],
                                "approved": True,
                                "review_ref": "reports/source_review.md",
                                "license": "reviewed USGS terms",
                            },
                        )
            # 페이지 단위 네트워크·입출력·정책 예외는 기록 후 다음 후보 진행
            except (requests.RequestException, OSError, ValueError) as exc:
                row["error_type"] = type(exc).__name__
            row["finished_at"] = utc()
            records.append(row)
    # robots 조회 실패 등 상위 치명 예외 시에도 실패 기록을 Manifest에 남기도록 포착
    except (requests.RequestException, OSError, ValueError) as exc:
        records.append(
            {
                "source_url": SEED,
                "status": "failed",
                "mode": "live",
                "error_type": type(exc).__name__,
                "finished_at": utc(),
            }
        )
    write_json(run / "crawl_manifest.json", records)
    print(run, [r["status"] for r in records])
    # 기록 부재 또는 단 1건이라도 실패 시 비정상 종료 코드(1) 반환
    return int(not records or any(r["status"] == "failed" for r in records))


if __name__ == "__main__":
    # 선택 과제 구간 구현 완료 여부 사전 검증 모듈 참조
    # - require : 지정 과제 ID 구현 상태 확인 후 미완성 실행 차단
    from common.progress import require

    require("20261218-A-04-05")
    raise SystemExit(main())

"""
설계 강점 및 구조적 의의:
사전 승인 플래그와 robots.txt 정책 검증 강제, 쿼리·프래그먼트 제거 URL 정규화로 중복 수집 차단,
허용 경로·페이지 수·최소 지연 상한과 비파괴 원천 등록을 결합한 안전한 제한 범위 크롤러
"""
