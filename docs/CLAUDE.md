# CLAUDE.md

This file provides guidance to Claude Code when working with the IPOS pipeline in this repository.

---

## Project Overview

**IPOS (Investment Prompt Optimization System)** — LLM 기반 주가 예측에서 프롬프트 구조를 최적화 가능한 실험 변수로 다루는 연구 파이프라인.

**핵심 가설**: 동일한 LLM과 데이터 조건에서도 프롬프트 스타일(P_style)과 컨텍스트 구성(P_context)에 따라 예측 오차가 유의미하게 달라진다.

**참고 문서**: `#2_A Study on Investment Prompt Optimization System(IPOS)_26.2.27.pdf`

---

## Commands

```bash
# 의존성 설치
pip install -r requirements.txt

# 파일럿 실험 실행 (Mock LLM, API 키 불필요)
python -m src.pipeline

# 개별 모듈 직접 테스트
python -m src.data_collector     # Quant + Macro 데이터 수집 테스트
python -m src.regime_detector    # NASDAQ/KOSPI Regime 판정 테스트
python -m src.prompt_builder     # 프롬프트 빌드 테스트
python -m src.llm_client         # Mock LLM 응답 테스트

# 전체 테스트 실행
pytest tests/ -v

# 특정 테스트만 실행
pytest tests/test_pipeline.py::TestEvaluator -v
pytest tests/test_pipeline.py::TestConfig::test_tickers_count -v
```

---

## Architecture

### Research Questions (RQ)

| RQ | 질문 | Stage | 핵심 변수 | Phase |
|----|------|-------|----------|-------|
| RQ1 | 프롬프트 스타일이 예측 오차에 영향을 주는가? | Optimization | P_style (A/B/C) | Phase 1 |
| RQ2 | 컨텍스트의 한계 기여도는 얼마인가? | Optimization | P_context, Δk | Phase 1 |
| RQ3 | 프롬프트 효과가 시장 국면에 따라 달라지는가? | Robustness | Regime (Bull/Bear) | Phase 2 |
| RQ4 | 컨텍스트 기여도가 시장 국면에 따라 달라지는가? | Robustness | Context × Regime | Phase 2 |
| RQ5 | 다중 LLM 간 합의/분기 영역이 존재하는가? | Robustness | LLM_k | Phase 2 |

### Experiment Design: Fixed / Manipulated / Eval

| 구분 | 변수 | 값 |
|------|------|-----|
| **Fixed** | f_θ(예측모델) | LLM 직접 출력 사용 (파라미터 고정) |
| **Fixed** | X_numeric | t-L:t 구간 가격/거래량 시계열 (L=20일) |
| **Fixed** | Δt | 4H-1, 4H-2, 1D |
| **Fixed** | 종목 풀 | KOSPI 10종목 + NASDAQ 10종목 |
| **Manipulated** | P_style | A(간결) / B(구조화) / C(시나리오-CoT) |
| **Manipulated** | P_context | Full / -News / -Fund / -Macro / Quant-only |
| **Manipulated** | Regime | Bull / Bear (지수 종가 vs 20일 MA) |
| **Manipulated** | LLM_k | GPT-4o / Claude Sonnet 4.6 |
| **Eval** | MAE, RMSE | 수치 예측 오차 |
| **Eval** | Directional Accuracy | 방향 예측 일치율 |
| **Eval** | Δk | k번째 컨텍스트 한계 기여도 |
| **Eval** | Corr(Quality, V \| r) | 국면별 품질-손실 상관 |
| **Eval** | Corr/Var(Ŷ^k) | 다중 LLM 합의/다양성 |

### Core Formulas

```
# 예측 함수
Ŷ_{t+1} = f_θ(X_numeric^{(t-L:t)}, X_LLM^{(t)}(P_style/P_context))

# RQ1: 최적 프롬프트
P*_t = arg min_p L(Y_{t+1}, f_θ(..., X_LLM^{(t)}(P_style)))

# RQ2: 컨텍스트 한계 기여도
Δk = L(X_LLM^{1:k-1}) - L(X_LLM^{1:k})

# RQ3: 국면별 품질-손실 상관
Corr_m(Quality(P_t), L(Y_{t+1}, Ŷ_{t+1}) | Regime = r)

# RQ4: 컨텍스트 × 국면 상호작용
ΔM_{k,r} = M(X_numeric, X_LLM^{(k)} | Regime=r) - M(X_numeric, X_LLM^{(k-1)} | Regime=r)

# RQ5: 다중 LLM 합의/다양성
Corr(Ŷ^{(1)}, ..., Ŷ^{(K)}) ↑  ∧  Var(Ŷ^{(k)}) > 0
```

### Code Structure

