"""프롬프트 생성 모듈 - Query-Aware Prompt Constructor

P_style: 프롬프트 스타일 (A/B/C)
P_context: 컨텍스트 구성 규칙
"""

from dataclasses import dataclass
from typing import Literal

from .config import PromptStyle, ContextType, DeltaT, Regime
from .data_collector import MultiContext, QuantContext, NewsContext, FundamentalContext, MacroContext


@dataclass
class UserQuery:
    """사용자 쿼리 구조"""
    ticker: str
    delta_t: DeltaT
    style: PromptStyle
    contexts: list[ContextType]
    regime_assumption: Regime | None = None  # RQ3용 국면 가정


SYSTEM_PROMPT = """You are a financial analyst AI specializing in stock price prediction.
You will analyze market data and provide predictions based on the given context.

Your response must be structured and factual. Base your analysis solely on the provided data.
Do not speculate beyond what the data supports."""


STYLE_A_INSTRUCTION = """Predict the next {delta_t} return of {ticker}.
Keep each section within 2 sentences. Be concise and direct.

Output format:
[Prediction]
Direction: Up/Down/Neutral
Expected Return Range: [min%, max%]

[Reasoning]
1. Quant: (2 sentences max)
2. News: (2 sentences max)
3. Fundamental: (2 sentences max)
4. Market/Macro: (2 sentences max)

[Confidence]
Level: 0.0-1.0"""


STYLE_B_INSTRUCTION = """Predict the next {delta_t} return of {ticker}.
For each context section, provide structured analysis.

Output format:
[Prediction]
Direction: Up/Down/Neutral
Expected Return Range: [min%, max%]

[Analysis]

### Quant
- Signal 1: (description)
- Signal 2: (description)
- Expected Impact: (description)
- Risk: (description)

### News
- Signal 1: (description)
- Signal 2: (description)
- Expected Impact: (description)
- Risk: (description)

### Fundamental
- Signal 1: (description)
- Signal 2: (description)
- Expected Impact: (description)
- Risk: (description)

### Market/Macro
- Signal 1: (description)
- Signal 2: (description)
- Expected Impact: (description)
- Risk: (description)

[Confidence]
Level: 0.0-1.0"""


STYLE_C_INSTRUCTION = """Predict the next {delta_t} return of {ticker}.
Provide two scenarios with probabilities that sum to 100%.

Output format:
[Summary]
Most Likely Direction: Up/Down/Neutral
Expected Return Range: [min%, max%]

[Scenario 1: Bullish/Bearish Case]
Probability: X%
Assumption: (market condition)
Reasoning Chain:
1. Quant → (analysis)
2. News → (analysis)
3. Fundamental → (analysis)
4. Macro → (synthesis)
Expected Return: [min%, max%]

[Scenario 2: Alternative Case]
Probability: (100-X)%
Assumption: (market condition)
Reasoning Chain:
1. Quant → (analysis)
2. News → (analysis)
3. Fundamental → (analysis)
4. Macro → (synthesis)
Expected Return: [min%, max%]

[Confidence]
Level: 0.0-1.0
Rationale: (why this confidence)"""


