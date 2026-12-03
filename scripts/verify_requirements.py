"""평가자용 원클릭 요구사항 시각적 검증 러너 (verify_requirements.py)

hw.md 기능 요구사항 1~6 및 패키지 무결성, 서비스 후보 기록, 합격선 변경 재실행,
pytest 단위 테스트까지 순서대로 실행하고 터미널 표 또는 JSON(--json)으로
실시간 검증 결과를 출력한다.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def _run_cmd(cmd):
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = round(time.perf_counter() - t0, 3)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip(), elapsed


def check_service_candidates():
    t0 = time.perf_counter()
    m_path = ROOT / "fixtures" / "service_candidates_manifest.json"
    r_path = ROOT / "reviews" / "service_review_records.json"
    if not m_path.is_file() or not r_path.is_file():
        return False, "서비스 매니페스트 또는 검수 기록 누락", round(time.perf_counter() - t0, 3)

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    reviews = json.loads(r_path.read_text(encoding="utf-8"))
    req_fields = (
        "asset_id", "scene_id", "prompt_version", "filename", "model",
        "seed_or_request_id", "generated_at", "source", "license", "prompt_text",
    )
    m_ids = [m["asset_id"] for m in manifest]
    r_ids = [r["asset_id"] for r in reviews]
    files_ok = all((ROOT / m["filename"]).is_file() for m in manifest)
    fields_ok = all(all(k in m for k in req_fields) for m in manifest)
    has_r2 = any(aid.endswith("_r2") for aid in m_ids)
    ok = len(manifest) >= 4 and m_ids == r_ids and files_ok and fields_ok and has_r2
    detail = f"서비스 후보 {len(manifest)}건(개정 _r2 포함), 파일·필드·검수 기록 1:1 일치"
    return ok, detail, round(time.perf_counter() - t0, 3)


def run_all_checks():
    checks = []

    # 1. 규격 검사
    rc, out, _, dt = _run_cmd([sys.executable, "scripts/check_t01_candidates.py"])
    last_line = out.splitlines()[-1] if out else ""
    checks.append({
        "id": "REQ-2",
        "name": "파일 규격 자동 검사 (check_t01_candidates.py)",
        "passed": rc == 0 and "규격 통과 17 / 규격 탈락 1" in last_line,
        "detail": last_line,
        "elapsed_sec": dt,
    })

    # 2. 검수 및 선별 (합격선 6)
    rc, out, _, dt = _run_cmd([sys.executable, "scripts/review_t01_candidates.py", "--style-min", "6"])
    last_line = out.splitlines()[-1] if out else ""
    checks.append({
        "id": "REQ-3/4",
        "name": "검수·선별 실행 (--style-min 6)",
        "passed": rc == 0 and "최종 6" in last_line,
        "detail": last_line,
        "elapsed_sec": dt,
    })

    # 3. 합격선 변경 재실행 (합격선 7)
    rc, out, _, dt = _run_cmd([
        sys.executable, "scripts/review_t01_candidates.py",
        "--style-min", "7",
        "--output", "reports/review_summary_min7.json",
        "--final-dir", "outputs/final_min7",
    ])
    last_line = out.splitlines()[-1] if out else ""
    checks.append({
        "id": "REQ-4b",
        "name": "합격선 변경 재실행 (--style-min 7, 재생성 없음)",
        "passed": rc == 0 and "최종 6" in last_line,
        "detail": last_line,
        "elapsed_sec": dt,
    })

    # 4. 제출 패키지 무결성 검증
    rc, out, _, dt = _run_cmd([sys.executable, "scripts/validate_t01_package.py"])
    last_line = out.splitlines()[-1] if out else ""
    checks.append({
        "id": "REQ-5",
        "name": "제출 패키지 무결성 검증 (validate_t01_package.py)",
        "passed": rc == 0 and "[Pass] 후보 18 / 최종 6" in last_line,
        "detail": last_line,
        "elapsed_sec": dt,
    })

    # 5. 실제 이미지 생성 서비스 후보 검증
    ok, detail, dt = check_service_candidates()
    checks.append({
        "id": "REQ-6",
        "name": "실제 이미지 생성 서비스 후보 & 개정(_r2) 기록",
        "passed": ok,
        "detail": detail,
        "elapsed_sec": dt,
    })

    # 6. 단위/통합 테스트 (pytest)
    rc, out, _, dt = _run_cmd([sys.executable, "-m", "pytest", "-q", "tests/test_t01_workflow.py"])
    last_line = out.splitlines()[-1] if out else ""
    checks.append({
        "id": "TEST",
        "name": "pytest 자동화 단위·통합 테스트",
        "passed": rc == 0,
        "detail": last_line,
        "elapsed_sec": dt,
    })

    all_passed = all(c["passed"] for c in checks)
    return {
        "project": "codyssey_pilot (T01 Scene Card AI Asset Workflow)",
        "all_passed": all_passed,
        "passed_count": sum(1 for c in checks if c["passed"]),
        "total_count": len(checks),
        "checks": checks,
    }


def print_table(report):
    bar = "=" * 92
    print(bar)
    print(f"  평가자 원클릭 요구사항 검증 러너 | {report['project']}")
    print(bar)
    print(f"{'ID':<8} | {'상태':<6} | {'소요(s)':<7} | {'검증 항목 & 결과 요약'}")
    print("-" * 92)
    for c in report["checks"]:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"{c['id']:<8} | {status:<6} | {c['elapsed_sec']:<7.3f} | {c['name']}")
        print(f"{'':<8} | {'':<6} | {'':<7} |   -> {c['detail']}")
    print(bar)
    overall = "ALL PASS (100%)" if report["all_passed"] else "FAILED"
    print(f"  최종 판정: {overall} ({report['passed_count']}/{report['total_count']})")
    print(bar)


def main(argv=None):
    parser = argparse.ArgumentParser(description="평가자용 원클릭 요구사항 검증 러너")
    parser.add_argument("--json", action="store_true", help="검증 결과를 JSON 포맷으로 출력")
    args = parser.parse_args(argv)

    report = run_all_checks()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_table(report)
    if not report["all_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
