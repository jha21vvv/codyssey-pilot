"""T01 게임 장면 카드 제작·검수·선별 워크플로우 단위 및 통합 테스트"""
import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image

from scripts import check_t01_candidates as checker
from scripts import generate_t01_public_samples as generator
from scripts import review_t01_candidates as reviewer
from scripts import validate_t01_package as validator

ROOT = Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_compute_seed_formula():
    assert generator.compute_seed(4100, 1, 1) == 4111
    assert generator.compute_seed(4100, 4, 1) == 4141
    assert generator.compute_seed(4100, 6, 3) == 4163
    assert generator.compute_seed(5000, 2, 3) == 5023


def test_parse_render_directives():
    sample = (
        "장면 설명 {theme}\n"
        "[render]\n"
        "contrast=1.22\n"
        "# 주석 줄\n"
        "outline_px=4\n"
        "light=top_left\n"
        "grain=paper\n"
        "noise_count=2400\n"
    )
    parsed = generator.parse_render_directives(sample)
    assert parsed == {
        "contrast": "1.22",
        "outline_px": "4",
        "light": "top_left",
        "grain": "paper",
        "noise_count": "2400",
    }
    assert generator.parse_render_directives("렌더 지시 없는 프롬프트") == {}


def test_determinism_same_seed_same_bytes(tmp_path):
    r1 = tmp_path / "run1"
    r2 = tmp_path / "run2"
    prompts_dir = ROOT / "prompts"
    briefs_path = ROOT / "fixtures" / "t01_briefs.json"
    m1 = generator.generate_all(
        seed_base=4100, root=r1,
        prompts_dir=prompts_dir, briefs_path=briefs_path,
    )
    m2 = generator.generate_all(
        seed_base=4100, root=r2,
        prompts_dir=prompts_dir, briefs_path=briefs_path,
    )
    assert len(m1) == 18
    assert len(m2) == 18
    for entry in m1:
        f1 = r1 / entry["filename"]
        f2 = r2 / entry["filename"]
        assert _sha256(f1) == _sha256(f2), f"비결정적 출력: {entry['asset_id']}"


def test_inspect_image_file_edge_cases(tmp_path):
    # 1) 정상 1024x1024 RGB PNG
    ok_png = tmp_path / "ok.png"
    Image.new("RGB", (1024, 1024), (10, 20, 30)).save(ok_png, format="PNG")
    res_ok = checker.inspect_image_file(ok_png)
    assert res_ok["spec_pass"] is True
    assert res_ok["reasons"] == []

    # 2) 크기 불일치
    bad_size = tmp_path / "small.png"
    Image.new("RGB", (768, 1024), (10, 20, 30)).save(bad_size, format="PNG")
    res_size = checker.inspect_image_file(bad_size)
    assert res_size["spec_pass"] is False
    assert res_size["reasons"] == ["size_mismatch"]

    # 3) 색상 모드 불일치 (Grayscale L)
    bad_mode = tmp_path / "gray.png"
    Image.new("L", (1024, 1024), 128).save(bad_mode, format="PNG")
    res_mode = checker.inspect_image_file(bad_mode)
    assert res_mode["spec_pass"] is False
    assert "mode_mismatch" in res_mode["reasons"]

    # 4) 형식 불일치 (JPEG)
    bad_fmt = tmp_path / "photo.jpg"
    Image.new("RGB", (1024, 1024), (10, 20, 30)).save(bad_fmt, format="JPEG")
    res_fmt = checker.inspect_image_file(bad_fmt)
    assert res_fmt["spec_pass"] is False
    assert "format_mismatch" in res_fmt["reasons"]

    # 5) 손상된 파일
    corrupt = tmp_path / "corrupt.png"
    corrupt.write_bytes(b"not-a-valid-png")
    res_corrupt = checker.inspect_image_file(corrupt)
    assert res_corrupt["spec_pass"] is False
    assert res_corrupt["reasons"] == ["format_mismatch"]

    # 6) 누락 파일
    res_missing = checker.inspect_image_file(tmp_path / "missing.png")
    assert res_missing["missing"] is True
    assert res_missing["spec_pass"] is False
    assert res_missing["reasons"] == ["missing_file"]


def test_spec_check_missing_file_structural_error(tmp_path, capsys):
    # 정상 생성 후 후보 1개 삭제 -> [Fail] 누락 파일 출력 및 exit_code=1
    generator.generate_all(
        seed_base=4100,
        root=tmp_path,
        prompts_dir=ROOT / "prompts",
        briefs_path=ROOT / "fixtures" / "t01_briefs.json",
    )
    missing_rel = "fixtures/t01_candidates/scene_06__prompt_v2.png"
    (tmp_path / missing_rel).unlink()
    _, exit_code = checker.run_spec_check(root=tmp_path)
    captured = capsys.readouterr().out
    assert exit_code == 1
    assert f"[Fail] 누락 파일 {missing_rel}" in captured
    assert "후보 18 / 규격 통과 16 / 규격 탈락 1" in captured


