"""
Adaptive Weight Management System for Oil Trading Bot.
Evolves strategy weights based on win/loss performance.
FIXED - Do not modify this file.
"""

import json
import os
import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class SignalWeights:
    """Weights for different signal types in trading decisions"""
    technical: float = 1.0
    news_sentiment: float = 1.0
    fundamental: float = 1.0
    trend_following: float = 1.0
    mean_reversion: float = 0.5
    volatility: float = 0.8
    
    def normalize(self):
        """Normalize weights to sum to 5.0"""
        total = (self.technical + self.news_sentiment + self.fundamental + 
                self.trend_following + self.mean_reversion + self.volatility)
        if total > 0:
            factor = 5.0 / total
            self.technical *= factor
            self.news_sentiment *= factor
            self.fundamental *= factor
            self.trend_following *= factor
            self.mean_reversion *= factor
            self.volatility *= factor


@dataclass
class PerformanceMetrics:
    """Performance tracking for weight updates"""
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_pnl: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    last_updated: str = ""


class WeightEvolutionSystem:
    """
    Manages the evolution of trading strategy weights based on performance.
    Uses a reinforcement learning-inspired approach to adjust weights.
    """
    
    WEIGHT_FILE = "data/strategy_weights.json"
    HISTORY_FILE = "data/weights_history.json"
    
    # Learning rate for weight adjustments
    LEARNING_RATE = 0.1
    
    # Minimum weight value (to prevent signals from being completely disabled)
    MIN_WEIGHT = 0.2
    
    # Maximum weight value
    MAX_WEIGHT = 3.0
    
    def __init__(self):
        self.weights = SignalWeights()
        self.metrics = PerformanceMetrics()
        self.history = []
        self.load_weights()
        
    def load_weights(self):
        """Load current weights from file"""
        if os.path.exists(self.WEIGHT_FILE):
            try:
                with open(self.WEIGHT_FILE, 'r') as f:
                    data = json.load(f)
                    self.weights = SignalWeights(**data.get('weights', {}))
                    self.metrics = PerformanceMetrics(**data.get('metrics', {}))
            except Exception as e:
                print(f"[Weights] Error loading weights: {e}")
                self._init_default_weights()
        else:
            self._init_default_weights()
    
    def _init_default_weights(self):
        """Initialize with default weights"""
        self.weights = SignalWeights()
        self.metrics = PerformanceMetrics()
        self.save_weights()
    
    def save_weights(self):
        """Save current weights to file"""
        os.makedirs(os.path.dirname(self.WEIGHT_FILE), exist_ok=True)
        data = {
            'weights': asdict(self.weights),
            'metrics': asdict(self.metrics),
            'timestamp': datetime.now().isoformat()
        }
        with open(self.WEIGHT_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    
    def save_history(self):
        """Save weight evolution history"""
        os.makedirs(os.path.dirname(self.HISTORY_FILE), exist_ok=True)
        with open(self.HISTORY_FILE, 'w') as f:
            json.dump(self.history, f, indent=2, default=str)
    
    def get_current_weights(self) -> SignalWeights:
        """Get current weights"""
        return self.weights
    
    def get_weights_dict(self) -> Dict[str, float]:
        """Get weights as dictionary"""
        return asdict(self.weights)
    
    def calculate_composite_signal(self, signals: Dict[str, float]) -> float:
        """
        Calculate composite signal from individual signals using current weights.
        
        Args:
            signals: Dict with keys matching weight categories, values -1 to 1
            
        Returns:
            Composite signal score (-1 to 1)
        """
        weighted_sum = 0.0
        total_weight = 0.0
        
        weight_map = {
            'technical': self.weights.technical,
            'news_sentiment': self.weights.news_sentiment,
            'fundamental': self.weights.fundamental,
            'trend_following': self.weights.trend_following,
            'mean_reversion': self.weights.mean_reversion,
            'volatility': self.weights.volatility
        }
        
        for signal_type, value in signals.items():
            if signal_type in weight_map:
                weight = weight_map[signal_type]
                weighted_sum += value * weight
                total_weight += abs(weight)
        
        if total_weight > 0:
            return max(-1, min(1, weighted_sum / total_weight))
        return 0.0
    
    def update_from_trade(self, trade_result: Dict):
        """
        Update weights based on a single trade outcome.
        
        Args:
            trade_result: Dict with keys:
                - pnl: profit/loss amount
                - signals_used: list of signal types that contributed
                - direction: 'long' or 'short'
                - confidence: initial confidence score
        """
        pnl = trade_result.get('pnl', 0)
        signals_used = trade_result.get('signals_used', [])
        
        # Update basic metrics
        self.metrics.total_trades += 1
        self.metrics.total_pnl += pnl
        
        if pnl > 0:
            self.metrics.winning_trades += 1
            # Update average win
            if self.metrics.avg_win == 0:
                self.metrics.avg_win = pnl
            else:
                self.metrics.avg_win = (self.metrics.avg_win * (self.metrics.winning_trades - 1) + pnl) / self.metrics.winning_trades
        else:
            self.metrics.losing_trades += 1
            # Update average loss
            loss_amount = abs(pnl)
            if self.metrics.avg_loss == 0:
                self.metrics.avg_loss = loss_amount
            else:
                self.metrics.avg_loss = (self.metrics.avg_loss * (self.metrics.losing_trades - 1) + loss_amount) / self.metrics.losing_trades
        
        self.metrics.last_updated = datetime.now().isoformat()
        
        # Adjust weights based on which signals were used
        self._adjust_weights(signals_used, pnl > 0, abs(pnl))
        
        # Save updated weights
        self.save_weights()
        
        # Record in history
        self._record_history(trade_result)
    
    def _adjust_weights(self, signals_used: List[str], won: bool, magnitude: float):
        """
        Adjust weights based on trade outcome.
        
        Winning trades with a signal -> increase that signal's weight
        Losing trades with a signal -> decrease that signal's weight
        """
        adjustment = self.LEARNING_RATE * (1 if won else -1) * math.log1p(magnitude / 100)
        
        for signal in signals_used:
            current = getattr(self.weights, signal, None)
            if current is not None:
                new_value = current + adjustment
                # Clamp to valid range
                new_value = max(self.MIN_WEIGHT, min(self.MAX_WEIGHT, new_value))
                setattr(self.weights, signal, new_value)
        
        # Normalize weights
        self.weights.normalize()
    
    def _record_history(self, trade_result: Dict):
        """Record weight state after trade"""
        entry = {
            'timestamp': datetime.now().isoformat(),
            'trade_id': trade_result.get('id'),
            'pnl': trade_result.get('pnl'),
            'weights': asdict(self.weights),
            'metrics': asdict(self.metrics)
        }
        self.history.append(entry)
        
        # Keep only last 1000 entries
        if len(self.history) > 1000:
            self.history = self.history[-1000:]
        
        self.save_history()
    
    def batch_update(self, trades: List[Dict]):
        """
        Update weights from batch of trades (more stable than per-trade).
        
        Args:
            trades: List of trade result dictionaries
        """
        if not trades:
            return
        
        # Group by signals used
        signal_performance = {}
        
        for trade in trades:
            signals = tuple(sorted(trade.get('signals_used', [])))
            pnl = trade.get('pnl', 0)
            
            if signals not in signal_performance:
                signal_performance[signals] = {'total_pnl': 0, 'count': 0, 'wins': 0}
            
            signal_performance[signals]['total_pnl'] += pnl
            signal_performance[signals]['count'] += 1
            if pnl > 0:
                signal_performance[signals]['wins'] += 1
        
        # Update weights based on signal group performance
        for signals, perf in signal_performance.items():
            if perf['count'] >= 3:  # Need minimum sample size
                win_rate = perf['wins'] / perf['count']
                avg_pnl = perf['total_pnl'] / perf['count']
                
                # Adjust individual signal weights
                for signal in signals:
                    current = getattr(self.weights, signal, 1.0)
                    
                    # Calculate adjustment
                    if win_rate > 0.6 and avg_pnl > 0:
                        adjustment = self.LEARNING_RATE * win_rate
                    elif win_rate < 0.4 or avg_pnl < 0:
                        adjustment = -self.LEARNING_RATE * (1 - win_rate)
                    else:
                        adjustment = 0
                    
                    new_value = current + adjustment
                    new_value = max(self.MIN_WEIGHT, min(self.MAX_WEIGHT, new_value))
                    setattr(self.weights, signal, new_value)
        
        # Update overall metrics
        total_pnl = sum(t.get('pnl', 0) for t in trades)
        wins = sum(1 for t in trades if t.get('pnl', 0) > 0)
        
        self.metrics.total_trades += len(trades)
        self.metrics.winning_trades += wins
        self.metrics.losing_trades += len(trades) - wins
        self.metrics.total_pnl += total_pnl
        self.metrics.last_updated = datetime.now().isoformat()
        
        # Normalize and save
        self.weights.normalize()
        self.save_weights()
    
    def get_weight_report(self) -> str:
        """Generate a human-readable weight report"""
        lines = [
            "=" * 50,
            "STRATEGY WEIGHT REPORT",
            "=" * 50,
            f"Last Updated: {self.metrics.last_updated}",
            "",
            "Current Weights:",
            f"  Technical Analysis:     {self.weights.technical:.3f}",
            f"  News Sentiment:         {self.weights.news_sentiment:.3f}",
            f"  Fundamental Data:       {self.weights.fundamental:.3f}",
            f"  Trend Following:        {self.weights.trend_following:.3f}",
            f"  Mean Reversion:         {self.weights.mean_reversion:.3f}",
            f"  Volatility:             {self.weights.volatility:.3f}",
            "",
            "Performance Metrics:",
            f"  Total Trades:           {self.metrics.total_trades}",
            f"  Win Rate:               {self.get_win_rate():.1%}",
            f"  Total P&L:              ${self.metrics.total_pnl:,.2f}",
            f"  Avg Win:                ${self.metrics.avg_win:,.2f}",
            f"  Avg Loss:               ${self.metrics.avg_loss:,.2f}",
            f"  Profit Factor:          {self.get_profit_factor():.2f}",
            "=" * 50
        ]
        return "\n".join(lines)
    
    def get_win_rate(self) -> float:
        """Calculate current win rate"""
        if self.metrics.total_trades > 0:
            return self.metrics.winning_trades / self.metrics.total_trades
        return 0.0
    
    def get_profit_factor(self) -> float:
        """Calculate profit factor (gross profit / gross loss)"""
        gross_profit = self.metrics.avg_win * self.metrics.winning_trades
        gross_loss = self.metrics.avg_loss * self.metrics.losing_trades
        if gross_loss > 0:
            return gross_profit / gross_loss
        return float('inf') if gross_profit > 0 else 1.0
    
    def reset_weights(self):
        """Reset weights to default values"""
        self.weights = SignalWeights()
        self.metrics = PerformanceMetrics()
        self.save_weights()
        print("[Weights] Reset to default values")
    
    def get_weight_trend(self, signal_type: str, lookback: int = 20) -> str:
        """
        Get trend direction for a specific weight over history.
        
        Returns: 'increasing', 'decreasing', or 'stable'
        """
        if len(self.history) < lookback:
            return "insufficient_data"
        
        recent = self.history[-lookback:]
        values = [h['weights'].get(signal_type, 1.0) for h in recent]
        
        # Simple linear trend
        first_half = sum(values[:len(values)//2]) / (len(values)//2)
        second_half = sum(values[len(values)//2:]) / (len(values) - len(values)//2)
        
        diff = second_half - first_half
        if diff > 0.1:
            return "increasing"
        elif diff < -0.1:
            return "decreasing"
        return "stable"


# Global instance
_weight_system = None

def get_weight_system() -> WeightEvolutionSystem:
    """Get or create global weight system instance"""
    global _weight_system
    if _weight_system is None:
        _weight_system = WeightEvolutionSystem()
    return _weight_system


def get_current_weights() -> SignalWeights:
    """Get current strategy weights"""
    return get_weight_system().get_current_weights()


def calculate_signal(signals: Dict[str, float]) -> float:
    """Calculate composite signal using current weights"""
    return get_weight_system().calculate_composite_signal(signals)


def update_weights_from_trade(trade_result: Dict):
    """Update weights from trade outcome"""
    get_weight_system().update_from_trade(trade_result)


def get_weight_report() -> str:
    """Get weight report string"""
    return get_weight_system().get_weight_report()


if __name__ == "__main__":
    # Test the weight system
    print("=" * 60)
    print("WEIGHT SYSTEM TEST")
    print("=" * 60)
    
    ws = WeightEvolutionSystem()
    
    print("\n1. Initial weights:")
    print(ws.get_weight_report())
    
    print("\n2. Testing signal calculation:")
    signals = {
        'technical': 0.8,
        'news_sentiment': 0.5,
        'fundamental': -0.3,
        'trend_following': 0.6,
        'mean_reversion': -0.2,
        'volatility': 0.1
    }
    composite = ws.calculate_composite_signal(signals)
    print(f"   Composite signal: {composite:.3f}")
    
    print("\n3. Simulating winning trades:")
    for i in range(5):
        trade = {
            'id': f"WIN{i}",
            'pnl': 150.0 + i * 10,
            'signals_used': ['technical', 'trend_following'],
            'direction': 'long',
            'confidence': 0.8
        }
        ws.update_from_trade(trade)
    
    print(ws.get_weight_report())
    
    print("\n4. Simulating losing trades:")
    for i in range(3):
        trade = {
            'id': f"LOSS{i}",
            'pnl': -100.0 - i * 20,
            'signals_used': ['mean_reversion', 'volatility'],
            'direction': 'short',
            'confidence': 0.6
        }
        ws.update_from_trade(trade)
    
    print(ws.get_weight_report())
    
    print("\n" + "=" * 60)
    print("WEIGHT SYSTEM TEST COMPLETE")
    print("=" * 60)
