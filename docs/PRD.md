# IPOS — Product Requirements Document (PRD v2)

> Investment Prompt Optimization System
> 프롬프트를 최적화 가능한 변수로 다루는 LLM 기반 주가 예측 실험 파이프라인
> **버전**: 2.0 (2026-02-27, PDF 연구 설계 문서 v26.2.27 기반)

---

## 1. 프로젝트 개요

### 1.1 배경

기존 LLM 주가 예측 연구의 세 가지 한계:
1. 프롬프트 구조를 최적화 가능한 **실험 변수로 다루지 않음**
2. 시장 국면(Regime)에 따른 **조건부 상호작용 효과를 분석하지 않음**
3. 단일 LLM에 의존하여 **다중 모델 간 합의도·분기 양상을 검증하지 않음**

### 1.2 연구 목표

| 목표 | 설명 |
|------|------|
| 인과적 검증 | P_style과 P_context가 예측 오차에 미치는 인과적 효과 실증 |
| 조건부 효과 | 시장 국면(Regime)에 따른 프롬프트/컨텍스트 효과 변화 분석 |
| 모델 견고성 | 다중 LLM 간 합의 영역과 분기 영역 식별 |

### 1.3 연구 구조

```
Paper a. Controlled Prompt Experiment
├── Paper a-1: RQ1 + RQ2 (Stage 1: Optimization)
└── Paper a-2: RQ3 + RQ4 + RQ5 (Stage 2: Robustness)

Paper b. Auto Learning Prompt Optimization [미래 연구]
```

### 1.4 범위

- **In-Scope**: RQ1~RQ5 실험 파이프라인, 데이터 수집, 평가 시스템, 결과 분석
- **Out-of-Scope**: 실시간 트레이딩 시스템, 백테스트 시뮬레이션, 포트폴리오 최적화, Paper b 구현

---

## 2. Research Questions

### Stage 1 — Optimization (Paper a-1)

#### RQ1: Prompt Style Effect (프롬프트 스타일 효과)

> 프롬프트를 최적화하면, 동일한 예측 모델에서도 다음 시점 주가 예측 오차를 유의미하게 줄일 수 있는가?

- **수식**: `Ŷ_{t+1} = f_θ(X_numeric^{(t-L:t)}, X_LLM^{(t)}(P_style))`
- **핵심 변수**: `P_style` (A/B/C)
- **고정 조건**: 동일 컨텍스트 조합, 동일 모델 f_θ, 동일 자산·예측구간
- **분석 지표**: `ΔV = V_baseline - V_prompt`

#### RQ2: Context Contribution (컨텍스트 기여도)

> 컨텍스트(Quant·News·Fundamental·Macro)가 프롬프트의 주가 예측 성능 개선에 실제로 얼마나, 어떤 순서로 기여하는가?

- **수식**: `Δk = L(X_LLM^{1:k-1}) - L(X_LLM^{1:k})`
- **방법**: Ablation — Full → -News → -Fundamental → -Macro → Quant-only
- **분석 지표**: `Δk` (양수 = 기여, 음수 = 성능 저하)

**→ Stage 1 출력: Best P_style & Context 조합 선정**

### Stage 2 — Robustness (Paper a-2)

#### RQ3: Market-Regime Sensitivity (시장 국면 민감도)

> 프롬프트 품질과 구조화 수준의 효과는 시장 국면이나 시장 유형(미국·한국)에 따라 다르게 나타나는가?

- **수식**: `Corr_m(Quality(P_t), L(Y_{t+1}, Ŷ_{t+1}) | Regime = r)`
- **핵심 변수**: `Regime = r ∈ {Bull, Bear} × {KOSPI, NASDAQ}`

#### RQ4: Context × Regime Interaction (컨텍스트 × 국면 상호작용)

> 컨텍스트 구성에 따른 프롬프트 주가 예측 개선 효과는 시장 국면에 따라 달라지는가?

- **수식**: `ΔM_{k,r} = M(X_numeric, X_LLM^{(k)} | r) - M(X_numeric, X_LLM^{(k-1)} | r)`
- **분석**: `InteractionEffect = Δk,Bull - Δk,Bear`

#### RQ5: Multi-LLM Consensus/Diversity (다중 LLM 합의·다양성)

> 동일한 입력 조건 하에서 다중 LLM의 예측 결과가 얼마나 구조적으로 수렴하거나 분기하는가?

- **수식**: `Corr(Ŷ^{(1)}, ..., Ŷ^{(K)}) ↑  ∧  Var(Ŷ^{(k)}) > 0`
- **LLM**: GPT-4o, Claude Sonnet 4.6