def test_review_regenerate_exit_code_and_tie_breaking(tmp_path):
    # 미니 가상 루트 구성: scene_01 동점 후보 2건, scene_02 합격 후보 0건
    cand_dir = tmp_path / "fixtures" / "t01_candidates"
    cand_dir.mkdir(parents=True)
    (tmp_path / "reports").mkdir()
    (tmp_path / "reviews").mkdir()

    aids = (
        "scene_01__prompt_v2",
        "scene_01__prompt_v3",
        "scene_02__prompt_v1",
    )
    for aid in aids:
        Image.new("RGB", (64, 64), (20, 40, 60)).save(
            cand_dir / f"{aid}.png", format="PNG",
        )

    manifest = [
        {
            "asset_id": "scene_01__prompt_v2",
            "scene_id": "scene_01",
            "prompt_version": "v2",
            "filename": "fixtures/t01_candidates/scene_01__prompt_v2.png",
        },
        {
            "asset_id": "scene_01__prompt_v3",
            "scene_id": "scene_01",
            "prompt_version": "v3",
            "filename": "fixtures/t01_candidates/scene_01__prompt_v3.png",
        },
        {
            "asset_id": "scene_02__prompt_v1",
            "scene_id": "scene_02",
            "prompt_version": "v1",
            "filename": "fixtures/t01_candidates/scene_02__prompt_v1.png",
        },
    ]
    spec = [
        {"asset_id": "scene_01__prompt_v2", "spec_pass": True, "reasons": []},
        {"asset_id": "scene_01__prompt_v3", "spec_pass": True, "reasons": []},
        {"asset_id": "scene_02__prompt_v1", "spec_pass": True, "reasons": []},
    ]
    reviews = [
        {
            "asset_id": "scene_01__prompt_v2",
            "required_met": ["돌문", "초승달 문양"],
            "required_total": 2,
            "forbidden_found": [],
            "style_scores": {
                "palette": 2, "lighting": 2, "density": 2, "texture": 1,
            },
            "style_metrics": {"palette": 0.99, "lighting": 30.0},
        },
        {
            "asset_id": "scene_01__prompt_v3",
            "required_met": ["돌문", "초승달 문양"],
            "required_total": 2,
            "forbidden_found": [],
            "style_scores": {
                "palette": 2, "lighting": 2, "density": 2, "texture": 1,
            },
            "style_metrics": {"palette": 0.90, "lighting": 50.0},
        },
        {
            "asset_id": "scene_02__prompt_v1",
            "required_met": ["돛단배", "등대"],
            "required_total": 2,
            "forbidden_found": [],
            "style_scores": {
                "palette": 1, "lighting": 0, "density": 1, "texture": 0,
            },
            "style_metrics": {"palette": 0.70, "lighting": 0.0},
        },
    ]

    m_path = tmp_path / "fixtures" / "t01_candidates_manifest.json"
    s_path = tmp_path / "reports" / "spec_check.json"
    r_path = tmp_path / "reviews" / "review_records.json"
    m_path.write_text(json.dumps(manifest), encoding="utf-8")
    s_path.write_text(json.dumps(spec), encoding="utf-8")
    r_path.write_text(json.dumps(reviews), encoding="utf-8")

    summary, exit_code = reviewer.run_review(root=tmp_path, style_min=6)
    assert exit_code == 1
    assert summary["regenerate_scenes"] == ["scene_02"]
    # 동점(7점)일 때 버전이 높은 v3 가 v2 보다 우선 선정되어야 함
    assert summary["selected_by_scene"]["scene_01"] == "scene_01__prompt_v3"
    dec_map = {c["asset_id"]: c["decision"] for c in summary["candidates"]}
    assert dec_map["scene_01__prompt_v3"] == "select"
    assert dec_map["scene_01__prompt_v2"] == "reject"
    assert dec_map["scene_02__prompt_v1"] == "regenerate"


def test_expected_sample_issue_never_referenced_in_check_or_review():
    check_file = ROOT / "scripts" / "check_t01_candidates.py"
    review_file = ROOT / "scripts" / "review_t01_candidates.py"
    check_src = check_file.read_text(encoding="utf-8")
    review_src = review_file.read_text(encoding="utf-8")
    # 주석 외 실행 코드에서 expected_sample_issue 키 접근 금지 검증
    for src in (check_src, review_src):
        code_lines = [
            ln for ln in src.splitlines()
            if not ln.strip().startswith("#")
            and "매니페스트의 expected_sample_issue" not in ln
        ]
        assert "expected_sample_issue" not in "\n".join(code_lines)


def test_validator_detects_tampered_final_image(tmp_path):
    # 전체 워크스페이스 사본 생성 후 outputs/final 이미지 1개 변조 시 검증 실패 확인
    for sub in ("fixtures", "prompts", "reports", "reviews", "outputs"):
        src = ROOT / sub
        if src.is_dir():
            shutil.copytree(src, tmp_path / sub)
    final_pngs = list((tmp_path / "outputs" / "final").glob("*.png"))
    assert len(final_pngs) == 6
    final_pngs[0].write_bytes(final_pngs[0].read_bytes() + b"tampered")
    passed, failures = validator.validate_package(root=tmp_path, style_min=6)
    assert passed is False
    assert any("바이트 불일치" in msg for msg in failures)
