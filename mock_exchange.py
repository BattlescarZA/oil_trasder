"""
Mock Exchange for simulated oil trading.
Emulates real market conditions for backtesting strategy evolution.
FIXED - Do not modify this file.
"""

import json
import os
import random
import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum


class PositionSide(Enum):
    LONG = "long"
    SHORT = "short"


@dataclass
class Position:
    """Represents an open trading position"""
    id: str
    symbol: str
    side: PositionSide
    entry_price: float
    quantity: int  # Number of contracts
    entry_time: datetime
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    
    # Calculated fields
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    
    def update_price(self, price: float):
        """Update position with current market price"""
        self.current_price = price
        
        if self.side == PositionSide.LONG:
            price_diff = price - self.entry_price
        else:  # SHORT
            price_diff = self.entry_price - price
        
        # Oil contract size: 1000 barrels per contract, $1 move = $1000 per contract
        self.unrealized_pnl = price_diff * self.quantity * 1000
    
    def check_exit(self, price: float) -> Optional[str]:
        """Check if position should be exited based on price"""
        if self.side == PositionSide.LONG:
            if self.stop_loss and price <= self.stop_loss:
                return "stop_loss"
            if self.take_profit and price >= self.take_profit:
                return "take_profit"
        else:  # SHORT
            if self.stop_loss and price >= self.stop_loss:
                return "stop_loss"
            if self.take_profit and price <= self.take_profit:
                return "take_profit"
        return None


@dataclass
class Trade:
    """Completed trade record"""
    id: str
    symbol: str
    side: PositionSide
    entry_price: float
    exit_price: float
    quantity: int
    entry_time: datetime
    exit_time: datetime
    pnl: float
    exit_reason: str
    signals_used: List[str]
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'symbol': self.symbol,
            'side': self.side.value,
            'entry_price': self.entry_price,
            'exit_price': self.exit_price,
            'quantity': self.quantity,
            'entry_time': self.entry_time.isoformat(),
            'exit_time': self.exit_time.isoformat(),
            'pnl': self.pnl,
            'exit_reason': self.exit_reason,
            'signals_used': self.signals_used
        }


class MockPriceFeed:
    """
    Simulates realistic oil price movements based on:
    - Random walk with drift
    - Mean reversion tendencies
    - Volatility clustering
    - Trend persistence
    """
    
    def __init__(self, start_price: float = 75.0, base_volatility: float = 0.02):
        self.current_price = start_price
        self.base_volatility = base_volatility
        self.volatility = base_volatility
        self.trend = 0.0
        self.time_step = 0
        
        # Price history for technical analysis
        self.price_history = [start_price]
        self.max_history = 100
        
    def get_price(self) -> float:
        """Get current market price"""
        return self.current_price
    
    def get_ohlc(self) -> Dict[str, float]:
        """Get OHLC for current bar"""
        # Simulate intrabar movement
        volatility = self.volatility * self.current_price
        high = self.current_price + abs(random.gauss(0, volatility * 0.5))
        low = self.current_price - abs(random.gauss(0, volatility * 0.5))
        
        return {
            'open': self.price_history[-1] if len(self.price_history) > 1 else self.current_price,
            'high': high,
            'low': low,
            'close': self.current_price,
            'volume': random.randint(10000, 100000)
        }
    
    def next_tick(self) -> float:
        """
        Advance one time step and return new price.
        Uses realistic oil price dynamics.
        """
        self.time_step += 1
        
        # Update volatility (GARCH-like clustering)
        self.volatility = self._update_volatility()
        
        # Calculate price change components
        # 1. Random component
        random_change = random.gauss(0, self.volatility * self.current_price)
        
        # 2. Trend component (momentum)
        if len(self.price_history) >= 10:
            recent_return = (self.current_price - self.price_history[-10]) / self.price_history[-10]
            trend_component = recent_return * 0.3 * self.current_price  # 30% trend persistence
        else:
            trend_component = 0
        
        # 3. Mean reversion (oil tends to revert to long-term mean around $60-80)
        long_term_mean = 70.0
        mean_reversion = (long_term_mean - self.current_price) * 0.001
        
        # Combine components
        price_change = random_change * 0.6 + trend_component * 0.3 + mean_reversion * 0.1
        
        # Occasional jumps (news events)
        if random.random() < 0.02:  # 2% chance of jump
            jump_size = random.gauss(0, self.volatility * self.current_price * 3)
            price_change += jump_size
        
        # Update price
        self.current_price += price_change
        self.current_price = max(20.0, min(150.0, self.current_price))  # Keep in realistic range
        
        # Update history
        self.price_history.append(self.current_price)
        if len(self.price_history) > self.max_history:
            self.price_history = self.price_history[-self.max_history:]
        
        return self.current_price
    
    def _update_volatility(self) -> float:
        """Update volatility with clustering effect"""
        # Volatility mean reversion
        vol_change = (self.base_volatility - self.volatility) * 0.05
        
        # Recent price movement impact
        if len(self.price_history) >= 2:
            recent_vol = abs(self.price_history[-1] - self.price_history[-2]) / self.price_history[-2]
            vol_change += (recent_vol - self.volatility) * 0.1
        
        new_vol = self.volatility + vol_change + random.gauss(0, 0.001)
        return max(0.005, min(0.1, new_vol))  # Keep in realistic range
    
    def get_technical_indicators(self) -> Dict:
        """Calculate technical indicators from price history"""
        if len(self.price_history) < 20:
            return {'sma_20': self.current_price, 'rsi': 50}
        
        # Simple Moving Average
        sma_20 = sum(self.price_history[-20:]) / 20
        
        # RSI (simplified)
        gains = []
        losses = []
        for i in range(-14, 0):
            if i == -14:
                continue
            change = self.price_history[i] - self.price_history[i-1]
            if change > 0:
                gains.append(change)
            else:
                losses.append(abs(change))
        
        avg_gain = sum(gains) / len(gains) if gains else 0.001
        avg_loss = sum(losses) / len(losses) if losses else 0.001
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return {
            'sma_20': sma_20,
            'price_vs_sma': (self.current_price - sma_20) / sma_20,
            'rsi': rsi,
            'trend_10d': (self.current_price - self.price_history[-10]) / self.price_history[-10] if len(self.price_history) >= 10 else 0
        }


