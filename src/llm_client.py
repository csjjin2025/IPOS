"""LLM 호출 모듈 - GPT / Claude API 클라이언트

X_LLM(P_style/P_context) 생성을 위한 LLM 호출
"""

import json
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

from .config import APIConfig

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """LLM 예측 결과"""
    direction: Literal["up", "down", "neutral"]
    return_min: float
    return_max: float
    confidence: float
    reasoning: str
    raw_response: str
    model: str
    tokens_used: int


class LLMClient(ABC):
    """LLM 클라이언트 추상 클래스"""

    @abstractmethod
    def predict(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3
    ) -> PredictionResult:
        """예측 수행"""
        pass

    def _parse_response(self, response: str, model: str, tokens: int) -> PredictionResult:
        """LLM 응답 파싱"""
        # 기본값
        direction = "neutral"
        return_min = 0.0
        return_max = 0.0
        confidence = 0.5

        # Direction 파싱
        direction_match = re.search(
            r"Direction:\s*(Up|Down|Neutral)",
            response,
            re.IGNORECASE
        )
        if direction_match:
            direction = direction_match.group(1).lower()

        # Return Range 파싱
        range_match = re.search(
            r"Expected Return Range:\s*\[?\s*([+-]?\d+\.?\d*)%?\s*,?\s*([+-]?\d+\.?\d*)%?\s*\]?",
            response,
            re.IGNORECASE
        )
        if range_match:
            return_min = float(range_match.group(1)) / 100
            return_max = float(range_match.group(2)) / 100

        # Confidence 파싱
        conf_match = re.search(
            r"(?:Confidence|Level):\s*(\d+\.?\d*)",
            response,
            re.IGNORECASE
        )
        if conf_match:
            confidence = float(conf_match.group(1))
            if confidence > 1:
                confidence = confidence / 100

        # Reasoning 추출
        reasoning_match = re.search(
            r"\[Reasoning\](.*?)(?:\[Confidence\]|\Z)",
            response,
            re.DOTALL | re.IGNORECASE
        )
        reasoning = reasoning_match.group(1).strip() if reasoning_match else response[:500]

        return PredictionResult(
            direction=direction,
            return_min=return_min,
            return_max=return_max,
            confidence=confidence,
            reasoning=reasoning,
            raw_response=response,
            model=model,
            tokens_used=tokens,
        )


class OpenAIClient(LLMClient):
    """OpenAI GPT 클라이언트"""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=self.api_key)
            except ImportError:
                raise ImportError("openai package not installed. Run: pip install openai")
        return self._client

    def predict(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3
    ) -> PredictionResult:
        client = self._get_client()

        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=2000,
            )

            content = response.choices[0].message.content
            tokens = response.usage.total_tokens if response.usage else 0

            return self._parse_response(content, self.model, tokens)

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise


class AnthropicClient(LLMClient):
    """Anthropic Claude 클라이언트"""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        self.api_key = api_key
        self.model = model
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError("anthropic package not installed. Run: pip install anthropic")
        return self._client

    def predict(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3
    ) -> PredictionResult:
        client = self._get_client()

        try:
            response = client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )

            content = response.content[0].text
            tokens = response.usage.input_tokens + response.usage.output_tokens

            return self._parse_response(content, self.model, tokens)

        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            raise


class MockLLMClient(LLMClient):
    """테스트용 Mock LLM 클라이언트"""

    def __init__(self, model: str = "mock-model"):
        self.model = model

    def predict(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3
    ) -> PredictionResult:
        # 더미 응답 생성
        import random

        direction = random.choice(["up", "down", "neutral"])
        base_return = random.uniform(-0.03, 0.03)

        mock_response = f"""[Prediction]
Direction: {direction.capitalize()}
Expected Return Range: [{base_return-0.01:.1%}, {base_return+0.01:.1%}]

[Reasoning]
1. Quant: Mock quant analysis shows mixed signals.
2. News: Mock news sentiment is neutral.
3. Fundamental: Mock fundamental data is stable.
4. Market/Macro: Mock macro environment is uncertain.

[Confidence]
Level: 0.55"""

        return self._parse_response(mock_response, self.model, 100)


class LLMClientFactory:
    """LLM 클라이언트 팩토리"""

    @staticmethod
    def create(
        provider: Literal["openai", "anthropic", "mock"],
        api_config: APIConfig | None = None,
        model: str | None = None
    ) -> LLMClient:
        """LLM 클라이언트 생성

        Args:
            provider: LLM 제공자 ("openai", "anthropic", "mock")
            api_config: API 설정 (None이면 환경변수에서 로드)
            model: 모델명 (None이면 기본값 사용)

        Returns:
            LLMClient 인스턴스
        """
        if api_config is None:
            api_config = APIConfig.from_env()

        if provider == "openai":
            return OpenAIClient(
                api_key=api_config.openai_api_key,
                model=model or "gpt-4o"
            )
        elif provider == "anthropic":
            return AnthropicClient(
                api_key=api_config.anthropic_api_key,
                model=model or "claude-sonnet-4-20250514"
            )
        elif provider == "mock":
            return MockLLMClient(model=model or "mock-model")
        else:
            raise ValueError(f"Unknown provider: {provider}")


def predict_with_multiple_llms(
    system_prompt: str,
    user_prompt: str,
    providers: list[Literal["openai", "anthropic"]],
    api_config: APIConfig | None = None
) -> dict[str, PredictionResult]:
    """RQ5: 다중 LLM으로 예측 수행

    Args:
        system_prompt: 시스템 프롬프트
        user_prompt: 사용자 프롬프트
        providers: LLM 제공자 리스트
        api_config: API 설정

    Returns:
        {provider: PredictionResult} 딕셔너리
    """
    results = {}

    for provider in providers:
        try:
            client = LLMClientFactory.create(provider, api_config)
            result = client.predict(system_prompt, user_prompt)
            results[provider] = result
            logger.info(f"{provider}: {result.direction} ({result.confidence:.2f})")
        except Exception as e:
            logger.error(f"Failed to get prediction from {provider}: {e}")

    return results


if __name__ == "__main__":
    # Mock 클라이언트 테스트
    logging.basicConfig(level=logging.INFO)

    client = MockLLMClient()
    result = client.predict(
        system_prompt="You are a financial analyst.",
        user_prompt="Predict AAPL return for tomorrow."
    )

    print(f"Direction: {result.direction}")
    print(f"Return Range: [{result.return_min:.2%}, {result.return_max:.2%}]")
    print(f"Confidence: {result.confidence:.2f}")
    print(f"Model: {result.model}")
