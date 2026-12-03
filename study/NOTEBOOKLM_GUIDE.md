# 🎙️ Google NotebookLM 오디오 오버뷰(팟캐스트) 학습 가이드 (`NOTEBOOKLM_GUIDE.md`)

> ## ✅ NotebookLM 업로드 추천 소스 파일 체크리스트 (최상단 필수 확인)
> Google NotebookLM에 새 노트북을 만들고 아래 **5개 파일**을 그대로 업로드하세요. (`.py` 파일은 NotebookLM이 직접 받지 못하므로 반드시 `NOTEBOOKLM_FULL_SOURCE.txt`를 업로드합니다.)
> - [ ] `study/NOTEBOOKLM_FULL_SOURCE.txt` — 핵심 프로덕션 파이썬 소스 코드 4개 파일 통합본 (1·2차 2단 주석 포함)
> - [ ] `study/스터디.md` — 과제 요구사항 전문(100%) + 1:1 충족 대조표 + 일상 비유
> - [ ] `study/REPORT.md` — 아키텍처 의사결정, 엣지 케이스 트러블슈팅, 벤치마크 리포트
> - [ ] `study/3개월차_주니어_완전정복_가이드.md` — 전문용어 선정의, 차트 해독법, 초보자 Q&A
> - [ ] `reports/QUALITY_REPORT.md` — 실제 검수 기준, 코드 vs 사람 불일치, 실패 분석 5건, AI 제안 수정 이력

---

## 1. 호스트 2인(시니어 아키텍트 & 주니어 멘토) 대화 배경 스토리

1인 게임 개발자가 게임 스토어 출시 심사에 대응하기 위해 **AI 장면 카드 이미지 6장**을 만드는 파이프라인을 구축했습니다. 처음에는 "그냥 AI한테 그림 그려달라고 하면 끝 아니야?"라고 생각하기 쉽지만, 실제로는 **시드 재현성, 자동 규격 검사, 코드와 사람의 교차 검수, 실패 후보 추적, 실제 서비스 출력 포맷 차이(JPEG vs PNG)**까지 해결해야 할 실무 과제가 가득합니다. 두 호스트는 3개월 차 주니어가 이동 중에 귀로 들으며 이 공정의 핵심 원리를 자연스럽게 체득할 수 있도록 대화를 이끌어갑니다.

### 추천 대화 질문 리스트
1. "왜 실제 AI 생성기 대신 먼저 Pillow로 도형을 그리는 공개 생성 규칙 18장을 만들었을까요?"
2. "검사 코드가 제대로 일하는지 확인하려고 일부러 불량품 3개를 넣었는데, 왜 지우지 않고 남겨두죠?"
3. "좌상단 조명을 재려고 `좌상단 - 우하단`을 뺐다가 실패하고 `좌상단 - 우상단`으로 바꾼 사건은 어떤 교훈을 주나요?"
4. "합격선을 6점에서 7점으로 바꿀 때 왜 이미지를 다시 생성하지 않고 0.35초 만에 재판정할 수 있었을까요?"
5. "실제 AI 서비스(`scene_01`)에서 `v1`(3점)이 실패하고 `v1_r2`(8점)로 극적 반전한 비결은 무엇인가요?"

---

## 2. 핵심 기술적 결정 3가지 & 일상 비유 모음

1. **독립 난수 생성기(`random.Random(4100 + i*10 + j)`)**:
   - *비유*: 공용 주사위 통을 쓰지 않고 장면마다 아파트 동·층·호수 번호가 적힌 개인 주사위 통을 따로 배정해 누가 실행해도 똑같은 그림을 재현합니다.
2. **수직 그라데이션 소거형 조명 측정(`TL - TR`)**:
   - *비유*: 경사진 언덕(위→아래로 밝아지는 배경)에서 키를 재면 아래쪽 사람이 커 보이므로, 같은 높이의 왼쪽과 오른쪽을 나란히 세워 비교해야 순수 조명 강도만 잴 수 있습니다.
