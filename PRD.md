# IPOS - Product Requirements Document (PRD)

> Investment Prompt Optimization System - 프롬프트를 최적화 가능한 변수로 다루는 LLM 기반 주가 예측 실험 시스템

---

## 1. 프로젝트 개요

### 1.1 배경
기존 LLM-주가 예측 연구들은 프롬프트 구조를 최적화 가능한 실험 변수로 다루지 않았으며, 시장 국면에 따른 조건부 상호작용 효과를 체계적으로 분석하지 않는다. 또한 대부분 단일 LLM에 의존하여 다중 모델 간 예측의 합의도나 분기 양상을 비교·검증하지 않는다.

### 1.2 목표
1. 프롬프트 스타일(P_style)과 컨텍스트 구성(P_context)이 예측 오차에 미치는 인과적 효과 검증
2. 시장 국면(Regime)에 따른 조건부 효과 분석
3. 다중 LLM 간 합의/분기 영역 식별

### 1.3 범위
- **In-Scope**: RQ1~RQ5 실험 파이프라인, 데이터 수집, 평가 시스템
- **Out-of-Scope**: 실시간 트레이딩 시스템, 백테스트 시뮬레이션, 포트폴리오 최적화

---

## 2. Research Questions

| RQ | 질문 | Stage | 핵심 변수 |
|----|------|-------|----------|
| RQ1 | 프롬프트 스타일이 예측 오차에 영향을 주는가? | Optimization | P_style |
| RQ2 | 컨텍스트의 한계 기여도는 얼마인가? | Optimization | P_context, Δk |
| RQ3 | 프롬프트 효과가 시장 국면에 따라 달라지는가? | Robustness | Regime |
| RQ4 | 컨텍스트 기여도가 시장 국면에 따라 달라지는가? | Robustness | Context × Regime |
| RQ5 | 다중 LLM 간 합의/분기 영역이 존재하는가? | Robustness | LLM_k |

---

## 3. 실험 설계

### 3.1 변수 구조

#### Fixed (고정 변수)
| 변수 | 정의 | 값 |
|------|------|-----|
| f_θ | 예측 모델 | 고정 (파라미터 θ 불변) |
| X_numeric | 수치 시계열 | t-L:t 구간 가격/거래량/변동성 |
| Δt | 예측 구간 | 4H-1, 4H-2, 1D |
| 종목 풀 | 대상 자산 | KOSPI 10종목 + NASDAQ 10종목 |

#### Manipulated (조작 변수)
| 변수 | 정의 | 수준 | 관련 RQ |
|------|------|------|--------|
| P_style | 프롬프트 스타일 | A(간결) / B(구조화) / C(시나리오) | RQ1 |
| P_context | 컨텍스트 조합 | Full / -News / -Fund / -Macro / Quant-only | RQ2 |
| Regime | 시장 국면 | Bull / Bear | RQ3, RQ4 |
| Market Type | 시장 유형 | KOSPI / NASDAQ | RQ3, RQ4 |
| LLM_k | LLM 모델 | GPT 5.2, Claude Sonnet 4.6 | RQ5 |

#### Eval (평가 지표)
| 지표 | 수식 | 설명 |
|------|------|------|
| MAE | \|Y - Ŷ\| | 평균 절대 오차 |
| RMSE | √(Y - Ŷ)² | 평균 제곱근 오차 |
| Directional Accuracy | sign(Y) == sign(Ŷ) | 방향 일치율 |
| Δk | V(X^{1:k-1}) - V(X^{1:k}) | k번째 컨텍스트 한계 기여도 |
| Corr(Quality, V \| r) | - | 국면별 품질-손실 상관 |
| Corr(Ŷ^{(k)}) | - | 모델 간 합의도 |
| Var(Ŷ^{(k)}) | - | 모델 간 다양성 |

### 3.2 실험 파라미터