---

## 3. 실험 설계

### 3.1 2-Phase 구조

```
Phase 1 (RQ1 + RQ2): Stage 1 Optimization
─────────────────────────────────────────────
목적: 프롬프트 형식/컨텍스트가 예측 오차에 영향을 주는가?
변수: P_style (A/B/C) × P_context (5가지 조합)
고정: Regime 무시, 단일 LLM

Phase 2 (RQ3 + RQ4 + RQ5): Stage 2 Robustness
─────────────────────────────────────────────
목적: 시장 국면과 LLM 모델에 따라 효과가 달라지는가?
변수: Regime (Bull/Bear) × Market (KOSPI/NASDAQ) × LLM_k
기반: Phase 1의 Best P_style & Context 조합 사용
```

### 3.2 변수 구조

#### Fixed (고정 변수)

| 변수 | 정의 | 값 |
|------|------|-----|
| f_θ | 예측 모델 | LLM 직접 출력 (파라미터 고정) |
| X_numeric | 수치 시계열 | t-L:t, L=20 거래일 |
| Δt | 예측 구간 | 4H-1, 4H-2, 1D (3단위) |
| 종목 풀 | 대상 자산 | KOSPI 10 + NASDAQ 10 = 20종목 |

#### Manipulated (조작 변수)

| 변수 | 정의 | 수준 | RQ |
|------|------|------|-----|
| P_style | 프롬프트 스타일 | A(Compact) / B(Structured) / C(Scenario-CoT) | RQ1 |
| P_context | 컨텍스트 조합 | Full / -News / -Fund / -Macro / Quant-only | RQ2 |
| Regime | 시장 국면 | Bull(종가>MA20) / Bear(종가<MA20) | RQ3, RQ4 |
| Market Type | 시장 유형 | KOSPI / NASDAQ | RQ3, RQ4 |
| LLM_k | LLM 모델 | GPT-4o, Claude Sonnet 4.6 | RQ5 |

#### Eval (평가 지표)

| 지표 | 수식 | 설명 | RQ |
|------|------|------|----|
| MAE | `|Y - Ŷ|` | 평균 절대 오차 | 전 RQ |
| RMSE | `√(Y - Ŷ)²` | 평균 제곱근 오차 | 전 RQ |
| Directional Accuracy | `sign(Y) == sign(Ŷ)` | 방향 일치율 | 전 RQ |
| Δk | `V(X^{1:k-1}) - V(X^{1:k})` | 컨텍스트 한계 기여도 | RQ2, RQ4 |
| Corr(Quality, V \| r) | Pearson r | 국면별 품질-손실 상관 | RQ3 |
| Corr(Ŷ^{(k)}) | Pearson r matrix | 모델 간 합의도 | RQ5 |
| Var(Ŷ^{(k)}) | Variance | 모델 간 다양성 | RQ5 |

### 3.3 실험 파라미터 (PDF v26.2.27 기준)

| 항목 | 값 |
|------|-----|
| 실험 기간 | 2026년 3월 1일 ~ 31일 (1개월) |
| 거래일 | KOSPI 21일, NASDAQ 22일 |
| 시장 | KOSPI + NASDAQ |
| 종목 수 | 20종목 (각 시장 상위5 + 하위5) |
| 예측 단위 | 4H-1 (09:00→13:00), 4H-2 (13:00→Close), 1D (Close→Next Close) |
| LLM | GPT-4o, Claude Sonnet 4.6 |
| 단일 LLM 일일 호출량 | 900 calls/day |
| 단일 LLM 월간 호출량 | **19,800 calls/month** ← 정정 (구버전 18,000은 오기) |
| 2 LLM (RQ5) | 39,600 calls/month |

**API 호출량 산출식**: 20종목 × 3단위 × 3스타일 × 5컨텍스트 = 900/day

### 3.4 Intraday Execution Protocol

| 시점 | 수집 데이터 | 예측 대상 |
|------|-----------|---------|
| 09:00 | t 직전까지의 모든 데이터 | 4H-1: 13:00 Close 예측 |
| 13:00 | 오전장 데이터 포함 업데이트 | 4H-2: 장마감 Close 예측 |
| Close | 당일 전체 데이터 | 1D: 다음 날 Close 예측 |

### 3.5 종목 리스트

