"""후보 생성기 (공개 생성 규칙의 그리기 절차)

장면 브리프(fixtures/t01_briefs.json)와 프롬프트 템플릿(prompts/v1.txt~v3.txt)의
[render] 지시를 읽어, 고정 seed 식(seed_base + i * 10 + j)으로 18개의 결정론적
후보 PNG와 자산 매니페스트(fixtures/t01_candidates_manifest.json)를 생성한다.
"""
# [1차]: CLI 파서(argparse), JSON 입출력(json), 난수 생성기(random), 시스템(sys), 경로 객체(Path)를 임포트합니다.
# [2차]: 옵션 안내원, 설계도 리더기, 개인 주사위 통, 인코딩 수리기, 파일 주소록을 작업대에 준비합니다.
import argparse
import inspect
import json
import random
import sys
from pathlib import Path

# [1차]: Pillow 의 핵심 모듈(이미지 생성, 도형 그리기, 대비 보정, 필터, 글꼴)을 임포트합니다.
# [2차]: 디지털 도화지, 붓, 명암 조절 다이얼, 블러 필터, 스탬프 글꼴 도구를 꺼냅니다.
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# [1차]: Windows 콘솔에서 UTF-8 한글 출력이 깨지지 않도록 stdout 인코딩을 재설정합니다.
# [2차]: 터미널 출력 통로를 UTF-8로 고정해 한글 완료 메시지가 깨지지 않게 방어합니다.
_reconfigure = getattr(sys.stdout, "reconfigure", None)
if callable(_reconfigure):
    _reconfigure(encoding="utf-8")

# [1차]: 기본 캔버스 크기(1024x1024), 고정 생성 시각 문자열, 프롬프트 버전 3종을 상수로 정의합니다.
# [2차]: 표준 도화지 규격, 기록용 타임스탬프, 그리고 v1·v2·v3 버전 이름표를 정해둡니다.
SIZE = (1024, 1024)
GENERATED_AT = "2026-12-03T11:30:00+09:00"
PROMPT_VERSIONS = ("v1", "v2", "v3")

# [1차]: 렌더 지시가 생략되었을 때 사용하는 무효과 기본값 딕셔너리입니다.
# [2차]: 아무 옵션도 안 적었을 때 대비·외곽선·조명·질감을 기본 상태로 유지하는 안전 기본값표입니다.
NO_EFFECT = {
    "contrast": 1.0,
    "outline_px": 0,
    "light": "none",
    "grain": "dots",
}

# [1차]: 허용되는 중심 도형 6종과 필수 요소 아이콘 3종 튜플입니다.
# [2차]: 도화지에 찍을 수 있는 공식 중심 도장 6개와 필수 요소 도장 3개 목록입니다.
CENTER_SHAPES = ("circle", "square", "triangle", "diamond", "hexagon", "arch")
ICON_KINDS = ("square", "circle", "triangle")

# [1차]: 검수 파이프라인 동작 확인용 공개 오류 샘플 3건의 asset_id 와 설명 매핑입니다.
# [2차]: 검사기가 불량품을 진짜로 잡아내는지 테스트하려고 일부러 심는 3종 불량 샘플 기록표입니다.
PUBLIC_ERROR_SAMPLES = {
    "scene_02__prompt_v1": "size: 768x1024 해상도로 생성한 규격 불일치 오류 샘플",
    "scene_04__prompt_v1": "forbidden: SAMPLE 워터마크를 그린 금지 요소 오류 샘플",
    "scene_05__prompt_v2": "required: 필수 요소인 책장 아이콘을 제외한 누락 오류 샘플",
}


# [1차]: '#RRGGBB' 16진수 색 문자열을 (R, G, B) 정수 튜플로 변환합니다.
# [2차]: '#1B2A4A' 같은 웹 색상 코드를 컴퓨터가 이해하는 물감 배합 숫자 (27, 42, 74)로 바꿉니다.
def hex_to_rgb(code):
    """'#RRGGBB' 를 (R, G, B) 로 바꾼다."""
    code = code.lstrip("#")
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


