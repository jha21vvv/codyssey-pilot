"""후보 검수 및 최종 선별 스크립트

규격 검사 결과(reports/spec_check.json)와 검수 기록(reviews/review_records.json)을
합쳐 4대 조건(규격, 필수 요소, 금지 요소, 스타일 합격선)으로 후보를 판정하고,
장면별 최종 1개 이미지를 --final-dir 로 바이트 동일하게 복사한다.
--compute-metrics 옵션을 주면 픽셀 기반 코드 판정 지표(palette, lighting)를
계산하여 review_records.json 의 style_metrics 와 style_scores 에 반영한다.
"""
# [1차]: CLI 파서(argparse), JSON(json), 수학(math), 파일 복사(shutil), 시스템(sys), 경로(Path)를 임포트합니다.
# [2차]: 심사위원장이 쓸 계산기(math), 복사기(shutil), 성적표 리더기(json)를 준비합니다.
import argparse
import json
import math
import shutil
import sys
from pathlib import Path

# [1차]: 픽셀 지표 계산을 위해 Pillow Image 클래스를 임포트합니다.
# [2차]: 사진 속 점(픽셀) 하나하나의 색깔과 밝기를 읽어내는 돋보기를 꺼냅니다.
from PIL import Image

# [1차]: Windows 콘솔 한글 깨짐 방지를 위해 표준 출력을 UTF-8로 설정합니다.
# [2차]: 터미널 출력 통로를 UTF-8로 맞춰 한글 판정 결과가 깔끔히 보이게 합니다.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# [1차]: 팔레트 RGB 유클리드 거리 허용 임계치(105.0)와 동점 처리용 버전 우선순위 사전을 상수로 정의합니다.
# [2차]: "지정 색에서 거리 105 이내면 같은 색조로 인정" 기준과 "v3 > v2 > v1" 버전 서열표입니다.
PALETTE_DIST_THRESHOLD = 105.0
VERSION_ORDER = {"v1": 1, "v2": 2, "v3": 3}


# [1차]: '#RRGGBB' 16진수 문자열을 (R, G, B) 정수 튜플로 변환합니다.
# [2차]: 웹 색상 코드를 빨강·초록·파랑 3개 숫자로 번역합니다.
def hex_to_rgb(code):
    """'#RRGGBB' 문자열을 (R, G, B) 정수 튜플로 변환한다."""
    code = code.lstrip("#")
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