| 항목 | 값 |
|------|-----|
| 실험 기간 | 2026년 3월 1일 ~ 3월 31일 (1개월) |
| 거래일 | KOSPI 21일, NASDAQ 22일 |
| 시장 | KOSPI + NASDAQ |
| 종목 수 | 20종목 (각 시장 상위5 + 하위5) |
| 예측 단위 | 4H-1 (09:00→13:00), 4H-2 (13:00→Close), 1D |
| LLM | GPT 5.2, Claude Sonnet 4.6 |
| 일일 호출량 | ~900 calls/day |
| 월간 호출량 | ~18,000 calls/month |

### 3.3 종목 리스트

**NASDAQ 상위 5종목:** AAPL, MSFT, NVDA, AMZN, META
**NASDAQ 하위 5종목:** RIVN, SNAP, PLTR, COIN, ZM
**KOSPI 상위 5종목:** 삼성전자, SK하이닉스, 현대차, 삼성바이오로직스, LG에너지솔루션
**KOSPI 하위 5종목:** 한화오션, 두산로보틱스, HLB, 에코프로비엠, 카카오게임즈

---

## 4. 컨텍스트 정의

### 4.1 Context 유형

| Context | 지표 | 계산식 | 데이터 소스 | 수집 시점 |
|---------|------|--------|-----------|----------|
| Quant | 1D return | (P_t / P_{t-1}) - 1 | yfinance | t 직전 |
| News | NewsScore | (1/5) Σ Sentiment_i | RSS 5건 | t 직전 |
| News | NewsIntensity | log(1 + News_n) | RSS | t 직전 |
| Fundamental | EPS Surprise | (Actual - Estimate) / \|Estimate\| | Yahoo API | 발표일 기준 |
| Macro | Yield Δ | Yield_t - Yield_{t-1} | FRED | 일단위 |
| Macro | VIX_z | (VIX_t - μ) / σ | FRED | 일단위 |
| Macro | RSI | 기술적 분석 | TA 계산 | 일단위 |

### 4.2 Regime 정의

| Regime | 정량 기준 | 데이터 소스 |
|--------|----------|-----------|
| Bull | 지수 종가 > 20일 이동평균 | yfinance |
| Bear | 지수 종가 < 20일 이동평균 | yfinance |
| Fear | VIX > 20 | FRED |
| Greed | RSI > 60 | TA 계산 |

---

## 5. 프롬프트 스타일 정의

### Style A: Compact (간결형)
```
"Predict the next {Δt} return of {Ticker}.
Each section must be within 2 sentences."
```

### Style B: Structured (구조화형)
```
"For each section provide:
1. Two signals
2. Expected impact
3. One risk"
```

### Style C: Scenario-CoT (시나리오 추론형)
```
"Provide two scenarios with probabilities (sum=100%)."
```

---

## 6. 시스템 아키텍처

### 6.1 파이프라인 구조

```
[Front-End: User Query]
     │
     ▼
[Query Parser] → UserQuery(Q_t)
     │
     ▼
[Query-Aware Prompt Constructor]
├── P_style 선택
└── P_context 구성
     │
     ▼
[Multi-Context Acquisition]
├── X_numeric (yfinance)
├── X_quant (yfinance)
├── X_news (RSS)
├── X_fundamental (Yahoo API)
└── X_macro (FRED)
     │
     ▼
[LLM-based Context Encoder]
├── 입력: P_t + contexts
└── 출력: X_LLM(P_style/P_context)
     │
     ▼
[Numeric Encoder / Feature Builder]
├── 입력: X_numeric(t-L:t)
└── 출력: h_num
     │
     ▼
[Fusion Layer]
h = concat(h_num, h_LLM)
     │
     ▼
[Predictor f_θ (Fixed)]
Ŷ_{t+1} = f_θ(h)
     │
     ▼
[Loss / Evaluation]
V(Y_{t+1}, Ŷ_{t+1})
```

### 6.2 Ablation Hook (RQ2)
컨텍스트를 1개씩 추가/제거하며 성능 변화 측정
- Full → -News → -Fundamental → -Macro → Quant-only

### 6.3 Track 분기

