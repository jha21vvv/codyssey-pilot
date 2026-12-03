"""NotebookLM 업로드용 순수 핵심 소스코드 단일 텍스트 빌더

Google NotebookLM은 .py 파일을 직접 업로드할 수 없으므로,
테스트 코드(tests/)나 기획 문서를 제외하고 오직 실제 프로덕션 구현
핵심 소스 코드 4개 파일(2단 주석 포함)만 파일명 헤더와 함께
study/NOTEBOOKLM_FULL_SOURCE.txt 로 통합 생성한다.
"""
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FILE = ROOT / "study" / "NOTEBOOKLM_FULL_SOURCE.txt"

CORE_SOURCE_FILES = [
    "scripts/generate_t01_public_samples.py",
    "scripts/check_t01_candidates.py",
    "scripts/review_t01_candidates.py",
    "scripts/validate_t01_package.py",
]


def build_source_bundle():
    parts = [
        "=" * 80,
        "codyssey_pilot (T01) 핵심 프로덕션 소스 코드 통합본 (NotebookLM 전용)",
        "포함 파일: " + ", ".join(CORE_SOURCE_FILES),
        "=" * 80,
        "",
    ]

    for rel_path in CORE_SOURCE_FILES:
        file_path = ROOT / rel_path
        content = file_path.read_text(encoding="utf-8")
        parts.append("#" * 80)
        parts.append(f"# FILE: {rel_path}")
        parts.append("#" * 80)
        parts.append(content.rstrip())
        parts.append("")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return OUTPUT_FILE, len(CORE_SOURCE_FILES)


def main():
    out_path, count = build_source_bundle()
    size_kb = out_path.stat().st_size / 1024
    print(f"NotebookLM 소스 통합 완료: {out_path.relative_to(ROOT).as_posix()} ({count}개 파일, {size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
