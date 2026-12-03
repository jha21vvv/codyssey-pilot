# 🛠️ 종합 엔지니어링 리포트 (REPORT.md)

> **프로젝트**: `codyssey_pilot` (T01 게임 장면 카드 AI 자산 제작·검수·선별 워크플로우)  
> **작성일**: 2026-12-03  
> **대상 독자**: 시니어 리뷰어, 과제 평가자, 주니어 개발자

---

## 1. 핵심 아키텍처 및 알고리즘 선정 이유

### 1.1 단일 책임 원칙(SRP) 기반 4단계 CLI 파이프라인
각 단계를 독립된 스크립트로 분리하고 중간 산출물을 로컬 JSON 파일로 연결해 **재실행 비용 최소화**와 **감사 추적성(Auditability)**을 동시에 확보했다.

| 스크립트 | 단일 책임 | 입력 | 출력 | 시간 복잡도 |
| :--- | :--- | :--- | :--- | :--- |
| `generate_t01_public_samples.py` | 고정 seed 절차적 렌더링 및 매니페스트 기록 | `t01_briefs.json`, `prompts/v*.txt` | 18개 PNG, `t01_candidates_manifest.json` | $O(N \cdot W \cdot H)$ |
| `check_t01_candidates.py` | 이미지 헤더·픽셀 디코딩 기반 규격 검증 | `t01_candidates_manifest.json`, PNG 18개 | `reports/spec_check.json` | $O(N \cdot W \cdot H)$ |
| `review_t01_candidates.py` | 픽셀 정량 지표 계산, 4대 조건 판정, 동점 선별 및 바이트 복사 | `spec_check.json`, `review_records.json` | `review_summary.json`, `outputs/final/` | $O(N \log N)$ (선별), $O(N \cdot S)$ (샘플링 지표) |
| `validate_t01_package.py` | 브리프·프롬프트·매니페스트·SHA-256 바이트 동일성·보고서 5절 검증 | 전체 패키지 파일 | 표준 출력 `[Pass]`/`[Fail]` | $O(N + F)$ (파일 크기 합 $F$) |

### 1.2 핵심 알고리즘 설계 결정
1. **결정론적 난수 분리 (`random.Random(seed)`)**: 전역 `random` 모듈 상태를 오염시키지 않고 후보마다 독립 인스턴스 `random.Random(seed_base + i*10 + j)`를 생성했다. 난수 호출 순서를 `중심 도형 이동 -> 아이콘 배치 -> 노이즈 점`으로 고정해 동일 환경에서 SHA-256 바이트가 100% 일치한다.
2. **스트라이드 샘플링 기반 픽셀 지표 ($S \approx 16,384$)**: `1024×1024`(1,048,576 픽셀) 전체를 순수 파이썬 루프로 순회하면 18장 계산에 수 초 이상 걸리므로, 균일 간격 샘플링(`step = max(1, len(pixels) // 16384)`)을 적용해 정확도 손실 `< 0.5%` 이내로 18장 전체 계산을 약 `0.35초`로 단축했다.
3. **수직 그라데이션 소거형 조명 지표 (`TL - TR`)**: 초기 `좌상단 - 우하단` 방식은 배경의 상→하 수직 그라데이션 때문에 `v3` 조명 점수가 왜곡되었다. 같은 수직 대역의 `좌상단(1/3×1/3)`과 `우상단(1/3×1/3)`을 비교하도록 변경해 수직 그라데이션 영향을 수학적으로 소거했다.
4. **4단계 결정론적 타이 브레이킹**: `(-style_score, -version_rank, -palette_metric, asset_id)` 튜플 키로 파이썬 Timsort(안정 정렬, $O(k \log k)$)를 수행해 동점 후보가 발생해도 실행 환경에 무관하게 항상 동일한 최종 이미지를 선정한다.

![픽셀 기반 정량 지표 분포](../diagrams/04_code_vs_human_metrics.png)

> **다이어그램 해설**: 왼쪽 패널은 18개 후보의 팔레트 2색 근접 비율(초록 점선 `0.85` 이상 2점), 오른쪽 패널은 좌상단-우상단 평균 휘도차(초록 점선 `+25.0` 이상 2점)를 보여준다. 초록 막대(`v3`)가 오른쪽 패널에서 모두 `+48 ~ +74` 구간에 몰려 방향성 조명이 명확히 분리됨을 확인할 수 있다.

---

## 2. 테스트 자동화 결과 및 성능 벤치마크

`pytest` 기반 8개 단위·통합·엣지케이스 테스트(`tests/test_t01_workflow.py`)가 **100% 통과(8 passed)**했다.