| Track | 목적 | 분석 내용 |
|-------|------|----------|
| Track A | Context Contribution (RQ2) | Δk 계산, 순서 효과 |
| Track B | Regime Sensitivity (RQ3) | Corr(Quality, V \| Regime) |
| Track C | Context × Regime (RQ4) | Δk,r 상호작용 효과 |
| Track D | Multi-LLM (RQ5) | Corr/Var(Ŷ^k) |

---

## 7. 데이터 스키마

### 7.1 Prediction Log Schema

| 컬럼 | 타입 | 설명 |
|------|------|------|
| date | DATE | 예측 일자 |
| time | TIME | 예측 시점 (09:00, 13:00, Close) |
| market | VARCHAR | KOSPI / NASDAQ |
| ticker | VARCHAR | 종목 티커 |
| delta_t | VARCHAR | 4H-1, 4H-2, 1D |
| regime | VARCHAR | Bull / Bear |
| p_style | VARCHAR | A, B, C |
| context_version | VARCHAR | Full, -News, -Fund, -Macro, Quant-only |
| llm_model | VARCHAR | gpt-5.2, claude-sonnet-4.6 |
| prediction | FLOAT | 예측 수익률 |
| actual | FLOAT | 실제 수익률 |
| mae | FLOAT | MAE |
| direction_match | BOOLEAN | 방향 일치 여부 |

### 7.2 Context Log Schema

| 컬럼 | 타입 | 설명 |
|------|------|------|
| date | DATE | 수집 일자 |
| ticker | VARCHAR | 종목 티커 |
| context_type | VARCHAR | quant, news, fundamental, macro |
| raw_data | JSON | 원본 데이터 |
| processed_data | JSON | 전처리된 데이터 |

---

## 8. 성공 기준

### 8.1 실험 완료 기준
- [ ] RQ1~RQ5 각 실험에 대해 통계적 유의미한 샘플 수 확보
- [ ] 모든 조합에 대해 최소 20회 이상 반복 실험
- [ ] 데이터 수집 누락률 < 5%

### 8.2 품질 기준
- [ ] Look-ahead bias 0%
- [ ] API 호출 실패율 < 2%
- [ ] 데이터 정합성 검증 통과

---

## 9. 리스크 및 제약

| 리스크 | 영향 | 완화 방안 |
|--------|------|----------|
| API 비용 초과 | 예산 초과 | 호출량 모니터링, 캐싱 |
| 데이터 수집 실패 | 실험 누락 | 재시도 로직, 백업 소스 |
| LLM 응답 지연 | 실시간 예측 지연 | 타임아웃 설정, 비동기 처리 |
| 시장 휴장 | 데이터 공백 | 휴장일 처리 로직 |

---

## 10. 마일스톤

| Phase | 기간 | 산출물 |
|-------|------|--------|
| Phase 1: 설계 | 2월 3~4주 | PRD, 프롬프트 템플릿, 스키마 |
| Phase 2: 구현 | 2월 4주 ~ 3월 1주 | 데이터 수집기, LLM 호출기, 평가기 |
| Phase 3: 파일럿 | 3월 1주 | 파일럿 실험 (3일) |
| Phase 4: 본실험 | 3월 1~31일 | 전체 실험 수행 |
| Phase 5: 분석 | 4월 1~2주 | 결과 분석, 논문 작성 |

---

## 11. 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0 | 2026-02-22 | 초기 버전 작성 |

---

## 부록

### A. 쿼리 예시

| RQ | 쿼리 예시 |
|----|----------|
| RQ1 | "AAPL의 향후 1D 수익률을 간단히 요약해서 예측해줘." (Style A) |
| RQ1 | "AAPL의 향후 1D 수익률을 예측해줘. 시나리오 2개와 확률을 제시해줘." (Style C) |
| RQ2 | "뉴스는 제외하고 AAPL 예측해줘." |
| RQ3 | "현재는 상승장이라고 가정하고 예측해줘." |
| RQ5 | (동일 쿼리, LLM만 교체) |

### B. 관련 파일

- [prompt_templates.md](./prompt_templates.md): 프롬프트 템플릿 상세
- [claude.md](./claude.md): Claude Code 컨텍스트
- [status.md](./status.md): 진행 상태
- [issue.md](./issue.md): 미결 이슈
