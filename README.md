# PSX Signal Terminal

A daily stock-screening and trade-signal system for the **Pakistan Stock Exchange (PSX)**.
It scans the listed universe, scores every liquid scrip 0–100 across five dimensions
(trend, momentum, volume, breakout, risk), classifies each into **Strong Buy / Buy /
Watchlist / Avoid**, attaches a complete ATR-based trade plan (entry, stop, two targets,
reward:risk, position size), and renders a TradingView-style terminal dashboard. A
point-in-time backtester lets you validate the rules before risking capital.

> **Compliance.** PSX market data is licensed. The PSX data portal's legal notice
> prohibits commercial use or redistribution of its market data without a licence
> (contact `marketdatarequest@psx.com.pk`). Use this project for personal research,
> or obtain a data licence first. Nothing here is investment advice.

---

## 1. System architecture

```
                    ┌──────────────────────────────────────────────┐
                    │                 DATA SOURCES                  │
                    │  PSX Data Portal · Broker API · CSV · Scraper │
                    └───────────────────────┬──────────────────────┘
                                            │  DataSource interface
                                            │  (one canonical OHLCV shape)
                                ┌───────────▼───────────┐
                                │   Liquidity filter     │  drop penny/illiquid
                                └───────────┬───────────┘
                                            │
                  ┌─────────────────────────▼─────────────────────────┐
                  │              Indicator engine                      │
                  │  EMA20/50/200 · RSI14 · MACD · ATR · Bollinger ·   │
                  │  VWAP · RVOL · 52w hi/lo · RS vs KSE100             │
                  └─────────────────────────┬─────────────────────────┘
                                            │
                  ┌─────────────────────────▼─────────────────────────┐
                  │               Scoring engine                       │
                  │  trend·momentum·volume·breakout·risk → weighted    │
                  │  total (weights vary by style: swing/mom/position) │
                  └─────────────────────────┬─────────────────────────┘
                                            │
                  ┌─────────────────────────▼─────────────────────────┐
                  │          Signal & risk engine                      │
                  │  classify → STRONG_BUY/BUY/WATCHLIST/AVOID         │
                  │  ATR stop · 2R/3.5R targets · 1%-risk sizing       │
                  └──────────┬───────────────────────────┬────────────┘
                             │                           │
        ┌────────────────────▼─────────┐      ┌──────────▼───────────────┐
        │  Ranking / market analytics  │      │      Backtester          │
        │  regime · breadth · sector   │      │  point-in-time replay,   │
        │  rotation · RS rank          │      │  equity curve + stats    │
        └────────────────────┬─────────┘      └──────────────────────────┘
                             │
              ┌───────────────┴───────────────┐
              ▼                               ▼
     ┌─────────────────┐            ┌────────────────────┐
     │  SQLite / PG     │            │  HTML dashboard     │
     │  scan history    │            │  (self-contained)   │
     └─────────────────┘            └────────────────────┘
```

Every layer is a separate module with a narrow interface, so you can swap the data
source, retune scoring weights, or replace the dashboard without touching the rest.

### Module map
| Module | Responsibility |
|---|---|
| `ingestion/sources.py` | `DataSource` interface + PSX portal / CSV / broker adapters + `LiquidityFilter` |
| `indicators/technicals.py` | All technical indicators (vectorised) + `compute_all()` |
| `scoring/engine.py` | Five sub-scores + weighted total; per-style weight presets |
| `signals/generator.py` | Signal classification, trade-plan geometry, position sizing |
| `scoring/ranking.py` | Daily-scan orchestrator + regime/breadth/sector/RS analytics |
| `backtest/engine.py` | Point-in-time event-driven backtester + performance stats |
| `db/schema.sql`, `db/store.py` | Persistence (SQLite dev, Postgres-portable) |
| `dashboard/render.py` | Self-contained HTML terminal |
| `cli.py` | `scan` and `backtest` commands (the daily job) |

---

## 2. Scoring model

Total = weighted sum of five 0–100 sub-scores. Default (swing) weights:
**Trend 30% · Momentum 25% · Volume 20% · Breakout 15% · Risk 10%.**
`momentum` and `position` presets re-weight automatically (see `STYLE_WEIGHTS`).

- **Trend** — 20 pts each for: price>EMA20, price>EMA50, price>EMA200, EMA20>EMA50, EMA50>EMA200.
- **Momentum** — RSI sweet-spot (peak at 55–65), MACD line>signal and positive histogram, positive relative strength vs KSE100.
- **Volume** — RVOL tiers (1.5×→3×+) plus expansion vs the 20-day average.
- **Breakout** — 52-week-high proximity, break of prior 60-bar resistance, Bollinger squeeze-then-expand.
- **Risk (quality)** — rewards a controlled ATR (2–5% sweet spot) and a nearby, definable support for a tight stop.

### Signal rules
| Signal | Requirement |
|---|---|
| **Strong Buy** | score>80 **and** RSI 55–70 **and** price>all EMAs **and** RVOL>1.5 **and** +MACD histogram |
| **Buy** | score 65–80 (or score>80 that misses a Strong-Buy guardrail) |
| **Watchlist** | score 50–65 |
| **Avoid** | score<50 |

### Trade plan
- **Stop** = the tighter of `entry − 1.5·ATR` and `recent swing-low − 0.25·ATR`.
- **Targets** = `entry + 2R` (T1) and `entry + 3.5R` (T2), where R = entry−stop.
- Plans below **2:1** reward:risk are flagged.
- **Position size** = `(equity × 1%) / risk_per_share`, rounded down to whole shares.

