"""
Oil Trading Bot - Main Trading Logic
=====================================
This is the file you modify to experiment with different strategies.
All other files (research.py, strategy_weights.py, trading_engine.py, mock_exchange.py) are fixed.

The bot uses:
1. Web research for oil market factors
2. Adaptive weight system for signal combination
3. Mock or Live trading execution
4. Continuous strategy evolution based on results

MODIFY THIS FILE to test different strategies.
"""

import os
import sys
import json
import time
import math
import random
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

# Import fixed modules
from research import get_latest_oil_factors, get_trade_context, get_researcher
from strategy_weights import get_weight_system, get_current_weights, calculate_signal
from mock_exchange import MockExchange, PositionSide
from trading_engine import TradingEngine, PositionSide as LivePositionSide


class OilTrader:
    """
    Autonomous Oil Trading Bot with adaptive strategy.
    This is the main trading agent that makes decisions.
    """
    
    def __init__(self, mode: str = "mock", capital: float = 100000.0):
        self.mode = mode
        self.capital = capital
        self.running = False
        self.trades_executed = 0
        self.start_time = None
        
        # Initialize exchange/engine
        if mode == "mock":
            self.exchange = MockExchange(initial_balance=capital)
            self.engine = None
            print(f"[Trader] Mock trading mode initialized with ${capital:,.2f}")
        else:
            self.exchange = None
            self.engine = TradingEngine(mode="paper" if mode == "paper" else "live")
            print(f"[Trader] {mode.upper()} trading mode initialized")
        
        # Get weight system
        self.weight_system = get_weight_system()
        self.last_research_time = None
        self.current_factors = []
        
        # Strategy parameters (modify these in experiments)
        self.min_confidence = 0.6  # Minimum signal confidence to trade
        self.risk_per_trade = 0.02  # 2% risk per trade
        self.max_positions = 3
        self.stop_loss_pct = 0.02  # 2% stop loss
        self.take_profit_pct = 0.04  # 4% take profit
        
    def run_research(self) -> List[Dict]:
        """
        Gather latest oil market intelligence.
        This is called every 30 minutes or before key decisions.
        """
        print("\n[Research] Gathering latest oil market factors...")
        factors = get_latest_oil_factors(max_results=10)
        
        self.current_factors = factors
        self.last_research_time = datetime.now()
        
        print(f"[Research] Found {len(factors)} relevant factors:")
        for f in factors[:5]:
            print(f"  - [{f.category}] {f.title}: {f.impact} (conf: {f.confidence:.2f})")
        
        return factors
    
    def analyze_signals(self) -> Dict[str, float]:
        """
        Generate trading signals from current market data.
        Returns dict with signal strengths (-1 to 1) for each category.
        
        MODIFY THIS METHOD to test different signal generation approaches.
        """
        signals = {
            'technical': 0.0,
            'news_sentiment': 0.0,
            'fundamental': 0.0,
            'trend_following': 0.0,
            'mean_reversion': 0.0,
            'volatility': 0.0
        }
        
        if not self.current_factors:
            return signals
        
        # 1. News Sentiment Signal
        # Aggregate bullish vs bearish factors
        bullish_score = 0
        bearish_score = 0
        total_confidence = 0
        
        for factor in self.current_factors:
            if factor.impact == 'bullish':
                bullish_score += factor.confidence
            elif factor.impact == 'bearish':
                bearish_score += factor.confidence
            total_confidence += factor.confidence
        
        if total_confidence > 0:
            # Normalize to -1 to 1 range
            signals['news_sentiment'] = (bullish_score - bearish_score) / total_confidence
        
        # 2. Fundamental Signal
        # Weight supply/demand and economic factors
        fundamental_bullish = 0
        fundamental_bearish = 0
        
        for factor in self.current_factors:
            if factor.category in ['supply_demand', 'economic']:
                if factor.impact == 'bullish':
                    fundamental_bullish += factor.confidence
                elif factor.impact == 'bearish':
                    fundamental_bearish += factor.confidence
        
        total_fund = fundamental_bullish + fundamental_bearish
        if total_fund > 0:
            signals['fundamental'] = (fundamental_bullish - fundamental_bearish) / total_fund
        
        # 3. Technical Signal (from mock exchange or price data)
        if self.mode == "mock":
            indicators = self.exchange.get_technical_indicators()
        else:
            indicators = {'price_vs_sma': 0, 'rsi': 50}
        
        # RSI-based signal
        rsi = indicators.get('rsi', 50)
        if rsi < 30:
            signals['technical'] = 0.8  # Oversold - bullish
        elif rsi > 70:
            signals['technical'] = -0.8  # Overbought - bearish
        else:
            signals['technical'] = (50 - rsi) / 50  # Linear scale
        
        # 4. Trend Following Signal
        price_vs_sma = indicators.get('price_vs_sma', 0)
        signals['trend_following'] = max(-1, min(1, price_vs_sma * 10))
        
        # 5. Mean Reversion Signal
        # Opposite of trend - look for extreme moves
        if abs(price_vs_sma) > 0.05:  # > 5% from SMA
            signals['mean_reversion'] = -price_vs_sma * 5  # Counter-trend
        
        # 6. Volatility Signal
        # Higher volatility can mean opportunity or danger
        trend_10d = indicators.get('trend_10d', 0)
        if abs(trend_10d) > 0.05:
            signals['volatility'] = 0.5 if trend_10d > 0 else -0.5
        
        return signals
    
    def calculate_position_size(self, confidence: float) -> int:
        """
        Calculate position size based on confidence and risk parameters.
        
        MODIFY THIS to test different sizing strategies.
        """
        # Base size: 1 contract minimum
        base_size = 1
        
        # Scale with confidence (0.6 to 1.0 maps to 1 to 3 contracts)
        confidence_factor = max(0, (confidence - 0.5) * 5)
        size = base_size + int(confidence_factor)
        
        # Cap at max risk
        max_size = 3
        return min(size, max_size)
    
    def should_enter_trade(self) -> Tuple[bool, str, float, List[str]]:
        """
        Determine if we should enter a trade and in which direction.
        
        Returns:
            (should_trade, direction, confidence, signals_used)
        
        MODIFY THIS to test different entry criteria.
        """
        # Generate signals
        signals = self.analyze_signals()
        
        # Get current weights
        weights = get_current_weights()
        
        # Calculate composite signal using adaptive weights
        composite = calculate_signal(signals)
        
        # Determine direction and confidence
        direction = "long" if composite > 0 else "short"
        confidence = abs(composite)
        
        # Track which signals contributed most
        signal_contributions = []
        weight_dict = {
            'technical': weights.technical,
            'news_sentiment': weights.news_sentiment,
            'fundamental': weights.fundamental,
            'trend_following': weights.trend_following,
            'mean_reversion': weights.mean_reversion,
            'volatility': weights.volatility
        }
        
        for signal_type, weight in weight_dict.items():
            if weight > 0.8 and abs(signals[signal_type]) > 0.5:
                signal_contributions.append(signal_type)
        
        # Entry criteria
        should_trade = confidence >= self.min_confidence
        
        # Check for conflicting signals
        if signals['trend_following'] * signals['mean_reversion'] < -0.3:
            # Strong trend vs mean reversion conflict - reduce confidence
            confidence *= 0.7
            should_trade = confidence >= self.min_confidence
        
        # Additional filter: require at least 2 contributing signals
        if len(signal_contributions) < 2:
            should_trade = False
        
        return should_trade, direction, confidence, signal_contributions
    
    def execute_trade(self, direction: str, confidence: float, signals_used: List[str]):
        """
        Execute a trade in the specified direction.
        """
        # Get current price
        if self.mode == "mock":
            current_price = self.exchange.get_price()
        else:
            current_price = self.engine.get_current_price()
        
        # Calculate stop loss and take profit
        if direction == "long":
            stop_loss = current_price * (1 - self.stop_loss_pct)
            take_profit = current_price * (1 + self.take_profit_pct)
            side = PositionSide.LONG if self.mode == "mock" else LivePositionSide.LONG
        else:  # short
            stop_loss = current_price * (1 + self.stop_loss_pct)
            take_profit = current_price * (1 - self.take_profit_pct)
            side = PositionSide.SHORT if self.mode == "mock" else LivePositionSide.SHORT
        
        # Calculate position size
        quantity = self.calculate_position_size(confidence)
        
        # Get trade context from research
        context = get_trade_context(direction, "1d")
        print(f"\n[Context] Trade recommendation: {context['recommendation']}")
        print(f"          Support: {context['support_score']:.2f}, Oppose: {context['oppose_score']:.2f}")
        
        if context['recommendation'] == 'avoid':
            print("[Trader] Research recommends avoiding this trade")
            return None
        
        # Execute the trade
        print(f"\n[Trade] Executing {direction.upper()} trade:")
        print(f"        Price: ${current_price:.2f}")
        print(f"        Size: {quantity} contracts")
        print(f"        Stop Loss: ${stop_loss:.2f}")
        print(f"        Take Profit: ${take_profit:.2f}")
        print(f"        Confidence: {confidence:.2f}")
        print(f"        Signals: {', '.join(signals_used)}")
        
        if self.mode == "mock":
            position = self.exchange.open_position(
                side=side,
                quantity=quantity,
                stop_loss=stop_loss,
                take_profit=take_profit
            )
        else:
            position = self.engine.enter_position(
                side=side,
                quantity=quantity,
                stop_loss=stop_loss,
                take_profit=take_profit,
                signals_used=signals_used
            )
        
        if position:
            self.trades_executed += 1
            print(f"[Trade] Position opened successfully: {position.id}")
        else:
            print("[Trade] Failed to open position")
        
        return position
    
    def update_positions(self):
        """
        Update all positions and check for exits.
        In mock mode, this also advances time.
        """
        if self.mode == "mock":
            # Advance time and update positions
            closed_trades = self.exchange.advance_time(steps=1)
            
            # Update weights from closed trades
            for trade in closed_trades:
                trade_data = {
                    'id': trade.id,
                    'pnl': trade.pnl,
                    'direction': trade.side.value,
                    'signals_used': trade.signals_used
                }
                self.weight_system.update_from_trade(trade_data)
        else:
            # Check for exits in live/paper mode
            closed_trades = self.engine.check_position_exits()
            
            for trade in closed_trades:
                trade_data = {
                    'id': trade.id,
                    'pnl': trade.pnl,
                    'direction': trade.side.value,
                    'signals_used': trade.signals_used
                }
                self.weight_system.update_from_trade(trade_data)
    
    def run_trading_cycle(self):
        """
        Execute one complete trading cycle.
        """
        # 1. Run research if needed
        if (self.last_research_time is None or 
            datetime.now() - self.last_research_time > timedelta(minutes=30)):
            self.run_research()
        
        # 2. Update existing positions
        self.update_positions()
        
        # 3. Check if we should enter a new trade
        should_trade, direction, confidence, signals_used = self.should_enter_trade()
        
        if should_trade:
            # Check position limit
            current_positions = (len(self.exchange.positions) if self.mode == "mock" 
                               else len(self.engine.positions))
            
            if current_positions < self.max_positions:
                self.execute_trade(direction, confidence, signals_used)
            else:
                print(f"\n[Trader] Max positions reached ({current_positions}), skipping entry")
        else:
            print(f"\n[Trader] No trade signal (confidence: {confidence:.2f})")
    
    def run(self, duration_seconds: int = 3600, cycles: Optional[int] = None):
        """
        Run the trading bot for specified duration or number of cycles.
        
        Args:
            duration_seconds: How long to run (for mock mode time simulation)
            cycles: Number of trading cycles (overrides duration if set)
        """
        print("\n" + "=" * 60)
        print("OIL TRADER BOT STARTING")
        print("=" * 60)
        print(f"Mode: {self.mode.upper()}")
        print(f"Initial Capital: ${self.capital:,.2f}")
        print(f"Strategy Parameters:")
        print(f"  Min Confidence: {self.min_confidence}")
        print(f"  Risk per Trade: {self.risk_per_trade:.1%}")
        print(f"  Stop Loss: {self.stop_loss_pct:.1%}")
        print(f"  Take Profit: {self.take_profit_pct:.1%}")
        print("=" * 60 + "\n")
        
        # Print current weights
        print(self.weight_system.get_weight_report())
        
        self.running = True
        self.start_time = datetime.now()
        cycle_count = 0
        
        try:
            while self.running:
                # Check time limit
                if cycles is None:
                    elapsed = (datetime.now() - self.start_time).total_seconds()
                    if elapsed >= duration_seconds:
                        print("\n[Trader] Time limit reached, stopping...")
                        break
                else:
                    if cycle_count >= cycles:
                        print("\n[Trader] Cycle limit reached, stopping...")
                        break
                
                cycle_count += 1
                print(f"\n{'='*60}")
                print(f"TRADING CYCLE #{cycle_count}")
                print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
                print('='*60)
                
                # Run trading cycle
                self.run_trading_cycle()
                
                # Print status
                if self.mode == "mock":
                    summary = self.exchange.get_account_summary()
                    print(f"\n[Status] Balance: ${summary['balance']:,.2f} | "
                          f"P&L: ${summary['total_pnl']:+.2f} | "
                          f"Trades: {summary['total_trades']}")
                else:
                    summary = self.engine.get_account_summary()
                    print(f"\n[Status] Open: {summary['open_positions']} | "
                          f"Realized P&L: ${summary['total_realized_pnl']:+.2f} | "
                          f"Trades: {summary['total_trades']}")
                
                # Delay between cycles (faster in mock mode)
                time.sleep(0.5 if self.mode == "mock" else 5)
                
        except KeyboardInterrupt:
            print("\n[Trader] Interrupted by user")
        finally:
            self.stop()
    
    def stop(self):
        """Stop trading and close all positions"""
        print("\n[Trader] Stopping and closing positions...")
        self.running = False
        
        # Close all positions
        if self.mode == "mock":
            self.exchange.close_all_positions("session_end")
            self.exchange.save_session()
            print(self.exchange.get_performance_report())
        else:
            self.engine.close_all_positions("session_end")
            self.engine.save_trade_history()
            print(self.engine.get_performance_report())
        
        # Print final weight report
        print("\n" + self.weight_system.get_weight_report())
        
        # Print summary for results.tsv
        self._print_summary()
    
    def _print_summary(self):
        """Print summary in format for results.tsv"""
        if self.mode == "mock":
            stats = self.exchange.get_account_summary()
            
            # Calculate additional metrics
            total_trades = stats['total_trades']
            winning = stats['winning_trades']
            losing = stats['losing_trades']
            
            avg_win = stats['total_pnl'] / winning if winning > 0 else 0
            avg_loss = abs(stats['total_pnl'] / losing) if losing > 0 else 0
            
            # Sharpe-like ratio (simplified)
            sharpe = (stats['win_rate'] - 0.5) * 10 if total_trades > 0 else 0
            
            print("\n" + "=" * 60)
            print("SUMMARY:")
            print(f"total_pnl:        {stats['total_pnl']:.2f}")
            print(f"win_rate:         {stats['win_rate']*100:.1f}%")
            print(f"sharpe_ratio:     {sharpe:.2f}")
            print(f"max_drawdown:     {stats['max_drawdown_pct']:.2f}%")
            print(f"profit_factor:    {avg_win/avg_loss if avg_loss > 0 else 0:.2f}")
            print(f"trades_executed:  {total_trades}")
            print(f"winning_trades:   {winning}")
            print(f"losing_trades:    {losing}")
            print(f"avg_win:          {avg_win:.2f}")
            print(f"avg_loss:         {avg_loss:.2f}")
            print(f"trading_hours:    1.0")
            print(f"mode:             {self.mode}")
            print(f"weights_hash:     {hash(str(get_current_weights())) % 10000000:07x}")
            print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description='Oil Trading Bot')
    parser.add_argument('--mode', choices=['mock', 'paper', 'live'], 
                       default='mock', help='Trading mode')
    parser.add_argument('--duration', type=int, default=3600,
                       help='Duration in seconds (mock mode)')
    parser.add_argument('--cycles', type=int, default=None,
                       help='Number of trading cycles')
    parser.add_argument('--capital', type=float, default=100000,
                       help='Initial capital')
    
    args = parser.parse_args()
    
    # Create and run trader
    trader = OilTrader(mode=args.mode, capital=args.capital)
    trader.run(duration_seconds=args.duration, cycles=args.cycles)


if __name__ == "__main__":
    main()