| 분류 | 종목 |
|------|------|
| NASDAQ 상위 5 | AAPL, MSFT, NVDA, AMZN, META |
| NASDAQ 하위 5 | RIVN, SNAP, PLTR, COIN, ZM |
| KOSPI 상위 5 | 삼성전자, SK하이닉스, 현대차, 삼성바이오로직스, LG에너지솔루션 |
| KOSPI 하위 5 | 한화오션, 두산로보틱스, HLB, 에코프로비엠, 카카오게임즈 |

---

## 4. 컨텍스트 정의

### 4.1 Context 유형 및 데이터 스펙

| Context | 지표 | 계산식 | 데이터 소스 | 수집 시점 | 고정 여부 |
|---------|------|--------|-----------|----------|----------|
| Quant | 1D return | `P_t/P_{t-1} - 1` | yfinance | t 직전 | 변동 |
| Quant | 5D return | `P_t/P_{t-5} - 1` | yfinance | t 직전 | 변동 |
| Quant | RSI(14) | Wilder RSI | yfinance | t 직전 | 변동 |
| Quant | Volume ratio | `Vol_t / avg(Vol_{20d})` | yfinance | t 직전 | 변동 |
| Quant | Price vs MA20 | `(P_t - MA20) / MA20` | yfinance | t 직전 | 변동 |
| News | NewsScore | `(1/5)Σ Sentiment_i` (-1~+1) | KR: NAVER RSS / US: Yahoo RSS | t 직전 | 변동 |
| News | NewsIntensity | `log(1 + n_articles)` | RSS | t 직전 | 변동 |
| Fundamental | EPS Surprise | `(Actual - Estimate) / |Estimate|` | KR: DART API / US: yfinance | 발표일 기준 | 준고정 |
| Fundamental | Fwd P/E, D/E ratio | - | yfinance | 발표일 기준 | 준고정 |
| Macro | 10Y Yield Δ | `Yield_t - Yield_{t-1}` | FRED (DGS10) | 일단위 | 변동 |
| Macro | VIX_z | `(VIX_t - μ) / σ` | yfinance (^VIX) | 일단위 | 변동★ |
| Macro | Index 1D return | `I_t/I_{t-1} - 1` | yfinance | 일단위 | 변동 |

> ★ VIX/RSI는 **Regime 라벨링 전용 메타데이터** — LLM 프롬프트 직접 입력 금지 (RQ3 교란 방지)

### 4.2 Regime 정의

| Regime | 정량 기준 | 데이터 소스 |
|--------|----------|-----------|
| Bull | 지수 종가 > 20일 이동평균 | yfinance (^KS11, ^IXIC) |
| Bear | 지수 종가 < 20일 이동평균 | yfinance |
| Fear (메타) | VIX > 20 | FRED / yfinance |
| Greed (메타) | RSI(지수) > 60 | TA 계산 |

> Quant context = 개별 종목 기준 / Regime = 지수 기준 (혼동 주의)

### 4.3 데이터 미수집 처리 정책

| 상황 | 처리 방식 | 이유 |
|------|---------|------|
| 뉴스 없는 날 | `[NEWS]` 블록 전체 미포함 (`available=False`) | N/A 주입 시 LLM이 정보 부재를 신호로 오용 가능 |
| 실적 발표 90일 초과 | `[FUNDAMENTAL]` 블록 미포함 | 오래된 실적은 단기 예측 기여도 노이즈 |
| FRED API 장애 | 전일 데이터 fallback + 로그 기록 | 실험 연속성 유지 |
| yfinance 오류 | ValueError 발생 → 해당 날짜 스킵 + 경고 로그 | 실험 무결성 유지 |

---

## 5. 프롬프트 스타일 정의

### Style A: Compact (간결형)

```
Predict the next {Δt} return of {Ticker}.
Each section must be within 2 sentences.
Output: Direction / Return Range / Confidence
```

### Style B: Structured (구조화형)

```
For each section provide:
1. [indicator]:[val]→[interp]
2. [Bull/Bear/Neutral], mag:[%]
3. Risk:[cond]→[consequence]
```

### Style C: Scenario-CoT (시나리오 추론강화형)

```
Step1: Identify most influential factor.
Step2: Construct exactly 2 scenarios.
Step3: Assign probabilities (sum=100%).
```

### RQ2 컨텍스트 Ablation 버전

| 버전 | 포함 컨텍스트 | 제거 컨텍스트 | 산출 |
|------|-------------|-------------|------|
| Full | Q + N + F + M | 없음 | 기준 손실 |
| -News | Q + F + M | News | Δk |
| -Fundamental | Q + N + M | Fundamental | Δk |
| -Macro | Q + N + F | Macro | Δk |
| Quant-only | Q | N + F + M | Δk |

