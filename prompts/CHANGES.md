# 프롬프트 버전별 변경점 및 기대 효과 (CHANGES.md)

본 문서는 `prompts/v1.txt` ~ `prompts/v3.txt`의 버전별 변경 의도, 렌더 지시(`[render]`) 수정 이력, 기대 효과를 기록한다. 모든 프롬프트 템플릿은 `fixtures/t01_briefs.json`에 정의된 브리프 항목만 변수(`{scene_id}`, `{theme}`, `{palette}`, `{center_shape}`, `{required_elements}`, `{forbidden_elements}`, `{style_palette}`, `{style_lighting}`, `{style_density}`, `{style_texture}`)로 사용한다.

---

## v1 (기준선 템플릿)
- **구성**: 장면 주제, 팔레트 2색, 중심 도형, 필수 요소 2개, 금지 요소 2개, 구도 밀도 규칙만 최소한으로 명시한다.
- **`[render]` 설정**: `contrast=1.0`, `outline_px=0`, `light=none`, `grain=dots` (후처리 효과 없음).
- **기대 효과**: 후속 버전(`v2`, `v3`)의 개선 폭을 정량·정성적으로 비교할 수 있는 기준선(baseline) 후보를 생성한다.

---

## v2 (v1 대비: 대비 및 필수 요소 강조 추가)
- **변경점**:
  1. 문구: 중심 실루엣과 배경의 명암 대비 강조 및 필수 요소 2개를 또렷한 외곽선·높은 대비로 부각하는 지시를 추가했다.
  2. `[render]`: `contrast=1.0 -> 1.18`, `outline_px=0 -> 3`.
- **기대 효과**:
  - 필수 요소 아이콘에 3px 대비 외곽선이 생겨 작은 썸네일 크기에서도 필수 요소 2개가 즉시 식별된다.
  - 전체 명암 대비가 높아져 구도 밀도(`density`) 및 시각적 분리도가 향상된다.

---

## v3 (v2 대비: 조명과 재질 추가 + 1차 재생성 반영)
- **변경점 (초안 v3 -> 개정 v3)**:
  1. 문구: `{style_lighting}`(좌상단 방향성 광원)과 `{style_texture}`(무광 종이 질감) 지시를 추가했다.
  2. `[render]` 초안: `contrast=1.22`, `outline_px=4`, `light=top_left`, `grain=paper` (기본 `noise_count=600`).
  3. **재생성 수정 (`v3` 6건 일괄 교체)**: 초안 `noise_count=600`에서는 `1024x1024` 해상도 기준 종이 입자가 `2,400`픽셀(전체 픽셀의 약 0.23%)에 불과해 원본 크기에서 무광 종이 질감이 미약하게 관찰되었다. 이에 `[render]`에 `noise_count=2400`을 명시적으로 추가하여 총 `9,600`픽셀의 잔 얼룩 질감을 적용하고 `v3` 후보 6건 전체를 재생성했다.
- **기대 효과**:
  - 좌상단 반투명 타원 광원(`light=top_left`)으로 조명(`lighting`) 지표가 상승하고 입체감이 확보된다.
  - 강화된 `grain=paper` + `noise_count=2400`으로 스토어 카드에 적합한 균일한 무광 종이 재질(`texture`)을 구현한다.