```
src/
├── config.py            # Enum 정의 (PromptStyle, ContextType, Regime, DeltaT)
│                        #   + TickerConfig, ExperimentConfig, APIConfig
├── data_collector.py    # Multi-Context Acquisition
│                        #   ✅ X_numeric (yfinance)
│                        #   ✅ X_quant (1D return, RSI, vol ratio, MA diff)
│                        #   ⚠️  X_news (더미 반환 → feedparser+FinBERT 구현 필요)
│                        #   ⚠️  X_fundamental (yfinance .info 기반, earnings_dates 미구현)
│                        #   ⚠️  X_macro (VIX만 yfinance → FRED 10Y yield 미구현)
├── prompt_builder.py    # Query-Aware Prompt Constructor
│                        #   ✅ Style A (Compact), B (Structured), C (Scenario-CoT)
│                        #   ✅ Context 블록 선택적 포함/제외 (Ablation)
│                        #   ✅ Regime 가정 삽입 (RQ3용)
├── llm_client.py        # LLM API 클라이언트
│                        #   ✅ OpenAIClient (GPT-4o)
│                        #   ✅ AnthropicClient (claude-sonnet-4-20250514)
│                        #   ✅ MockLLMClient (테스트용)
│                        #   ✅ PredictionResult 파싱 (Direction/Return/Confidence)
├── regime_detector.py   # 시장 국면 탐지
│                        #   ✅ Bull/Bear (종가 > 20일 MA)
│                        #   ✅ VIX 기반 확신도 보정
│                        #   ✅ get_regime_for_ticker() 헬퍼
├── evaluator.py         # Loss/Evaluation
│                        #   ✅ MAE, RMSE, Directional Accuracy
│                        #   ✅ evaluate_by_style() → RQ1
│                        #   ✅ evaluate_ablation() → RQ2 (Δk)
│                        #   ✅ evaluate_by_regime() → RQ3
│                        #   ✅ evaluate_multi_llm() → RQ5
└── pipeline.py          # 메인 실험 실행기
                         #   ✅ IPOSPipeline (단일/배치 예측)
                         #   ✅ run_rq1_experiment(), run_rq2_experiment(), run_rq5_experiment()
                         #   ✅ run_full_experiment()
                         #   ✅ run_pilot_experiment() (Mock LLM 포함)
```

### Pipeline Flow

```
UserQuery (ticker, delta_t, style, contexts, regime_assumption)
         ↓
DataCollector.collect(ticker, date, contexts)  → MultiContext
         ↓
PromptBuilder.build(query, context)            → (system_prompt, user_prompt)
         ↓
LLMClient.predict(system_prompt, user_prompt)  → PredictionResult
         ↓
Evaluator.add_record(...)                      → records[]
         ↓
Evaluator.evaluate*()                          → EvaluationMetrics
```

---

## Key Definitions

### Prompt Styles

| Style | 명칭 | 핵심 지시문 구조 |
|-------|------|----------------|
| A | Compact (간결형) | 각 섹션 2문장 이내, 직관적 출력 |
| B | Structured (구조화형) | 신호 2개 + Expected Impact + Risk 구조 |
| C | Scenario-CoT (추론강화형) | Step1→Step2→Step3, 시나리오 2개 + 확률(합=100%) |

### Context Types

| Context | 지표 | 계산식 | 데이터 소스 | 구현 상태 |
|---------|------|--------|-----------|----------|
| Quant | 1D/5D return, RSI(14), Vol ratio, MA diff | P_t/P_{t-1}-1 | yfinance | ✅ 완료 |
| News | NewsScore, NewsIntensity, Headlines | avg(Sentiment_i), log(1+n) | NAVER RSS / Yahoo RSS + FinBERT | ⚠️ 미구현 |
| Fundamental | EPS Surprise, P/E ratio, Market Cap | (Actual-Estimate)/|Estimate| | yfinance .earnings_dates | ⚠️ 부분구현 |
| Macro | Yield Δ, VIX_z, Index 1D return | yield_t - yield_{t-1} | FRED(yield) + yfinance(VIX) | ⚠️ VIX만 구현 |

### Regime Labels

| Regime | 정량 기준 | 데이터 소스 | 주의 |
|--------|----------|-----------|------|
| Bull | 지수 종가 > 20일 이동평균 | yfinance | 지수 기준 (^KS11, ^IXIC) |
| Bear | 지수 종가 < 20일 이동평균 | yfinance | 개별 종목 기준 아님 |
| Fear(메타) | VIX > 20 | FRED | LLM 프롬프트 직접 입력 금지 (RQ3 교란 방지) |
| Greed(메타) | RSI > 60 | TA 계산 | LLM 프롬프트 직접 입력 금지 |

---

## Coding Conventions

