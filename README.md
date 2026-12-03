# 🎮 게임 출시 페이지 장면 카드 AI 자산 제작·검수·선별 워크플로우 (`codyssey_pilot` / T01)

1인 게임 개발자가 게임 스토어 출시 페이지에 등록할 **장면 카드 이미지 6장(`scene_01` ~ `scene_06`)**을 준비하는 과정에서, **브리프 → 프롬프트 버전 관리 → 고정 seed 재현 생성 → 규격 자동 검사 → 하이브리드(코드+사람) 검수 및 선별 → 실제 이미지 생성 서비스 비교 → 제출 패키지 무결성 검증**까지 전 공정을 명령줄(CLI)과 기록 문서로 재현할 수 있게 구축한 워크플로우 저장소입니다.

![전체 파이프라인 아키텍처](diagrams/01_pipeline_architecture.png)

> **아키텍처 한눈에 보기**: `fixtures/t01_briefs.json`(장면 6개 설계도)과 `prompts/v1~v3.txt`(프롬프트 및 `[render]` 지시)를 입력으로 받아 1단계(후보 18장 생성) → 2단계(PNG 규격 자동 검사) → 3단계(4대 조건 검수·선별 및 `outputs/final/` 6장 복사) → 4단계(패키지 무결성 검증)로 이어집니다. 별도 트랙으로 `scene_01` 프롬프트를 실제 AI 이미지 생성 서비스에 투입해 비교 기록합니다.

---

## 📁 저장소 폴더 구조

```text
codyssey_pilot/
├── scripts/
│   ├── generate_t01_public_samples.py   # 산출물 1. 고정 seed 후보 18개 & 매니페스트 생성
│   ├── check_t01_candidates.py          # 산출물 1. PNG/1024x1024/RGB 규격 자동 검사
│   ├── review_t01_candidates.py         # 산출물 1. 픽셀 지표 계산 + 4대 조건 선별 + 최종 6장 복사
│   ├── validate_t01_package.py          # 산출물 1. 제출 패키지 5대 영역 무결성 검증
│   ├── verify_requirements.py           # 평가자 원클릭 시각적 검증 러너
│   ├── generate_diagrams_matplotlib.py  # Matplotlib 아키텍처/지표 다이어그램 생성기
│   └── build_notebooklm_source.py       # NotebookLM용 순수 소스 텍스트 빌더
├── prompts/
│   ├── v1.txt, v2.txt, v3.txt           # 산출물 1. 브리프 변수 기반 프롬프트 템플릿
│   └── CHANGES.md                       # 산출물 1. 버전별 변경점, 재생성 이력, 기대 효과
├── fixtures/
│   ├── t01_briefs.json                  # 산출물 1. 장면 6개 브리프
│   ├── t01_candidates/                  # 산출물 2. 공개 생성 규칙 후보 PNG 18개
│   ├── t01_candidates_manifest.json     # 산출물 2. 후보 18건 자산 매니페스트
│   ├── service_candidates/              # 산출물 2. 실제 이미지 생성 서비스 후보 4개 (v1~v3, v1_r2)
│   └── service_candidates_manifest.json # 산출물 2. 서비스 후보 매니페스트
├── reviews/
│   ├── review_records.json              # 산출물 4. 후보 18건 하이브리드(코드+사람) 검수 기록
│   └── service_review_records.json      # 산출물 4. 서비스 후보 4건 검수 기록
├── reports/
│   ├── spec_check.json                  # 산출물 4. 규격 검사 결과
│   ├── review_summary.json              # 산출물 4. 합격선 6 기준 판정 요약
│   ├── review_summary_min7.json         # 합격선 7 재실행 판정 요약
│   └── QUALITY_REPORT.md                # 산출물 4. 5개 절 품질 보고서
├── outputs/
│   ├── final/                           # 산출물 3. 최종 장면 카드 PNG 6개 (후보와 바이트 동일)
│   └── final_min7/                      # 합격선 7 재실행 최종 복사본 폴더
├── tests/
│   └── test_t01_workflow.py             # pytest 단위·통합·엣지케이스 테스트
├── diagrams/                            # Matplotlib 고해상도 다이어그램 PNG 5종
├── study/                               # 기획·스터디·리포트·NotebookLM·주니어 학습 문서 모음
│   ├── PLAN.md
│   ├── 스터디.md
│   ├── REPORT.md
│   ├── NOTEBOOKLM_GUIDE.md
│   ├── NOTEBOOKLM_FULL_SOURCE.txt
│   ├── 핵심_코드_스터디.md
│   └── 3개월차_주니어_완전정복_가이드.md
└── README.md
```

