# 원천 바이트의 SHA-256 계산 및 경로 이탈(Path Traversal) 방지를 위함
# - digest : 파일 바이트 기준 현재 SHA-256 해시 계산
# - safe_relative : 실행 폴더 내부로 한정된 안전한 상대 경로 해석
from common.support import digest, safe_relative

"""
수집 Manifest 각 항목의 원천 파일 존재·경로 안전성·SHA-256 일치 여부와
성공·빈 결과 항목의 count 유효성을 검증해 점검 결과 목록을 반환하는 모듈
"""


def validate_manifest(run_dir, records):
    """Manifest 기록별 원천 무결성(경로·해시·count) 검증 후 findings 목록 반환"""
    findings = []
    for r in records:
        status = r.get("status")
        path = r.get("raw_path")
        # 원천 파일이 없는 정상 상태(204·not_run·failed 등)의 기본 통과 값 설정
        ok = True
        detail = "no raw body"
        if path:
            try:
                # 상위 폴더 접근 공격(../) 차단 후 실제 원천 파일 바이트 재로딩
                content = safe_relative(run_dir, path).read_bytes()
                # BEGIN 20261218-A-05-04
                # 파일 변조나 기록 해시 누락 시 False가 되도록 get으로 안전 비교
                ok = digest(content) == r.get("sha256")
                # END 20261218-A-05-04
                detail = "hash matched" if ok else "hash mismatch"
            # 파일 누락·권한 오류·비정상 경로만 포착해 검증 실패 사유로 기록
            except (OSError, ValueError, KeyError):
                ok = False
                detail = "file missing or invalid path"
        # 성공 상태인데 원천 경로가 없으면 감사·재현 불가이므로 불합격 처리
        elif status == "success":
            ok = False
            detail = "success without raw path"
        # bool이 int 하위 타입인 함정을 피해 정확한 음이 아닌 정수(type is int)만 허용
        if status in ("success", "empty") and (
            type(r.get("count")) is not int or r["count"] < 0
        ):
            ok = False
            detail = "invalid count"
        findings.append(
            {
                "source": r.get("source"),
                "status": status,
                "integrity_ok": ok,
                "detail": detail,
            }
        )
    return findings


"""
설계 강점 및 구조적 의의:
안전 경로 검증(safe_relative)과 바이트 재계산 SHA-256 대조를 통한 원천 변조 탐지,
성공 상태의 raw_path 누락 차단, bool 오탐을 배제한 엄격한 정수 count 검사로
보고서 작성 전 데이터 신뢰성을 보증하는 검증 모듈
"""
