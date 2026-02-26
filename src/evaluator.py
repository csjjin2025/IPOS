"""평가 모듈 - Loss/Evaluation

V(Y, Ŷ): MAE, RMSE
Directional Accuracy
Δk: 컨텍스트 한계 기여도 (RQ2)
Corr(Quality, Loss | Regime): 국면별 상관 (RQ3)
Corr/Var(Ŷ^k): 다중 LLM 합의/다양성 (RQ5)
"""

import logging
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
from scipy import stats

from .config import PromptStyle, ContextType, Regime
from .llm_client import PredictionResult

logger = logging.getLogger(__name__)


@dataclass
class PredictionRecord:
    """단일 예측 기록"""
    ticker: str
    date: str
    delta_t: str
    style: PromptStyle
    contexts: list[ContextType]
    regime: Regime
    llm_model: str
    predicted_direction: str
    predicted_return_min: float
    predicted_return_max: float
    predicted_return_mid: float  # (min + max) / 2
    actual_return: float
    confidence: float


@dataclass
class EvaluationMetrics:
    """평가 지표"""
    n_samples: int
    mae: float                    # Mean Absolute Error
    rmse: float                   # Root Mean Square Error
    directional_accuracy: float   # 방향 일치율
    mean_confidence: float        # 평균 신뢰도
    correlation: float            # 예측-실제 상관계수


@dataclass
class AblationResult:
    """Ablation 분석 결과 (RQ2)"""
    context_removed: ContextType | None  # None이면 Full
    mae: float
    delta_mae: float  # Full 대비 MAE 변화
    directional_accuracy: float
    n_samples: int


@dataclass
class RegimeAnalysisResult:
    """Regime 분석 결과 (RQ3)"""
    regime: Regime
    n_samples: int
    mae: float
    directional_accuracy: float
    quality_loss_correlation: float  # Quality(P) vs Loss 상관


@dataclass
class MultiLLMAnalysisResult:
    """다중 LLM 분석 결과 (RQ5)"""
    models: list[str]
    n_samples: int
    correlation_matrix: list[list[float]]  # 모델 간 예측 상관
    variance_by_model: dict[str, float]    # 모델별 예측 분산
    consensus_ratio: float                  # 방향 일치율