---

## 6. 시스템 아키텍처

### 6.1 Controlled Prompt-Context Evaluation Framework

```
[Front: UserQuery]               [Back: Pipeline]
   │                                   │
   │  "Style A / B / C"                ↓
   │  "Predict {Δt} return of       [Query-Aware Prompt Constructor]
   │   {Ticker}"                     P_style: 표현/형식/사고깊이
   │                                 P_context: 포함할 컨텍스트 규칙
   │                                 목적: 예측 오차 최소화 P* 탐색
   │                                    │
   ↓                                    ↓
[Multi-Context Acquisition]      [LLM-based Context Encoder]
├── X_numeric (yfinance)         ─ 입력: P_t + contexts
├── X_quant (yfinance)           ─ 출력: X_LLM(P_style/P_context)
├── X_news (RSS + FinBERT)       ─ AblationHook: 컨텍스트 1개씩 추가/제거
├── X_fundamental (DART/Yahoo)      │
└── X_macro (FRED + yfinance)        ↓
                                 [Numeric Encoder]
                                 ─ 입력: X_numeric(t-L:t)
                                 ─ 출력: h_num
                                    │
                                    ↓
                                 [Fusion Layer]
                                 h = concat(h_num, h_LLM)
                                    │
                                    ↓
                                 [Predictor f_θ (Fixed)]
                                 Ŷ_{t+1} = f_θ(h)
                                    │
                                    ↓
                                 [Loss / Evaluation]
                                 V(Y_{t+1}, Ŷ_{t+1})
                                    │
                              ┌─────┴──────────┬──────────────┬─────────────┐
                              ↓                ↓              ↓             ↓
                         [Track A]        [Track B]      [Track C]    [Track D]
                         RQ2 Ablation   RQ3 Regime     RQ4 Ctx×Regime  RQ5 Multi-LLM
                         Δk             Corr(Q,V|r)    ΔM_{k,r}        Corr/Var(Ŷ^k)
```

### 6.2 Track 분기 상세

| Track | RQ | 분석 내용 | 핵심 출력 |
|-------|-----|----------|---------|
| Track A | RQ2 | 컨텍스트 k개까지 누적(X_LLM^{1:k})하며 성능 변화 측정 | Δk, 순서 효과 |
| Track B | RQ3 | Regime 라벨링 후 Corr(Quality, Loss \| Regime) 계산 | 국면별 상관계수 |
| Track C | RQ4 | 국면 조건 하에서 Δk 재계산, Bull-Bear 차이 비교 | 상호작용 효과 |
| Track D | RQ5 | 동일 조건 K개 LLM 예측값 비교, Corr/Var 계산 | 합의·분기 영역 |

---

## 7. 데이터 스키마

### 7.1 Prediction Log (실험 로그)

| 컬럼 | 타입 | 설명 |
|------|------|------|
| date | DATE | 예측 일자 |
| time | TIME | 예측 시점 (09:00, 13:00, Close) |
| market | VARCHAR | KOSPI / NASDAQ |
| ticker | VARCHAR | 종목 티커 |
| delta_t | VARCHAR | 4H-1, 4H-2, 1D |
| regime | VARCHAR | bull / bear |
| p_style | VARCHAR | compact, structured, scenario |
| context_version | VARCHAR | full, -news, -fundamental, -macro, quant-only |
| llm_model | VARCHAR | gpt-4o, claude-sonnet-4.6 |
| prediction | FLOAT | 예측 수익률 (return_mid) |
| actual | FLOAT | 실제 수익률 |
| mae | FLOAT | |prediction - actual| |
| direction_match | BOOLEAN | 방향 일치 여부 |
| news_available | BOOLEAN | 당일 뉴스 수집 여부 (RQ2 flag) |
| fundamental_available | BOOLEAN | 실적 데이터 수집 여부 (RQ2 flag) |
| confidence | FLOAT | LLM 신뢰도 (0~1) |

### 7.2 Context Log (컨텍스트 원본)

| 컬럼 | 타입 | 설명 |
|------|------|------|
| date | DATE | 수집 일자 |
| ticker | VARCHAR | 종목 티커 |
| context_type | VARCHAR | quant, news, fundamental, macro |
| raw_data | JSON | 원본 지표값 |
| block_text | TEXT | LLM에 주입된 텍스트 블록 |
| available | BOOLEAN | 데이터 수집 성공 여부 |

---

## 8. 쿼리 예시

