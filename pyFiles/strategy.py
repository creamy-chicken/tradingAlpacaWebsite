from __future__ import annotations

from abc import ABC, abstractmethod

from models import TradeDecision, TradeSide
from models import MarketBar

class Strategy(ABC):
    """Explicit base class every trading strategy must implement."""

    @abstractmethod
    def on_price(self, price: float) -> TradeDecision:
        """Return the action to take for the latest market price."""

    @abstractmethod
    def on_fill(self, action: TradeDecision) -> None:
        """Update strategy state after the broker accepts an order."""


class ThresholdStrategy(Strategy):
    """A tiny threshold strategy class."""

    order_qty = 30

    number_of_stocks = 0
    market_open_event = True

    def on_price(self, bar: MarketBar) -> TradeDecision:
        price = bar.close
        if self.market_open_event:
            self.buy_below = price+0.5
            self.sell_above = self.buy_below + 2.0
            self.market_open_event = False


        if self.number_of_stocks == 0 and price < self.buy_below:
            return TradeDecision(TradeSide.BUY, self.order_qty)

        if self.number_of_stocks > 0 and price > self.sell_above:
            return TradeDecision(TradeSide.SELL, self.order_qty)

        return TradeDecision(TradeSide.HOLD)

    def on_fill(self, action: TradeDecision) -> None:
        """Update strategy state only after the broker accepts a simulated order."""
        
        if action.side == TradeSide.BUY:
            self.number_of_stocks += action.number_of_stocks
        elif action.side == TradeSide.SELL:
            self.number_of_stocks -= action.number_of_stocks
