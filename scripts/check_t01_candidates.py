"""후보 이미지 파일 규격 자동 검사 스크립트

fixtures/t01_candidates_manifest.json 에 기록된 각 후보 PNG 파일을 직접 열어
형식(PNG), 해상도(1024x1024), 색상 모드(RGB/RGBA)를 검사하고
reports/spec_check.json 에 결과를 기록한다.
매니페스트의 expected_sample_issue 필드는 검사 입력으로 절대 사용하지 않는다.
"""
# [1차]: 명령줄 인자 파싱(argparse), JSON 입출력(json), 시스템 종료/인코딩(sys), 경로 객체(Path)를 임포트합니다.
# [2차]: 터미널 옵션을 읽는 안내원, JSON 장부 리더기, 콘솔 인코딩 수리기, 파일 주소록 도구를 작업대에 꺼냅니다.
import argparse
import json
import sys
from pathlib import Path

# [1차]: Pillow 라이브러리에서 이미지 로더(Image)와 손상 파일 예외(UnidentifiedImageError)를 임포트합니다.
# [2차]: 사진 파일을 열어보는 돋보기와, 깨진 사진이 들어왔을 때 경보를 울리는 감지기를 가져옵니다.
from PIL import Image, UnidentifiedImageError

# [1차]: 표준 출력 스트림에 reconfigure 메서드가 있으면 UTF-8 인코딩으로 재설정합니다.
# [2차]: Windows 파워쉘에서 한글 출력이 외계어로 깨지지 않도록 출력 통로를 UTF-8로 고정합니다.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# [1차]: 통과 기준 상수 — 파일 형식("PNG"), 해상도((1024, 1024)), 허용 색상 모드(("RGB", "RGBA"))를 정의합니다.
# [2차]: 공장 입구 검측기에 "PNG 상자, 가로세로 1024mm, 컬러(RGB/RGBA)만 통과!"라는 합격 기준표를 붙입니다.
REQUIRED_FORMAT = "PNG"
REQUIRED_SIZE = (1024, 1024)
ALLOWED_MODES = ("RGB", "RGBA")


# [1차]: 단일 이미지 파일 경로를 받아 형식·크기·색상 모드를 검사하고 결과 딕셔너리를 반환하는 함수입니다.
# [2차]: 상자 하나를 컨베이어 벨트 위에 올려놓고 레이저로 스캔해 합격/탈락 성적표를 찍어내는 함수입니다.
def inspect_image_file(file_path):
    """이미지 파일을 직접 열어 형식, 크기, 색상 모드를 검사하고 결과를 반환한다."""
    # [1차]: 문자열 또는 Path 인자를 Path 객체로 정규화합니다.
    # [2차]: 어떤 형태로 주소가 들어오든 다루기 쉬운 표준 파일 주소 객체로 바꿉니다.
    path = Path(file_path)
    # [1차]: 대상 경로에 실제 파일이 존재하지 않으면 누락 플래그(missing=True)와 사유를 즉시 반환합니다.
    # [2차]: 상자가 아예 벨트 위에 없으면 "물건 없음(missing_file)" 보고서를 바로 돌려줍니다.
    if not path.is_file():
        return {
            "missing": True,
            "spec_pass": False,
            "reasons": ["missing_file"],
            "format": None,
            "size": None,
            "mode": None,
        }

    # [1차]: try/except 블록으로 이미지를 열고 load()로 픽셀 디코딩까지 검증해 손상 파일을 방어합니다.
    # [2차]: 겉표지만 보지 않고 실제 내용물까지 끝까지 열어보되, 깨진 파일이어도 프로그램이 뻗지 않게 안전망을 칩니다.
    try:
        with Image.open(path) as img:
            img.load()
            fmt = img.format
            size = tuple(img.size)
            mode = img.mode
    except (UnidentifiedImageError, OSError):
        return {
            "missing": False,
            "spec_pass": False,
            "reasons": ["format_mismatch"],
            "format": None,
            "size": None,
            "mode": None,
        }

    # [1차]: 빈 리스트 reasons 에 형식, 크기, 색상 모드 불일치 사유를 순서대로 누적합니다.
    # [2차]: 불합격 사유를 적을 빈 메모지를 꺼내어 어긋난 항목마다 하나씩 도장을 찍습니다.
    reasons = []
    if fmt != REQUIRED_FORMAT:
        reasons.append("format_mismatch")
    if size != REQUIRED_SIZE:
        reasons.append("size_mismatch")
    if mode not in ALLOWED_MODES:
        reasons.append("mode_mismatch")

    # [1차]: 탈락 사유가 0개이면 spec_pass=True 로 설정하고 검사 메타데이터를 딕셔너리로 반환합니다.
    # [2차]: 메모지가 깨끗이 비어 있으면 합격(True), 하나라도 적혀 있으면 탈락(False) 성적표를 반환합니다.
    return {
        "missing": False,
        "spec_pass": len(reasons) == 0,
        "reasons": reasons,
        "format": fmt,
        "size": list(size),
        "mode": mode,
    }


