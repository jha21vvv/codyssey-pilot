"""Matplotlib 기반 고해상도 아키텍처 및 데이터 분석 다이어그램 생성기

diagrams/ 폴더에 5종의 고해상도 PNG 다이어그램을 생성한다.
- 01_pipeline_architecture.png: 전체 4단계 제작·검수·선별·검증 파이프라인
- 02_seed_determinism_flow.png: 고정 seed 및 난수 호출 순서 재현 원리
- 03_style_scores_by_version.png: 장면별 v1/v2/v3 스타일 점수 비교 & 합격선(6/7)
- 04_code_vs_human_metrics.png: 픽셀 기반 코드 지표(팔레트 비율, 좌우상단 휘도차)
- 05_service_vs_procedural_comparison.png: 실제 서비스(v1~v3, v1_r2) vs 모의 후보 비교
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parent.parent
DIAG_DIR = ROOT / "diagrams"
DIAG_DIR.mkdir(parents=True, exist_ok=True)


def draw_box(ax, x, y, w, h, title, body, facecolor, edgecolor="#1B2A4A", title_color="#1B2A4A"):
    box = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=1.8,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center",
            fontsize=11, fontweight="bold", color=title_color)
    ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
            fontsize=9, color="#222222", linespacing=1.35)


def make_01_pipeline():
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=180)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(6.5, 5.75, "T01 게임 장면 카드 AI 자산 제작 · 검수 · 선별 · 검증 아키텍처",
            ha="center", va="center", fontsize=15, fontweight="bold", color="#1B2A4A")

    # 상단 입력 박스
    draw_box(ax, 0.4, 3.8, 2.5, 1.3, "입력 1: 장면 브리프",
             "fixtures/t01_briefs.json\n6장면 · 팔레트 · 필수2 · 금지2", "#EBF3FA", "#2B5B84")
    draw_box(ax, 0.4, 2.0, 2.5, 1.3, "입력 2: 프롬프트 템플릿",
             "prompts/v1.txt ~ v3.txt\n브리프 변수 + [render] 지시", "#EBF3FA", "#2B5B84")

    # 4단계 파이프라인
    draw_box(ax, 3.5, 2.9, 2.1, 1.6, "1단계: 후보 생성",
             "generate_t01_public_samples.py\n고정 seed 18장 PNG\n+ 매니페스트 + 오류샘플 3건", "#FFF4E5", "#D97706")
    draw_box(ax, 6.1, 2.9, 2.0, 1.6, "2단계: 규격 검사",
             "check_t01_candidates.py\nPNG / 1024x1024 / RGB\n-> spec_check.json", "#E8F8F0", "#059669")
    draw_box(ax, 8.6, 2.9, 2.0, 1.6, "3단계: 검수 · 선별",
             "review_t01_candidates.py\n4대 조건 + 동점 규칙\n-> outputs/final/ (6장)", "#F3E8FF", "#7C3AED")
    draw_box(ax, 11.0, 2.9, 1.7, 1.6, "4단계: 검증",
             "validate_t01_package.py\n바이트동일 · 평균>=7\n보고서 5절 체크", "#FEE2E2", "#DC2626")

    # 하단 보조 기록 / 실제 서비스 트랙
    draw_box(ax, 3.5, 0.6, 4.6, 1.4, "실제 이미지 생성 서비스 트랙 (요구사항 6)",
             "scene_01 v1/v2/v3 + v1_r2 (JPEG 1024x1024)\nfixtures/service_candidates_manifest.json & service_review_records.json", "#F1F5F9", "#475569")
    draw_box(ax, 8.6, 0.6, 4.1, 1.4, "하이브리드 검수 기록 & 품질 보고서",
             "reviews/review_records.json (코드 지표 + 사람 점수)\nreports/review_summary.json & QUALITY_REPORT.md", "#FEF9C3", "#A16207")

    arrow_kw = dict(arrowstyle="->,head_width=0.35,head_length=0.4", lw=2.0, color="#334155")
    ax.annotate("", xy=(3.5, 3.9), xytext=(2.9, 4.3), arrowprops=arrow_kw)
    ax.annotate("", xy=(3.5, 3.4), xytext=(2.9, 2.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(6.1, 3.7), xytext=(5.6, 3.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(8.6, 3.7), xytext=(8.1, 3.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(11.0, 3.7), xytext=(10.6, 3.7), arrowprops=arrow_kw)
    ax.annotate("", xy=(9.6, 2.9), xytext=(9.6, 2.0), arrowprops=dict(arrowstyle="<->,head_width=0.3", lw=1.6, color="#A16207"))
    ax.annotate("", xy=(11.8, 2.9), xytext=(11.8, 2.0), arrowprops=dict(arrowstyle="->,head_width=0.3", lw=1.6, color="#A16207"))
    ax.annotate("", xy=(3.5, 1.3), xytext=(2.9, 2.2), arrowprops=dict(arrowstyle="->,head_width=0.3", lw=1.5, ls="--", color="#475569"))

    plt.tight_layout()
    plt.savefig(DIAG_DIR / "01_pipeline_architecture.png", dpi=180)
    plt.close()


def make_02_seed_determinism():
    fig, ax = plt.subplots(figsize=(12.5, 5.4), dpi=180)
    ax.set_xlim(0, 12.5)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    ax.text(6.25, 5.0, "고정 Seed 재현 생성 원리 (seed = seed_base + i × 10 + j) & 공개 오류 샘플 3건",
            ha="center", va="center", fontsize=14, fontweight="bold", color="#1B2A4A")

    draw_box(ax, 0.3, 2.6, 2.2, 1.6, "Seed 계산식",
             "seed_base = 4100\n장면 i (1~6), 버전 j (1~3)\n예: scene_04 v1 -> 4141", "#DBEAFE", "#1D4ED8")
    draw_box(ax, 2.9, 2.6, 2.1, 1.6, "난수 1: 중심 도형",
             "rng.randint(-40, 40)\ndx, dy 이동 후\n팔레트 2번째 색 채움", "#FEF3C7", "#B45309")
    draw_box(ax, 5.4, 2.6, 2.1, 1.6, "난수 2: 아이콘 배치",
             "place_icons() 최대 200회\n중심 도형·아이콘 간\n16px 비겹침 보장", "#D1FAE5", "#047857")
    draw_box(ax, 7.9, 2.6, 2.1, 1.6, "난수 3: 질감 노이즈",
             "dots: 600개 원형 점\npaper: noise_count×4\n미세 명암 흔들기", "#EDE9FE", "#6D28D9")
    draw_box(ax, 10.3, 2.6, 1.9, 1.6, "후처리 ([render])",
             "apply_contrast()\napply_light(top_left)\n-> 1024x1024 RGB", "#FCE7F3", "#BE185D")

    arrow_kw = dict(arrowstyle="->,head_width=0.3", lw=2.0, color="#334155")
    for x0, x1 in [(2.5, 2.9), (5.0, 5.4), (7.5, 7.9), (10.0, 10.3)]:
        ax.annotate("", xy=(x1, 3.4), xytext=(x0, 3.4), arrowprops=arrow_kw)

    # 하단 공개 오류 샘플 3건
    draw_box(ax, 0.5, 0.45, 3.6, 1.4, "오류 샘플 1: scene_02__prompt_v1",
             "해상도를 768×1024로 생성\n-> check_t01_candidates.py 에서 size_mismatch 검출", "#FEE2E2", "#B91C1C")
    draw_box(ax, 4.45, 0.45, 3.6, 1.4, "오류 샘플 2: scene_04__prompt_v1",
             "하단에 SAMPLE 워터마크 삽입\n-> 검수에서 금지 요소(워터마크) 탈락 검출", "#FEE2E2", "#B91C1C")
    draw_box(ax, 8.4, 0.45, 3.6, 1.4, "오류 샘플 3: scene_05__prompt_v2",
             "필수 요소 중 '책장' 아이콘 제외\n-> 검수에서 필수 요소 누락(1/2) 검출", "#FEE2E2", "#B91C1C")

    plt.tight_layout()
    plt.savefig(DIAG_DIR / "02_seed_determinism_flow.png", dpi=180)
    plt.close()


def make_03_style_scores():
    summary = json.loads((ROOT / "reports" / "review_summary.json").read_text(encoding="utf-8"))
    scenes = [f"scene_0{i}" for i in range(1, 7)]
    scores = {ver: [] for ver in ("v1", "v2", "v3")}
    by_id = {c["asset_id"]: c["style_score"] for c in summary["candidates"]}
    for s in scenes:
        for ver in ("v1", "v2", "v3"):
            scores[ver].append(by_id[f"{s}__prompt_{ver}"])

    x = list(range(len(scenes)))
    w = 0.25
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=180)
    b1 = ax.bar([i - w for i in x], scores["v1"], width=w, label="v1 (기준선)", color="#94A3B8")
    b2 = ax.bar(x, scores["v2"], width=w, label="v2 (대비 + 외곽선)", color="#3B82F6")
    b3 = ax.bar([i + w for i in x], scores["v3"], width=w, label="v3 (조명 + 종이질감)", color="#10B981")

    ax.axhline(6.0, color="#F59E0B", linestyle="--", linewidth=1.8, label="기본 합격선 (--style-min 6)")
    ax.axhline(7.0, color="#EF4444", linestyle=":", linewidth=2.0, label="강화 합격선 (--style-min 7) / 최종 평균 기준")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.12, f"{int(h)}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(scenes, fontsize=10)
    ax.set_ylim(0, 9.2)
    ax.set_ylabel("스타일 총점 (0 ~ 8점)", fontsize=11)
    ax.set_title("장면별 · 프롬프트 버전별 스타일 점수 분포 및 합격선(6점 / 7점) 비교", fontsize=13, fontweight="bold", color="#1B2A4A")
    ax.legend(loc="upper left", ncol=2, fontsize=9)
    ax.grid(axis="y", alpha=0.25)

    plt.tight_layout()
    plt.savefig(DIAG_DIR / "03_style_scores_by_version.png", dpi=180)
    plt.close()


def make_04_code_metrics():
    records = json.loads((ROOT / "reviews" / "review_records.json").read_text(encoding="utf-8"))
    labels = [r["asset_id"].replace("__prompt_", "\n") for r in records]
    pal_vals = [r["style_metrics"]["palette"] for r in records]
    lgt_vals = [r["style_metrics"]["lighting"] for r in records]
    colors = ["#94A3B8" if "v1" in r["asset_id"] else ("#3B82F6" if "v2" in r["asset_id"] else "#10B981") for r in records]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.6), dpi=180)
    idx = list(range(len(records)))

    ax1.bar(idx, pal_vals, color=colors)
    ax1.axhline(0.85, color="#059669", linestyle="--", linewidth=1.6, label="2점 기준 (0.85)")
    ax1.axhline(0.65, color="#F59E0B", linestyle=":", linewidth=1.6, label="1점 기준 (0.65)")
    ax1.set_xticks(idx)
    ax1.set_xticklabels(labels, fontsize=7.5, rotation=45, ha="right")
    ax1.set_ylim(0.5, 1.08)
    ax1.set_ylabel("브리프 2색 근접 픽셀 비율")
    ax1.set_title("코드 판정 지표 1: 팔레트 일치 비율 (palette)", fontsize=11, fontweight="bold")
    ax1.legend(loc="lower right", fontsize=8.5)
    ax1.grid(axis="y", alpha=0.25)

    ax2.bar(idx, lgt_vals, color=colors)
    ax2.axhline(25.0, color="#059669", linestyle="--", linewidth=1.6, label="2점 기준 (+25.0)")
    ax2.axhline(10.0, color="#F59E0B", linestyle=":", linewidth=1.6, label="1점 기준 (+10.0)")
    ax2.axhline(0.0, color="#64748B", linewidth=0.8)
    ax2.set_xticks(idx)
    ax2.set_xticklabels(labels, fontsize=7.5, rotation=45, ha="right")
    ax2.set_ylabel("좌상단 - 우상단 평균 휘도차")
    ax2.set_title("코드 판정 지표 2: 좌상단 조명 휘도차 (lighting)", fontsize=11, fontweight="bold")
    ax2.legend(loc="upper left", fontsize=8.5)
    ax2.grid(axis="y", alpha=0.25)

    fig.suptitle("후보 18건 픽셀 기반 정량 지표 분포 (회색=v1, 파랑=v2, 초록=v3)", fontsize=13, fontweight="bold", color="#1B2A4A")
    plt.tight_layout()
    plt.savefig(DIAG_DIR / "04_code_vs_human_metrics.png", dpi=180)
    plt.close()


def make_05_service_comparison():
    svc = json.loads((ROOT / "reviews" / "service_review_records.json").read_text(encoding="utf-8"))
    proc = [r for r in json.loads((ROOT / "reviews" / "review_records.json").read_text(encoding="utf-8")) if r["asset_id"].startswith("scene_01")]

    names = [
        "모의 v1", "모의 v2", "모의 v3",
        "서비스 v1\n(실패)", "서비스 v2", "서비스 v3", "서비스 v1_r2\n(수정·재생성)"
    ]
    all_items = proc + svc
    pal = [it["style_scores"]["palette"] for it in all_items]
    lgt = [it["style_scores"]["lighting"] for it in all_items]
    den = [it["style_scores"]["density"] for it in all_items]
    tex = [it["style_scores"]["texture"] for it in all_items]

    x = list(range(len(names)))
    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=180)
    ax.bar(x, pal, label="팔레트 (palette)", color="#1D4ED8")
    ax.bar(x, lgt, bottom=pal, label="조명 (lighting)", color="#F59E0B")
    b2 = [a + b for a, b in zip(pal, lgt)]
    ax.bar(x, den, bottom=b2, label="구도 밀도 (density)", color="#10B981")
    b3 = [a + b for a, b in zip(b2, den)]
    ax.bar(x, tex, bottom=b3, label="재질 (texture)", color="#8B5CF6")

    totals = [a + b for a, b in zip(b3, tex)]
    for i, tot in enumerate(totals):
        ax.text(i, tot + 0.15, f"{tot}/8", ha="center", va="bottom", fontsize=10, fontweight="bold")

    ax.axhline(6.0, color="#DC2626", linestyle="--", linewidth=1.8, label="스타일 합격선 (6점)")
    ax.axvline(2.5, color="#475569", linestyle="-.", linewidth=1.2)
    ax.text(1.0, 8.6, "공개 생성 규칙 (PNG)", ha="center", fontsize=10, fontweight="bold", color="#334155")
    ax.text(4.5, 8.6, "실제 이미지 생성 서비스 (JPEG)", ha="center", fontsize=10, fontweight="bold", color="#334155")

    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=9.5)
    ax.set_ylim(0, 9.3)
    ax.set_ylabel("누적 스타일 점수 (0 ~ 8점)")
    ax.set_title("scene_01 모의 후보 vs 실제 이미지 생성 서비스 후보 항목별 점수 비교", fontsize=13, fontweight="bold", color="#1B2A4A")
    ax.legend(loc="lower right", ncol=3, fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)

    plt.tight_layout()
    plt.savefig(DIAG_DIR / "05_service_vs_procedural_comparison.png", dpi=180)
    plt.close()


def main():
    make_01_pipeline()
    make_02_seed_determinism()
    make_03_style_scores()
    make_04_code_metrics()
    make_05_service_comparison()
    generated = sorted(p.name for p in DIAG_DIR.glob("*.png"))
    print(f"Matplotlib 다이어그램 {len(generated)}종 생성 완료: {', '.join(generated)}")


if __name__ == "__main__":
    main()
