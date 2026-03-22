# OilTrader Auto-Research System

An autonomous oil trading bot that researches global events, predicts oil price movements, and trades (long/short) with an evolving strategy. Based on the autoresearch pattern by karpathy.

## Overview

This system autonomously:
1. **Researches** oil market factors (geopolitical, economic, supply/demand)
2. **Generates signals** using multiple strategies (technical, sentiment, fundamental)
3. **Combines signals** using adaptive weights that evolve based on performance
4. **Trades** both LONG and SHORT positions (must short when oil predicted to drop)
5. **Learns** from wins/losses to continuously improve strategy weights
6. **Runs experiments** to find optimal trading parameters

## Architecture

```
oiltrader/
├── program.md              # Agent instructions (like a skill file)
├── trader.py               # THE FILE YOU EDIT - trading logic
├── research.py             # Web research & oil factor analysis (FIXED)
├── strategy_weights.py     # Adaptive weight evolution (FIXED)
├── trading_engine.py       # Live trading execution (FIXED)
├── mock_exchange.py        # Mock trading simulation (FIXED)
├── results.tsv             # Experiment results log
├── LEARNINGS.md            # Accumulated wisdom
└── data/                   # Runtime data
    ├── strategy_weights.json
    ├── trade_history.json
    └── mock_session.json
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Test the System

```bash
# Test mock trading (simulated)
python trader.py --mode mock --duration 60 --cycles 10

# Test individual components
python research.py
python strategy_weights.py
python mock_exchange.py
python trading_engine.py
```

### 3. Run Baseline

```bash
# Run baseline experiment (1 hour simulated)
python trader.py --mode mock --duration 3600
```

## Usage Modes

### Mock Trading (Simulation)
```bash
python trader.py --mode mock --duration 3600
```
- Uses realistic price simulation with volatility clustering
- Simulates oil market dynamics (mean reversion, trend persistence)
- Tracks virtual P&L and updates strategy weights
- Safe for rapid experimentation

### Paper Trading (Real Data, Fake Money)
```bash
python trader.py --mode paper --duration 3600
```
- Uses real market data via yfinance
- Simulates trades without real money
- Tests strategy against live market conditions

### Live Trading (Real Money - NOT YET IMPLEMENTED)
```bash
python trader.py --mode live --capital 10000
```
- ⚠️ **DANGER**: Only use with explicit human approval
- Connects to broker API for real execution
- Requires proper broker configuration

## Experimentation Loop

The AI agent (you or Claude) follows this loop:

1. **Setup**: Read program.md for context
2. **Modify**: Edit `trader.py` to test a new strategy
3. **Run**: Execute `python trader.py --mode mock --duration 3600`
4. **Evaluate**: Check SUMMARY output for metrics
5. **Log**: Append results to `results.tsv`
6. **Iterate**: If improved, keep changes; else, revert

### Success Metrics (in order)
1. **Sharpe Ratio** (> 1.0 good, > 2.0 excellent)
2. **Win Rate** (> 55% minimum)
3. **Total P&L** (positive expected value)
4. **Max Drawdown** (< 20%)
5. **Profit Factor** (> 1.5)

## Key Features

### 1. Adaptive Weight System
Strategy weights auto-adjust based on performance:
- Technical analysis weight
- News sentiment weight
- Fundamental data weight
- Trend following weight
- Mean reversion weight
- Volatility weight

Winning signals → increased weight
Losing signals → decreased weight

### 2. Web Research Integration
- Fetches oil market factors every 30 minutes
- Analyzes geopolitical, economic, supply/demand data
- Provides trade context before entry
- Analyzes outcomes after trades close

### 3. Long & Short Trading
- **Long positions**: When expecting price increase
- **Short positions**: When expecting price decrease
- Must short when bearish signals dominate
- Both contribute to weight learning

### 4. Risk Management
- Max 5% risk per trade
- Stop losses on every position
- Max 3 concurrent positions
- Position sizing based on confidence

## Modifying the Strategy

Edit `trader.py` to experiment with:

### Signal Generation (`analyze_signals` method)
```python
def analyze_signals(self) -> Dict[str, float]:
    # Add new indicators
    # Change signal thresholds
    # Combine differently
    pass
```

### Entry Criteria (`should_enter_trade` method)
```python
def should_enter_trade(self):
    # Change confidence thresholds
    # Add filters
    # Modify signal requirements
    pass
```

### Position Sizing (`calculate_position_size` method)
```python
def calculate_position_size(self, confidence: float):
    # Change sizing formula
    # Add volatility adjustment
    # Kelly criterion, etc.
    pass
```

### Risk Parameters (in `__init__`)
```python
self.min_confidence = 0.6      # Entry threshold
self.stop_loss_pct = 0.02      # 2% stop loss
self.take_profit_pct = 0.04    # 4% take profit
self.risk_per_trade = 0.02     # 2% risk per trade
```

## Research Triggers

The AI is responsible for triggering research when:

1. **Every 30 minutes**: `get_latest_oil_factors()`
2. **Before each trade**: `get_trade_context(direction, timeframe)`
3. **After each trade**: `analyze_trade_outcome(trade_data)`
4. **High volatility**: `get_breaking_news()`

## Example Output

```
============================================================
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
============================================================
```

## Logging Results

Add to `results.tsv` after each experiment:

```
commit	pnl	win_rate	sharpe	max_dd	status	description
a1b2c3d	1250.50	62.5	1.85	8.2	keep	baseline momentum + sentiment
b2c3d4e	-450.20	40.0	-0.5	15.3	discard	removed stop losses - bad idea
c3d4e5f	2100.80	68.0	2.3	5.1	keep	added Bollinger bands + mean reversion
```

## Safety & Warnings

⚠️ **IMPORTANT**:
- Mock trading is safe and recommended for experimentation
- Paper trading uses real data but fake money
- **Live trading requires explicit human approval**
- Never trade with money you can't afford to lose
- Past performance does not guarantee future results

## License

MIT - Use at your own risk for educational purposes.

## Credits

Based on the autoresearch pattern by Andrej Karpathy:
https://github.com/karpathy/autoresearch
