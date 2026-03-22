# Oil Trading Bot - Learnings & Insights

This file documents accumulated wisdom from experiments.
Update this every ~10 experiments with patterns observed.

## Experiment History

### Baseline (Commit: 6f28cbb)
- **Strategy**: Momentum + News sentiment with adaptive weights (bootstrapped with simple RSI)
- **Results**: 19.46% ROI, 100% win rate (8 trades), Sharpe 5.00
- **Key Parameters**: 
  - min_confidence = 0.4
  - stop_loss = 2%
  - take_profit = 4%
  - risk_per_trade = 2%
- **Bootstrapping**: Used simple RSI strategy to generate initial trade history (15 trades, -7.23% ROI) which adapted weights away from technical signals toward fundamental/trend signals
- **Final Weights**: Technical 0.105, News 0.586, Fundamental 1.773, Trend 1.773, Mean Reversion 0.293, Volatility 0.469

## Observed Patterns

### Bootstrapping is Crucial
- Without initial trade history, weights remain equal and conflicting signals cancel out
- Simple strategies (like RSI) can generate initial trades even if unprofitable
- Weight adaptation quickly downweights losing strategies and upweights winning ones

### Signal Conflicts
- Trend following and mean reversion often conflict (one says continue trend, other says reverse)
- Our conflict resolution (don't trade on strong conflicts) seems effective
- Technical (RSI) signals performed poorly in our simulation

### Weight Adaptation Works
- Technical weight dropped from 1.0 to 0.105 after RSI losses
- Fundamental and trend weights increased to 1.773 after successful trades
- System learns which signals work in current market conditions

## Best Practices Discovered

1. **Bootstrapping**: Start with a simple strategy to generate initial trade history
2. **Conflict Resolution**: Avoid trades when trend and mean reversion strongly conflict
3. **Adaptive Weights**: Let the system learn which signals work
4. **Position Limits**: Max 3 positions prevents overexposure

## Hypotheses to Test

- [x] Weight adaptation improves performance over static weights ✓
- [ ] Mean reversion works better in range-bound markets
- [ ] Trend following excels during strong directional moves  
- [ ] Multi-timeframe confirmation improves win rate
- [ ] Volatility-adjusted position sizing reduces drawdown
- [ ] News sentiment weight should increase during high-volatility news events

## Next Experiments

1. **Experiment 2**: Test mean reversion strategy in range-bound market simulation
2. **Experiment 3**: Add volatility-adjusted position sizing
3. **Experiment 4**: Incorporate breaking news detection for sentiment spikes
4. **Experiment 5**: Test different stop-loss/take-profit ratios