class MockExchange:
    """
    Simulates a futures exchange for oil trading.
    Handles order execution, position management, and P&L tracking.
    """
    
    def __init__(self, initial_balance: float = 100000.0):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Trade] = []
        self.price_feed = MockPriceFeed()
        
        # Trading statistics
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_pnl = 0.0
        self.max_balance = initial_balance
        self.max_drawdown = 0.0
        
        # Trade ID counter
        self.trade_counter = 0
        
    def get_price(self) -> float:
        """Get current market price"""
        return self.price_feed.get_price()
    
    def get_account_summary(self) -> Dict:
        """Get current account status"""
        # Update open positions
        current_price = self.get_price()
        total_unrealized = 0
        
        for pos in self.positions.values():
            pos.update_price(current_price)
            total_unrealized += pos.unrealized_pnl
        
        total_value = self.balance + total_unrealized
        
        # Calculate drawdown
        if total_value > self.max_balance:
            self.max_balance = total_value
        drawdown = (self.max_balance - total_value) / self.max_balance * 100
        self.max_drawdown = max(self.max_drawdown, drawdown)
        
        return {
            'balance': self.balance,
            'unrealized_pnl': total_unrealized,
            'total_value': total_value,
            'open_positions': len(self.positions),
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.winning_trades / self.total_trades if self.total_trades > 0 else 0,
            'total_pnl': self.total_pnl,
            'max_drawdown_pct': self.max_drawdown,
            'current_price': current_price,
            'roi_pct': (total_value - self.initial_balance) / self.initial_balance * 100
        }
    
    def open_position(self, side: PositionSide, quantity: int, 
                      stop_loss: Optional[float] = None,
                      take_profit: Optional[float] = None,
                      signals_used: List[str] = None) -> Optional[Position]:
        """
        Open a new position.
        
        Args:
            side: LONG or SHORT
            quantity: Number of contracts
            stop_loss: Stop loss price
            take_profit: Take profit price
            signals_used: List of signal types that triggered this trade
        """
        # Check max positions
        if len(self.positions) >= 3:
            print(f"[Mock] Max positions reached ({len(self.positions)})")
            return None
        
        # Check margin requirement (simplified: 10% margin)
        current_price = self.get_price()
        margin_required = current_price * quantity * 1000 * 0.10
        
        if margin_required > self.balance * 0.5:  # Max 50% of balance in margin
            print(f"[Mock] Insufficient margin. Required: ${margin_required:.2f}")
            return None
        
        # Generate position ID
        self.trade_counter += 1
        pos_id = f"POS_{self.trade_counter:04d}"
        
        # Create position
        position = Position(
            id=pos_id,
            symbol="CL=F",  # Crude Oil Futures
            side=side,
            entry_price=current_price,
            quantity=quantity,
            entry_time=datetime.now(),
            stop_loss=stop_loss,
            take_profit=take_profit,
            current_price=current_price
        )
        
        self.positions[pos_id] = position
        print(f"[Mock] Opened {side.value.upper()} position #{pos_id} at ${current_price:.2f}")
        
        return position
    
    def close_position(self, position_id: str, reason: str = "manual") -> Optional[Trade]:
        """Close an open position"""
        if position_id not in self.positions:
            return None
        
        position = self.positions.pop(position_id)
        exit_price = self.get_price()
        
        # Calculate final P&L
        position.update_price(exit_price)
        pnl = position.unrealized_pnl
        
        # Update balance
        self.balance += pnl
        
        # Create trade record
        trade = Trade(
            id=position.id,
            symbol=position.symbol,
            side=position.side,
            entry_price=position.entry_price,
            exit_price=exit_price,
            quantity=position.quantity,
            entry_time=position.entry_time,
            exit_time=datetime.now(),
            pnl=pnl,
            exit_reason=reason,
            signals_used=[]
        )
        
        self.trade_history.append(trade)
        
        # Update statistics
        self.total_trades += 1
        self.total_pnl += pnl
        if pnl > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1
        
        print(f"[Mock] Closed position #{position.id}: {reason}, P&L: ${pnl:+.2f}")
        
        return trade
    
    def update_positions(self) -> List[Trade]:
        """
        Update all positions and check for exits.
        Returns list of closed trades.
        """
        closed_trades = []
        current_price = self.get_price()
        
        for pos_id in list(self.positions.keys()):
            position = self.positions[pos_id]
            
            # Update unrealized P&L
            position.update_price(current_price)
            
            # Check for stop loss / take profit
            exit_reason = position.check_exit(current_price)
            if exit_reason:
                trade = self.close_position(pos_id, exit_reason)
                if trade:
                    closed_trades.append(trade)
        
        return closed_trades
    
    def close_all_positions(self, reason: str = "session_end") -> List[Trade]:
        """Close all open positions"""
        closed = []
        for pos_id in list(self.positions.keys()):
            trade = self.close_position(pos_id, reason)
            if trade:
                closed.append(trade)
        return closed
    
    def advance_time(self, steps: int = 1) -> List[Trade]:
        """
        Advance simulation time by N steps.
        Updates prices and checks for position exits.
        Returns list of closed trades.
        """
        all_closed_trades = []
        for _ in range(steps):
            self.price_feed.next_tick()
            closed = self.update_positions()
            all_closed_trades.extend(closed)
        
        return all_closed_trades
    
    def get_price_history(self, periods: int = 50) -> List[float]:
        """Get recent price history"""
        return self.price_feed.price_history[-periods:]
    
    def get_technical_indicators(self) -> Dict:
        """Get current technical indicators"""
        return self.price_feed.get_technical_indicators()
    
    def save_session(self, filename: str = "data/mock_session.json"):
        """Save session data"""
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        data = {
            'timestamp': datetime.now().isoformat(),
            'balance': self.balance,
            'trade_history': [t.to_dict() for t in self.trade_history],
            'statistics': {
                'total_trades': self.total_trades,
                'winning_trades': self.winning_trades,
                'losing_trades': self.losing_trades,
                'total_pnl': self.total_pnl,
                'max_drawdown': self.max_drawdown
            }
        }
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
    
    def get_performance_report(self) -> str:
        """Generate performance report"""
        stats = self.get_account_summary()
        
        lines = [
            "=" * 60,
            "MOCK TRADING PERFORMANCE REPORT",
            "=" * 60,
            f"",
            f"Account Summary:",
            f"  Initial Balance:        ${self.initial_balance:,.2f}",
            f"  Current Balance:        ${stats['balance']:,.2f}",
            f"  Total Value:            ${stats['total_value']:,.2f}",
            f"  ROI:                    {stats['roi_pct']:+.2f}%",
            f"",
            f"Trading Statistics:",
            f"  Total Trades:           {stats['total_trades']}",
            f"  Winning Trades:         {stats['winning_trades']}",
            f"  Losing Trades:          {stats['losing_trades']}",
            f"  Win Rate:               {stats['win_rate']:.1%}",
            f"  Total P&L:              ${stats['total_pnl']:,.2f}",
            f"  Max Drawdown:           {stats['max_drawdown_pct']:.2f}%",
            f"",
            f"Current Status:",
            f"  Open Positions:         {stats['open_positions']}",
            f"  Current Oil Price:      ${stats['current_price']:.2f}",
            "=" * 60
        ]
        
        return "\n".join(lines)