class Evaluator:
    """평가기"""

    def __init__(self):
        self.records: list[PredictionRecord] = []

    def add_record(
        self,
        ticker: str,
        date: str,
        delta_t: str,
        style: PromptStyle,
        contexts: list[ContextType],
        regime: Regime,
        prediction: PredictionResult,
        actual_return: float
    ):
        """예측 기록 추가"""
        record = PredictionRecord(
            ticker=ticker,
            date=date,
            delta_t=delta_t,
            style=style,
            contexts=contexts,
            regime=regime,
            llm_model=prediction.model,
            predicted_direction=prediction.direction,
            predicted_return_min=prediction.return_min,
            predicted_return_max=prediction.return_max,
            predicted_return_mid=(prediction.return_min + prediction.return_max) / 2,
            actual_return=actual_return,
            confidence=prediction.confidence,
        )
        self.records.append(record)

    def evaluate(
        self,
        records: list[PredictionRecord] | None = None
    ) -> EvaluationMetrics:
        """전체 평가 지표 계산"""
        if records is None:
            records = self.records

        if not records:
            return EvaluationMetrics(
                n_samples=0,
                mae=0.0,
                rmse=0.0,
                directional_accuracy=0.0,
                mean_confidence=0.0,
                correlation=0.0,
            )

        predicted = np.array([r.predicted_return_mid for r in records])
        actual = np.array([r.actual_return for r in records])

        # MAE
        mae = np.mean(np.abs(predicted - actual))

        # RMSE
        rmse = np.sqrt(np.mean((predicted - actual) ** 2))

        # Directional Accuracy
        pred_direction = np.sign(predicted)
        actual_direction = np.sign(actual)
        directional_accuracy = np.mean(pred_direction == actual_direction)

        # Mean Confidence
        mean_confidence = np.mean([r.confidence for r in records])

        # Correlation
        if len(predicted) > 2:
            correlation, _ = stats.pearsonr(predicted, actual)
        else:
            correlation = 0.0

        return EvaluationMetrics(
            n_samples=len(records),
            mae=mae,
            rmse=rmse,
            directional_accuracy=directional_accuracy,
            mean_confidence=mean_confidence,
            correlation=correlation,
        )

    def evaluate_by_style(self) -> dict[PromptStyle, EvaluationMetrics]:
        """RQ1: 스타일별 평가"""
        results = {}
        for style in PromptStyle:
            filtered = [r for r in self.records if r.style == style]
            results[style] = self.evaluate(filtered)
        return results

    def evaluate_ablation(self) -> list[AblationResult]:
        """RQ2: Context Ablation 분석"""
        results = []

        # Full context 기준
        full_records = [
            r for r in self.records
            if set(r.contexts) == set(ContextType)
        ]
        full_metrics = self.evaluate(full_records)
        results.append(AblationResult(
            context_removed=None,
            mae=full_metrics.mae,
            delta_mae=0.0,
            directional_accuracy=full_metrics.directional_accuracy,
            n_samples=full_metrics.n_samples,
        ))

        # 각 컨텍스트 제거 시
        for ctx in ContextType:
            # 해당 컨텍스트가 제외된 레코드
            ablated_records = [
                r for r in self.records
                if ctx not in r.contexts and len(r.contexts) == len(ContextType) - 1
            ]
            if ablated_records:
                metrics = self.evaluate(ablated_records)
                delta_mae = metrics.mae - full_metrics.mae
                results.append(AblationResult(
                    context_removed=ctx,
                    mae=metrics.mae,
                    delta_mae=delta_mae,
                    directional_accuracy=metrics.directional_accuracy,
                    n_samples=metrics.n_samples,
                ))

        return results

    def evaluate_by_regime(self) -> dict[Regime, RegimeAnalysisResult]:
        """RQ3: Regime별 분석"""
        results = {}

        for regime in Regime:
            filtered = [r for r in self.records if r.regime == regime]
            if not filtered:
                continue

            metrics = self.evaluate(filtered)

            # Quality vs Loss 상관 계산
            # Quality = 스타일 수준 (A=1, B=2, C=3)
            style_scores = {PromptStyle.A: 1, PromptStyle.B: 2, PromptStyle.C: 3}
            qualities = [style_scores[r.style] for r in filtered]
            losses = [abs(r.predicted_return_mid - r.actual_return) for r in filtered]

            if len(qualities) > 2:
                quality_loss_corr, _ = stats.pearsonr(qualities, losses)
            else:
                quality_loss_corr = 0.0

            results[regime] = RegimeAnalysisResult(
                regime=regime,
                n_samples=metrics.n_samples,
                mae=metrics.mae,
                directional_accuracy=metrics.directional_accuracy,
                quality_loss_correlation=quality_loss_corr,
            )

        return results

    def evaluate_multi_llm(self) -> MultiLLMAnalysisResult | None:
        """RQ5: 다중 LLM 분석"""
        # 동일 조건(ticker, date, style, contexts)에서 여러 모델의 예측 수집
        from collections import defaultdict

        # (ticker, date, delta_t, style, contexts_tuple) → {model: prediction}
        grouped: dict[tuple, dict[str, float]] = defaultdict(dict)

        for r in self.records:
            key = (r.ticker, r.date, r.delta_t, r.style, tuple(sorted(c.value for c in r.contexts)))
            grouped[key][r.llm_model] = r.predicted_return_mid

        # 최소 2개 이상 모델이 예측한 케이스만 필터
        multi_model_cases = {k: v for k, v in grouped.items() if len(v) >= 2}

        if not multi_model_cases:
            return None

        # 모든 모델 식별
        all_models = sorted(set(
            model for predictions in multi_model_cases.values()
            for model in predictions.keys()
        ))

        if len(all_models) < 2:
            return None

        # 모델별 예측값 배열 구성
        model_predictions: dict[str, list[float]] = {m: [] for m in all_models}
        for predictions in multi_model_cases.values():
            for model in all_models:
                if model in predictions:
                    model_predictions[model].append(predictions[model])
                else:
                    model_predictions[model].append(np.nan)

        # 상관 행렬 계산
        n_models = len(all_models)
        corr_matrix = [[0.0] * n_models for _ in range(n_models)]

        for i, m1 in enumerate(all_models):
            for j, m2 in enumerate(all_models):
                if i == j:
                    corr_matrix[i][j] = 1.0
                elif i < j:
                    # NaN 제거 후 상관 계산
                    p1 = np.array(model_predictions[m1])
                    p2 = np.array(model_predictions[m2])
                    mask = ~(np.isnan(p1) | np.isnan(p2))
                    if mask.sum() > 2:
                        corr, _ = stats.pearsonr(p1[mask], p2[mask])
                        corr_matrix[i][j] = corr
                        corr_matrix[j][i] = corr

        # 모델별 분산
        variance_by_model = {}
        for model in all_models:
            preds = [p for p in model_predictions[model] if not np.isnan(p)]
            variance_by_model[model] = np.var(preds) if preds else 0.0

        # Consensus ratio: 모든 모델이 같은 방향 예측한 비율
        consensus_count = 0
        for predictions in multi_model_cases.values():
            directions = [np.sign(v) for v in predictions.values()]
            if len(set(directions)) == 1:
                consensus_count += 1
        consensus_ratio = consensus_count / len(multi_model_cases) if multi_model_cases else 0.0

        return MultiLLMAnalysisResult(
            models=all_models,
            n_samples=len(multi_model_cases),
            correlation_matrix=corr_matrix,
            variance_by_model=variance_by_model,
            consensus_ratio=consensus_ratio,
        )


