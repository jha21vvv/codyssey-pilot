# 📋 프로젝트 설계 계획서 (PLAN.md)

> **프로젝트명**: 게임 출시 페이지 장면 카드 AI 자산 제작·검수·선별 워크플로우 (`codyssey_pilot` / T01)  
> **작성 기준**: `hw.md` 기능 요구사항 1~6 + `PROJECT_WORKFLOW_PROMPT_TEMPLATE.md` 9단계 마스터 학습 프레임워크  
> **작성일**: 2026-12-03

---

## 1. 과제 개요 및 핵심 목표

1인 게임 개발자가 게임 스토어 출시 페이지에 등록할 **장면 카드 이미지 6장(`scene_01` ~ `scene_06`)**을 준비하는 실무 공정을 재현 가능한 파이썬 CLI 워크플로우와 문서 체계로 구축한다.

- **재현 가능한 후보 생성**: 공개 생성 규칙(Pillow 기반 절차적 그리기)과 고정 seed 식(`seed_base + i * 10 + j`, 기본 `seed_base=4100`)으로 18개 후보 이미지(`6 scenes × 3 prompt versions`)를 결정론적으로 생성한다.
- **자동 규격 검사**: 모든 후보 PNG를 직접 열어 형식(`PNG`), 해상도(`1024×1024`), 색상 모드(`RGB`/`RGBA`)를 검증한다.
- **하이브리드(코드+사람) 검수 및 선별**: 픽셀 기반 정량 지표(코드 판정)와 사람 판정을 구분하여 `reviews/review_records.json`에 기록하고, 4개 합격 조건(규격 통과, 필수 요소 100%, 금지 요소 0건, 스타일 합계 `>= --style-min`)을 모두 충족한 후보 중 장면당 1개를 `outputs/final/`로 복사한다.
- **실제 이미지 생성 서비스 적용**: 선택한 1개 장면(`scene_01`)에 대해 `v1`, `v2`, `v3` 프롬프트를 실제 AI 이미지 생성 서비스(Antigravity Image Generator / Imagen 계열)에 투입하고, 가장 낮은 점수 또는 미달 후보 1건의 프롬프트를 수정해 `_r2`로 재생성·비교 기록한다.
- **패키지 무결성 검증 및 보고서**: `scripts/validate_t01_package.py`로 전체 산출물의 정합성을 자동 검증하고 `reports/QUALITY_REPORT.md` 5개 절을 완성한다.

---

## 2. 디렉터리 및 모듈 아키텍처 (SRP 설계)

```text
codyssey_pilot/
├── scripts/
│   ├── generate_t01_public_samples.py   # [산출물 1] 브리프·프롬프트 [render] 파싱, 18개 후보 PNG & 매니페스트 생성
│   ├── check_t01_candidates.py          # [산출물 1] PNG 형식/크기/색상 모드 자동 검사 & 누락 파일 감지
│   ├── review_t01_candidates.py         # [산출물 1] 픽셀 지표 계산(옵션) + 4대 조건 선별 + 최종 6장 복사
│   ├── validate_t01_package.py          # [산출물 1] 제출 패키지 5대 영역 무결성 검증
│   ├── verify_requirements.py           # [Phase 5] 평가자 원클릭 시각적 검증 러너
│   ├── generate_diagrams_matplotlib.py  # [Phase 4] Matplotlib 고해상도 아키텍처/원리 다이어그램 생성
│   └── build_notebooklm_source.py       # [Phase 6] 순수 핵심 소스코드 단일 텍스트(NOTEBOOKLM_FULL_SOURCE.txt) 빌더
├── prompts/
│   ├── v1.txt, v2.txt, v3.txt           # 브리프 변수만 사용하는 3개 프롬프트 템플릿 + [render] 블록
│   └── CHANGES.md                       # 버전별 변경점, 기대 효과, 재생성 수정 이력
├── fixtures/
│   ├── t01_briefs.json                  # 장면 6개 브리프 (ID, 목적, 필수2, 금지2, 공통 스타일 규칙 4)
│   ├── t01_candidates/                  # 절차적 생성 후보 PNG 18개
│   ├── t01_candidates_manifest.json     # 후보 18건 자산 매니페스트
│   ├── service_candidates/              # 실제 이미지 생성 서비스 후보 PNG 4개 (v1, v2, v3, _r2)
│   └── service_candidates_manifest.json # 서비스 후보 매니페스트
├── reviews/
│   ├── review_records.json              # 후보 18건 하이브리드(코드+사람) 검수 기록
│   └── service_review_records.json      # 서비스 후보 4건 검수 기록 (형식/크기/색상 모드 포함)
├── reports/
│   ├── spec_check.json                  # 규격 검사 결과 JSON
│   ├── review_summary.json              # 합격선 6 기준 최종 판정 요약 JSON
│   ├── review_summary_min7.json         # 합격선 7 재실행 판정 요약 JSON
│   └── QUALITY_REPORT.md                # 5개 절 품질 보고서
├── outputs/
│   ├── final/                           # 최종 선정 PNG 6개 (후보와 바이트 동일)
│   └── final_min7/                      # 합격선 7 재실행 최종 복사본 폴더
├── tests/
│   └── test_t01_workflow.py             # pytest 기반 초고속 단위/통합/엣지케이스 테스트
├── diagrams/                            # Matplotlib 생성 고해상도 PNG 다이어그램 6종
├── study/                               # README 제외 모든 학습/기획/리포트 마크다운 문서 모음
│   ├── PLAN.md
│   ├── 스터디.md
│   ├── REPORT.md
│   ├── NOTEBOOKLM_GUIDE.md
│   ├── NOTEBOOKLM_FULL_SOURCE.txt
│   ├── 핵심_코드_스터디.md
│   └── 3개월차_주니어_완전정복_가이드.md
└── README.md                            # 설치, 재실행, 선별 규칙, 서비스 약관, 평가자 검증 가이드
```

