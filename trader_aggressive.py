"""
Oil Trading Bot - AGGRESSIVE VERSION FOR TESTING
This is a copy of trader.py with lower confidence threshold to generate trades.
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

from research import get_latest_oil_factors, get_trade_context, get_researcher
from strategy_weights import get_weight_system, get_current_weights, calculate_signal
from mock_exchange import MockExchange, PositionSide
from trading_engine import TradingEngine, PositionSide as LivePositionSide


class OilTrader:
    def __init__(self, mode: str = "mock", capital: float = 100000.0):
        self.mode = mode
        self.capital = capital
        self.running = False
        self.trades_executed = 0
        self.start_time = None
        
        if mode == "mock":
            self.exchange = MockExchange(initial_balance=capital)
            self.engine = None
            print(f"[Trader] Mock trading mode initialized with ${capital:,.2f}")
        else:
            self.exchange = None
            self.engine = TradingEngine(mode="paper" if mode == "paper" else "live")
            print(f"[Trader] {mode.upper()} trading mode initialized")
        
        self.weight_system = get_weight_system()
        self.last_research_time = None
        self.current_factors = []
        
        # AGGRESSIVE PARAMETERS for testing
        self.min_confidence = 0.3  # LOWERED from 0.6
        self.risk_per_trade = 0.02
        self.max_positions = 3
        self.stop_loss_pct = 0.02
        self.take_profit_pct = 0.04
        
    def run_research(self) -> List[Dict]:
        print("\n[Research] Gathering latest oil market factors...")
        factors = get_latest_oil_factors(max_results=10)
        self.current_factors = factors
        self.last_research_time = datetime.now()
        
        print(f"[Research] Found {len(factors)} relevant factors:")
        for f in factors[:5]:
            print(f"  - [{f.category}] {f.title}: {f.impact} (conf: {f.confidence:.2f})")
        return factors
    
    def analyze_signals(self) -> Dict[str, float]:
        signals = {
            'technical': 0.0, 'news_sentiment': 0.0, 'fundamental': 0.0,
            'trend_following': 0.0, 'mean_reversion': 0.0, 'volatility': 0.0
        }
        
        if not self.current_factors:
            return signals
        
        # News Sentiment
        bullish = sum(f.confidence for f in self.current_factors if f.impact == 'bullish')
        bearish = sum(f.confidence for f in self.current_factors if f.impact == 'bearish')
        total = bullish + bearish
        if total > 0:
            signals['news_sentiment'] = (bullish - bearish) / total
        
        # Fundamental
        fund_bull = sum(f.confidence for f in self.current_factors 
                       if f.category in ['supply_demand', 'economic'] and f.impact == 'bullish')
        fund_bear = sum(f.confidence for f in self.current_factors 
                       if f.category in ['supply_demand', 'economic'] and f.impact == 'bearish')
        fund_total = fund_bull + fund_bear
        if fund_total > 0:
            signals['fundamental'] = (fund_bull - fund_bear) / fund_total
        
        # Technical
        if self.mode == "mock":
            indicators = self.exchange.get_technical_indicators()
        else:
            indicators = {'price_vs_sma': 0, 'rsi': 50}
        
        rsi = indicators.get('rsi', 50)
        if rsi < 30:
            signals['technical'] = 0.8
        elif rsi > 70:
            signals['technical'] = -0.8
        else:
            signals['technical'] = (50 - rsi) / 50
        
        # Trend
        price_vs_sma = indicators.get('price_vs_sma', 0)
        signals['trend_following'] = max(-1, min(1, price_vs_sma * 10))
        
        # Mean reversion
        if abs(price_vs_sma) > 0.05:
            signals['mean_reversion'] = -price_vs_sma * 5
        
        return signals
    
    def calculate_position_size(self, confidence: float) -> int:
        base_size = 1
        confidence_factor = max(0, (confidence - 0.3) * 3)
        return min(base_size + int(confidence_factor), 3)
    
    def should_enter_trade(self) -> Tuple[bool, str, float, List[str]]:
        signals = self.analyze_signals()
        composite = calculate_signal(signals)
        
        direction = "long" if composite > 0 else "short"
        confidence = abs(composite)
        
        signal_contributions = [
            s for s, v in signals.items() 
            if abs(v) > 0.3
        ]
        
        should_trade = confidence >= self.min_confidence and len(signal_contributions) >= 1
        
        return should_trade, direction, confidence, signal_contributions
    
    def execute_trade(self, direction: str, confidence: float, signals_used: List[str]):
        if self.mode == "mock":
            current_price = self.exchange.get_price()
        else:
            current_price = self.engine.get_current_price()
        
        if direction == "long":
            stop_loss = current_price * (1 - self.stop_loss_pct)
            take_profit = current_price * (1 + self.take_profit_pct)
            side = PositionSide.LONG if self.mode == "mock" else LivePositionSide.LONG
        else:
            stop_loss = current_price * (1 + self.stop_loss_pct)
            take_profit = current_price * (1 - self.take_profit_pct)
            side = PositionSide.SHORT if self.mode == "mock" else LivePositionSide.SHORT
        
        quantity = self.calculate_position_size(confidence)
        context = get_trade_context(direction, "1d")
        
        print(f"\n[Trade] Executing {direction.upper()} trade:")
        print(f"        Price: ${current_price:.2f}")
        print(f"        Size: {quantity} contracts")
        print(f"        Stop Loss: ${stop_loss:.2f}")
        print(f"        Take Profit: ${take_profit:.2f}")
        print(f"        Confidence: {confidence:.2f}")
        print(f"        Signals: {', '.join(signals_used)}")
        
        if context['recommendation'] == 'avoid':
            print("[Trade] Research recommends avoiding this trade")
            return None
        
        if self.mode == "mock":
            position = self.exchange.open_position(side=side, quantity=quantity,
                                                   stop_loss=stop_loss, take_profit=take_profit)
        else:
            position = self.engine.enter_position(side=side, quantity=quantity,
                                                  stop_loss=stop_loss, take_profit=take_profit,
                                                  signals_used=signals_used)
        
        if position:
            self.trades_executed += 1
            print(f"[Trade] Position opened: {position.id}")
        return position
    
    def update_positions(self):
        if self.mode == "mock":
            closed_trades = self.exchange.advance_time(steps=1)
            for trade in closed_trades:
                self.weight_system.update_from_trade({
                    'id': trade.id, 'pnl': trade.pnl,
                    'direction': trade.side.value, 'signals_used': trade.signals_used
                })
        else:
            closed_trades = self.engine.check_position_exits()
            for trade in closed_trades:
                self.weight_system.update_from_trade({
                    'id': trade.id, 'pnl': trade.pnl,
                    'direction': trade.side.value, 'signals_used': trade.signals_used
                })
    
    def run_trading_cycle(self):
        if (self.last_research_time is None or 
            datetime.now() - self.last_research_time > timedelta(minutes=30)):
            self.run_research()
        
        self.update_positions()
        
        should_trade, direction, confidence, signals_used = self.should_enter_trade()
        
        if should_trade:
            current_positions = (len(self.exchange.positions) if self.mode == "mock" 
                               else len(self.engine.positions))
            if current_positions < self.max_positions:
                self.execute_trade(direction, confidence, signals_used)
        else:
            print(f"\n[Trader] No trade (confidence: {confidence:.2f})")
    
    def run(self, duration_seconds: int = 3600, cycles: Optional[int] = None):
        print("\n" + "=" * 60)
        print("OIL TRADER BOT - AGGRESSIVE MODE")
        print("=" * 60)
        print(f"Mode: {self.mode.upper()}")
        print(f"Min Confidence: {self.min_confidence} (LOWERED FOR TESTING)")
        print("=" * 60 + "\n")
        
        print(self.weight_system.get_weight_report())
        
        self.running = True
        self.start_time = datetime.now()
        cycle_count = 0
        
        try:
            while self.running:
                if cycles is None:
                    elapsed = (datetime.now() - self.start_time).total_seconds()
                    if elapsed >= duration_seconds:
                        break
                else:
                    if cycle_count >= cycles:
                        break
                
                cycle_count += 1
                print(f"\n{'='*60}")
                print(f"TRADING CYCLE #{cycle_count}")
                print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
                print('='*60)
                
                self.run_trading_cycle()
                
                if self.mode == "mock":
                    summary = self.exchange.get_account_summary()
                    print(f"\n[Status] Balance: ${summary['balance']:,.2f} | "
                          f"P&L: ${summary['total_pnl']:+.2f} | "
                          f"Trades: {summary['total_trades']} | "
                          f"Open: {summary['open_positions']}")
                else:
                    summary = self.engine.get_account_summary()
                    print(f"\n[Status] Open: {summary['open_positions']} | "
                          f"Realized P&L: ${summary['total_realized_pnl']:+.2f}")
                
                time.sleep(0.3)
                
        except KeyboardInterrupt:
            print("\n[Trader] Interrupted")
        finally:
            self.stop()
    
    def stop(self):
        print("\n[Trader] Stopping and closing positions...")
        self.running = False
        
        if self.mode == "mock":
            self.exchange.close_all_positions("session_end")
            self.exchange.save_session()
            print(self.exchange.get_performance_report())
        else:
            self.engine.close_all_positions("session_end")
            self.engine.save_trade_history()
            print(self.engine.get_performance_report())
        
        print("\n" + self.weight_system.get_weight_report())
        self._print_summary()
    
    def _print_summary(self):
        if self.mode == "mock":
            stats = self.exchange.get_account_summary()
            total_trades = stats['total_trades']
            winning = stats['winning_trades']
            losing = stats['losing_trades']
            
            avg_win = stats['total_pnl'] / winning if winning > 0 else 0
            avg_loss = abs(stats['total_pnl'] / losing) if losing > 0 else 0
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
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['mock', 'paper', 'live'], default='mock')
    parser.add_argument('--duration', type=int, default=3600)
    parser.add_argument('--cycles', type=int, default=None)
    parser.add_argument('--capital', type=float, default=100000)
    args = parser.parse_args()
    
    trader = OilTrader(mode=args.mode, capital=args.capital)
    trader.run(duration_seconds=args.duration, cycles=args.cycles)


if __name__ == "__main__":
    main()
