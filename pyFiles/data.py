from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from alpaca.data.enums import DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame

from models import MarketBar


def fetch_historical_bars(
    api_key: str,
    secret_key: str,
    symbol: str,
    start: datetime,
    end: datetime,
    feed_name: str,
    display_timezone: ZoneInfo,
) -> list[MarketBar]:
    """Fetch historical 1-minute stock bars from Alpaca."""
    data_feed = _parse_data_feed(feed_name)
    client = StockHistoricalDataClient(api_key, secret_key)

    request = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame.Minute,
        start=start,
        end=end,
        feed=data_feed,
    )

    bar_set = client.get_stock_bars(request)
    alpaca_bars = _bars_for_symbol(bar_set, symbol)

    return [
        MarketBar(
            symbol=symbol,
            timestamp=_ensure_timezone(bar.timestamp, display_timezone),
            open=float(bar.open),
            high=float(bar.high),
            low=float(bar.low),
            close=float(bar.close),
            volume=int(bar.volume),
        )
        for bar in alpaca_bars
    ]


def _parse_data_feed(feed_name: str) -> DataFeed:
    normalized = feed_name.strip().upper()
    try:
        return DataFeed[normalized]
    except KeyError as exc:
        valid_feeds = ", ".join(feed.name for feed in DataFeed)
        raise ValueError(
            f"Unsupported DATA_FEED={feed_name!r}. Choose one of: {valid_feeds}."
        ) from exc


def _bars_for_symbol(bar_set: object, symbol: str) -> list[object]:
    """Handle Alpaca's BarSet while keeping the rest of the app SDK-neutral."""
    try:
        return list(bar_set[symbol])  # type: ignore[index]
    except (KeyError, TypeError):
        data = getattr(bar_set, "data", {})
        return list(data.get(symbol, []))


def _ensure_timezone(timestamp: datetime, target_timezone: ZoneInfo) -> datetime:
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(target_timezone)
