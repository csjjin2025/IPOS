# IPOS Project - Status

> 프로젝트 진행 상태 및 Next Actions 관리 문서

---

## 현재 Phase

**Phase 1: 설계** (2026-02-22 기준)

---

## 완료 항목 (Done)

| 날짜 | 항목 | 산출물 |
|------|------|--------|
| 2026-02-22 | PDF 연구 설계 문서 분석 | RQ1~RQ5 구조 파악 |
| 2026-02-22 | Fixed/Manipulated/Eval 구조 정리 | 3덩어리 분류표 |
| 2026-02-22 | 프롬프트 템플릿 세트 작성 | [prompt_templates.md](./prompt_templates.md) |
| 2026-02-22 | claude.md 작성 | [claude.md](./claude.md) |
| 2026-02-22 | PRD.md 작성 | [PRD.md](./PRD.md) |
| 2026-02-22 | status.md 작성 | 본 문서 |
| 2026-02-22 | issue.md 작성 | [issue.md](./issue.md) |

---

## 진행 중 (In Progress)

| 항목 | 담당 | 시작일 | 예상 완료 | 상태 |
|------|------|--------|----------|------|
| 실험 파이프라인 설계 검토 | - | 2026-02-22 | - | 대기 |

---

## Next Actions (실행 가능한 액션 Top 5)

### [Next 1] 데이터 수집 모듈 구현
- **목적**: yfinance, FRED, RSS 기반 컨텍스트 데이터 자동 수집
- **입력**: 종목 티커, 날짜 범위
- **출력**: X_numeric, X_quant, X_news, X_fundamental, X_macro
- **검증**: 단일 종목(AAPL) 1일치 데이터 수집 테스트
- **우선순위**: P0 (즉시)

### [Next 2] LLM 호출 모듈 구현
- **목적**: GPT 5.2 / Claude Sonnet 4.6 API 호출 및 응답 파싱
- **입력**: 프롬프트 템플릿 + 컨텍스트 데이터
- **출력**: 예측값(direction, return_range, confidence), 추론 텍스트
- **검증**: Style A 템플릿으로 AAPL 1회 예측 테스트
- **우선순위**: P0 (즉시)

### [Next 3] Regime 판정 로직 구현
- **목적**: Bull/Bear 시장 국면 자동 라벨링
- **입력**: 지수 종가 시계열
- **출력**: Regime = "Bull" | "Bear"
- **로직**: 종가 > 20일 이동평균 → Bull, else → Bear
- **검증**: KOSPI/NASDAQ 최근 30일 Regime 라벨링 테스트
- **우선순위**: P1 (이번 주)

### [Next 4] 평가 지표 계산 모듈 구현
- **목적**: MAE, RMSE, Directional Accuracy, Δk 계산
- **입력**: (예측값, 실제값) 쌍
- **출력**: 평가 지표 딕셔너리
- **검증**: 더미 데이터로 계산 정합성 테스트
- **우선순위**: P1 (이번 주)

### [Next 5] RQ1 파일럿 실험 설계서 작성
- **목적**: RQ1(Prompt Style Effect) 첫 파일럿 실험 계획
- **내용**:
  - 대상: AAPL, 삼성전자 (각 1종목)
  - 기간: 3일
  - 스타일: A, B, C 각 3회 반복
  - 예측 구간: 1D만
- **산출물**: 파일럿 실험 체크리스트
- **우선순위**: P1 (이번 주)

---

## Backlog (대기 항목)

| 항목 | 의존성 | 우선순위 |
|------|--------|----------|
| Numeric Encoder 아키텍처 결정 | Issue #001 결정 필요 | P2 |
| Fusion Layer 구현 | Numeric Encoder 완료 후 | P2 |
| Fixed Predictor f_θ 구현 | Fusion Layer 완료 후 | P2 |
| Ablation Hook 구현 (RQ2) | 데이터 수집 모듈 완료 후 | P2 |
| Multi-LLM 비교 로직 (RQ5) | LLM 호출 모듈 완료 후 | P3 |
| 결과 시각화 대시보드 | 본실험 시작 후 | P3 |

---

## 블로커 (Blockers)

| ID | 항목 | 상태 | 담당 | 해결 방안 |
|----|------|------|------|----------|
| - | 현재 블로커 없음 | - | - | - |

---

## 주간 목표 (Week of 2026-02-24)

- [ ] 데이터 수집 모듈 초안 완성
- [ ] LLM 호출 모듈 초안 완성
- [ ] RQ1 파일럿 실험 설계서 완성
- [ ] Issue #001~#003 결정 완료

---

## 메모

- API 비용 관리 필요: 일일 900 calls 예상, 월간 약 18,000 calls
- 실험 시작 전 파일럿(3일)으로 파이프라인 안정성 검증 필수
- Regime 판정은 지수 기준(KOSPI 지수, NASDAQ Composite)으로 하되, 개별 종목 기준 옵션도 고려

---

## 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0 | 2026-02-22 | 초기 버전 작성 |