- Python 3.10+, type hints 필수 (`X | None`, `list[str]` 등 PEP 604/585 스타일)
- 변수명은 논문 수식 기호와 일치: `p_style`, `x_numeric`, `delta_k`, `regime`
- **Look-ahead bias 방지 원칙**: t 시점 데이터 수집 시 `df[df.index <= target_date]` 필터 필수
- yfinance 멀티인덱스 처리 필수: `if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)`
- 뉴스/실적 미수집 시 `None` 반환 (빈 더미값 주입 금지 → RQ2 log에 `available=False` flag 기록)

---

## Experiment Parameters (v26.2.27 기준)

| 항목 | 값 |
|------|-----|
| 실험 기간 | 2026년 3월 1일 ~ 31일 |
| 거래일 | KOSPI 21일 / NASDAQ 22일 |
| 시장 | KOSPI + NASDAQ |
| 종목 수 | 총 20종목 (각 시장 상위5 + 하위5) |
| 예측 단위 | 4H-1 (09:00→13:00), 4H-2 (13:00→Close), 1D (Close→Next Close) |
| LLM | GPT-4o, Claude Sonnet 4.6 |
| 일일 API 호출량 | ~900 calls/day (단일 LLM) |
| 월간 API 호출량 | ~19,800 calls/month (단일 LLM) ← PDF 26.2.27 정정값 |
| 2 LLM (RQ5) | ~39,600 calls/month |

**API 호출량 산출식**: 20종목 × 3단위 × 3스타일 × 5컨텍스트 = 900/day × 22일 = 19,800/month

---

## Ticker List

**NASDAQ 상위 5**: AAPL, MSFT, NVDA, AMZN, META
**NASDAQ 하위 5**: RIVN, SNAP, PLTR, COIN, ZM
**KOSPI 상위 5**: 005930.KS(삼성전자), 000660.KS(SK하이닉스), 005380.KS(현대차), 207940.KS(삼성바이오로직스), 373220.KS(LG에너지솔루션)
**KOSPI 하위 5**: 042660.KS(한화오션), 454910.KS(두산로보틱스), 028300.KS(HLB), 247540.KS(에코프로비엠), 293490.KS(카카오게임즈)

---

## Implementation Notes

### News Context 구현 시 참고 (PDF Appendix 기반)

```python
# KR 뉴스: feedparser로 네이버 금융 RSS 수집
# US 뉴스: feedparser로 Yahoo Finance RSS 수집
# 감성 분석: KR → snunlp/KR-FinBert-SC, US → ProsusAI/finbert
# 뉴스 없는 날: block = None (프롬프트에서 [NEWS] 블록 전체 미포함)
```

### Macro Context 구현 시 참고 (PDF Appendix 기반)

```python
# FRED API: fredapi 패키지, DGS10 시리즈로 10Y yield 수집
# VIX Regime 판단: VIX > 25 → Fear, VIX 20-25 → Caution, VIX < 20 → Greed
# VIX/RSI는 Regime 라벨링 전용 — LLM 프롬프트 직접 입력 금지 (RQ3 교란 방지)
```

### Fundamental Context 구현 시 참고

```python
# yfinance Ticker.earnings_dates 사용
# 90일 이내 실적 발표가 없으면 available=False (미포함)
# EPS Surprise = (Actual - Estimate) / |Estimate|
```

---

## Project Documents

| 파일 | 용도 |
|------|------|
| [PRD.md](./PRD.md) | 요구사항 정의서 (v2 — 26.2.27 PDF 기반) |
| [status.md](./status.md) | 진행 상태, Next Actions |
| [issue.md](./issue.md) | 미결 이슈, Decision Needed |
| [../Claude_work/prompt_templates.md](../Claude_work/prompt_templates.md) | RQ1 실험용 프롬프트 템플릿 상세 |
| [../Claude_work/src/](../Claude_work/src/) | 실제 파이프라인 소스 코드 |

---

## Experiment Quick Start

```bash
# 1. 환경 설정
cd /Users/seongjincho/Desktop/HYU-07/Claude_work
pip install -r requirements.txt

# 2. Mock으로 파이프라인 동작 확인
python -m src.pipeline
# 출력: AAPL 2024-12-20 기준 RQ1(Style A/B/C), RQ2(Full/-News/-Fund/-Macro/Quant-only) 결과

# 3. 테스트 통과 확인
pytest tests/ -v
# 예상: 모든 테스트 PASS

# 4. 실제 API 연동 (환경변수 설정 필요)
export OPENAI_API_KEY="your_key"
export ANTHROPIC_API_KEY="your_key"
export FRED_API_KEY="your_key"
python -m src.pipeline  # use_mock=False로 변경 후 실행
```