if __name__ == "__main__":
    # Test the mock exchange
    print("=" * 60)
    print("MOCK EXCHANGE TEST")
    print("=" * 60)
    
    exchange = MockExchange(initial_balance=100000)
    
    print("\n1. Initial state:")
    print(exchange.get_performance_report())
    
    print("\n2. Opening positions:")
    # Open long position
    exchange.open_position(
        side=PositionSide.LONG,
        quantity=1,
        stop_loss=exchange.get_price() * 0.98,
        take_profit=exchange.get_price() * 1.03
    )
    
    # Open short position
    exchange.open_position(
        side=PositionSide.SHORT,
        quantity=1,
        stop_loss=exchange.get_price() * 1.02,
        take_profit=exchange.get_price() * 0.97
    )
    
    print(f"Open positions: {len(exchange.positions)}")
    
    print("\n3. Simulating price movements:")
    for i in range(20):
        summary = exchange.advance_time(1)
        if i % 5 == 0:
            print(f"   Step {i}: Price=${summary['current_price']:.2f}, "
                  f"Positions={summary['open_positions']}, "
                  f"Unrealized=${summary['unrealized_pnl']:+.2f}")
    
    print("\n4. Closing remaining positions:")
    exchange.close_all_positions("test_end")
    
    print("\n5. Final performance:")
    print(exchange.get_performance_report())
    
    print("\n" + "=" * 60)
    print("MOCK EXCHANGE TEST COMPLETE")
    print("=" * 60)
