"""Regime 판정 모듈 - 시장 국면 탐지

Bull vs Bear 판정 (RQ3, RQ4)
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

import numpy as np
import pandas as pd
import yfinance as yf

from .config import Regime, MarketType, REGIME_CONFIG

logger = logging.getLogger(__name__)


@dataclass
class RegimeInfo:
    """시장 국면 정보"""
    date: str
    market: MarketType
    regime: Regime
    index_close: float
    ma_20: float
    vix: float | None
    rsi: float | None
    confidence: float  # 판정 확신도


class RegimeDetector:
    """시장 국면 탐지기"""

    # 시장별 대표 지수
    INDEX_TICKERS = {
        MarketType.KOSPI: "^KS11",      # KOSPI 지수
        MarketType.NASDAQ: "^IXIC",     # NASDAQ Composite
    }

    def __init__(self, config: type = REGIME_CONFIG):
        self.ma_window = config.ma_window
        self.vix_fear_threshold = config.vix_fear_threshold
        self.rsi_greed_threshold = config.rsi_greed_threshold
        self.rsi_fear_threshold = config.rsi_fear_threshold
        self._cache: dict[str, pd.DataFrame] = {}

    def detect(self, market: MarketType, target_date: str) -> RegimeInfo:
        """시장 국면 판정

        Args:
            market: 시장 유형 (KOSPI/NASDAQ)
            target_date: 대상 날짜

        Returns:
            RegimeInfo 객체
        """
        index_ticker = self.INDEX_TICKERS[market]

        # 지수 데이터 수집
        end_date = datetime.strptime(target_date, "%Y-%m-%d")
        start_date = end_date - timedelta(days=self.ma_window + 30)

        cache_key = f"{index_ticker}_{start_date.date()}_{end_date.date()}"
        if cache_key not in self._cache:
            try:
                df = yf.download(
                    index_ticker,
                    start=start_date.strftime("%Y-%m-%d"),
                    end=(end_date + timedelta(days=1)).strftime("%Y-%m-%d"),
                    progress=False,
                    auto_adjust=True
                )
                # 멀티인덱스 컬럼 처리
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                self._cache[cache_key] = df
            except Exception as e:
                logger.error(f"Failed to download index {index_ticker}: {e}")
                # 기본값 반환
                return RegimeInfo(
                    date=target_date,
                    market=market,
                    regime=Regime.BULL,  # 기본값
                    index_close=0.0,
                    ma_20=0.0,
                    vix=None,
                    rsi=None,
                    confidence=0.0,
                )

        df = self._cache[cache_key].copy()
        df = df[df.index <= target_date]

        if len(df) < self.ma_window:
            logger.warning(f"Insufficient data for regime detection on {target_date}")
            return RegimeInfo(
                date=target_date,
                market=market,
                regime=Regime.BULL,
                index_close=0.0,
                ma_20=0.0,
                vix=None,
                rsi=None,
                confidence=0.0,
            )

        # 종가 및 이동평균
        close_series = df["Close"]
        close = float(close_series.iloc[-1])
        ma_20 = float(close_series.rolling(window=self.ma_window).mean().iloc[-1])

        # RSI 계산
        returns = df["Close"].pct_change().dropna()
        rsi = self._calculate_rsi(returns.values)

        # VIX 수집 (NASDAQ만)
        vix = None
        if market == MarketType.NASDAQ:
            vix = self._get_vix(target_date)

        # Regime 판정
        regime, confidence = self._determine_regime(close, ma_20, vix, rsi)

        return RegimeInfo(
            date=target_date,
            market=market,
            regime=regime,
            index_close=close,
            ma_20=ma_20,
            vix=vix,
            rsi=rsi,
            confidence=confidence,
        )

    def _calculate_rsi(self, returns: np.ndarray, period: int = 14) -> float:
        """RSI 계산"""
        if len(returns) < period:
            return 50.0

        gains = np.maximum(returns, 0)
        losses = np.abs(np.minimum(returns, 0))

        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def _get_vix(self, target_date: str) -> float | None:
        """VIX 지수 수집"""
        try:
            end_date = datetime.strptime(target_date, "%Y-%m-%d")
            start_date = end_date - timedelta(days=5)

            vix_df = yf.download(
                "^VIX",
                start=start_date.strftime("%Y-%m-%d"),
                end=(end_date + timedelta(days=1)).strftime("%Y-%m-%d"),
                progress=False,
                auto_adjust=True
            )

            # 멀티인덱스 컬럼 처리
            if isinstance(vix_df.columns, pd.MultiIndex):
                vix_df.columns = vix_df.columns.get_level_values(0)

            if len(vix_df) > 0:
                vix_df = vix_df[vix_df.index <= target_date]
                return float(vix_df["Close"].iloc[-1])
        except Exception as e:
            logger.warning(f"Failed to get VIX: {e}")

        return None

    def _determine_regime(
        self,
        close: float,
        ma_20: float,
        vix: float | None,
        rsi: float | None
    ) -> tuple[Regime, float]:
        """Regime 최종 판정

        기본 규칙: 종가 > 20일 MA → Bull, else → Bear
        보조 지표(VIX, RSI)로 확신도 조정

        Returns:
            (Regime, confidence) 튜플
        """
        # 기본 판정
        if close > ma_20:
            regime = Regime.BULL
            base_confidence = min((close / ma_20 - 1) * 10, 0.5)  # 이격도 기반
        else:
            regime = Regime.BEAR
            base_confidence = min((1 - close / ma_20) * 10, 0.5)

        confidence = 0.5 + base_confidence

        # VIX 보조 판정
        if vix is not None:
            if regime == Regime.BEAR and vix > self.vix_fear_threshold:
                confidence += 0.1  # Bear + 높은 VIX = 확신 증가
            elif regime == Regime.BULL and vix < self.vix_fear_threshold:
                confidence += 0.1  # Bull + 낮은 VIX = 확신 증가

        # RSI 보조 판정
        if rsi is not None:
            if regime == Regime.BULL and rsi > self.rsi_greed_threshold:
                confidence += 0.1  # Bull + 과매수 = 확신 증가 (but 반전 주의)
            elif regime == Regime.BEAR and rsi < self.rsi_fear_threshold:
                confidence += 0.1  # Bear + 과매도 = 확신 증가

        return regime, min(confidence, 1.0)

    def detect_batch(
        self,
        market: MarketType,
        start_date: str,
        end_date: str
    ) -> list[RegimeInfo]:
        """기간별 Regime 일괄 판정

        Args:
            market: 시장 유형
            start_date: 시작 날짜
            end_date: 종료 날짜

        Returns:
            RegimeInfo 리스트
        """
        date_range = pd.date_range(start=start_date, end=end_date, freq="B")
        results = []

        for date in date_range:
            date_str = date.strftime("%Y-%m-%d")
            try:
                info = self.detect(market, date_str)
                results.append(info)
            except Exception as e:
                logger.warning(f"Failed to detect regime for {date_str}: {e}")

        return results


def get_regime_for_ticker(ticker: str, target_date: str) -> RegimeInfo:
    """종목 티커 기반 Regime 판정

    Args:
        ticker: 종목 티커
        target_date: 대상 날짜

    Returns:
        RegimeInfo 객체
    """
    # 티커에서 시장 유형 추론
    if ticker.endswith(".KS") or ticker.endswith(".KQ"):
        market = MarketType.KOSPI
    else:
        market = MarketType.NASDAQ

    detector = RegimeDetector()
    return detector.detect(market, target_date)


if __name__ == "__main__":
    # 테스트
    logging.basicConfig(level=logging.INFO)

    detector = RegimeDetector()

    # NASDAQ Regime 판정
    info = detector.detect(MarketType.NASDAQ, "2024-12-20")
    print(f"Market: {info.market.value}")
    print(f"Date: {info.date}")
    print(f"Regime: {info.regime.value}")
    print(f"Index Close: {info.index_close:.2f}")
    print(f"MA(20): {info.ma_20:.2f}")
    print(f"VIX: {info.vix:.2f}" if info.vix else "VIX: N/A")
    print(f"RSI: {info.rsi:.2f}" if info.rsi else "RSI: N/A")
    print(f"Confidence: {info.confidence:.2f}")
