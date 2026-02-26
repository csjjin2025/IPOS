# IPOS Prompt Template Set (RQ1 Experiment)

> 본 문서는 RQ1(Prompt Style Effect) 실험을 위한 3가지 프롬프트 스타일 템플릿입니다.
> 동일한 컨텍스트(Quant, News, Fundamental, Macro)를 유지하면서 스타일만 변경하여 예측 오차 차이를 측정합니다.

---

## 공통 구조 (System Prompt)

```
You are a financial analyst AI. You will receive market data and context for a specific stock.
Your task is to predict the stock's return for the specified time horizon.

[Context Sections - Always Provided]
1. Quant Context: Recent price/volume/volatility metrics
2. News Context: Recent news sentiment summary
3. Fundamental Context: Earnings, financial ratios
4. Market/Macro Context: Broader market conditions, interest rates, VIX

[Output Requirements]
- Prediction: Direction (Up/Down/Neutral) and expected return range
- Confidence: 0.0 to 1.0
- Reasoning: Structured by context section
```

---

## Style A: Compact (간결형)

**지시문:**
```
Predict the next {delta_t} return of {ticker}.
Each section must be within 2 sentences.
Keep total response under 200 characters per section.
```

**출력 형식:**
```
[Prediction]
Direction: {Up/Down/Neutral}
Expected Return Range: [{min}%, {max}%]

[Reasoning]
1. Quant: {2문장 이내}
2. News: {2문장 이내}
3. Fundamental: {2문장 이내}
4. Market/Macro: {2문장 이내}

[Confidence]
Confidence Level: {0.0-1.0}
```

**예시 쿼리:**
```
"AAPL의 향후 1일(1D) 수익률을 간단히 요약해서 예측해줘."
```

---

## Style B: Structured (구조화형)

**지시문:**
```
Predict the next {delta_t} return of {ticker}.
For each context section, provide:
1. Two key signals (bullish/bearish indicators)
2. Expected impact on price
3. One primary risk factor
```

**출력 형식:**
```
[Prediction]
Direction: {Up/Down/Neutral}
Expected Return Range: [{min}%, {max}%]

[Reasoning]

### 1. Quant Context
- Signal 1: {description}
- Signal 2: {description}
- Expected Impact: {description}
- Risk: {description}

### 2. News Context
- Signal 1: {description}
- Signal 2: {description}
- Expected Impact: {description}
- Risk: {description}

### 3. Fundamental Context
- Signal 1: {description}
- Signal 2: {description}
- Expected Impact: {description}
- Risk: {description}

### 4. Market/Macro Context
- Signal 1: {description}
- Signal 2: {description}
- Expected Impact: {description}
- Risk: {description}

[Confidence]
Confidence Level: {0.0-1.0}
```

**예시 쿼리:**
```
"AAPL의 향후 1일(1D) 수익률을 예측해줘. Quant, News, Fundamental, Macro 순서로 나눠 설명해줘."
```

---

## Style C: Scenario-CoT (시나리오 추론형)

**지시문:**
```
Predict the next {delta_t} return of {ticker}.
Provide two scenarios with probabilities (must sum to 100%).
For each scenario:
1. Describe the market condition assumption
2. Explain the reasoning chain (Chain-of-Thought)
3. Provide expected return range
```

**출력 형식:**
```
[Prediction Summary]
Most Likely Direction: {Up/Down/Neutral}
Expected Return Range: [{min}%, {max}%]

[Scenario Analysis]

### Scenario 1: {Bullish/Bearish/Neutral Case}
**Probability: {X}%**

**Condition Assumption:**
{시장 조건 가정}

**Reasoning Chain:**
1. Quant → {분석}
2. News → {분석}
3. Fundamental → {분석}
4. Market/Macro → {분석}
5. Synthesis → {종합 판단}

**Expected Return:** [{min}%, {max}%]

---

### Scenario 2: {Alternative Case}
**Probability: {100-X}%**

**Condition Assumption:**
{시장 조건 가정}

**Reasoning Chain:**
1. Quant → {분석}
2. News → {분석}
3. Fundamental → {분석}
4. Market/Macro → {분석}
5. Synthesis → {종합 판단}

**Expected Return:** [{min}%, {max}%]

[Confidence]
Confidence Level: {0.0-1.0}
Confidence Rationale: {why this confidence level}
```

**예시 쿼리:**
```
"AAPL의 향후 1일(1D) 수익률을 예측해줘. 가능한 시나리오 2개와 확률을 제시해줘."
```

---

## 템플릿 변수 정의

| 변수 | 설명 | 예시 값 |
|------|------|--------|
| `{ticker}` | 종목 티커 | AAPL, 005930.KS |
| `{delta_t}` | 예측 구간 | 4H-1, 4H-2, 1D |
| `{min}`, `{max}` | 수익률 범위 | -2.5, +1.8 |

---

## 실험 적용 가이드

### 고정 조건 (RQ1 실험 시)
- 동일 종목, 동일 시점, 동일 컨텍스트 데이터
- 동일 LLM 모델 사용
- 동일 예측 구간(Δt)

### 조작 변수
- P_style만 A/B/C로 변경

### 평가 지표
- V(Y, Ŷ): MAE, RMSE
- Directional Accuracy
- ΔV = V_baseline - V_optimized

---

## 버전 정보
- Version: 1.0
- Created: 2026-02-22
- Author: IPOS Research Team
