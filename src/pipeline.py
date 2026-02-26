"""메인 파이프라인 - IPOS 실험 실행기

전체 파이프라인:
UserQuery → DataCollector → PromptBuilder → LLMClient → Evaluator
"""

import json
import logging
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Literal

from .config import (
    PromptStyle, ContextType, DeltaT, Regime, MarketType,
    TICKERS, CONTEXT_VERSIONS, EXPERIMENT_CONFIG, APIConfig
)
from .data_collector import DataCollector, MultiContext
from .prompt_builder import PromptBuilder, UserQuery
from .llm_client import LLMClientFactory, LLMClient, PredictionResult
from .regime_detector import RegimeDetector, get_regime_for_ticker
from .evaluator import Evaluator, EvaluationMetrics

logger = logging.getLogger(__name__)


class IPOSPipeline:
    """IPOS 실험 파이프라인"""

    def __init__(
        self,
        llm_provider: Literal["openai", "anthropic", "mock"] = "mock",
        api_config: APIConfig | None = None,
        output_dir: str = "results"
    ):
        self.data_collector = DataCollector()
        self.prompt_builder = PromptBuilder()
        self.regime_detector = RegimeDetector()
        self.evaluator = Evaluator()
        self.llm_client = LLMClientFactory.create(llm_provider, api_config)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run_single_prediction(
        self,
        ticker: str,
        target_date: str,
        delta_t: DeltaT,
        style: PromptStyle,
        contexts: list[ContextType],
        actual_return: float | None = None
    ) -> PredictionResult:
        """단일 예측 실행

        Args:
            ticker: 종목 티커
            target_date: 대상 날짜
            delta_t: 예측 구간
            style: 프롬프트 스타일
            contexts: 컨텍스트 유형 리스트
            actual_return: 실제 수익률 (평가용, None이면 평가 생략)

        Returns:
            PredictionResult
        """
        # 1. 데이터 수집
        logger.info(f"Collecting data for {ticker} on {target_date}")
        context_data = self.data_collector.collect(ticker, target_date, contexts)

        # 2. Regime 판정
        regime_info = get_regime_for_ticker(ticker, target_date)
        regime = regime_info.regime

        # 3. 프롬프트 생성
        query = UserQuery(
            ticker=ticker,
            delta_t=delta_t,
            style=style,
            contexts=contexts,
        )
        system_prompt, user_prompt = self.prompt_builder.build(query, context_data)

        # 4. LLM 예측
        logger.info(f"Calling LLM for {ticker} with style {style.value}")
        prediction = self.llm_client.predict(system_prompt, user_prompt)

        # 5. 평가 기록 (실제값이 있는 경우)
        if actual_return is not None:
            self.evaluator.add_record(
                ticker=ticker,
                date=target_date,
                delta_t=delta_t.value,
                style=style,
                contexts=contexts,
                regime=regime,
                prediction=prediction,
                actual_return=actual_return,
            )

        return prediction

    def run_rq1_experiment(
        self,
        ticker: str,
        target_date: str,
        delta_t: DeltaT,
        actual_return: float
    ) -> dict[PromptStyle, PredictionResult]:
        """RQ1: 프롬프트 스타일 효과 실험

        동일 조건에서 스타일만 A/B/C로 변경하여 비교
        """
        results = {}
        contexts = list(ContextType)  # Full context

        for style in PromptStyle:
            try:
                result = self.run_single_prediction(
                    ticker=ticker,
                    target_date=target_date,
                    delta_t=delta_t,
                    style=style,
                    contexts=contexts,
                    actual_return=actual_return,
                )
                results[style] = result
                logger.info(f"RQ1 {style.value}: {result.direction} ({result.confidence:.2f})")
            except Exception as e:
                logger.error(f"RQ1 {style.value} failed: {e}")

        return results

    def run_rq2_experiment(
        self,
        ticker: str,
        target_date: str,
        delta_t: DeltaT,
        style: PromptStyle,
        actual_return: float
    ) -> dict[str, PredictionResult]:
        """RQ2: 컨텍스트 기여도 실험

        Full / -News / -Fundamental / -Macro / Quant-only 비교
        """
        results = {}

        for version_name, contexts in CONTEXT_VERSIONS.items():
            try:
                result = self.run_single_prediction(
                    ticker=ticker,
                    target_date=target_date,
                    delta_t=delta_t,
                    style=style,
                    contexts=contexts,
                    actual_return=actual_return,
                )
                results[version_name] = result
                logger.info(f"RQ2 {version_name}: {result.direction} ({result.confidence:.2f})")
            except Exception as e:
                logger.error(f"RQ2 {version_name} failed: {e}")

        return results

    def run_rq5_experiment(
        self,
        ticker: str,
        target_date: str,
        delta_t: DeltaT,
        style: PromptStyle,
        api_config: APIConfig
    ) -> dict[str, PredictionResult]:
        """RQ5: 다중 LLM 합의/분기 실험

        동일 조건에서 여러 LLM 모델로 예측
        """
        results = {}
        contexts = list(ContextType)

        # 데이터 및 프롬프트는 한 번만 생성
        context_data = self.data_collector.collect(ticker, target_date, contexts)
        query = UserQuery(
            ticker=ticker,
            delta_t=delta_t,
            style=style,
            contexts=contexts,
        )
        system_prompt, user_prompt = self.prompt_builder.build(query, context_data)

        # 여러 LLM으로 예측
        providers = ["openai", "anthropic"]
        for provider in providers:
            try:
                client = LLMClientFactory.create(provider, api_config)
                result = client.predict(system_prompt, user_prompt)
                results[provider] = result
                logger.info(f"RQ5 {provider}: {result.direction} ({result.confidence:.2f})")
            except Exception as e:
                logger.error(f"RQ5 {provider} failed: {e}")

        return results

    def run_full_experiment(
        self,
        tickers: list[str],
        start_date: str,
        end_date: str,
        delta_t: DeltaT = DeltaT.D1
    ) -> EvaluationMetrics:
        """전체 실험 실행

        Args:
            tickers: 종목 리스트
            start_date: 시작 날짜
            end_date: 종료 날짜
            delta_t: 예측 구간

        Returns:
            전체 평가 지표
        """
        import pandas as pd

        # 실험 로그
        experiment_log = []

        # 거래일 생성
        date_range = pd.date_range(start=start_date, end=end_date, freq="B")

        for ticker in tickers:
            for date in date_range:
                date_str = date.strftime("%Y-%m-%d")
                next_date = (date + pd.Timedelta(days=1))

                # 실제 수익률 계산 (다음 날 종가 기준)
                try:
                    actual_return = self._get_actual_return(ticker, date_str, delta_t)
                except Exception as e:
                    logger.warning(f"Failed to get actual return for {ticker} on {date_str}: {e}")
                    continue

                # RQ1: 스타일별 실험
                for style in PromptStyle:
                    try:
                        result = self.run_single_prediction(
                            ticker=ticker,
                            target_date=date_str,
                            delta_t=delta_t,
                            style=style,
                            contexts=list(ContextType),
                            actual_return=actual_return,
                        )
                        experiment_log.append({
                            "ticker": ticker,
                            "date": date_str,
                            "style": style.value,
                            "context_version": "full",
                            "prediction": result.direction,
                            "return_mid": (result.return_min + result.return_max) / 2,
                            "actual": actual_return,
                            "confidence": result.confidence,
                        })
                    except Exception as e:
                        logger.error(f"Experiment failed for {ticker} on {date_str}: {e}")

        # 결과 저장
        self._save_experiment_log(experiment_log)

        return self.evaluator.evaluate()

    def _get_actual_return(
        self,
        ticker: str,
        base_date: str,
        delta_t: DeltaT
    ) -> float:
        """실제 수익률 계산"""
        import yfinance as yf
        from datetime import datetime, timedelta

        end_date = datetime.strptime(base_date, "%Y-%m-%d")
        start_date = end_date - timedelta(days=5)

        df = yf.download(
            ticker,
            start=start_date.strftime("%Y-%m-%d"),
            end=(end_date + timedelta(days=5)).strftime("%Y-%m-%d"),
            progress=False
        )

        if len(df) < 2:
            raise ValueError(f"Insufficient data for {ticker}")

        # base_date와 그 다음 거래일 찾기
        df = df[df.index >= base_date]
        if len(df) < 2:
            raise ValueError(f"No next trading day data for {ticker}")

        base_close = df["Close"].iloc[0]
        next_close = df["Close"].iloc[1]

        return (next_close - base_close) / base_close

    def _save_experiment_log(self, log: list[dict]):
        """실험 로그 저장"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.output_dir / f"experiment_{timestamp}.json"

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(log, f, indent=2, ensure_ascii=False)

        logger.info(f"Experiment log saved to {filepath}")

    def get_evaluation_summary(self) -> dict:
        """평가 요약 반환"""
        return {
            "overall": asdict(self.evaluator.evaluate()),
            "by_style": {
                k.value: asdict(v)
                for k, v in self.evaluator.evaluate_by_style().items()
            },
            "by_regime": {
                k.value: asdict(v)
                for k, v in self.evaluator.evaluate_by_regime().items()
            },
            "ablation": [asdict(r) for r in self.evaluator.evaluate_ablation()],
        }


def run_pilot_experiment(
    ticker: str = "AAPL",
    target_date: str = "2024-12-20",
    use_mock: bool = True
):
    """파일럿 실험 실행

    Args:
        ticker: 테스트 종목
        target_date: 테스트 날짜
        use_mock: Mock LLM 사용 여부
    """
    logging.basicConfig(level=logging.INFO)

    pipeline = IPOSPipeline(
        llm_provider="mock" if use_mock else "openai",
        output_dir="results"
    )

    print(f"\n=== IPOS Pilot Experiment ===")
    print(f"Ticker: {ticker}")
    print(f"Date: {target_date}")
    print(f"LLM: {'Mock' if use_mock else 'OpenAI'}")

    # RQ1 테스트
    print("\n--- RQ1: Prompt Style Effect ---")
    rq1_results = pipeline.run_rq1_experiment(
        ticker=ticker,
        target_date=target_date,
        delta_t=DeltaT.D1,
        actual_return=0.01,  # 더미 실제값
    )
    for style, result in rq1_results.items():
        print(f"  {style.value}: {result.direction} | "
              f"[{result.return_min:.2%}, {result.return_max:.2%}] | "
              f"conf={result.confidence:.2f}")

    # RQ2 테스트
    print("\n--- RQ2: Context Contribution ---")
    rq2_results = pipeline.run_rq2_experiment(
        ticker=ticker,
        target_date=target_date,
        delta_t=DeltaT.D1,
        style=PromptStyle.B,
        actual_return=0.01,
    )
    for version, result in rq2_results.items():
        print(f"  {version}: {result.direction} | "
              f"[{result.return_min:.2%}, {result.return_max:.2%}]")

    # 평가 요약
    print("\n--- Evaluation Summary ---")
    summary = pipeline.get_evaluation_summary()
    overall = summary["overall"]
    print(f"  N Samples: {overall['n_samples']}")
    print(f"  MAE: {overall['mae']:.4f}")
    print(f"  Directional Accuracy: {overall['directional_accuracy']:.2%}")

    print("\n=== Pilot Complete ===")


if __name__ == "__main__":
    run_pilot_experiment()