# [1차]: ITU-R BT.601 휘도 공식으로 배경 밝기를 계산해 밝으면 어두운 색, 어두우면 밝은 색을 반환합니다.
# [2차]: 어두운 밤하늘 위에는 밝은 흰색 아이콘을, 밝은 배경 위에는 짙은 먹색 아이콘을 골라 잘 보이게 합니다.
def _contrast_color(rgb):
    """배경 밝기에 따라 잘 보이는 아이콘 색(밝은 색 또는 어두운 색)을 고른다."""
    r, g, b = rgb
    return (24, 24, 24) if (0.299 * r + 0.587 * g + 0.114 * b) >= 128 else (240, 240, 240)


# [1차]: y 좌표에 따라 t=0~0.35 비율로 팔레트 1번 색과 2번 색을 선형 보간해 가로선으로 배경을 채웁니다.
# [2차]: 도화지 맨 위부터 맨 아래까지 한 줄씩 내려가며 두 물감을 서서히 섞어 부드러운 배경 그라데이션을 칠합니다.
def draw_background(img, palette):
    """첫째 팔레트 색에서 둘째 팔레트 색으로 위에서 아래로 섞어 배경을 채운다."""
    top, bottom = palette[0], palette[1]
    w, h = img.size
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = 0.35 * y / max(h - 1, 1)
        color = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        draw.line([(0, y), (w, y)], fill=color)


# [1차]: 지정된 중심 좌표(center)와 반지름(radius)을 기준으로 6종 도형 중 하나를 그립니다.
# [2차]: 장면의 대표 상징(아치, 삼각형, 다이아몬드 등)을 도화지 한가운데 큼지막하게 찍습니다.
def draw_center_shape(draw, shape, color, center, radius):
    """중심 도형을 그린다. shape 는 CENTER_SHAPES 가운데 하나이다."""
    cx, cy = center
    r = radius
    if shape == "circle":
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    elif shape == "square":
        draw.rectangle([cx - r, cy - r, cx + r, cy + r], fill=color)
    elif shape == "triangle":
        draw.polygon([(cx, cy - r), (cx + r, cy + r), (cx - r, cy + r)], fill=color)
    elif shape == "diamond":
        draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=color)
    elif shape == "hexagon":
        k = r // 2
        draw.polygon(
            [(cx - k, cy - r), (cx + k, cy - r), (cx + r, cy),
             (cx + k, cy + r), (cx - k, cy + r), (cx - r, cy)],
            fill=color,
        )
    elif shape == "arch":
        draw.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=color)
        draw.rectangle([cx - r, cy, cx + r, cy + r], fill=color)
    else:
        raise ValueError("알 수 없는 중심 도형: %s (가능한 값: %s)" % (shape, ", ".join(CENTER_SHAPES)))