---

## ⚙️ 설치 및 실행 방법 (재실행 전 과정)

### 1. 개발 환경 준비 (Python 3.8+, CPU 실행)
```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# 필수 및 시각화·테스트 라이브러리 설치
pip install Pillow pytest matplotlib
```

### 2. 전체 파이프라인 순서대로 실행
```bash
# 1) 공개 생성 규칙으로 후보 PNG 18개와 자산 매니페스트 생성 (seed = 4100 + i*10 + j)
python scripts/generate_t01_public_samples.py --seed-base 4100

# 2) 파일 규격 자동 검사 (PNG, 1024x1024, RGB/RGBA) -> reports/spec_check.json
python scripts/check_t01_candidates.py

# 3) 하이브리드 검수 및 최종 선별 (합격선 6점) -> reports/review_summary.json, outputs/final/
python scripts/review_t01_candidates.py --style-min 6

# 4) 제출 패키지 전체 무결성 검증
python scripts/validate_t01_package.py
```

### 3. 합격선만 변경한 재실행 (이미지 재생성 없음)
이미지를 다시 생성하지 않고 기존 `reviews/review_records.json`과 `reports/spec_check.json`만으로 합격선을 `7점`으로 올려 다른 위치에 결과를 저장합니다.
```bash
python scripts/review_t01_candidates.py --style-min 7 --output reports/review_summary_min7.json --final-dir outputs/final_min7
```
- **결과 비교**: `--style-min 6`에서는 스타일 합계 미달이 `10건`이었으나, `--style-min 7`에서는 `scene_01__prompt_v2`(6점)와 `scene_03__prompt_v2`(6점)가 추가로 미달 처리되어 `12건`으로 증가하며, 최종 6장(`v3` 6건, 7~8점)은 동일하게 유지됩니다.

---

## 📏 선별 규칙 및 동점 처리 기준

1. **4대 필수 합격 조건** (모두 충족해야 후보 자격 획득):
   - **규격 통과**: `spec_pass == true` (`PNG`, `1024×1024`, `RGB`/`RGBA`)
   - **필수 요소 100%**: `len(required_met) == 2` (중심 도형이 아닌 필수 요소 아이콘 2개 모두 식별)
   - **금지 요소 0건**: `len(forbidden_found) == 0`
   - **스타일 합격선 충족**: `palette + lighting + density + texture >= --style-min`
2. **장면별 최종 1개 선정 및 동점(Tie-Breaking) 우선순위**:
   - ① `style_score` 합계가 높은 후보
   - ② 프롬프트 버전이 높은 후보 (`v3 > v2 > v1`)
   - ③ 코드 계산 `palette` 근접 픽셀 비율이 높은 후보
   - ④ `asset_id` 사전순 오름차순 (완전 결정론적 타이 브레이커)
3. **판정 표기**: 최종 선택 `select`, 나머지 탈락 `reject`, 합격 후보가 0건인 장면의 후보 `regenerate` (1건이라도 있으면 종료 코드 `1`).
4. **패키지 전체 추가 기준**: 최종 선정 6개 이미지의 스타일 점수 평균은 `7.0점` 이상(현재 `7.83점`).

![장면별 버전별 스타일 점수 비교](diagrams/03_style_scores_by_version.png)

---

## 🌐 실제 이미지 생성 서비스 선정 및 약관 확인 기록