# [1차]: 약 16,384개 균일 표본 픽셀에 대해 브리프 2색과의 최소 RGB 유클리드 거리가 임계치 이내인 비율과 0~2점을 계산합니다.
# [2차]: 사진에서 16,384개 점을 골고루 뽑아 지정 물감 2색과 얼마나 가까운지 비율을 재고 0~2점 성적을 매깁니다.
def compute_palette_metric(img, palette_hex):
    """브리프 팔레트 2색 중 가까운 색과의 RGB 유클리드 거리가 임계치 이내인 픽셀 비율을 계산한다."""
    rgb_img = img.convert("RGB")
    targets = [hex_to_rgb(c) for c in palette_hex]
    pixels = list(rgb_img.getdata())
    step = max(1, len(pixels) // 16384)
    sampled = pixels[::step]
    matched = 0
    for r, g, b in sampled:
        min_dist = min(
            math.sqrt((r - tr) ** 2 + (g - tg) ** 2 + (b - tb) ** 2)
            for tr, tg, tb in targets
        )
        if min_dist <= PALETTE_DIST_THRESHOLD:
            matched += 1
    ratio = matched / max(len(sampled), 1)
    if ratio >= 0.85:
        score = 2
    elif ratio >= 0.65:
        score = 1
    else:
        score = 0
    return round(ratio, 4), score


# [1차]: 흑백 휘도 이미지의 좌상단(1/3×1/3)과 우상단(1/3×1/3) 평균 밝기 차이를 구해 수직 그라데이션 영향을 제거합니다.
# [2차]: 윗줄 왼쪽 칸과 오른쪽 칸의 밝기를 비교해 위→아래 배경 변화는 없애고 순수 좌상단 조명 세기만 잽니다.
def compute_lighting_metric(img):
    """좌상단(1/3x1/3)과 우상단(1/3x1/3) 평균 휘도 차이로 수직 그라데이션 영향을 제거한 좌상단 조명 강도를 계산한다."""
    gray = img.convert("L")
    w, h = gray.size
    tl_crop = gray.crop((0, 0, w // 3, h // 3))
    tr_crop = gray.crop((2 * w // 3, 0, w, h // 3))

    tl_pixels = list(tl_crop.getdata())[::16]
    tr_pixels = list(tr_crop.getdata())[::16]
    tl_mean = sum(tl_pixels) / max(len(tl_pixels), 1)
    tr_mean = sum(tr_pixels) / max(len(tr_pixels), 1)
    diff = tl_mean - tr_mean

    if diff >= 25.0:
        score = 2
    elif diff >= 10.0:
        score = 1
    else:
        score = 0
    return round(diff, 2), score


# [1차]: 매니페스트의 18개 후보 PNG 를 순회하며 코드 판정 지표(palette, lighting)와 점수를 일괄 계산합니다.
# [2차]: 18장 사진 전부를 색감·조명 측정기에 통과시켜 정량 성적표 딕셔너리를 만듭니다.
def compute_code_style_metrics(root="."):
    """후보 18건 전체에 대해 palette, lighting 픽셀 지표를 계산해 dict 로 반환한다."""
    root_path = Path(root)
    briefs = json.loads((root_path / "fixtures" / "t01_briefs.json").read_text(encoding="utf-8"))
    manifest = json.loads((root_path / "fixtures" / "t01_candidates_manifest.json").read_text(encoding="utf-8"))
    palette_by_scene = {b["scene_id"]: b["purpose"]["palette"] for b in briefs}

    computed = {}
    for entry in manifest:
        asset_id = entry["asset_id"]
        scene_id = entry["scene_id"]
        img_path = root_path / entry["filename"]
        with Image.open(img_path) as img:
            pal_ratio, pal_score = compute_palette_metric(img, palette_by_scene[scene_id])
            light_diff, light_score = compute_lighting_metric(img)
        computed[asset_id] = {
            "style_metrics": {
                "palette": pal_ratio,
                "lighting": light_diff,
            },
            "code_scores": {
                "palette": pal_score,
                "lighting": light_score,
            },
        }
    return computed


# [1차]: 계산된 코드 판정 지표와 점수를 기존 reviews/review_records.json 에 병합해 저장합니다.
# [2차]: 기계가 잰 최신 점수를 사람 심사 기록부에 자동으로 덮어써 동기화합니다.
def sync_metrics_into_records(root="."):
    """계산한 코드 판정 지표와 점수를 reviews/review_records.json 에 반영한다."""
    root_path = Path(root)
    records_path = root_path / "reviews" / "review_records.json"
    records = json.loads(records_path.read_text(encoding="utf-8"))
    computed = compute_code_style_metrics(root=root)

    for rec in records:
        aid = rec["asset_id"]
        if aid in computed:
            rec["style_metrics"] = computed[aid]["style_metrics"]
            rec["style_scores"]["palette"] = computed[aid]["code_scores"]["palette"]
            rec["style_scores"]["lighting"] = computed[aid]["code_scores"]["lighting"]

    records_path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return records


# [1차]: 프롬프트 버전 문자열("v1"~"v3")을 숫자 순위(1~3)로 변환합니다.
# [2차]: 동점 비교를 위해 버전 이름표를 숫자 서열로 바꿉니다.
def _version_rank(prompt_version):
    return VERSION_ORDER.get(prompt_version, 0)


# [1차]: 후보의 4대 조건 통과 여부와 판정(select/reject/regenerate)을 바탕으로 한국어 근거 한 문장을 조합합니다.
# [2차]: "왜 뽑혔는지 / 왜 떨어졌는지"를 심사 결과표에 적을 깔끔한 한 줄 요약 문장으로 만들어줍니다.
def build_rationale(spec_pass, spec_reasons, req_ok, req_met_cnt, req_total,
                    forb_ok, forbidden_found, style_ok, style_score, style_min, decision):
    """후보별 판정 근거 한 문장을 생성한다."""
    if decision == "select":
        return (
            f"규격 통과, 필수 요소 {req_met_cnt}/{req_total}, 금지 요소 0건, "
            f"스타일 {style_score}점(합격선 {style_min}점 이상)으로 장면 최고 후보 선정."
        )
    failures = []
    if not spec_pass:
        failures.append(f"규격 불일치({', '.join(spec_reasons)})")
    if not req_ok:
        failures.append(f"필수 요소 누락({req_met_cnt}/{req_total})")
    if not forb_ok:
        failures.append(f"금지 요소 발견({', '.join(forbidden_found)})")
    if not style_ok:
        failures.append(f"스타일 합계 미달({style_score}<{style_min})")
    if failures:
        prefix = "재생성 대상" if decision == "regenerate" else "탈락"
        return f"{prefix}: " + "; ".join(failures) + "."
    return (
        f"4대 조건은 충족했으나(스타일 {style_score}점) 동일 장면 내 더 높은 우선순위 후보가 선정되어 탈락."
    )


# [1차]: 규격 검사 결과와 검수 기록을 통합 평가해 장면별 최종 1개를 복사하고 요약 JSON 및 종료 코드를 반환합니다.
# [2차]: 모든 심사표를 합쳐 장면별 1등 6장을 최종 폴더로 복사하고, 합격자가 없는 장면이 있으면 경보(종료코드 1)를 울립니다.
def run_review(root=".", style_min=6, output_path=None, final_dir=None, compute_metrics=False):
    """후보 18건을 검수·선별하고 요약 JSON과 최종 이미지를 저장한다."""
    root_path = Path(root)
    if compute_metrics:
        sync_metrics_into_records(root=root)

    manifest = json.loads((root_path / "fixtures" / "t01_candidates_manifest.json").read_text(encoding="utf-8"))
    spec_list = json.loads((root_path / "reports" / "spec_check.json").read_text(encoding="utf-8"))
    review_list = json.loads((root_path / "reviews" / "review_records.json").read_text(encoding="utf-8"))

    spec_by_id = {item["asset_id"]: item for item in spec_list}
    review_by_id = {item["asset_id"]: item for item in review_list}

    evaluated = []
    by_scene = {}

    # [1차]: 각 후보의 규격·필수·금지·스타일 4대 조건 통과 여부를 계산하고 장면별로 그룹화합니다.
    # [2차]: 18개 후보 각각에 대해 4개 합격 관문을 통과했는지 채점한 뒤, 6개 장면 조별로 나눕니다.
    for entry in manifest:
        aid = entry["asset_id"]
        sid = entry["scene_id"]
        ver = entry["prompt_version"]
        spec = spec_by_id[aid]
        rev = review_by_id[aid]

        spec_pass = bool(spec["spec_pass"])
        spec_reasons = list(spec.get("reasons", []))
        req_met = list(rev["required_met"])
        req_total = int(rev["required_total"])
        req_ok = len(req_met) == req_total
        forbidden_found = list(rev["forbidden_found"])
        forb_ok = len(forbidden_found) == 0

        scores = rev["style_scores"]
        style_score = int(scores["palette"]) + int(scores["lighting"]) + int(scores["density"]) + int(scores["texture"])
        style_ok = style_score >= int(style_min)
        eligible = spec_pass and req_ok and forb_ok and style_ok

        item = {
            "asset_id": aid,
            "scene_id": sid,
            "prompt_version": ver,
            "filename": entry["filename"],
            "spec_pass": spec_pass,
            "spec_reasons": spec_reasons,
            "required_met_count": len(req_met),
            "required_total": req_total,
            "required_pass": req_ok,
            "forbidden_found": forbidden_found,
            "forbidden_pass": forb_ok,
            "style_scores": scores,
            "style_metrics": rev.get("style_metrics", {}),
            "style_score": style_score,
            "style_pass": style_ok,
            "eligible": eligible,
        }
        evaluated.append(item)
        by_scene.setdefault(sid, []).append(item)

    selected_by_scene = {}
    regenerate_scenes = set()

    # [1차]: 장면별 합격 후보를 4단계 결정론적 타이 브레이커로 정렬해 1위를 선정하고, 합격자가 없으면 재생성 대상에 추가합니다.
    # [2차]: 각 조에서 합격자만 추려 총점→버전→팔레트→이름순으로 1등을 뽑고, 전원 탈락한 조는 재생성 명단에 올립니다.
    for sid, items in sorted(by_scene.items()):
        passing = [it for it in items if it["eligible"]]
        if not passing:
            regenerate_scenes.add(sid)
            continue
        passing.sort(
            key=lambda it: (
                -it["style_score"],
                -_version_rank(it["prompt_version"]),
                -float(it["style_metrics"].get("palette", 0.0)),
                it["asset_id"],
            )
        )
        selected_by_scene[sid] = passing[0]["asset_id"]

    # [1차]: 최종 출력 폴더를 준비하고 이전 실행의 잔여 PNG 를 정리한 뒤 새로 선정된 이미지를 복사합니다.
    # [2차]: 시상대 폴더를 깨끗이 비워 옛날 수상작이 섞이지 않게 한 뒤 새 최종 6장을 바이트 그대로 복사합니다.
    final_out_dir = Path(final_dir) if final_dir is not None else (root_path / "outputs" / "final")
    final_out_dir.mkdir(parents=True, exist_ok=True)
    for stale in final_out_dir.glob("*.png"):
        stale.unlink()

    summary_candidates = []
    spec_fail_cnt = 0
    forb_fail_cnt = 0
    req_fail_cnt = 0
    style_fail_cnt = 0

    for item in evaluated:
        aid = item["asset_id"]
        sid = item["scene_id"]
        if not item["spec_pass"]:
            spec_fail_cnt += 1
        if not item["forbidden_pass"]:
            forb_fail_cnt += 1
        if not item["required_pass"]:
            req_fail_cnt += 1
        if not item["style_pass"]:
            style_fail_cnt += 1

        if sid in regenerate_scenes:
            decision = "regenerate"
        elif selected_by_scene.get(sid) == aid:
            decision = "select"
            src = root_path / item["filename"]
            dst = final_out_dir / f"{aid}.png"
            shutil.copyfile(src, dst)
        else:
            decision = "reject"

        rationale = build_rationale(
            item["spec_pass"],
            item["spec_reasons"],
            item["required_pass"],
            item["required_met_count"],
            item["required_total"],
            item["forbidden_pass"],
            item["forbidden_found"],
            item["style_pass"],
            item["style_score"],
            style_min,
            decision,
        )

        summary_candidates.append(
            {
                "asset_id": aid,
                "scene_id": sid,
                "prompt_version": item["prompt_version"],
                "spec_pass": item["spec_pass"],
                "required_pass": item["required_pass"],
                "forbidden_pass": item["forbidden_pass"],
                "style_pass": item["style_pass"],
                "style_score": item["style_score"],
                "decision": decision,
                "rationale": rationale,
            }
        )

        spec_lbl = "pass" if item["spec_pass"] else "fail"
        forb_lbl = "none" if item["forbidden_pass"] else ",".join(item["forbidden_found"])
        print(
            f"asset_id: {aid} spec_check: {spec_lbl} "
            f"required_elements: {item['required_met_count']}/{item['required_total']} "
            f"forbidden_elements: {forb_lbl} style_score: {item['style_score']}/8 "
            f"decision: {decision}"
        )

    summary = {
        "style_min": int(style_min),
        "selected_count": len(selected_by_scene),
        "regenerate_scenes": sorted(regenerate_scenes),
        "selected_by_scene": selected_by_scene,
        "candidates": summary_candidates,
    }

    summary_out = Path(output_path) if output_path is not None else (root_path / "reports" / "review_summary.json")
    summary_out.parent.mkdir(parents=True, exist_ok=True)
    summary_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"후보 {len(evaluated)} / 규격 탈락 {spec_fail_cnt} / 금지 요소 탈락 {forb_fail_cnt} / "
        f"필수 요소 누락 {req_fail_cnt} / 스타일 합계 미달 {style_fail_cnt} / 최종 {len(selected_by_scene)}"
    )

    exit_code = 1 if regenerate_scenes else 0
    return summary, exit_code


# [1차]: CLI 옵션(--root, --style-min, --output, --final-dir, --compute-metrics)을 정의하고 파싱합니다.
# [2차]: 합격선을 6에서 7로 바꾸거나 다른 폴더에 저장할 수 있게 터미널 옵션을 받아줍니다.
def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="후보 18건을 검수·선별하고 최종 6개를 복사한다")
    parser.add_argument("--root", default=".", help="기준 폴더")
    parser.add_argument("--style-min", type=int, default=6, help="스타일 합계 합격선")
    parser.add_argument("--output", default=None, help="요약 JSON 저장 경로 (기본: <root>/reports/review_summary.json)")
    parser.add_argument("--final-dir", default=None, help="최종 이미지 저장 폴더 (기본: <root>/outputs/final)")
    parser.add_argument("--compute-metrics", action="store_true", help="픽셀 지표 계산 결과를 review_records.json 에 반영")
    return parser.parse_args(argv)


# [1차]: 스크립트 진입점으로 검수·선별을 실행하고 재생성 대상이 있으면 종료 코드 1로 종료합니다.
# [2차]: 심사를 실행한 뒤 빈 자리가 생긴 장면이 있으면 에러 코드(1)를 울려 재생성을 요청합니다.
def main(argv=None):
    args = parse_args(argv)
    _, exit_code = run_review(
        root=args.root,
        style_min=args.style_min,
        output_path=args.output,
        final_dir=args.final_dir,
        compute_metrics=args.compute_metrics,
    )
    if exit_code != 0:
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