# [1차]: 기준 폴더(root) 아래의 매니페스트를 읽어 전 후보의 규격을 검사하고 reports/spec_check.json 에 저장합니다.
# [2차]: 창고 출고 목록(매니페스트)을 보고 18개 상자를 차례대로 검사한 뒤 최종 성적표를 JSON 파일로 출력합니다.
def run_spec_check(root="."):
    """기준 폴더 아래의 후보 18건 규격을 검사하고 reports/spec_check.json 을 저장한다."""
    root_path = Path(root)
    manifest_path = root_path / "fixtures" / "t01_candidates_manifest.json"
    # [1차]: 매니페스트 자체가 없으면 구조 오류([Fail])를 출력하고 종료 코드 1을 반환합니다.
    # [2차]: 검사할 물건 목록표 자체가 없으면 검사를 시작할 수 없으니 경보(종료코드 1)를 울립니다.
    if not manifest_path.is_file():
        print(f"[Fail] 누락 파일 {manifest_path.as_posix()}")
        return [], 1

    # [1차]: UTF-8로 매니페스트 JSON 배열을 파싱합니다.
    # [2차]: 한글이 깨지지 않게 UTF-8로 물건 목록표를 읽어 리스트로 펼칩니다.
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    # [1차]: 검사 결과 목록과 통과/탈락/누락 카운터를 0으로 초기화합니다.
    # [2차]: 전체 성적표 묶음과 합격·불합격·실종 상자 개수를 셀 계수기를 0으로 맞춥니다.
    results = []
    pass_count = 0
    reject_count = 0
    missing_count = 0

    # [1차]: 매니페스트의 각 레코드를 순회하며 실제 파일 경로를 검사합니다.
    # [2차]: 목록표의 첫 번째 후보부터 마지막 후보까지 한 개씩 컨베이어 벨트에 올립니다.
    for entry in manifest:
        asset_id = entry["asset_id"]
        rel_filename = entry["filename"]
        img_path = root_path / rel_filename
        info = inspect_image_file(img_path)

        # [1차]: JSON 보고서에 저장할 후보별 규격 판정 레코드를 구성합니다.
        # [2차]: 이 후보의 이름표, 합격 여부, 탈락 사유, 실제 크기·모드를 한 장의 카드로 정리합니다.
        record = {
            "asset_id": asset_id,
            "filename": rel_filename,
            "spec_pass": info["spec_pass"],
            "reasons": info["reasons"],
            "format": info["format"],
            "size": info["size"],
            "mode": info["mode"],
        }
        results.append(record)

        # [1차]: 누락 파일은 [Fail]로 출력하고 pass/reject 집계에서 제외하며, 정상 파일은 [Pass]/[Reject]로 집계합니다.
        # [2차]: 아예 없어진 파일은 빨간 경보([Fail])만 띄우고, 정상적으로 검사한 파일만 통과/탈락 개수에 더합니다.
        if info["missing"]:
            missing_count += 1
            print(f"[Fail] 누락 파일 {rel_filename}")
        elif info["spec_pass"]:
            pass_count += 1
            print(f"[Pass] {asset_id}")
        else:
            reject_count += 1
            reason_str = " ".join(info["reasons"])
            print(f"[Reject] {asset_id} {reason_str}")

    # [1차]: reports/ 디렉터리를 자동 생성하고 spec_check.json 을 들여쓰기 2칸 UTF-8로 저장합니다.
    # [2차]: 보고서 폴더가 없으면 만들고, 사람이 읽기 좋은 깔끔한 JSON 성적표를 저장합니다.
    report_path = root_path / "reports" / "spec_check.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    # [1차]: 전체 후보 수, 통과 수, 탈락 수를 요약 출력하고 누락 파일이 있을 때만 종료 코드 1을 반환합니다.
    # [2차]: 최종 성적 요약을 화면에 띄우며, 단순 규격 탈락은 정상 종료(0)하고 파일 실종 때만 에러(1)를 알립니다.
    print(f"후보 {len(manifest)} / 규격 통과 {pass_count} / 규격 탈락 {reject_count}")
    return results, (1 if missing_count > 0 else 0)


# [1차]: CLI 인자(--root)를 정의하고 파싱하는 함수입니다.
# [2차]: 사용자가 "--root 다른폴더"처럼 기준 폴더를 바꿀 수 있게 옵션을 받아줍니다.
def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="후보 PNG 파일의 형식, 크기, 색상 모드를 자동 검사한다")
    parser.add_argument("--root", default=".", help="기준 폴더")
    return parser.parse_args(argv)


# [1차]: 스크립트 진입점으로 인자를 파싱하고 검사 실행 후 오류 코드가 0이 아니면 sys.exit()로 종료합니다.
# [2차]: 프로그램을 시작하면 검사기를 돌리고, 심각한 누락 오류가 있을 때만 에러 코드로 종료합니다.
def main(argv=None):
    args = parse_args(argv)
    _, exit_code = run_spec_check(root=args.root)
    if exit_code != 0:
        sys.exit(exit_code)


# [1차]: 이 파일이 직접 실행될 때만 main()을 호출하고, 모듈로 임포트될 때는 실행하지 않습니다.
# [2차]: 테스트 코드가 함수를 빌려 쓸 때는 자동으로 실행되지 않게 막아주는 파이썬 표준 안전장치입니다.
if __name__ == "__main__":
    main()
