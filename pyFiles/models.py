from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class TradeSide(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class TradeDecision:
    side: TradeSide
    number_of_stocks: int = 0


@dataclass(frozen=True)
class MarketBar:
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