# [1차]: 필수 요소 아이콘을 사각형 경계(box) 안에 채워 그리고 outline_px > 0 이면 대비 외곽선을 추가합니다.
# [2차]: 필수 요소 도장(네모/동그라미/세모)을 찍고, v2·v3에서는 테두리 펜으로 외곽선을 굵게 둘러 강조합니다.
def draw_icon(draw, kind, box, color, outline_px=0, outline_color=None):
    """필수 요소 아이콘 하나를 box(x0, y0, x1, y1) 안에 그린다. kind 는 ICON_KINDS 가운데 하나이다."""
    x0, y0, x1, y1 = box
    width = int(outline_px)
    line = outline_color if (width > 0 and outline_color is not None) else None
    if kind == "square":
        draw.rectangle(box, fill=color, outline=line, width=width)
    elif kind == "circle":
        draw.ellipse(box, fill=color, outline=line, width=width)
    elif kind == "triangle":
        points = [((x0 + x1) // 2, y0), (x1, y1), (x0, y1)]
        draw.polygon(points, fill=color)
        if line is not None:
            draw.line(points + [points[0]], fill=line, width=width)
    else:
        raise ValueError("알 수 없는 아이콘 모양: %s (가능한 값: %s)" % (kind, ", ".join(ICON_KINDS)))


# [1차]: 두 사각형 a, b 가 여백(gap)을 포함해 서로 겹치는지 AABB 충돌 공식으로 판정합니다.
# [2차]: 두 스티커 사이에 최소 16px 간격이 확보되었는지 겹침 여부를 검사합니다.
def _overlaps(a, b, gap):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


# [1차]: 난수 생성기(rng)로 아이콘 좌표를 최대 200회 시도해 중심 도형 및 기존 아이콘과 겹치지 않는 위치를 고릅니다.
# [2차]: 주사위를 굴려 스티커 붙일 자리를 찾되, 중심 도형이나 다른 스티커와 부딪히면 빈자리가 나올 때까지 다시 굴립니다.
def place_icons(rng, count, canvas, icon_size, avoid_box, gap=16):
    """아이콘 count 개의 자리를 중심 도형(avoid_box)과 서로 겹치지 않게 고른다."""
    w, h = canvas
    margin = 24
    boxes = []
    for _ in range(count):
        for _attempt in range(200):
            x = rng.randint(margin, w - margin - icon_size)
            y = rng.randint(margin, h - margin - icon_size)
            box = (x, y, x + icon_size, y + icon_size)
            if not _overlaps(box, avoid_box, gap) and all(not _overlaps(box, b, gap) for b in boxes):
                boxes.append(box)
                break
        else:
            raise RuntimeError("아이콘 자리를 찾지 못함. icon_size 를 줄이거나 중심 도형을 작게 한다")
    return boxes


# [1차]: grain 모드에 따라 작은 원형 점('dots') 또는 픽셀 명암 미세 흔들기('paper', count*4회)를 적용합니다.
# [2차]: dots면 도화지에 물방울 점을 뿌리고, paper면 무광 도화지 결처럼 미세한 입자를 4배 촘촘하게 입힙니다.
def draw_noise(img, rng, grain, count, color):
    """노이즈 점을 그린다. grain 이 'dots' 이면 작은 점을, 'paper' 이면 무광 종이 같은 잔 얼룩을 흩뿌린다."""
    w, h = img.size
    draw = ImageDraw.Draw(img)
    if grain == "dots":
        for _ in range(count):
            x, y = rng.randrange(w), rng.randrange(h)
            r = rng.randint(1, 3)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    elif grain == "paper":
        for _ in range(count * 4):
            x, y = rng.randrange(w), rng.randrange(h)
            pixel = img.getpixel((x, y))
            base = pixel[:3] if isinstance(pixel, tuple) else (int(pixel), int(pixel), int(pixel))
            shift = rng.randint(-18, 18)
            draw.point((x, y), fill=tuple(max(0, min(255, int(c) + shift)) for c in base))
    else:
        raise ValueError("알 수 없는 grain: %s (가능한 값: dots, paper)" % grain)


# [1차]: contrast 계수가 1.0 이 아니면 ImageEnhance.Contrast 로 명암 대비를 증폭합니다.
# [2차]: 대비 다이얼이 1.0보다 크면 밝은 곳은 더 밝게, 어두운 곳은 더 어둡게 또렷이 보정합니다.
def apply_contrast(img, factor):
    """대비 계수를 적용한다. 1.0 이면 그대로이다."""
    return img if float(factor) == 1.0 else ImageEnhance.Contrast(img).enhance(float(factor))


# [1차]: light=='top_left' 일 때 좌상단에 반투명 따뜻한 타원(alpha=70)을 알파 합성합니다.
# [2차]: 왼쪽 위 모서리에서 부드러운 손전등 빛을 비추듯 반투명 광원 레이어를 겹쳐 입체감을 줍니다.
def apply_light(img, light):
    """light 가 'top_left' 이면 왼쪽 위에 반투명 타원형 조명을 더한다. 'none' 이면 그대로이다."""
    if light == "none":
        return img
    if light != "top_left":
        raise ValueError("알 수 없는 light: %s (가능한 값: none, top_left)" % light)
    w, h = img.size
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-w // 4, -h // 4, w // 2, h // 2], fill=(255, 250, 230, 70))
    return Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")


# [1차]: 구버전 Pillow 호환을 위해 기본 비트맵 글꼴을 확대하고 MaxFilter 로 검은 테두리를 합성합니다.
# [2차]: 글자 크기를 키울 수 없는 구형 버전에서도 선명한 워터마크가 찍히도록 확대 복사하는 안전장치입니다.
def _paste_scaled_text(img, text, height):
    """기본 비트맵 글꼴로 작게 쓴 글자를 height 높이 가까이 키워 흰 글자와 검은 테두리로 붙인다."""
    small = Image.new("L", (8 * len(text) + 8, 24), 0)
    ImageDraw.Draw(small).text((4, 4), text, fill=255, font=ImageFont.load_default())
    bbox = small.getbbox()
    if bbox is None:
        return
    small = small.crop(bbox)
    scale = max(1, height // max(small.size[1], 1))
    nearest = getattr(Image, "Resampling", Image).NEAREST
    mask = small.resize((small.size[0] * scale, small.size[1] * scale), nearest)
    edge = mask.filter(ImageFilter.MaxFilter(5))
    x = (img.size[0] - mask.size[0]) // 2
    y = img.size[1] - mask.size[1] - img.size[1] // 12
    img.paste((0, 0, 0), (x, y), edge)
    img.paste((255, 255, 255), (x, y), mask)


# [1차]: 이미지 하단 중앙에 흰색 글자 + 검은 테두리로 워터마크("SAMPLE")를 그립니다.
# [2차]: 금지 요소 검사 테스트용으로 그림 아래쪽에 큼지막한 'SAMPLE' 도장을 찍습니다.
def draw_watermark(img, text="SAMPLE"):
    """이미지 가운데 아래쪽에 워터마크 글자를 그린다."""
    draw = ImageDraw.Draw(img)
    target_size = max(24, img.size[0] // 10)
    load_default_fn = getattr(ImageFont, "load_default")
    if "size" not in inspect.signature(load_default_fn).parameters:
        _paste_scaled_text(img, text, target_size)
        return
    font = load_default_fn(size=target_size)  # pylint: disable=unexpected-keyword-arg
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    x = (img.size[0] - (right - left)) // 2
    y = img.size[1] - (bottom - top) - img.size[1] // 12
    draw.text((x, y), text, fill=(255, 255, 255), font=font, stroke_width=2, stroke_fill=(0, 0, 0))


# [1차]: 고정된 난수 소비 순서(1.중심 이동 -> 2.아이콘 배치 -> 3.노이즈)와 후처리로 후보 이미지 1장을 렌더링합니다.
# [2차]: 정해진 순서대로만 주사위를 굴려 배경 → 중심 도형 → 아이콘 → 질감 → 대비/조명 순으로 카드 1장을 완성합니다.
def render_candidate(rng, palette, center_shape, icons, render=None, size=SIZE,
                     max_shift=40, center_radius=200, icon_size=120, noise_count=600):
    """후보 이미지 한 장을 그려 RGB 이미지로 돌려준다."""
    settings = dict(NO_EFFECT)
    settings.update(render or {})
    effective_noise = int(settings.get("noise_count", noise_count))
    pal = [hex_to_rgb(c) for c in palette]
    w, h = size
    img = Image.new("RGB", size)
    draw_background(img, pal)
    draw = ImageDraw.Draw(img)

    # [1차]: 1) 중심 도형 위치 이동 난수 소비 (dx, dy) 및 중심 도형 렌더링.
    # [2차]: 첫 번째 주사위로 중심 도형을 살짝 움직인 뒤 도화지 가운데에 그립니다.
    dx = rng.randint(-max_shift, max_shift)
    dy = rng.randint(-max_shift, max_shift)
    center = (w // 2 + dx, h // 2 + dy)
    radius = min(center_radius, min(w, h) // 4)
    draw_center_shape(draw, center_shape, pal[1], center, radius)
    avoid = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)

    # [1차]: 2) 아이콘 배치 난수 소비 및 외곽선 포함 아이콘 렌더링.
    # [2차]: 두 번째 주사위로 중심 도형을 피해 필수 요소 아이콘 자리를 잡고 찍어냅니다.
    icon_color = _contrast_color(pal[0])
    outline_color = _contrast_color(icon_color)
    for kind, box in zip(icons, place_icons(rng, len(icons), size, icon_size, avoid)):
        draw_icon(draw, kind, box, icon_color, int(settings["outline_px"]), outline_color)

    # [1차]: 3) 노이즈 점/종이 질감 난수 소비 후 대비·좌상단 조명 후처리 적용.
    # [2차]: 세 번째 주사위로 표면 질감을 뿌린 뒤 대비와 조명으로 마감하고 RGB 이미지로 반환합니다.
    draw_noise(img, rng, settings["grain"], effective_noise, pal[1])
    img = apply_contrast(img, settings["contrast"])
    img = apply_light(img, settings["light"])
    return img.convert("RGB")


# [1차]: 프롬프트 텍스트 끝의 [render] 줄 아래에서 key=value 형식의 렌더 지시만 파싱해 dict 로 반환합니다.
# [2차]: 프롬프트 설명 문장은 건너뛰고 "[render]" 표지판 아래에 적힌 "옵션=값" 메모만 쏙 뽑아옵니다.
def parse_render_directives(prompt_text):
    """프롬프트 파일 끝의 [render] 줄 아래에서 키=값 렌더 지시를 파싱한다."""
    directives = {}
    in_render = False
    for raw_line in prompt_text.splitlines():
        line = raw_line.strip()
        if line == "[render]":
            in_render = True
            continue
        if in_render and line.startswith("[") and line.endswith("]"):
            break
        if not in_render or not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        directives[key.strip()] = value.strip()
    return directives


# [1차]: 장면 번호 i(1~6)와 버전 번호 j(1~3)로부터 결정론적 시드(seed_base + i*10 + j)를 계산합니다.
# [2차]: 아파트 동·층·호수처럼 절대 겹치지 않는 고유 주사위 시드 번호를 만들어냅니다.
def compute_seed(seed_base, scene_index, version_index):
    """요구사항의 고정 seed 식(seed_base + i * 10 + j)을 계산한다."""
    return int(seed_base) + int(scene_index) * 10 + int(version_index)


# [1차]: 브리프 JSON 파일을 UTF-8로 읽어 파싱된 리스트를 반환합니다.
# [2차]: 6개 장면 설계도 장부(t01_briefs.json)를 열어 파이썬 리스트로 불러옵니다.
def load_briefs(briefs_path):
    """브리프 JSON 파일을 읽어 리스트로 반환한다."""
    with open(briefs_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


# [1차]: 6개 장면 × 3개 버전 = 18개 후보 PNG 와 자산 매니페스트 JSON을 일괄 생성합니다.
# [2차]: 6장면 × 3버전 이중 반복문을 돌며 18장의 그림을 모두 저장하고 출생신고서(매니페스트)까지 작성합니다.
def generate_all(seed_base=4100, root=".", prompts_dir=None, briefs_path=None):
    """후보 PNG 18개와 자산 매니페스트 JSON을 생성한다."""
    root_path = Path(root)
    cwd_path = Path(".")
    repo_path = Path(__file__).resolve().parent.parent
    if prompts_dir is not None:
        p_dir = Path(prompts_dir)
    elif (root_path / "prompts").is_dir():
        p_dir = root_path / "prompts"
    elif (cwd_path / "prompts").is_dir():
        p_dir = cwd_path / "prompts"
    else:
        p_dir = repo_path / "prompts"

    if briefs_path is not None:
        b_path = Path(briefs_path)
    elif (root_path / "fixtures" / "t01_briefs.json").is_file():
        b_path = root_path / "fixtures" / "t01_briefs.json"
    elif (cwd_path / "fixtures" / "t01_briefs.json").is_file():
        b_path = cwd_path / "fixtures" / "t01_briefs.json"
    else:
        b_path = repo_path / "fixtures" / "t01_briefs.json"

    briefs = load_briefs(b_path)
    render_by_version = {}
    for ver in PROMPT_VERSIONS:
        prompt_file = p_dir / f"{ver}.txt"
        render_by_version[ver] = parse_render_directives(prompt_file.read_text(encoding="utf-8"))

    out_dir = root_path / "fixtures" / "t01_candidates"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = []
    for scene_idx, brief in enumerate(briefs, start=1):
        scene_id = brief["scene_id"]
        purpose = brief["purpose"]
        palette = purpose["palette"]
        center_shape = purpose["center_shape"]
        default_icons = purpose.get("icon_kinds", ["square", "circle"])

        for ver_idx, ver in enumerate(PROMPT_VERSIONS, start=1):
            asset_id = f"{scene_id}__prompt_{ver}"
            seed = compute_seed(seed_base, scene_idx, ver_idx)
            rng = random.Random(seed)
            render_cfg = render_by_version[ver]

            # [1차]: 공개 오류 샘플 1(scene_02 v1 크기 768x1024)과 3(scene_05 v2 첫 번째 아이콘 제외)을 분기 처리합니다.
            # [2차]: 정해진 불량 테스트 후보 2건에만 각각 크기 축소와 아이콘 누락을 적용합니다.
            size = (768, 1024) if asset_id == "scene_02__prompt_v1" else SIZE
            icons = list(default_icons[1:]) if asset_id == "scene_05__prompt_v2" else list(default_icons)

            img = render_candidate(
                rng=rng,
                palette=palette,
                center_shape=center_shape,
                icons=icons,
                render=render_cfg,
                size=size,
            )

            # [1차]: 공개 오류 샘플 2(scene_04 v1)에 금지 요소인 SAMPLE 워터마크를 그립니다.
            # [2차]: 4번 장면 v1 후보에만 하단 'SAMPLE' 워터마크 도장을 찍어둡니다.
            if asset_id == "scene_04__prompt_v1":
                draw_watermark(img, text="SAMPLE")

            rel_filename = f"fixtures/t01_candidates/{asset_id}.png"
            out_file = out_dir / f"{asset_id}.png"
            img.save(out_file, format="PNG")

            manifest.append(
                {
                    "asset_id": asset_id,
                    "scene_id": scene_id,
                    "prompt_version": ver,
                    "filename": rel_filename,
                    "model": "public-mock-v1",
                    "seed_or_request_id": str(seed),
                    "generated_at": GENERATED_AT,
                    "source": "public_procedural_rule",
                    "license": "CC0-1.0",
                    "render_directives": render_cfg,
                    "expected_sample_issue": PUBLIC_ERROR_SAMPLES.get(asset_id),
                }
            )

    manifest_path = root_path / "fixtures" / "t01_candidates_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    return manifest


# [1차]: CLI 옵션(--seed-base, --root)을 파싱하는 함수입니다.
# [2차]: 시드 시작값과 출력 폴더를 명령줄에서 바꿀 수 있게 옵션을 받아줍니다.
def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="공개 생성 규칙으로 후보 18개와 자산 매니페스트를 만든다")
    parser.add_argument("--seed-base", type=int, default=4100, help="seed 식의 4100 자리")
    parser.add_argument("--root", default=".", help="출력 폴더")
    return parser.parse_args(argv)


# [1차]: 스크립트 진입점으로 18개 후보를 생성하고 완료 요약을 출력합니다.
# [2차]: 공장을 가동해 18장을 모두 찍어낸 뒤 몇 장을 만들었는지 보고합니다.
def main(argv=None):
    args = parse_args(argv)
    manifest = generate_all(seed_base=args.seed_base, root=args.root)
    print(f"후보 {len(manifest)}개 생성 완료 (seed-base={args.seed_base}, root={args.root})")


if __name__ == "__main__":
    main()
