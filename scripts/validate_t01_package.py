"""제출 패키지 무결성 검증 스크립트

브리프, 프롬프트, 후보 18개와 매니페스트, 최종 6개와 바이트 동일성 및 평균 점수,
품질 보고서 5개 절과 실패 분석 표를 일괄 검증한다.
어긋난 항목이 하나라도 있으면 [Fail]을 출력하고 종료 코드 1로 종료한다.
"""
# [1차]: CLI 인자(argparse), 암호학적 해시(hashlib), JSON(json), 정규표현식(re), 시스템(sys), 경로(Path)를 임포트합니다.
# [2차]: 감사관이 사용할 지문 감식기(hashlib), 패턴 돋보기(re), 서류 리더기(json)를 모두 꺼냅니다.
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

# [1차]: Windows 콘솔 한글 깨짐 방지를 위해 표준 출력을 UTF-8로 재설정합니다.
# [2차]: 터미널 출력 통로를 UTF-8로 맞춰 한글 검증 메시지가 깔끔하게 보이도록 합니다.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# [1차]: 브리프 필수 5개 키, 프롬프트 허용 변수 집합, 보고서 필수 5개 절, 버전 목록, 최종 평균 최소 기준(7.0)을 상수로 고정합니다.
# [2차]: 감사관이 들고 다닐 5가지 체크리스트 기준표를 미리 인쇄해 둡니다.
REQUIRED_BRIEF_FIELDS = ("scene_id", "purpose", "required_elements", "forbidden_elements", "style_rules")
ALLOWED_PROMPT_VARS = {
    "scene_id",
    "theme",
    "palette",
    "center_shape",
    "required_elements",
    "forbidden_elements",
    "style_palette",
    "style_lighting",
    "style_density",
    "style_texture",
}
REQUIRED_REPORT_SECTIONS = (
    "## 검수 기준",
    "## 버전 비교",
    "## 선택 근거",
    "## 실패 분석",
    "## AI 제안 검증",
)
PROMPT_VERSIONS = ("v1", "v2", "v3")
FINAL_AVG_MIN = 7.0


# [1차]: 파일을 64KB 청크 단위로 읽어 SHA-256 16진수 해시 문자열을 계산합니다.
# [2차]: 대용량 파일도 메모리 부담 없이 64KB 숟가락으로 퍼 읽어 64자리 고유 디지털 지문을 뽑아냅니다.
def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# [1차]: 프롬프트 본문([render] 이전 영역)에서 중괄호 변수명({var})을 정규표현식으로 모두 추출해 집합으로 반환합니다.
# [2차]: 프롬프트 문서에서 "[render]" 윗부분만 잘라내어 `{변수이름}` 빈칸들이 무엇인지 전부 수집합니다.
def _extract_prompt_vars(text):
    body = text.split("[render]", 1)[0]
    return set(re.findall(r"\{([A-Za-z0-9_]+)\}", body))


# [1차]: 품질 보고서 마크다운 텍스트의 `## 실패 분석` 절 아래에 있는 표 데이터 행을 파싱해 리스트로 반환합니다.
# [2차]: 보고서에서 '## 실패 분석' 챕터만 오려낸 뒤, 표의 제목줄과 구분선(---)을 뺀 진짜 실패 사례 줄만 모아옵니다.
def _parse_failure_table(report_text):
    """## 실패 분석 절 아래의 마크다운 표 데이터 행을 파싱한다."""
    marker = "## 실패 분석"
    if marker not in report_text:
        return []
    after = report_text.split(marker, 1)[1]
    next_sec = re.search(r"\n##\s+", after)
    section = after[:next_sec.start()] if next_sec else after

    rows = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 4:
            continue
        if cells[0].lower() == "asset_id" or all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows


