"""IPOS Configuration - 실험 설정 및 상수 정의"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


class PromptStyle(str, Enum):
    """프롬프트 스타일 (RQ1)"""
    A = "compact"      # 간결형: 각 섹션 2문장 이내
    B = "structured"   # 구조화형: 신호 2개 + 영향 + 리스크
    C = "scenario"     # 시나리오형: 시나리오 2개 + 확률


class ContextType(str, Enum):
    """컨텍스트 유형 (RQ2)"""
    QUANT = "quant"
    NEWS = "news"
    FUNDAMENTAL = "fundamental"
    MACRO = "macro"


class Regime(str, Enum):
    """시장 국면 (RQ3, RQ4)"""
    BULL = "bull"
    BEAR = "bear"


class MarketType(str, Enum):
    """시장 유형"""
    KOSPI = "kospi"
    NASDAQ = "nasdaq"


class DeltaT(str, Enum):
    """예측 구간"""
    H4_1 = "4H-1"  # 09:00 → 13:00
    H4_2 = "4H-2"  # 13:00 → Close
    D1 = "1D"      # Close → Next Close


@dataclass
class TickerConfig:
    """종목 설정"""
    # NASDAQ 상위 5종목
    NASDAQ_TOP: list[str] = field(default_factory=lambda: [
        "AAPL", "MSFT", "NVDA", "AMZN", "META"
    ])
    # NASDAQ 하위 5종목
    NASDAQ_BOTTOM: list[str] = field(default_factory=lambda: [
        "RIVN", "SNAP", "PLTR", "COIN", "ZM"
    ])
    # KOSPI 상위 5종목
    KOSPI_TOP: list[str] = field(default_factory=lambda: [
        "005930.KS",  # 삼성전자
        "000660.KS",  # SK하이닉스
        "005380.KS",  # 현대차
        "207940.KS",  # 삼성바이오로직스
        "373220.KS",  # LG에너지솔루션
    ])
    # KOSPI 하위 5종목
    KOSPI_BOTTOM: list[str] = field(default_factory=lambda: [
        "042660.KS",  # 한화오션
        "454910.KS",  # 두산로보틱스
        "028300.KS",  # HLB
        "247540.KS",  # 에코프로비엠
        "293490.KS",  # 카카오게임즈
    ])

    @property
    def all_tickers(self) -> list[str]:
        return self.NASDAQ_TOP + self.NASDAQ_BOTTOM + self.KOSPI_TOP + self.KOSPI_BOTTOM

    @property
    def nasdaq_tickers(self) -> list[str]:
        return self.NASDAQ_TOP + self.NASDAQ_BOTTOM

    @property
    def kospi_tickers(self) -> list[str]:
        return self.KOSPI_TOP + self.KOSPI_BOTTOM


@dataclass
class RegimeConfig:
    """Regime 판정 설정"""
    ma_window: int = 20          # 이동평균 기간
    vix_fear_threshold: float = 20.0
    rsi_greed_threshold: float = 60.0
    rsi_fear_threshold: float = 40.0


@dataclass
class ExperimentConfig:
    """실험 설정"""
    # 실험 기간
    start_date: str = "2026-03-01"
    end_date: str = "2026-03-31"

    # 컨텍스트 설정
    news_count: int = 5          # 수집할 뉴스 개수
    lookback_days: int = 20      # 수치 데이터 룩백 기간 (L)

    # API 설정
    llm_models: list[str] = field(default_factory=lambda: [
        "gpt-5.2",
        "claude-sonnet-4.6"
    ])

    # 평가 설정
    min_samples_per_condition: int = 20  # 조건당 최소 샘플 수


@dataclass
class APIConfig:
    """API 설정 (환경변수에서 로드)"""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    fred_api_key: str = ""

    @classmethod
    def from_env(cls) -> "APIConfig":
        import os
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
            fred_api_key=os.getenv("FRED_API_KEY", ""),
        )


# 컨텍스트 버전 (RQ2 Ablation)
CONTEXT_VERSIONS: dict[str, list[ContextType]] = {
    "full": [ContextType.QUANT, ContextType.NEWS, ContextType.FUNDAMENTAL, ContextType.MACRO],
    "-news": [ContextType.QUANT, ContextType.FUNDAMENTAL, ContextType.MACRO],
    "-fundamental": [ContextType.QUANT, ContextType.NEWS, ContextType.MACRO],
    "-macro": [ContextType.QUANT, ContextType.NEWS, ContextType.FUNDAMENTAL],
    "quant-only": [ContextType.QUANT],
}


# 기본 설정 인스턴스
TICKERS = TickerConfig()
REGIME_CONFIG = RegimeConfig()
EXPERIMENT_CONFIG = ExperimentConfig()
