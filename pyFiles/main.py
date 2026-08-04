from __future__ import annotations

import os
import time as time_module
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from broker import PaperBroker
from data import fetch_historical_bars
from models import TradeSide
from strategy6 import Strategy, ThresholdStrategy



MARKET_TIMEZONE = ZoneInfo("America/New_York")


def main() -> int:
    try:
        load_dotenv()

        data_feed = os.environ["DATA_FEED"].strip().upper()

        replay_seconds_per_bar = float(os.environ["REPLAY_SECONDS_PER_BAR"])

        starting_cash = float(os.environ["STARTING_CASH"])
        
        alpaca_api_key = os.environ["ALPACA_API_KEY"].strip()
        alpaca_secret_key = os.environ["ALPACA_SECRET_KEY"].strip()

        symbol = os.environ["SYMBOL"].strip().upper()
                
        start_date_value = os.environ.get("MARKET_START_DATE", "").strip()
        end_date_value = os.environ.get("MARKET_END_DATE", "").strip()

        if start_date_value:
            start_date = date.fromisoformat(start_date_value)
            end_date = date.fromisoformat(end_date_value or start_date_value)
        else:
            market_date = date.fromisoformat(os.environ["MARKET_DATE"])
            start_date = market_date
            end_date = market_date

        session_start = datetime.combine(
            start_date, 
            time(9, 30), 
            MARKET_TIMEZONE)
        session_end = datetime.combine(
            end_date, 
            time(16, 0), 
            MARKET_TIMEZONE)



        print(
            f"Fetching {symbol} 1-minute bars for "
            f"{session_start.isoformat(' ')} to "
            f"{session_end.isoformat(' ')} using {data_feed} feed..."
        )

        bars = fetch_historical_bars(
            alpaca_api_key,
            alpaca_secret_key,
            symbol,
            session_start,
            session_end,
            data_feed,
            MARKET_TIMEZONE,
        )
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return 1
    except Exception as exc:
        print(f"Could not load historical bars: {exc}")
        return 1

    if not bars:
        print(
            "No historical bars were returned. Check the symbol, market date, "
            "data feed access, and Alpaca credentials."
        )
        return 1

    print(f"Loaded {len(bars)} bars for {symbol}")

    strategy: Strategy = ThresholdStrategy()
    broker = PaperBroker(starting_cash)
    last_prices: dict[str, float] = {}

    print("Starting replay...")

    for bar in bars:

        print(
            f"{bar.timestamp.isoformat(' ')} "
            f"{bar.symbol} close=${bar.close:.2f}"
            f"\tcash: ${broker.cash:.2f} stocks={broker.positions} "
        )
        last_prices[symbol] = bar.close

        action = strategy.on_price(bar)
        if action.side != TradeSide.HOLD:
            print(
                f"Signal: {action.side.value} {symbol} "
                f"qty={action.number_of_stocks}"
            )
            was_filled = broker.execute_order(action, symbol, bar.close)
            if was_filled:
                strategy.on_fill(action)

        if replay_seconds_per_bar > 0:
            time_module.sleep(replay_seconds_per_bar)

    print("Replay finished.")
   
    broker.print_summary(last_prices)
    return 0


if __name__ == "__main__":
    main()
