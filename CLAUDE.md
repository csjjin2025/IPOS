# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Project Overview

**IPOS (Investment Prompt Optimization System)** - LLM 기반 주가 예측에서 프롬프트 구조를 최적화 가능한 실험 변수로 다루는 연구 프로젝트.

**핵심 가설**: 동일한 LLM과 데이터 조건에서도 프롬프트 스타일(P_style)과 컨텍스트 구성(P_context)에 따라 예측 오차가 유의미하게 달라진다.

---

## Commands

```bash
# 의존성 설치
pip install -r requirements.txt

# 파일럿 실험 실행 (Mock LLM)
python -m src.pipeline

# 데이터 수집 테스트
python -m src.data_collector

# Regime 판정 테스트
python -m src.regime_detector

# 테스트 실행
pytest tests/ -v
pytest tests/test_pipeline.py::TestEvaluator -v  # 특정 클래스만
pytest tests/test_pipeline.py::TestConfig::test_tickers_count -v  # 단일 테스트
```

---

## Architecture

### Research Questions (RQ)

| RQ | 목적 | Stage | 핵심 변수 |
|----|------|-------|----------|
| RQ1 | 프롬프트 스타일 효과 | Optimization | P_style (A/B/C) |
| RQ2 | 컨텍스트 한계 기여도 | Optimization | P_context, Δk |
| RQ3 | 시장 국면별 효과 | Robustness | Regime (Bull/Bear) |
| RQ4 | Context × Regime 상호작용 | Robustness | Δk,r |
| RQ5 | 다중 LLM 합의/분기 | Robustness | LLM_k |

### Experiment Design: Fixed / Manipulated / Eval

**Fixed**: f_θ(예측모델), X_numeric(수치시계열), Δt(예측구간), 종목풀(20종목)
**Manipulated**: P_style, P_context, Regime, LLM_k
**Eval**: MAE, RMSE, Directional Accuracy, Δk, Corr/Var

### Core Formulas

```
# RQ1: Prompt Optimization
Ŷ_{t+1} = f_θ(X_numeric^{(t-L:t)}, X_LLM^{(t)}(P_style))

# RQ2: Context Contribution
Δk = L(X^{1:k-1}) - L(X^{1:k})

# RQ3: Regime Sensitivity
Corr(Quality(P_t), Loss | Regime = r)
```

### Code Structure

```
src/
├── config.py          # 설정, Enum 정의 (PromptStyle, ContextType, Regime)
├── data_collector.py  # 데이터 수집 (yfinance, Quant/News/Fundamental/Macro)
├── prompt_builder.py  # 프롬프트 생성 (Style A/B/C)
├── llm_client.py      # LLM API 클라이언트 (OpenAI, Anthropic, Mock)
├── regime_detector.py # 시장 국면 판정 (Bull/Bear)
├── evaluator.py       # 평가 (MAE, RMSE, Δk, Corr)
└── pipeline.py        # 메인 파이프라인 (RQ1~RQ5 실험)
```

### Pipeline Flow

```
DataCollector.collect() → MultiContext
         ↓
PromptBuilder.build() → (system_prompt, user_prompt)
         ↓
LLMClient.predict() → PredictionResult
         ↓
Evaluator.add_record() → EvaluationMetrics
```

---

## Key Definitions

### Context Types
- **Quant**: 1D return, 거래량, 변동성 (yfinance)
- **News**: 감성 점수, 뉴스 강도 (RSS 5건)
- **Fundamental**: EPS Surprise (Yahoo API)
- **Macro**: Yield Δ, VIX_z, RSI (FRED)

### Regime Labels
- **Bull**: 지수 종가 > 20일 이동평균
- **Bear**: 지수 종가 < 20일 이동평균

### Prompt Styles
- **Style A (Compact)**: 각 섹션 2문장 이내
- **Style B (Structured)**: 신호 2개 + 영향 + 리스크
- **Style C (Scenario-CoT)**: 시나리오 2개 + 확률

---

## Coding Conventions

- Python 3.10+, type hints 필수
- 변수명은 논문 수식 기호와 일치: `p_style`, `x_numeric`, `delta_k`
- Look-ahead bias 방지: t 시점에서 t+1 데이터 사용 금지

---

## Project Documents

| 파일 | 용도 |
|------|------|
| [PRD.md](./PRD.md) | 요구사항 정의서 |
| [status.md](./status.md) | 진행 상태, Next Actions |
| [issue.md](./issue.md) | 미결 이슈, Decision Needed |
| [prompt_templates.md](./prompt_templates.md) | RQ1 실험용 프롬프트 템플릿 |

---

## Experiment Parameters

- **기간**: 2026년 3월 1일 ~ 31일
- **시장**: KOSPI + NASDAQ
- **종목**: 각 시장 상위5 + 하위5 = 20종목
- **예측 단위**: 4H-1, 4H-2, 1D
- **LLM**: GPT 5.2, Claude Sonnet 4.6
- **일일 호출량**: ~900 calls/day