# [1차]: 제출 패키지 5대 영역을 순차 검증하고 (전체 통과 여부, 출력 메시지 리스트) 튜플을 반환합니다.
# [2차]: 브리프 → 프롬프트 → 후보 18장 → 최종 6장 → 품질 보고서 5관문을 차례로 심사해 최종 합격 도장을 찍습니다.
def validate_package(root=".", style_min=6):
    """제출 패키지 5대 항목을 검증하고 (passed, messages) 를 반환한다."""
    root_path = Path(root)
    failures = []
    messages = []

    # [1차]: [관문 1] fixtures/t01_briefs.json 존재 여부, 6건 고유 scene_id, 필수 필드 5개 포함 여부를 검증합니다.
    # [2차]: 1관문! 6개 장면의 설계도가 빠짐없이 있고 이름표가 중복되지 않았는지 확인합니다.
    briefs_path = root_path / "fixtures" / "t01_briefs.json"
    briefs = []
    if not briefs_path.is_file():
        failures.append("브리프 파일 누락: fixtures/t01_briefs.json")
    else:
        briefs = json.loads(briefs_path.read_text(encoding="utf-8"))
        scene_ids = [b.get("scene_id") for b in briefs]
        if len(briefs) != 6 or len(set(scene_ids)) != 6:
            failures.append(f"브리프 6건/고유 장면 ID 조건 미충족 (현재 {len(briefs)}건)")
        elif not all(all(k in b for k in REQUIRED_BRIEF_FIELDS) for b in briefs):
            failures.append("브리프 필수 필드 5개 누락")
        else:
            messages.append("[Pass] 브리프 6건 · 장면 ID 고유 · 필드 5개")

    # [1차]: [관문 2] prompts/v1~v3.txt 존재, 허용된 브리프 변수만 사용 여부, CHANGES.md 비어있지 않음을 검증합니다.
    # [2차]: 2관문! 프롬프트 3종이 설계도에 없는 엉뚱한 변수를 쓰지 않았고, 변경 이력서(CHANGES.md)가 있는지 확인합니다.
    prompt_ok = True
    for ver in PROMPT_VERSIONS:
        pfile = root_path / "prompts" / f"{ver}.txt"
        if not pfile.is_file():
            failures.append(f"프롬프트 파일 누락: prompts/{ver}.txt")
            prompt_ok = False
            continue
        used_vars = _extract_prompt_vars(pfile.read_text(encoding="utf-8"))
        invalid_vars = used_vars - ALLOWED_PROMPT_VARS
        if invalid_vars:
            failures.append(f"prompts/{ver}.txt 에 허용되지 않은 변수 포함: {sorted(invalid_vars)}")
            prompt_ok = False
    changes_path = root_path / "prompts" / "CHANGES.md"
    if not changes_path.is_file() or not changes_path.read_text(encoding="utf-8").strip():
        failures.append("prompts/CHANGES.md 누락 또는 비어 있음")
        prompt_ok = False
    if prompt_ok:
        messages.append("[Pass] 프롬프트 3개 버전 · 브리프 변수만 사용 · CHANGES.md")

    # [1차]: [관문 3] 후보 PNG 18개와 매니페스트 18건의 1:1 파일명 일치, 출처 및 라이선스(CC0-1.0) 기입 여부를 검증합니다.
    # [2차]: 3관문! 실제 그림 18장과 출생신고서(매니페스트) 18건이 정확히 짝이 맞고 CC0-1.0 저작권이 적혀 있는지 확인합니다.
    manifest_path = root_path / "fixtures" / "t01_candidates_manifest.json"
    cand_dir = root_path / "fixtures" / "t01_candidates"
    manifest = []
    cand_ok = True
    if not manifest_path.is_file() or not cand_dir.is_dir():
        failures.append("후보 폴더 또는 매니페스트 누락")
        cand_ok = False
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        png_files = sorted(p.name for p in cand_dir.glob("*.png"))
        manifest_names = sorted(Path(m["filename"]).name for m in manifest)
        if len(manifest) != 18 or len(png_files) != 18 or png_files != manifest_names:
            failures.append(f"후보 PNG({len(png_files)})와 매니페스트({len(manifest)}) 1:1 불일치")
            cand_ok = False
        for m in manifest:
            if not m.get("source") or m.get("license") != "CC0-1.0":
                failures.append(f"{m.get('asset_id')} 출처 또는 라이선스(CC0-1.0) 누락")
                cand_ok = False
                break
    if cand_ok:
        messages.append("[Pass] 후보 18개 · 매니페스트 18건 일대일 · 출처와 라이선스")

    # [1차]: [관문 4] outputs/final/ 6개 PNG 의 SHA-256 바이트 동일성, 4대 조건, 6개 장면 커버리지, 평균 점수 >= 7.0을 검증합니다.
    # [2차]: 4관문! 최종 6장이 원본 후보와 1바이트도 안 틀리고(SHA-256 일치), 6장면 모두 1장씩 뽑혔으며, 평균 7점 이상인지 확인합니다.
    final_dir = root_path / "outputs" / "final"
    summary_path = root_path / "reports" / "review_summary.json"
    final_ok = True
    final_pngs = sorted(final_dir.glob("*.png")) if final_dir.is_dir() else []
    if len(final_pngs) != 6 or not summary_path.is_file():
        failures.append(f"최종 PNG 6개 또는 review_summary.json 누락 (현재 {len(final_pngs)}개)")
        final_ok = False
    else:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        cand_by_id = {c["asset_id"]: c for c in summary.get("candidates", [])}
        manifest_by_id = {m["asset_id"]: m for m in manifest}
        seen_scenes = set()
        scores = []
        for fpng in final_pngs:
            aid = fpng.stem
            if aid not in cand_by_id or aid not in manifest_by_id:
                failures.append(f"최종 이미지 {aid} 가 요약/매니페스트에 없음")
                final_ok = False
                continue
            c = cand_by_id[aid]
            src_png = root_path / manifest_by_id[aid]["filename"]
            if not src_png.is_file() or _sha256(fpng) != _sha256(src_png):
                failures.append(f"최종 이미지 {aid} 가 후보 파일과 바이트 불일치")
                final_ok = False
            if c.get("decision") != "select":
                failures.append(f"최종 이미지 {aid} 판정이 select 가 아님")
                final_ok = False
            if not (c.get("spec_pass") and c.get("required_pass") and c.get("forbidden_pass")):
                failures.append(f"최종 이미지 {aid} 필수/금지/규격 조건 미충족")
                final_ok = False
            if int(c.get("style_score", 0)) < int(style_min):
                failures.append(f"최종 이미지 {aid} 스타일 점수 {c.get('style_score')} < {style_min}")
                final_ok = False
            seen_scenes.add(c["scene_id"])
            scores.append(int(c["style_score"]))

        if len(seen_scenes) != 6:
            failures.append(f"최종 이미지가 6개 장면을 모두 커버하지 못함 ({len(seen_scenes)}개)")
            final_ok = False
        avg_score = sum(scores) / max(len(scores), 1)
        if avg_score < FINAL_AVG_MIN:
            failures.append(f"최종 6개 스타일 평균 {avg_score:.2f} < {FINAL_AVG_MIN}")
            final_ok = False

    if final_ok:
        messages.append("[Pass] 최종 6개 · 장면마다 하나 · 바이트 동일 · 규격 · 필수 100% · 금지 0 · 스타일")

    # [1차]: [관문 5] QUALITY_REPORT.md 의 필수 5개 절 존재와 실패 분석 표 3건 이상(원인 3종 이상)을 검증합니다.
    # [2차]: 5관문! 품질 보고서에 5개 챕터가 다 있고, 서로 다른 원인의 실패 분석이 3건 이상 적혔는지 확인합니다.
    report_path = root_path / "reports" / "QUALITY_REPORT.md"
    failure_rows = []
    report_ok = True
    if not report_path.is_file():
        failures.append("품질 보고서 누락: reports/QUALITY_REPORT.md")
        report_ok = False
    else:
        report_text = report_path.read_text(encoding="utf-8")
        missing_secs = [sec for sec in REQUIRED_REPORT_SECTIONS if sec not in report_text]
        if missing_secs:
            failures.append(f"품질 보고서 누락 절: {', '.join(missing_secs)}")
            report_ok = False
        failure_rows = _parse_failure_table(report_text)
        distinct_causes = {row[1] for row in failure_rows if row[1]}
        if len(failure_rows) < 3 or len(distinct_causes) < 3:
            failures.append(
                f"실패 분석 3건 및 원인 3종 이상 미충족 (현재 {len(failure_rows)}건 / 원인 {len(distinct_causes)}종)"
            )
            report_ok = False

    if report_ok:
        messages.append("[Pass] 품질 보고서 다섯 절 · 실패 분석 3건 · 원인 3종")

    # [1차]: 통과 메시지와 실패 메시지를 출력하고, 실패가 0건일 때만 최종 [Pass] 요약 줄을 출력합니다.
    # [2차]: 5관문 심사 결과를 화면에 보고하며, 단 하나라도 불합격이 있으면 최종 합격 도장을 찍지 않습니다.
    for msg in messages:
        print(msg)
    for err in failures:
        print(f"[Fail] {err}")

    if not failures:
        summary_line = f"[Pass] 후보 {len(manifest)} / 최종 {len(final_pngs)} / 프롬프트 버전 {len(PROMPT_VERSIONS)} / 실패 분석 {len(failure_rows)}"
        print(summary_line)
        return True, messages + [summary_line]
    return False, failures


# [1차]: CLI 인자(--root, --style-min)를 정의하고 파싱합니다.
# [2차]: 검증할 기준 폴더와 스타일 합격선 옵션을 터미널에서 입력받습니다.
def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="제출 패키지 전체 정합성을 검증한다")
    parser.add_argument("--root", default=".", help="기준 폴더")
    parser.add_argument("--style-min", type=int, default=6, help="스타일 합계 합격선")
    return parser.parse_args(argv)


# [1차]: 메인 진입점으로 패키지 검증을 수행하고 실패 시 종료 코드 1로 프로세스를 종료합니다.
# [2차]: 감사관을 출동시켜 불합격 항목이 나오면 에러 코드(1)를 반환해 납품을 중단시킵니다.
def main(argv=None):
    args = parse_args(argv)
    passed, _ = validate_package(root=args.root, style_min=args.style_min)
    if not passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
