from __future__ import annotations

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, TimeInForce
from alpaca.trading.requests import MarketOrderRequest

from models import TradeDecision, TradeSide


class AlpacaBroker:
    """Broker adapter that submits live market orders to Alpaca."""

    def __init__(
        self,
        api_key: str,
        secret_key: str,
        *,
        paper: bool = True,
    ) -> None:
        self.client = TradingClient(api_key, secret_key, paper=paper)
        self.paper = paper

    def execute_order(self, action: TradeDecision, symbol: str) -> bool:
        if action.side == TradeSide.HOLD:
            return False

        if action.number_of_stocks <= 0:
            print(
                f"REJECTED {action.side.value} {symbol}: "
                f"qty must be positive, got {action.number_of_stocks}"
            )
            return False

        if action.side == TradeSide.BUY:
            order_side = OrderSide.BUY
        elif action.side == TradeSide.SELL:
            order_side = OrderSide.SELL
        else:
            print(f"REJECTED unknown action: {action.side.value}")
            return False

        order_request = MarketOrderRequest(
            symbol=symbol,
            qty=action.number_of_stocks,
            side=order_side,
            time_in_force=TimeInForce.DAY,
        )

        try:
            order = self.client.submit_order(order_data=order_request)
        except Exception as exc:
            print(
                f"REJECTED {action.side.value} {action.number_of_stocks} "
                f"{symbol}: Alpaca submit_order failed: {exc}"
            )
            return False

        print(
            f"SUBMITTED {action.side.value} {action.number_of_stocks} {symbol} "
            f"order_id={order.id} status={order.status}"
        )
        return True


class PaperBroker:
    """A local simulated broker for historical replay.

    Historical replay must not call Alpaca TradingClient.submit_order. The replay
    clock is fake and historical, but Alpaca paper orders execute in the current
    paper-trading environment. For replay, fills need to be simulated locally at
    the replayed bar price.
    """

    def __init__(self, starting_cash: float) -> None:
        self.cash = starting_cash
        self.starting_cash = starting_cash
        self.positions: dict[str, int] = {}
        self.cost_basis: dict[str, float] = {}
        self.realized_pnl = 0.0

    def execute_order(
        self,
        action: TradeDecision,
        symbol: str,
        price: float,
    ) -> bool:
        if action.side == TradeSide.BUY:
            return self._buy(symbol, action.number_of_stocks, price)

        if action.side == TradeSide.SELL:
            return self._sell(symbol, action.number_of_stocks, price)

        if action.side == TradeSide.HOLD:
            return False

        print(f"REJECTED unknown action: {action.side.value}")
        return False

    def portfolio_value(self, last_prices: dict[str, float]) -> float:
        position_value = sum(
            qty * last_prices.get(symbol, 0.0)
            for symbol, qty in self.positions.items()
        )
        return self.cash + position_value

    def unrealized_pnl(self, last_prices: dict[str, float]) -> float:
        total = 0.0
        for symbol, qty in self.positions.items():
            last_price = last_prices.get(symbol)
            if last_price is None:
                continue

            avg_cost = self._average_cost(symbol)
            total += (last_price - avg_cost) * qty

        return total

    def print_summary(self, last_prices: dict[str, float]) -> None:
        print(f"Final cash: ${self.cash:.2f}")
        print(f"Positions: {self.positions}")
        print(f"Portfolio value: ${self.portfolio_value(last_prices):.2f}")
        print(f"Realized Profit and Loss: ${self.realized_pnl:.2f}")
        print(f"Unrealized Profit and Loss: ${self.unrealized_pnl(last_prices):.2f}")

    def _buy(self, symbol: str, qty: int, price: float) -> bool:
        total_cost = qty * price
        if total_cost > self.cash:
            print(
                f"REJECTED BUY {qty} {symbol} @ ${price:.2f}: "
                f"need ${total_cost:.2f}, have ${self.cash:.2f}"
            )
            return False

        self.cash -= total_cost
        self.positions[symbol] = self.positions.get(symbol, 0) + qty
        self.cost_basis[symbol] = self.cost_basis.get(symbol, 0.0) + total_cost

        print(f"BOUGHT {qty} {symbol} @ ${price:.2f}")
        return True

    def _sell(self, symbol: str, qty: int, price: float) -> bool:
        current_qty = self.positions.get(symbol, 0)
        if qty > current_qty:
            print(
                f"REJECTED SELL {qty} {symbol} @ ${price:.2f}: "
                f"only holding {current_qty}"
            )
            return False

        avg_cost = self._average_cost(symbol)
        proceeds = qty * price

        self.cash += proceeds
        self.realized_pnl += (price - avg_cost) * qty
        self.positions[symbol] = current_qty - qty
        self.cost_basis[symbol] = self.cost_basis.get(symbol, 0.0) - avg_cost * qty

        if self.positions[symbol] == 0:
            self.positions.pop(symbol, None)
            self.cost_basis.pop(symbol, None)

        print(f"SOLD {qty} {symbol} @ ${price:.2f}")
        return True

    def _average_cost(self, symbol: str) -> float:
        qty = self.positions.get(symbol, 0)
        if qty <= 0:
            return 0.0
        return self.cost_basis.get(symbol, 0.0) / qty