def calculate_delta_k(
    full_mae: float,
    ablated_mae: float
) -> float:
    """컨텍스트 k의 한계 기여도 계산

    Δk = L(X^{1:k-1}) - L(X^{1:k})

    양수: 해당 컨텍스트가 성능 향상에 기여
    음수: 해당 컨텍스트가 성능 저하에 기여
    """
    return ablated_mae - full_mae


def calculate_interaction_effect(
    delta_k_bull: float,
    delta_k_bear: float
) -> float:
    """RQ4: Context × Regime 상호작용 효과

    양수: Bull에서 더 효과적
    음수: Bear에서 더 효과적
    """
    return delta_k_bull - delta_k_bear


if __name__ == "__main__":
    # 테스트
    from .config import PromptStyle, ContextType, Regime
    from .llm_client import PredictionResult

    evaluator = Evaluator()

    # 더미 데이터 추가
    for i in range(20):
        mock_prediction = PredictionResult(
            direction="up" if i % 2 == 0 else "down",
            return_min=-0.02 + i * 0.001,
            return_max=0.02 + i * 0.001,
            confidence=0.6,
            reasoning="Test",
            raw_response="Test",
            model="mock-model",
            tokens_used=100,
        )

        evaluator.add_record(
            ticker="AAPL",
            date=f"2024-12-{i+1:02d}",
            delta_t="1D",
            style=PromptStyle.A if i % 3 == 0 else PromptStyle.B if i % 3 == 1 else PromptStyle.C,
            contexts=list(ContextType),
            regime=Regime.BULL if i % 2 == 0 else Regime.BEAR,
            prediction=mock_prediction,
            actual_return=0.01 if i % 2 == 0 else -0.01,
        )

    # 평가
    metrics = evaluator.evaluate()
    print(f"N Samples: {metrics.n_samples}")
    print(f"MAE: {metrics.mae:.4f}")
    print(f"RMSE: {metrics.rmse:.4f}")
    print(f"Directional Accuracy: {metrics.directional_accuracy:.2%}")

    # 스타일별 평가
    print("\n=== By Style (RQ1) ===")
    for style, m in evaluator.evaluate_by_style().items():
        print(f"{style.value}: MAE={m.mae:.4f}, DA={m.directional_accuracy:.2%}")

    # Regime별 평가
    print("\n=== By Regime (RQ3) ===")
    for regime, r in evaluator.evaluate_by_regime().items():
        print(f"{regime.value}: MAE={r.mae:.4f}, Quality-Loss Corr={r.quality_loss_correlation:.2f}")