class PromptBuilder:
    """프롬프트 생성기"""

    def __init__(self):
        self.style_instructions = {
            PromptStyle.A: STYLE_A_INSTRUCTION,
            PromptStyle.B: STYLE_B_INSTRUCTION,
            PromptStyle.C: STYLE_C_INSTRUCTION,
        }

    def build(self, query: UserQuery, context: MultiContext) -> tuple[str, str]:
        """프롬프트 생성

        Args:
            query: 사용자 쿼리
            context: 멀티 컨텍스트 데이터

        Returns:
            (system_prompt, user_prompt) 튜플
        """
        # 스타일별 지시문
        instruction = self.style_instructions[query.style].format(
            ticker=query.ticker,
            delta_t=query.delta_t.value,
        )

        # 컨텍스트 데이터 포맷팅
        context_text = self._format_context(context, query.contexts)

        # 국면 가정 추가 (RQ3)
        regime_text = ""
        if query.regime_assumption:
            regime_text = f"\n[Market Regime Assumption]\nCurrent regime: {query.regime_assumption.value.upper()} market\n"

        # 사용자 프롬프트 조합
        user_prompt = f"""{instruction}

{regime_text}
[Context Data]
{context_text}

Please provide your prediction now."""

        return SYSTEM_PROMPT, user_prompt

    def _format_context(
        self,
        context: MultiContext,
        included_contexts: list[ContextType]
    ) -> str:
        """컨텍스트 데이터를 텍스트로 포맷팅"""
        sections = []

        if ContextType.QUANT in included_contexts:
            sections.append(self._format_quant(context.quant))

        if ContextType.NEWS in included_contexts and context.news:
            sections.append(self._format_news(context.news))

        if ContextType.FUNDAMENTAL in included_contexts and context.fundamental:
            sections.append(self._format_fundamental(context.fundamental))

        if ContextType.MACRO in included_contexts and context.macro:
            sections.append(self._format_macro(context.macro))

        return "\n\n".join(sections)

    def _format_quant(self, quant: QuantContext) -> str:
        """퀀트 컨텍스트 포맷팅"""
        return f"""### Quant Context ({quant.ticker}, {quant.date})
- 1-Day Return: {quant.return_1d:+.2%}
- 5-Day Return: {quant.return_5d:+.2%}
- Volume Ratio (vs 20d avg): {quant.volume_ratio:.2f}x
- 20-Day Volatility (annualized): {quant.volatility_20d:.1%}
- RSI(14): {quant.rsi_14:.1f}
- Price vs MA(20): {quant.ma_20_diff:+.2%}"""

    def _format_news(self, news: NewsContext) -> str:
        """뉴스 컨텍스트 포맷팅"""
        sentiment = "Positive" if news.news_score > 0.1 else "Negative" if news.news_score < -0.1 else "Neutral"
        headlines_text = "\n".join(f"  - {h}" for h in news.headlines[:5]) if news.headlines else "  (No recent headlines)"

        return f"""### News Context ({news.ticker}, {news.date})
- Sentiment Score: {news.news_score:.2f} ({sentiment})
- News Intensity: {news.news_intensity:.2f}
- Recent Headlines:
{headlines_text}"""

    def _format_fundamental(self, fund: FundamentalContext) -> str:
        """펀더멘털 컨텍스트 포맷팅"""
        eps_text = f"{fund.eps_surprise:+.1%}" if fund.eps_surprise is not None else "N/A"
        pe_text = f"{fund.pe_ratio:.1f}" if fund.pe_ratio is not None else "N/A"
        mcap_text = f"${fund.market_cap/1e9:.1f}B" if fund.market_cap is not None else "N/A"

        return f"""### Fundamental Context ({fund.ticker}, {fund.date})
- EPS Surprise: {eps_text}
- P/E Ratio: {pe_text}
- Market Cap: {mcap_text}"""

    def _format_macro(self, macro: MacroContext) -> str:
        """매크로 컨텍스트 포맷팅"""
        vix_sentiment = "Fear" if macro.vix > 20 else "Calm" if macro.vix < 15 else "Neutral"

        return f"""### Market/Macro Context ({macro.date})
- 10Y Treasury Yield: {macro.yield_10y:.2%}
- Yield Change (1D): {macro.yield_delta:+.2%}
- VIX: {macro.vix:.1f} ({vix_sentiment})
- VIX Z-Score: {macro.vix_z:+.2f}"""


def build_prompt_for_rq1(
    ticker: str,
    delta_t: DeltaT,
    style: PromptStyle,
    context: MultiContext
) -> tuple[str, str]:
    """RQ1 실험용 프롬프트 생성 (스타일만 변경)"""
    query = UserQuery(
        ticker=ticker,
        delta_t=delta_t,
        style=style,
        contexts=list(ContextType),  # 전체 컨텍스트 사용
    )
    builder = PromptBuilder()
    return builder.build(query, context)


def build_prompt_for_rq2(
    ticker: str,
    delta_t: DeltaT,
    style: PromptStyle,
    context: MultiContext,
    included_contexts: list[ContextType]
) -> tuple[str, str]:
    """RQ2 실험용 프롬프트 생성 (컨텍스트 ablation)"""
    query = UserQuery(
        ticker=ticker,
        delta_t=delta_t,
        style=style,
        contexts=included_contexts,
    )
    builder = PromptBuilder()
    return builder.build(query, context)


def build_prompt_for_rq3(
    ticker: str,
    delta_t: DeltaT,
    style: PromptStyle,
    context: MultiContext,
    regime: Regime
) -> tuple[str, str]:
    """RQ3 실험용 프롬프트 생성 (국면 가정 포함)"""
    query = UserQuery(
        ticker=ticker,
        delta_t=delta_t,
        style=style,
        contexts=list(ContextType),
        regime_assumption=regime,
    )
    builder = PromptBuilder()
    return builder.build(query, context)


if __name__ == "__main__":
    # 테스트
    from .data_collector import DataCollector

    collector = DataCollector()
    ctx = collector.collect("AAPL", "2024-12-20")

    builder = PromptBuilder()
    query = UserQuery(
        ticker="AAPL",
        delta_t=DeltaT.D1,
        style=PromptStyle.A,
        contexts=list(ContextType),
    )

    system_prompt, user_prompt = builder.build(query, ctx)
    print("=== System Prompt ===")
    print(system_prompt)
    print("\n=== User Prompt ===")
    print(user_prompt)