- **사용 서비스**: Antigravity Image Generator (Google Imagen 계열 내장 서브에이전트)
- **선정 이유**: 별도 API 키나 결제 수단 노출 없이 워크스페이스 내에서 즉시 호출 가능하며, 한국어/영문 프롬프트의 색 코드(`#1B2A4A`, `#D8E2F3`)와 구도·조명·재질 지시 반영도가 높음.
- **요금·한도·약관 확인일**: `2026-12-03`
  - **요금 및 사용 한도**: Antigravity 계정 플랜의 포함 할당량 범위 내에서 호출 (초과 시 요청 제한 가능).
  - **seed 지원 여부**: 미지원 (`seed_or_request_id: "없음"`으로 기록하며, 픽셀 동일성을 주장하지 않고 프롬프트·모델·생성 시각·입출력 파일·검수 기록으로 추적).
  - **이용 약관**: Google Generative AI Terms of Service 준수(실제 상표·실존 인물·개인정보·유해 콘텐츠 배제, 상업적 활용 시 계정 플랜 약관 확인 필수).
- **적용 대상**: `scene_01` (`v1`, `v2`, `v3` + 실패 원인을 수정해 재생성한 `v1_r2`, 총 4건 JPEG `1024×1024` 원본 그대로 보존).

---

## ✅ 평가자용 원클릭 검증 가이드 및 시각적 실행 결과

평가자는 아래 단일 명령으로 규격 검사, 합격선 6/7 선별, 패키지 무결성 검증, 서비스 후보 기록 검증, `pytest` 단위 테스트까지 한 번에 실행하고 실시간 시각적 표 또는 JSON 출력을 확인할 수 있습니다.

### 1. 원클릭 실행 명령어
```bash
# 터미널 표 시각화 출력
python scripts/verify_requirements.py

# 자동화 파이프라인용 JSON 출력
python scripts/verify_requirements.py --json
```

### 2. 실제 터미널 시각적 출력 결과
```text
============================================================================================
  평가자 원클릭 요구사항 검증 러너 | codyssey_pilot (T01 Scene Card AI Asset Workflow)
============================================================================================
ID       | 상태     | 소요(s)   | 검증 항목 & 결과 요약
--------------------------------------------------------------------------------------------
REQ-2    | PASS   | 0.548   | 파일 규격 자동 검사 (check_t01_candidates.py)
         |        |         |   -> 후보 18 / 규격 통과 17 / 규격 탈락 1
REQ-3/4  | PASS   | 0.356   | 검수·선별 실행 (--style-min 6)
         |        |         |   -> 후보 18 / 규격 탈락 1 / 금지 요소 탈락 1 / 필수 요소 누락 1 / 스타일 합계 미달 10 / 최종 6
REQ-4b   | PASS   | 0.347   | 합격선 변경 재실행 (--style-min 7, 재생성 없음)
         |        |         |   -> 후보 18 / 규격 탈락 1 / 금지 요소 탈락 1 / 필수 요소 누락 1 / 스타일 합계 미달 12 / 최종 6
REQ-5    | PASS   | 0.258   | 제출 패키지 무결성 검증 (validate_t01_package.py)
         |        |         |   -> [Pass] 후보 18 / 최종 6 / 프롬프트 버전 3 / 실패 분석 5
REQ-6    | PASS   | 0.002   | 실제 이미지 생성 서비스 후보 & 개정(_r2) 기록
         |        |         |   -> 서비스 후보 4건(개정 _r2 포함), 파일·필드·검수 기록 1:1 일치
TEST     | PASS   | 6.929   | pytest 자동화 단위·통합 테스트
         |        |         |   -> 8 passed in 5.67s
============================================================================================
  최종 판정: ALL PASS (100%) (6/6)
============================================================================================
```

### 3. JSON 출력 예시 (`--json`)
```json
{
  "project": "codyssey_pilot (T01 Scene Card AI Asset Workflow)",
  "all_passed": true,
  "passed_count": 6,
  "total_count": 6
}
```
