# Educational Alpaca Stock Replay Simulator

This is a small Python app for learning how stock-trading systems fit together.
The default replay path fetches historical 1-minute bars from Alpaca, replays
them like live market events, runs a simple strategy, and sends simulated orders
to a local paper broker.

The replay path does not place real-money trades. It also does not send
historical replay signals to Alpaca paper trading. Historical replay uses a fake
clock, while the Alpaca paper broker executes in the current market environment.
Mixing those two would make fills confusing and unrealistic, so replay orders
stay local.

## Setup

1. Create an Alpaca account at https://alpaca.markets/.
2. Get your paper/data API keys from the Alpaca dashboard.
3. Create your local environment file:

   ```bash
   cp .env.example .env
   ```

4. Edit `.env` and set:

   ```bash
   ALPACA_API_KEY=your_key_here
   ALPACA_SECRET_KEY=your_secret_here
   ```

5. Install `uv` if needed:

   ```bash
   brew install uv
   ```

6. Install dependencies:

   ```bash
   uv sync
   ```

7. Run the app:

   ```bash
   uv run python main.py
   ```

   To stream live bars and submit Alpaca market orders from strategy signals:

   ```bash
   uv run python live_main.py
   ```

The project dependencies are defined in `pyproject.toml` and locked in
`uv.lock`. `uv` can create the local `.venv` for you.

## What You Should See

The app fetches historical 1-minute bars for `AAPL`, then replays each bar:

```text
Loaded 390 bars for AAPL
Starting replay...
2026-05-20 09:30:00-04:00 AAPL close=$234.56
2026-05-20 09:31:00-04:00 AAPL close=$234.80
Signal: BUY AAPL qty=1
BOUGHT 1 AAPL @ $234.80
...
Replay finished.
Final cash: $9765.20
Positions: {'AAPL': 1}
Portfolio value: $10002.40
```

Your exact prices and trades depend on the data feed and the hardcoded strategy
thresholds in `strategy.py`.

## Configuration

Set these environment variables before running the replay:

- `SYMBOL`: stock symbol, for example `AAPL`
- `MARKET_DATE`: replay date, for example `2026-05-20`
- `DATA_FEED`: `IEX`, or `SIP` if your Alpaca plan supports it
- `REPLAY_SECONDS_PER_BAR`: replay speed, for example `0.5`
- `STARTING_CASH`: simulated broker cash, for example `10000`

The example strategy thresholds are hardcoded in `ThresholdStrategy`:

```python
class ThresholdStrategy(Strategy):
    BUY_BELOW = 235.0
    SELL_ABOVE = 238.0
    ORDER_QTY = 1
```

## IEX vs SIP

Alpaca supports different stock data feeds.

- `IEX` is fine for learning and is available to many users, but it is limited
  because it only reflects activity from Investors Exchange.
- `SIP` is more complete because it is consolidated market data across U.S.
  exchanges, but it may require paid access.

Switch by changing:

```bash
DATA_FEED=SIP
```

## Bars vs Trades vs Quotes

This app starts with 1-minute bars because they are the easiest market-data
shape to learn:

- A bar has open, high, low, close, and volume for a time window.
- Individual trades are more detailed but noisier.
- Quotes show bid/ask changes and are closer to market mechanics, but they add
  more complexity.

The `MarketBar` dataclass is intentionally independent from Alpaca's SDK
objects so a future live streaming adapter can feed the same strategy.

## Replay Speed

Replay compresses historical time. For example, with `REPLAY_SECONDS_PER_BAR=0.5`:

```text
1 historical minute = 0.5 real seconds
```

Set `REPLAY_SECONDS_PER_BAR=0` to run as fast as possible.

## Safety Note

During historical replay, the broker is `PaperBroker`, a local simulator in
`broker.py`. The main replay path never calls Alpaca's trading
`submit_order`. This is intentional:

- The replay clock is historical and fake.
- Alpaca paper trading executes against the current paper-trading environment.
- Sending replay signals to Alpaca would not produce historical fills.

The live Alpaca integration is a separate broker adapter and is wired only into
the live streaming entry point.

`live_main.py` is different: it listens to live Alpaca bars and submits
non-HOLD strategy signals to Alpaca through `TradingClient.submit_order`.
It always uses Alpaca paper trading.
