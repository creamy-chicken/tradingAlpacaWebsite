from __future__ import annotations

from abc import ABC, abstractmethod

from models import TradeDecision, TradeSide
from models import MarketBar
from datetime import time


class Strategy(ABC):
    """Explicit base class every trading strategy must implement."""

    @abstractmethod
    def on_price(self,  bar: MarketBar) -> TradeDecision:
        """Return the action to take for the latest market price."""



    @abstractmethod
    def on_fill(self, action: TradeDecision) -> None:
        """Update strategy state after the broker accepts an order."""


class ThresholdStrategy(Strategy):
    """A tiny threshold strategy class."""

    order_qty = 2
    number_of_stocks = 0
    market_open_event = True

    def __init__(self):
        self.close_prices = []


    def on_price(self, bar: MarketBar) -> TradeDecision:

        self.close_prices.append(bar.close)
        if len(self.close_prices) > 1:
            previous_price = self.close_prices[-2]
        else:
            previous_price = bar.close
    
        current_price = bar.close

        self.buy_below = previous_price-0.01
        self.sell_above = previous_price + 0.01


        if(self.isMarketAboutToClose(bar) and self.number_of_stocks > 0):
            return TradeDecision(TradeSide.SELL, self.number_of_stocks)

        if self.number_of_stocks == 0 or current_price <= self.buy_below:
            return TradeDecision(TradeSide.BUY, self.order_qty)

        if self.number_of_stocks > 0 and current_price >= self.sell_above:
            return TradeDecision(TradeSide.SELL, self.order_qty)

        return TradeDecision(TradeSide.HOLD)

    def on_fill(self, action: TradeDecision) -> None:
        """Update strategy state only after the broker accepts a simulated order."""
        
        if action.side == TradeSide.BUY:
            self.number_of_stocks += action.number_of_stocks
        elif action.side == TradeSide.SELL:
            self.number_of_stocks -= action.number_of_stocks

    def isMarketAboutToClose(self, bar: MarketBar) -> bool:
        return bar.timestamp.time() >= time(15, 59)            


