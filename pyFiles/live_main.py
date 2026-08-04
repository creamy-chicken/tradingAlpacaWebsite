from __future__ import annotations

import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from alpaca.data.enums import DataFeed
from alpaca.data.live import StockDataStream

from broker import AlpacaBroker
from models import MarketBar
from models import TradeSide
from strategy6 import ThresholdStrategy


MARKET_TIMEZONE = ZoneInfo("America/New_York")


def main() -> None:
    load_dotenv()

    alpaca_api_key = os.environ["ALPACA_API_KEY"].strip()
    alpaca_secret_key = os.environ["ALPACA_SECRET_KEY"].strip()
    symbol = os.environ["SYMBOL"].strip().upper()
    data_feed = os.environ["DATA_FEED"].strip().upper()

    strategy = ThresholdStrategy()
    broker = AlpacaBroker(
        alpaca_api_key,
        alpaca_secret_key,
        paper=True,
    )

    stream = StockDataStream(
        alpaca_api_key,
        alpaca_secret_key,
        feed=DataFeed[data_feed],
    )

    async def handle_bar(alpaca_bar) -> None:
        bar = MarketBar(
            symbol=alpaca_bar.symbol,
            timestamp=alpaca_bar.timestamp.astimezone(MARKET_TIMEZONE),
            open=float(alpaca_bar.open),
            high=float(alpaca_bar.high),
            low=float(alpaca_bar.low),
            close=float(alpaca_bar.close),
            volume=int(alpaca_bar.volume),
        )

        print(
            f"{bar.timestamp.isoformat(' ')} "
            f"{bar.symbol} close=${bar.close:.2f}"
        )

        action = strategy.on_price(bar)
        print(f"Signal: {action.side.value} qty={action.number_of_stocks}")
        if action.side == TradeSide.HOLD:
            return

        was_submitted = broker.execute_order(action, symbol)
        if was_submitted:
            strategy.on_fill(action)

    stream.subscribe_bars(handle_bar, symbol)

    print(f"Listening for live {symbol} bars and submitting paper orders...")
    stream.run()


if __name__ == "__main__":
    main()