---

## 3. 핵심 설계 세부 규격

### 3.1 장면 6개 브리프 (`fixtures/t01_briefs.json`)
| scene_id | 장면 주제 | 팔레트 2색 (`#RRGGBB`) | 중심 도형 | 필수 요소 (아이콘 2종) | 금지 요소 2종 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `scene_01` | 달빛 숲의 입구 | `#1B2A4A`, `#D8E2F3` | `arch` | 돌문(`square`), 초승달 문양(`circle`) | 판독 가능한 글자, 사람 얼굴 |
| `scene_02` | 안개 낀 항구 | `#2C3E50`, `#B8C9D4` | `triangle` | 돛단배(`triangle`), 등대(`square`) | 실제 상표, 판독 가능한 글자 |
| `scene_03` | 수정 공방 | `#1A233A`, `#48CAE4` | `diamond` | 작업대(`square`), 파란 수정(`triangle`) | 사람 얼굴, 워터마크 |
| `scene_04` | 사막 관측소 | `#6B3E26`, `#F2C57C` | `circle` | 망원경(`triangle`), 관측 돔(`circle`) | 실제 로고, 워터마크 |
| `scene_05` | 지하 기록보관소 | `#2A1F2D`, `#E6B86A` | `square` | 책장(`square`), 빛나는 지도(`circle`) | 사람 얼굴, 판독 가능한 개인정보 |
| `scene_06` | 하늘 다리 | `#1D4E89`, `#F7D6A0` | `hexagon` | 공중 다리(`square`), 비행선(`circle`) | 실제 상표, 워터마크 |

### 3.2 프롬프트 버전 및 `[render]` 지시 설계
- **`v1.txt`**: 기본 장면 구성. `[render]` 없음(기본값 `contrast=1.0`, `outline_px=0`, `light=none`, `grain=dots`).
- **`v2.txt`**: `v1` + 대비 강화 및 필수 요소 외곽선 강조. `[render]` → `contrast=1.18`, `outline_px=3`, `light=none`, `grain=dots`.
- **`v3.txt`**: `v2` + 좌상단 조명 및 무광 종이 재질 추가. `[render]` → `contrast=1.22`, `outline_px=4`, `light=top_left`, `grain=paper`, `noise_count=1800` (초기 v3의 `noise_count=600`에서 질감 부족 발견 후 프롬프트 수정 재생성 이력 반영).

### 3.3 공개 오류 샘플 3건 (삭제 금지, 검사 입력 금지)
1. `scene_02__prompt_v1`: 크기 `768×1024` (`size_mismatch`)
2. `scene_04__prompt_v1`: 하단 `SAMPLE` 워터마크 삽입 (`forbidden_elements`)
3. `scene_05__prompt_v2`: 필수 요소 중 첫 번째 아이콘(책장) 누락 (`required_elements`)