3. **4단계 결정론적 타이 브레이킹 & SHA-256 지문 검증**:
   - *비유*: 동점자가 나오면 `총점 → 최신 버전 → 팔레트 비율 → 가나다순`으로 심판 규칙을 고정하고, 최종 6장은 출고 직전 64자리 디지털 지문(SHA-256)을 대조해 1바이트의 위변조도 막습니다.

---

## 3. 3개월 차 주니어가 반드시 깨달아야 할 청취 포인트 3가지

1. **자동화와 사람 검수는 경쟁 관계가 아니라 상호 보완 관계다**: 밝은 아이콘이 좌상단에 우연히 놓여 코드가 조명 1점으로 오판한 사례처럼, 기계 지표의 맹점을 사람 교차 검증(`human_style_scores`)으로 잡는 하이브리드 설계가 실무의 정석입니다.
2. **데이터(기록)와 정책(합격선)을 분리하면 재실행 비용이 0에 수렴한다**: 생성·규격·검수·선별을 JSON 파일로 분리한 덕분에 `--style-min 6 → 7` 정책 변경이 이미지 재생성 없이 0.35초에 끝납니다.
3. **AI의 제안은 반드시 실제 실행 데이터로 반증·검증해야 한다**: AI가 초안으로 짠 `좌상단 - 우하단` 조명 계산식을 실제 출력 숫자로 검증해 결함을 잡아내고 수정한 과정이 진짜 엔지니어링입니다.

---

## 4. NotebookLM `Customize Audio Overview` 복사용 전용 프롬프트

### 🇰🇷 한국어 전용 시스템 프롬프트
```text
두 명의 호스트(실무 경험이 풍부한 시니어 소프트웨어 아키텍트와 친절한 3개월 차 주니어 멘토)가 대화하는 딥다이브 기술 팟캐스트를 진행해 주세요.
주제는 'codyssey_pilot (T01) 게임 장면 카드 AI 자산 제작·검수·선별 워크플로우'입니다.
다음 4가지를 반드시 쉬운 일상 비유와 실제 숫자를 섞어 흥미롭게 다뤄 주세요:
1) 고정 seed(4100 + i*10 + j)와 공개 오류 샘플 3건(해상도 불일치, SAMPLE 워터마크, 책장 아이콘 누락)을 왜 삭제하지 않고 보존하는지
2) AI 초안의 '좌상단-우하단' 조명 계산식이 수직 배경 그라데이션 때문에 오판된 사건과 '좌상단-우상단'으로 고쳐 해결한 트러블슈팅
3) 코드 판정과 사람 판정이 어긋난 실제 사례(좌상단 아이콘 오탐, 광원 합성으로 인한 팔레트 거리 초과)
4) 실제 AI 이미지 생성 서비스(scene_01)에서 v1(3점)이 실패하고 프롬프트 수정 후 v1_r2(8점)로 개선된 과정과 모의 후보(PNG) vs 서비스(JPEG)의 차이점
전문 용어가 나오면 바로 쉬운 일상 비유로 풀어 설명해 주세요.
```

### 🇺🇸 English System Prompt
```text
Create an engaging Deep Dive technical podcast between two hosts: a seasoned Senior Software Architect and a friendly Mentor guiding a 3-month junior developer.
Focus on the 'codyssey_pilot (T01) Game Store Scene Card AI Asset Production, QA, and Selection Workflow'.
Make sure to cover these four concrete engineering highlights with relatable analogies and real numbers:
1) Why we use deterministic procedural seeds (4100 + i*10 + j) and deliberately preserve 3 negative test samples (size mismatch, SAMPLE watermark, missing bookshelf icon) without letting the checker read manifest hints.
2) How we caught a real bug in the AI-drafted lighting metric (top-left minus bottom-right was confounded by the vertical background gradient) and fixed it by comparing top-left vs top-right.
3) Real code-vs-human scoring discrepancies and why hybrid QA beats pure automation.
4) Comparing procedural PNG candidates against real AI image generation service JPEGs for scene_01, including how revising the failing v1 prompt (3/8) produced v1_r2 (8/8).
Explain every technical term (seed, Euclidean RGB distance, SHA-256, tie-breaking) in plain language before diving deeper.
```