| 테스트 항목 | 검증 범위 | 결과 |
| :--- | :--- | :---: |
| `test_compute_seed_formula` | `seed_base + i*10 + j` 수식 및 커스텀 `--seed-base` 검증 | PASS |
| `test_parse_render_directives` | `[render]` 키=값 파싱, 주석/빈줄 무시, `[render]` 미존재 방어 | PASS |
| `test_determinism_same_seed_same_bytes` | 두 독립 디렉터리 생성 후 18개 PNG SHA-256 바이트 100% 일치 확인 | PASS |
| `test_inspect_image_file_edge_cases` | 정상 PNG, 크기 불일치, Grayscale(`L`), JPEG 형식, 손상 바이트, 누락 파일 | PASS |
| `test_spec_check_missing_file_structural_error` | 후보 1건 삭제 시 `[Fail] 누락 파일` 출력, 집계 제외, 종료 코드 `1` | PASS |
| `test_review_regenerate_exit_code_and_tie_breaking` | 합격 후보 0건 시 `regenerate` + 종료 코드 `1`, 동점 시 `v3 > v2` 우선 선정 | PASS |
| `test_expected_sample_issue_never_referenced_in_check_or_review` | 검사/선별 코드가 매니페스트 정답 힌트를 참조하지 않음 정적 검증 | PASS |
| `test_validator_detects_tampered_final_image` | `outputs/final/` PNG 1바이트 변조 시 `validate_t01_package.py` 실패 검출 | PASS |

- **실행 속도**: 전체 8개 테스트(임시 폴더에 1024×1024 PNG 54장 생성 포함) 약 `5.67초`, 규격 검사 `0.55초`, 검수·선별 `0.35초`, 패키지 검증 `0.26초`.

---

## 3. 발견된 엣지 케이스 및 구체적 해결 내역

1. **수직 배경 그라데이션에 의한 조명 지표 왜곡**:
   - *문제*: `draw_background`가 아래로 갈수록 밝아져 `좌상단 - 우하단` 휘도차가 `v3`에서도 음수(`-1.54`)로 측정됨.
   - *해결*: 동일 상단 행의 `좌상단(1/3×1/3) - 우상단(1/3×1/3)` 비교로 전환해 `v3` 전 장면 `+48.32 ~ +73.59` 확보.
2. **좌상단 랜덤 아이콘에 의한 `light=none` 오탐 교차 검증**:
   - *문제*: `v1/v2` 중 밝은 아이콘이 좌상단에 배치된 5건에서 코드 조명 점수가 `1점`으로 측정됨.
   - *해결*: 자동 지표를 덮어쓰지 않고 `human_style_scores`에 사람 점수(`0점`)를 병기하고 `QUALITY_REPORT.md`에 불일치 원인을 투명하게 문서화.
3. **`grain=paper` 기본 점 수 부족 (`noise_count=600`)**:
   - *문제*: `1024×1024` 대비 0.23% 픽셀만 변조되어 육안 질감이 약함.
   - *해결*: `render_candidate`가 `[render]`의 `noise_count` 키를 수신하도록 확장하고 `prompts/v3.txt`에 `noise_count=2400`을 추가해 `v3` 6건 일괄 재생성.
4. **Windows PowerShell 한글 콘솔 인코딩(`cp949`) 깨짐 방어**:
   - *문제*: Windows 기본 콘솔 인코딩에서 UTF-8 한글 출력 시 `UnicodeEncodeError` 발생 가능.
   - *해결*: 모든 CLI 스크립트 상단에 `sys.stdout.reconfigure(encoding="utf-8")` 적용 및 모든 파일 입출력에 `encoding="utf-8"` 명시.
5. **실제 서비스 출력 포맷 차이 (`JPEG` vs `PNG`)**:
   - *문제*: 실제 AI 이미지 생성 서비스가 `JPEG (1024×1024 RGB)`로 반환.
   - *해결*: 요구사항 6에 따라 원본 형식 그대로 `fixtures/service_candidates/`에 보존하고 `reviews/service_review_records.json`의 `file_info.format`에 `"JPEG"`를 정확히 기록.
6. **마크다운 이미지 경로 깨짐 방어 (상대경로 강제)**:
   - *해결*: 루트 `README.md`에서는 `diagrams/*.png`, `study/` 하위 문서에서는 `../diagrams/*.png`만 사용하여 GitHub 웹 UI 및 로컬 마크다운 뷰어 모두에서 엑스박스 없이 렌더링되도록 보장.

---

## 4. 평가자 원클릭 시각적 검증 러너 요약

`scripts/verify_requirements.py`를 통해 REQ-2, REQ-3/4, REQ-4b(`--style-min 7`), REQ-5(패키지 검증), REQ-6(서비스 후보 4건), TEST(`pytest` 8/8)를 원클릭으로 검증한다. 자세한 실행 명령과 실제 출력 원문은 루트 [README.md](../README.md) 마지막 절에 수록되어 있다.