### 3.4 코드 자동 판정 스타일 지표 (`style_metrics`)
- **`palette` (코드 판정)**: 이미지 전체 픽셀을 샘플링/순회하여 브리프 팔레트 2색과의 유클리드 RGB 거리 최소값이 임계치(`<= 95`) 이내인 픽셀 비율(`palette_match_ratio`)을 계산해 0~2점 부여 (`>= 0.85` → 2점, `>= 0.65` → 1점, `< 0.65` → 0점).
- **`lighting` (코드 판정)**: 좌상단 1/4 영역 평균 휘도에서 우하단 1/4 영역 평균 휘도를 뺀 값(`lighting_gradient`)으로 조명 방향성 측정 (`>= 12.0` → 2점, `>= 4.0` → 1점, `< 4.0` → 0점).
- 코드가 판정한 `palette`, `lighting` 항목도 18건 모두 사람이 별도로 평가해 `human_style_scores`에 기록하고, 불일치 사례는 `QUALITY_REPORT.md` `## 버전 비교`에 명시한다.

### 3.5 선별 규칙 및 동점 타이 브레이킹
1. **4대 필수 조건**: `spec_pass == True` AND `len(required_met) == required_total` AND `len(forbidden_found) == 0` AND `style_score >= style_min`.
2. **장면별 최종 1개 선정 기준 (내림차순 우선순위)**:
   1) `style_score` 합계 높은 후보
   2) 프롬프트 버전 번호가 높은 후보 (`v3 > v2 > v1`)
   3) 코드 계산 `palette` 지표 값 높은 후보
   4) `asset_id` 사전순 오름차순 (결정론적 최종 타이 브레이커)
3. **판정 표기**: 선택 `select`, 탈락 `reject`, 충족 후보가 없는 장면의 후보 `regenerate` (하나라도 있으면 종료 코드 `1`).

### 3.6 예외 처리 및 제약 준수
- 외부 딥러닝 프레임워크(PyTorch/TensorFlow/Keras) 미사용.
- `expected_sample_issue` 필드는 검사/선별 코드에서 절대 참조하지 않음.
- Windows 콘솔 UTF-8 한글 출력 방어 (`sys.stdout.reconfigure(encoding="utf-8")`).
- 누락 파일·손상 이미지 등 구조 오류 시 `[Fail]` 출력 및 요약 집계 제외.

---

## 4. 단계별 마일스톤

1. **Step 1 (PLAN & Git)**: `study/PLAN.md` 작성, Git 저장소 초기화 및 `.gitignore` 구성.
2. **Step 2 (BUILD)**: 브리프, 프롬프트 `v1~v3` & `CHANGES.md`, 사전 `QUALITY_REPORT.md` (`## 검수 기준` 선커밋), 핵심 스크립트 4종 구현.
3. **Step 3 (GENERATE)**: 18개 절차적 후보 생성 및 실제 이미지 생성 서비스(`scene_01` `v1`, `v2`, `v3`, `_r2`) 이미지 4장 생성.
4. **Step 4 (REVIEW & VALIDATE)**: 규격 검사, 하이브리드 검수 기록 작성, 합격선 6/7 선별 실행, `QUALITY_REPORT.md` 5개 절 완성, `validate_t01_package.py` 100% 통과.
5. **Step 5 (TEST & VERIFIER)**: `tests/test_t01_workflow.py` 초고속 pytest 테스트(100% 통과) 및 `scripts/verify_requirements.py` 평가자 러너 작성.
6. **Step 6 (DIAGRAMS & STUDY & REPORT)**: Matplotlib 다이어그램 6종 생성, `study/스터디.md`, `study/REPORT.md`, `study/핵심_코드_스터디.md`, `study/3개월차_주니어_완전정복_가이드.md`, `README.md` 완성.
7. **Step 7 (NOTEBOOKLM & 2-TIER COMMENTS)**: 핵심 스크립트 전 라인 1차/2차 2단 주석 추가, `scripts/build_notebooklm_source.py` 실행, `study/NOTEBOOKLM_FULL_SOURCE.txt` 및 `study/NOTEBOOKLM_GUIDE.md` 작성.
8. **Step 8 (FINAL AUDIT)**: 전체 테스트, 패키지 검증, 평가자 러너, 링크/경로 점검 후 최종 커밋.
