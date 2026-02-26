"""파이프라인 테스트"""

import pytest
from src.config import PromptStyle, ContextType, DeltaT, Regime, TICKERS
from src.llm_client import MockLLMClient, PredictionResult
from src.evaluator import Evaluator, calculate_delta_k


class TestMockLLMClient:
    """Mock LLM 클라이언트 테스트"""

    def test_predict_returns_valid_result(self):
        client = MockLLMClient()
        result = client.predict(
            system_prompt="Test system",
            user_prompt="Test user"
        )

        assert isinstance(result, PredictionResult)
        assert result.direction in ["up", "down", "neutral"]
        assert 0 <= result.confidence <= 1
        assert result.return_min <= result.return_max

    def test_predict_model_name(self):
        client = MockLLMClient(model="test-model")
        result = client.predict("sys", "user")

        assert result.model == "test-model"


class TestEvaluator:
    """평가기 테스트"""

    def setup_method(self):
        self.evaluator = Evaluator()

    def _create_mock_prediction(
        self,
        direction: str = "up",
        return_min: float = -0.01,
        return_max: float = 0.02
    ) -> PredictionResult:
        return PredictionResult(
            direction=direction,
            return_min=return_min,
            return_max=return_max,
            confidence=0.6,
            reasoning="Test",
            raw_response="Test",
            model="mock",
            tokens_used=100,
        )

    def test_empty_evaluation(self):
        metrics = self.evaluator.evaluate()
        assert metrics.n_samples == 0
        assert metrics.mae == 0.0

    def test_single_record_evaluation(self):
        prediction = self._create_mock_prediction(
            direction="up",
            return_min=0.01,
            return_max=0.03
        )

        self.evaluator.add_record(
            ticker="AAPL",
            date="2024-12-20",
            delta_t="1D",
            style=PromptStyle.A,
            contexts=list(ContextType),
            regime=Regime.BULL,
            prediction=prediction,
            actual_return=0.02,
        )

        metrics = self.evaluator.evaluate()
        assert metrics.n_samples == 1
        assert metrics.mae == 0.0  # (0.01+0.03)/2 = 0.02 == actual

    def test_directional_accuracy(self):
        # 방향 일치 케이스
        self.evaluator.add_record(
            ticker="AAPL",
            date="2024-12-20",
            delta_t="1D",
            style=PromptStyle.A,
            contexts=list(ContextType),
            regime=Regime.BULL,
            prediction=self._create_mock_prediction("up", 0.01, 0.02),
            actual_return=0.01,  # 양수 → 방향 일치
        )

        # 방향 불일치 케이스
        self.evaluator.add_record(
            ticker="AAPL",
            date="2024-12-21",
            delta_t="1D",
            style=PromptStyle.A,
            contexts=list(ContextType),
            regime=Regime.BULL,
            prediction=self._create_mock_prediction("up", 0.01, 0.02),
            actual_return=-0.01,  # 음수 → 방향 불일치
        )

        metrics = self.evaluator.evaluate()
        assert metrics.directional_accuracy == 0.5

    def test_evaluate_by_style(self):
        for style in PromptStyle:
            self.evaluator.add_record(
                ticker="AAPL",
                date="2024-12-20",
                delta_t="1D",
                style=style,
                contexts=list(ContextType),
                regime=Regime.BULL,
                prediction=self._create_mock_prediction(),
                actual_return=0.01,
            )

        by_style = self.evaluator.evaluate_by_style()
        assert len(by_style) == 3
        assert all(m.n_samples == 1 for m in by_style.values())


class TestDeltaK:
    """한계 기여도 계산 테스트"""

    def test_positive_contribution(self):
        # 컨텍스트 추가로 MAE 감소 = 양의 기여도
        full_mae = 0.01
        ablated_mae = 0.02  # 제거 시 MAE 증가
        delta_k = calculate_delta_k(full_mae, ablated_mae)
        assert delta_k > 0  # 해당 컨텍스트가 성능 향상에 기여

    def test_negative_contribution(self):
        # 컨텍스트 추가로 MAE 증가 = 음의 기여도
        full_mae = 0.02
        ablated_mae = 0.01  # 제거 시 MAE 감소
        delta_k = calculate_delta_k(full_mae, ablated_mae)
        assert delta_k < 0  # 해당 컨텍스트가 오히려 성능 저하


class TestConfig:
    """설정 테스트"""

    def test_tickers_count(self):
        assert len(TICKERS.all_tickers) == 20
        assert len(TICKERS.nasdaq_tickers) == 10
        assert len(TICKERS.kospi_tickers) == 10

    def test_prompt_styles(self):
        assert len(PromptStyle) == 3
        assert PromptStyle.A.value == "compact"
        assert PromptStyle.B.value == "structured"
        assert PromptStyle.C.value == "scenario"

    def test_context_types(self):
        assert len(ContextType) == 4


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