---

## 3. Database schema

See `psx_screener/db/schema.sql`. Core tables: `symbols`, `prices_daily`,
`benchmark_daily`, `scan_runs`, `scan_results`, `sector_stats`, `trades`.
Written for SQLite; the comments note the two-line change for PostgreSQL.

---

## 4. Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1) Offline demo on the bundled synthetic data
python gen_data.py                                  # creates sample_data/
python -m psx_screener.cli scan --source csv --path sample_data --style swing
open dashboard.html                                 # the terminal

# 2) Backtest the rules
python -m psx_screener.cli backtest --path sample_data --style swing --trades-csv trades.csv

# 3) Live run against the PSX portal (personal research)
python -m psx_screener.cli scan --source psx --style momentum --limit 600
```

---

## 4a. Live web app (openable in a browser, auto-updating)

A small FastAPI backend fetches live data **server-side**, runs the scoring
engine, and serves a JSON API plus the auto-refreshing dashboard. (A browser
can't call `dps.psx.com.pk` directly — CORS blocks it and those aren't public
APIs — so the backend is what makes "live in a browser" possible.)

```bash
pip install -r requirements.txt

# Live PSX data (default):
python -m psx_screener.cli serve --source live
#   → open http://localhost:8000

# Or offline demo data, same UI:
python -m psx_screener.cli serve --source csv --path sample_data
```

The page shows a **live status dot** (top-right), auto-polls every 20 s, and has
a **Refresh** button that triggers a fresh server-side scan. First load shows
"scanning the market…" while the initial scan runs in the background, then fills in.

### One-command Docker
```bash
docker compose up --build        # → http://localhost:8000
```

### Web API
| Route | Purpose |
|---|---|
| `GET /` | the dashboard (auto-refreshing) |
| `GET /api/scan` | latest scan as JSON (202 while warming up) |
| `POST /api/scan/refresh` | trigger a fresh scan |
| `GET /api/health` | liveness + last-scan metadata |

### Configuration (env vars)
`PSX_SOURCE` (live·csv·tradingview) · `PSX_STYLE` (swing·momentum·position) ·
`PSX_EQUITY` · `PSX_LIMIT` (cap universe for faster scans) · `PSX_CACHE_TTL`.

---

## 4b. Data sources — PSX portal vs TradingView

| Source (`PSX_SOURCE`) | Universe + live "today" bar | Deep daily history |
|---|---|---|
| `live` (default) | `dps.psx.com.pk/market-watch` (all 460+ scrips) | `dps.psx.com.pk/timeseries/eod/{SYM}` (~5y) |
| `tradingview` | TradingView scanner snapshot for exchange `PSX` (close, EMAs, RSI, MACD, RVOL, sector, mcap — pre-computed) | `tvdatafeed` if installed, else falls back to the PSX EOD feed |
| `csv` | `sample_data/_meta.csv` | per-symbol CSVs (offline / reproducible) |

The **live** path uses the confirmed PSX endpoints: `/market-watch` for the live
universe and today's O/H/L/C/V, and `/timeseries/eod/{SYMBOL}` (JSON
`[unix_ts, close, volume]`) for history. Today's exact OHLC from the snapshot is
overlaid onto the most recent bar so the decision-relevant candle is precise.

The **tradingview** path pulls the PSX universe and TradingView's own indicator
fields in a single scanner call (handy for a fast live view), and uses the PSX
EOD feed for the long history that ATR/EMA200/backtests need. Install
`tvdatafeed` if you'd rather get history from TradingView too.

> EOD note: the PSX EOD feed carries close+volume per bar, not full OHLC. For
> historical bars we synthesise a conservative H/L envelope from the daily move
> so ATR/Bollinger have sane input; today's bar is exact. For institution-grade
> historical OHLC, use a licensed feed (Capital Stake API, broker, or a PSX
> data licence) via `BrokerAPISource`.

---

## 5. Deployment

**Scheduled daily job (after the 3:30pm PKT close, data settles ~5 min later):**

```cron
# /etc/cron.d/psx-screener  — 16:10 PKT on weekdays
10 16 * * 1-5  trader  cd /opt/psx && /opt/psx/.venv/bin/python -m psx_screener.cli \
    scan --source psx --style swing --db /opt/psx/psx.db \
    --out /var/www/psx/dashboard.html >> /var/log/psx.log 2>&1
```

**Containerised:**
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt . && RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python","-m","psx_screener.cli","scan","--source","psx"]
```

Serve the generated `dashboard.html` from any static host (it has zero runtime
dependencies). For history/Postgres, point `db/store.py` at psycopg and run the
schema once. Add retries/alerting around `run_scan` for production hardening.

---

## 6. Validation done in this build
- Indicators checked against synthetic series (RSI bounded 0–100, EMA stack, MACD).
- Full scan run end-to-end: liquidity filter correctly drops penny + illiquid names;
  position sizing risks exactly ~1% of equity.
- Backtester is point-in-time correct (scores only `[:t]`, enters `t+1` open) and
  reports return, Sharpe, max drawdown, win rate, profit factor, expectancy.
- Dashboard rendered and screenshot-verified across tabs.

## 7. Extending
- **Insider/unusual-volume detection:** ingest PSX company announcements + the RVOL
  field already computed; flag z-score volume spikes against earnings/payout dates.
- **More breakout patterns:** add flag/pennant/cup-handle detectors in `breakout_score`.
- **Walk-forward optimisation:** loop `backtest_universe` over rolling windows to tune weights.
