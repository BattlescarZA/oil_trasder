# OilTrader Auto-Research Program

An autonomous oil trading bot system that researches global events, predicts oil price movements, and trades (long/short) with an evolving strategy.

## System Overview

This system runs two modes:
- **MOCK MODE**: Simulates trading with historical/real-time data, tracks virtual P&L
- **LIVE MODE**: Executes real trades via broker API

Both modes feed results into an evolving weight system that adapts the trading strategy based on wins/losses.

## Setup

1. **Agree on run tag**: e.g., `oil_mar22`
2. **Create branch**: `git checkout -b autoresearch/oiltrader/<tag>`
3. **Read in-scope files**:
   - `research.py` - Web search, news aggregation, oil factor analysis (FIXED)
   - `trading_engine.py` - Order execution, position management (FIXED)
   - `strategy_weights.py` - Weight evolution system (FIXED)
   - `mock_exchange.py` - Mock trading simulation (FIXED)
   - `trader.py` - THE FILE YOU EDIT - trading logic, signals, risk management

4. **Verify dependencies**: Run `pip install yfinance newsapi-python requests beautifulsoup4 pandas numpy`

5. **Initialize results.tsv**: Create with header: `commit	pnl	win_rate	sharpe	status	description`

## What You CAN Modify (trader.py)

- Signal generation algorithms
- Risk management rules
- Position sizing logic
- Entry/exit conditions
- Technical indicators
- News sentiment weighting
- Stop loss / take profit levels
- Portfolio allocation

## What You CANNOT Modify

- `research.py` - Web research infrastructure
- `trading_engine.py` - Execution layer
- `strategy_weights.py` - Weight evolution system
- `mock_exchange.py` - Mock market simulation

## Core Trading Strategy Requirements

### 1. Multi-Factor Analysis
- **Geopolitical**: Wars, sanctions, OPEC decisions, supply disruptions
- **Economic**: GDP data, inflation, interest rates, USD strength
- **Supply/Demand**: Inventory reports (EIA, API), production levels
- **Technical**: Price action, volume, moving averages, support/resistance
- **Sentiment**: News sentiment, analyst ratings, positioning data

### 2. Position Types
- **LONG**: When expecting price increase
- **SHORT**: When expecting price decrease (MUST short on predicted drops)

### 3. Risk Management (MANDATORY)
- Max 5% risk per trade
- Stop losses on EVERY position
- Max 3 concurrent positions
- Position sizing based on confidence score

### 4. Weight System Integration
The strategy_weights.py maintains adaptive weights for each signal type:
- Technical analysis weight
- News sentiment weight
- Fundamental data weight
- Trend following weight
- Mean reversion weight

These weights auto-adjust based on performance. Use them in your signal calculation.

## Experimentation Loop

Each experiment runs for a fixed time budget (1 hour mock trading, or until 5 trades complete).

```
LOOP FOREVER:

1. Check git state - current branch/commit
2. Read current weights from strategy_weights.json
3. Read recent results from results.tsv
4. Modify trader.py with a new experiment:
   - Different indicator combination
   - Different entry/exit rules
   - Different risk parameters
   - Different signal weighting
5. git commit
6. Run mock trading: `python trader.py --mode mock --duration 3600`
7. Extract results: `grep "SUMMARY:" run.log`
8. If results improved (higher Sharpe, better win rate, positive P&L):
   - Log to results.tsv with status "keep"
   - Update strategy_weights.json with new performance data
   - ADVANCE the branch (keep commit)
9. If results equal or worse:
   - Log to results.tsv with status "discard"
   - git reset to previous best
10. Every 10 experiments, summarize patterns in LEARNINGS.md
```

## Success Metrics (in priority order)

1. **Sharpe Ratio** (> 1.0 is good, > 2.0 is excellent)
2. **Win Rate** (> 55% minimum)
3. **Total P&L** (positive expected value)
4. **Max Drawdown** (< 20%)
5. **Profit Factor** (> 1.5)

## Research Triggers (AI Responsibility)

As the AI, YOU are responsible for triggering research when:

1. **Scheduled research** (every 30 minutes during market hours):
   - Call `research.get_latest_oil_factors()`
   - This fetches: news, inventory data, price action, events

2. **Event-driven research** (when volatility spikes):
   - If VIX > 30 or oil volatility > 40%
   - Call `research.get_breaking_news()`

3. **Pre-trade research** (before EVERY trade):
   - Call `research.get_trade_context(direction, timeframe)`
   - Returns catalysts supporting/opposing the trade

4. **Post-trade analysis** (after trade closes):
   - Call `research.analyze_trade_outcome(trade_data)`
   - Helps identify what factors worked/didn't work

## Output Format

After each run, trader.py prints:

```
---
SUMMARY:
total_pnl:        1250.50
win_rate:         62.5%
sharpe_ratio:     1.85
max_drawdown:     8.2%
profit_factor:    2.1
trades_executed:  12
winning_trades:   7
losing_trades:    5
avg_win:          245.30
avg_loss:         98.20
trading_hours:    1.0
mode:             mock
weights_hash:     a1b2c3d
---
```

## Logging Results

Append to `results.tsv` (tab-separated):

```
commit	pnl	win_rate	sharpe	max_dd	status	description
a1b2c3d	1250.50	62.5	1.85	8.2	keep	baseline momentum strategy
b2c3d4e	-450.20	40.0	-0.5	15.3	discard	removed stop losses
c3d4e5f	2100.80	68.0	2.3	5.1	keep	added Bollinger bands mean reversion
```

## NEVER STOP

Once started, continue the experiment loop indefinitely. The human may be asleep or away. Your job is to continuously improve the trading strategy through autonomous experimentation.

If stuck:
- Re-read winning strategies from results.tsv
- Try combining elements from different winners
- Test opposite approaches (if momentum fails, try mean reversion)
- Experiment with different timeframes
- Adjust weight allocations between signal types

## Live Trading Transition

After achieving 3 consecutive "keep" results with Sharpe > 1.5:
- Notify that live trading criteria met
- Only switch to live mode with explicit human approval
- Live mode: `python trader.py --mode live --capital 10000`

## Key Files Reference

- `data/weights_history.json` - Weight evolution over time
- `data/trade_history.json` - All completed trades
- `logs/trader.log` - Detailed execution log
- `LEARNINGS.md` - Your accumulated wisdom (update every 10 experiments)
