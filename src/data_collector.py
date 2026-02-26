"""데이터 수집 모듈 - Multi-Context Acquisition

X_numeric: 가격/거래량/변동성 시계열 (yfinance)
X_quant: 퀀트 지표 (1D return, RSI 등)
X_news: 뉴스 감성/강도 (RSS)
X_fundamental: 실적 서프라이즈 (Yahoo API)
X_macro: 매크로 지표 (FRED)
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

from .config import ContextType, REGIME_CONFIG, EXPERIMENT_CONFIG

logger = logging.getLogger(__name__)


@dataclass
class QuantContext:
    """퀀트 컨텍스트 데이터"""
    ticker: str
    date: str
    return_1d: float           # 1일 수익률
    return_5d: float           # 5일 수익률
    volume_ratio: float        # 거래량 비율 (현재/20일 평균)
    volatility_20d: float      # 20일 변동성
    rsi_14: float              # RSI(14)
    ma_20_diff: float          # (종가 - 20일 MA) / 20일 MA


@dataclass
class NewsContext:
    """뉴스 컨텍스트 데이터"""
    ticker: str
    date: str
    news_score: float          # 감성 점수 평균 (-1 ~ 1)
    news_intensity: float      # log(1 + 뉴스 수)
    headlines: list[str] = field(default_factory=list)


@dataclass
class FundamentalContext:
    """펀더멘털 컨텍스트 데이터"""
    ticker: str
    date: str
    eps_surprise: float | None     # (실제 - 예상) / |예상|
    pe_ratio: float | None
    market_cap: float | None


@dataclass
class MacroContext:
    """매크로 컨텍스트 데이터"""
    date: str
    yield_10y: float               # 10년물 금리
    yield_delta: float             # 금리 변화
    vix: float                     # VIX
    vix_z: float                   # VIX z-score


@dataclass
class NumericData:
    """수치 시계열 데이터 (X_numeric)"""
    ticker: str
    dates: list[str]
    close: list[float]
    volume: list[float]
    high: list[float]
    low: list[float]
    returns: list[float]


@dataclass
class MultiContext:
    """통합 컨텍스트 데이터"""
    ticker: str
    date: str
    numeric: NumericData
    quant: QuantContext
    news: NewsContext | None
    fundamental: FundamentalContext | None
    macro: MacroContext | None


class DataCollector:
    """Multi-Context 데이터 수집기"""

    def __init__(self, lookback_days: int = 20):
        self.lookback_days = lookback_days
        self._cache: dict[str, pd.DataFrame] = {}

    def collect(
        self,
        ticker: str,
        target_date: str,
        contexts: list[ContextType] | None = None
    ) -> MultiContext:
        """지정된 종목/날짜에 대한 멀티 컨텍스트 데이터 수집

        Args:
            ticker: 종목 티커
            target_date: 대상 날짜 (YYYY-MM-DD)
            contexts: 수집할 컨텍스트 유형 리스트 (None이면 전체)

        Returns:
            MultiContext 객체
        """
        if contexts is None:
            contexts = list(ContextType)

        # 수치 데이터 수집 (항상 필요)
        numeric = self._collect_numeric(ticker, target_date)
        quant = self._collect_quant(ticker, target_date, numeric)

        # 선택적 컨텍스트 수집
        news = self._collect_news(ticker, target_date) if ContextType.NEWS in contexts else None
        fundamental = self._collect_fundamental(ticker, target_date) if ContextType.FUNDAMENTAL in contexts else None
        macro = self._collect_macro(target_date) if ContextType.MACRO in contexts else None

        return MultiContext(
            ticker=ticker,
            date=target_date,
            numeric=numeric,
            quant=quant,
            news=news,
            fundamental=fundamental,
            macro=macro,
        )

    def _collect_numeric(self, ticker: str, target_date: str) -> NumericData:
        """수치 시계열 데이터 수집 (yfinance)"""
        end_date = datetime.strptime(target_date, "%Y-%m-%d")
        start_date = end_date - timedelta(days=self.lookback_days + 10)  # 여유분 추가

        cache_key = f"{ticker}_{start_date.date()}_{end_date.date()}"
        if cache_key not in self._cache:
            try:
                df = yf.download(
                    ticker,
                    start=start_date.strftime("%Y-%m-%d"),
                    end=(end_date + timedelta(days=1)).strftime("%Y-%m-%d"),
                    progress=False,
                    auto_adjust=True
                )
                # 멀티인덱스 컬럼 처리 (yfinance 최신 버전)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                self._cache[cache_key] = df
            except Exception as e:
                logger.error(f"Failed to download {ticker}: {e}")
                raise

        df = self._cache[cache_key].copy()

        # target_date 이전 데이터만 사용 (look-ahead bias 방지)
        df = df[df.index <= target_date].tail(self.lookback_days)

        if len(df) < 5:
            raise ValueError(f"Insufficient data for {ticker} on {target_date}")

        # 수익률 계산
        close_series = df["Close"]
        returns = close_series.pct_change().fillna(0).values.tolist()

        return NumericData(
            ticker=ticker,
            dates=[d.strftime("%Y-%m-%d") for d in df.index],
            close=close_series.values.tolist(),
            volume=df["Volume"].values.tolist(),
            high=df["High"].values.tolist(),
            low=df["Low"].values.tolist(),
            returns=returns,
        )

    def _collect_quant(
        self,
        ticker: str,
        target_date: str,
        numeric: NumericData
    ) -> QuantContext:
        """퀀트 지표 계산"""
        closes = np.array(numeric.close)
        volumes = np.array(numeric.volume)
        returns = np.array(numeric.returns)

        # 1일/5일 수익률
        return_1d = returns[-1] if len(returns) > 0 else 0.0
        return_5d = (closes[-1] / closes[-5] - 1) if len(closes) >= 5 else 0.0

        # 거래량 비율
        vol_avg = np.mean(volumes) if len(volumes) > 0 else 1.0
        volume_ratio = volumes[-1] / vol_avg if vol_avg > 0 else 1.0

        # 20일 변동성
        volatility_20d = np.std(returns) * np.sqrt(252) if len(returns) > 1 else 0.0

        # RSI(14)
        rsi_14 = self._calculate_rsi(returns, period=14)

        # MA 대비 이격도
        ma_20 = np.mean(closes) if len(closes) > 0 else closes[-1]
        ma_20_diff = (closes[-1] - ma_20) / ma_20 if ma_20 > 0 else 0.0

        return QuantContext(
            ticker=ticker,
            date=target_date,
            return_1d=return_1d,
            return_5d=return_5d,
            volume_ratio=volume_ratio,
            volatility_20d=volatility_20d,
            rsi_14=rsi_14,
            ma_20_diff=ma_20_diff,
        )

    def _calculate_rsi(self, returns: np.ndarray, period: int = 14) -> float:
        """RSI 계산"""
        if len(returns) < period:
            return 50.0  # 기본값

        gains = np.maximum(returns, 0)
        losses = np.abs(np.minimum(returns, 0))

        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _collect_news(self, ticker: str, target_date: str) -> NewsContext:
        """뉴스 데이터 수집 (RSS) - 시뮬레이션"""
        # TODO: 실제 RSS 피드 연동 구현
        # 현재는 더미 데이터 반환
        logger.warning(f"News collection not implemented, returning dummy data for {ticker}")

        return NewsContext(
            ticker=ticker,
            date=target_date,
            news_score=0.0,  # 중립
            news_intensity=0.0,
            headlines=[],
        )

    def _collect_fundamental(self, ticker: str, target_date: str) -> FundamentalContext:
        """펀더멘털 데이터 수집 (Yahoo Finance)"""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            # EPS 서프라이즈 계산
            eps_surprise = None
            if "trailingEps" in info and "forwardEps" in info:
                actual = info.get("trailingEps", 0)
                estimate = info.get("forwardEps", 0)
                if estimate and estimate != 0:
                    eps_surprise = (actual - estimate) / abs(estimate)

            return FundamentalContext(
                ticker=ticker,
                date=target_date,
                eps_surprise=eps_surprise,
                pe_ratio=info.get("trailingPE"),
                market_cap=info.get("marketCap"),
            )
        except Exception as e:
            logger.warning(f"Failed to get fundamental data for {ticker}: {e}")
            return FundamentalContext(
                ticker=ticker,
                date=target_date,
                eps_surprise=None,
                pe_ratio=None,
                market_cap=None,
            )

    def _collect_macro(self, target_date: str) -> MacroContext:
        """매크로 데이터 수집 (FRED) - 시뮬레이션"""
        # TODO: FRED API 연동 구현
        # 현재는 VIX 데이터만 yfinance로 수집
        try:
            end_date = datetime.strptime(target_date, "%Y-%m-%d")
            start_date = end_date - timedelta(days=30)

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
                close_series = vix_df["Close"]
                vix = float(close_series.iloc[-1])
                vix_mean = float(close_series.mean())
                vix_std = float(close_series.std())
                vix_z = (vix - vix_mean) / vix_std if vix_std > 0 else 0.0
            else:
                vix = 20.0
                vix_z = 0.0

            return MacroContext(
                date=target_date,
                yield_10y=0.0,      # TODO: FRED 연동
                yield_delta=0.0,    # TODO: FRED 연동
                vix=vix,
                vix_z=vix_z,
            )
        except Exception as e:
            logger.warning(f"Failed to get macro data: {e}")
            return MacroContext(
                date=target_date,
                yield_10y=0.0,
                yield_delta=0.0,
                vix=20.0,
                vix_z=0.0,
            )


def collect_for_experiment(
    tickers: list[str],
    start_date: str,
    end_date: str,
    contexts: list[ContextType] | None = None
) -> dict[str, list[MultiContext]]:
    """실험용 배치 데이터 수집

    Args:
        tickers: 종목 리스트
        start_date: 시작 날짜
        end_date: 종료 날짜
        contexts: 컨텍스트 유형 리스트

    Returns:
        {ticker: [MultiContext, ...]} 딕셔너리
    """
    collector = DataCollector()
    results: dict[str, list[MultiContext]] = {}

    # 거래일 생성
    date_range = pd.date_range(start=start_date, end=end_date, freq="B")

    for ticker in tickers:
        results[ticker] = []
        for date in date_range:
            date_str = date.strftime("%Y-%m-%d")
            try:
                ctx = collector.collect(ticker, date_str, contexts)
                results[ticker].append(ctx)
                logger.info(f"Collected {ticker} on {date_str}")
            except Exception as e:
                logger.warning(f"Failed to collect {ticker} on {date_str}: {e}")

    return results


if __name__ == "__main__":
    # 테스트 실행
    logging.basicConfig(level=logging.INFO)

    collector = DataCollector()
    ctx = collector.collect("AAPL", "2024-12-20")

    print(f"Ticker: {ctx.ticker}")
    print(f"Date: {ctx.date}")
    print(f"Quant - 1D Return: {ctx.quant.return_1d:.4f}")
    print(f"Quant - RSI: {ctx.quant.rsi_14:.2f}")
    print(f"Macro - VIX: {ctx.macro.vix:.2f}" if ctx.macro else "Macro: N/A")