| RQ | 실험 목적 | 예시 쿼리 | 변경 요소 | 고정 요소 |
|----|--------|---------|---------|---------|
| RQ1 | 스타일 효과 | Style A: "AAPL의 1D 수익률을 간단히 예측해줘." | P_style | 자산, Δt, context |
| RQ1 | | Style C: "시나리오 2개와 확률을 제시해줘." | P_style | 동일 |
| RQ2 | 컨텍스트 기여 | "뉴스는 제외하고 예측해줘." | 포함/제외 컨텍스트 | 자산, Δt, P_style |
| RQ2 | | "수치 정보만 사용해서 예측해줘." | 포함 컨텍스트 | 동일 |
| RQ3 | 국면 민감도 | "현재는 상승장이라고 가정하고 예측해줘." | Regime 가정 | 동일 쿼리 구조 |
| RQ4 | 컨텍스트×국면 | "현재는 하락장이다. 뉴스는 제외하고 예측해줘." | 국면 + 컨텍스트 동시 | 자산, Δt |
| RQ5 | 다중 LLM 합의 | (동일 쿼리, LLM 모델만 교체) | LLM_k | 쿼리 완전 동일 |

---

## 9. Statistical Plan

| 분석 유형 | 지표 | 용도 |
|---------|------|------|
| 기술 통계 | MAE, RMSE, Directional Accuracy | 전 RQ 기본 성능 |
| Regime별 상관 | Corr(Quality, V \| r) | RQ3 |
| 한계 기여도 비교 | Δk 비교, 순서 효과 | RQ2 |
| 상호작용 분석 | Δk,Bull vs Δk,Bear | RQ4 |
| 다중 LLM 비교 | Corr(Ŷ^(1),...,Ŷ^(K)), Var(Ŷ^(k)) | RQ5 |

---

## 10. 성공 기준

### 10.1 실험 완료 기준

- [ ] RQ1~RQ5 각 실험에 대해 통계적 유의미한 샘플 수 확보
- [ ] 조건당 최소 20회 이상 반복 실험
- [ ] 데이터 수집 누락률 < 5%

### 10.2 품질 기준

- [ ] Look-ahead bias 0% (t+1 데이터를 t 시점에서 사용 금지)
- [ ] API 호출 실패율 < 2%
- [ ] VIX/RSI가 프롬프트에 직접 주입되지 않음 (Regime 라벨링 전용 유지)

---

## 11. 리스크 및 완화 방안

| 리스크 | 영향 | 완화 방안 |
|--------|------|----------|
| API 비용 초과 | 예산 과다 지출 | 일일 900 calls 모니터링, 컨텍스트 캐싱 |
| News RSS 수집 실패 | RQ2 뉴스 컨텍스트 누락 | available=False flag, 더미 주입 금지 |
| FRED API 장애 | 매크로 컨텍스트 누락 | 전일 데이터 fallback, 로그 기록 |
| LLM 응답 파싱 실패 | 예측값 손실 | 재시도 2회 후 해당 날짜 스킵 |
| 시장 휴장일 | 데이터 공백 | yfinance 거래일 필터 적용 |
| LLM API 버전 변경 | 실험 중단 | 버전 고정 (model="gpt-4o", "claude-sonnet-4-20250514") |

---

## 12. 마일스톤

| Phase | 기간 | 목표 | 산출물 |
|-------|------|------|--------|
| Phase 1: 설계 | 2026-02-22 ~ 02-28 | PRD, 프롬프트 템플릿, 기본 파이프라인 | CLAUDE.md, PRD.md, src/ |
| Phase 2: 구현 완성 | 2026-02-28 ~ 03-07 | News RSS, FRED API, 파일럿 | 완성된 data_collector.py |
| Phase 3: 파일럿 | 2026-03-01 ~ 03-07 | 3일 파일럿 (AAPL, 삼성전자) | 파일럿 결과 리포트 |
| Phase 4: 본실험 | 2026-03-01 ~ 03-31 | RQ1~RQ5 전체 실험 | results/ JSON |
| Phase 5: 분석 | 2026-04-01 ~ 04-14 | 통계 분석, 시각화 | 논문 초안 |

---

## 13. 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0 | 2026-02-22 | 초기 버전 작성 |
| 2.0 | 2026-02-27 | PDF v26.2.27 기반 전면 개정. API 호출량 정정(18,000→19,800), 2-Phase 구조 명시, 컨텍스트 스펙 상세화, Intraday 프로토콜 추가, 데이터 미수집 처리 정책 추가 |
