"""
Live Trading Engine for Oil Trading Bot.
Handles real order execution via broker APIs.
FIXED - Do not modify this file.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import logging


class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class PositionSide(Enum):
    LONG = "long"
    SHORT = "short"


@dataclass
class Order:
    """Trading order"""
    id: str
    symbol: str
    side: OrderSide
    quantity: int
    order_type: OrderType
    price: Optional[float] = None
    stop_price: Optional[float] = None
    status: str = "pending"  # pending, filled, cancelled, rejected
    filled_price: Optional[float] = None
    filled_time: Optional[datetime] = None
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'symbol': self.symbol,
            'side': self.side.value,
            'quantity': self.quantity,
            'order_type': self.order_type.value,
            'price': self.price,
            'stop_price': self.stop_price,
            'status': self.status,
            'filled_price': self.filled_price,
            'filled_time': self.filled_time.isoformat() if self.filled_time else None
        }


@dataclass
class Position:
    """Live trading position"""
    id: str
    symbol: str
    side: PositionSide
    entry_price: float
    quantity: int
    entry_time: datetime
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    
    def update_price(self, price: float):
        """Update position with current market price"""
        self.current_price = price
        
        if self.side == PositionSide.LONG:
            price_diff = price - self.entry_price
        else:  # SHORT
            price_diff = self.entry_price - price
        
        # Oil contract: $1 move = $1000 per contract
        self.unrealized_pnl = price_diff * self.quantity * 1000
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'symbol': self.symbol,
            'side': self.side.value,
            'entry_price': self.entry_price,
            'quantity': self.quantity,
            'entry_time': self.entry_time.isoformat(),
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'current_price': self.current_price,
            'unrealized_pnl': self.unrealized_pnl
        }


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
    fees: float = 0.0
    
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
            'signals_used': self.signals_used,
            'fees': self.fees
        }


class TradingEngine:
    """
    Live trading engine that interfaces with broker APIs.
    Supports paper trading mode for testing with real data.
    """
    
    def __init__(self, mode: str = "paper", config: Optional[Dict] = None):
        """
        Initialize trading engine.
        
        Args:
            mode: "paper" for paper trading, "live" for real money
            config: Broker API configuration
        """
        self.mode = mode
        self.config = config or {}
        self.positions: Dict[str, Position] = {}
        self.orders: Dict[str, Order] = {}
        self.trade_history: List[Trade] = []
        
        # Trading statistics
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_pnl = 0.0
        self.total_fees = 0.0
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/trading_engine.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('TradingEngine')
        
        # Initialize broker connection
        self._init_broker()
        
        # Ensure directories exist
        os.makedirs('logs', exist_ok=True)
        os.makedirs('data', exist_ok=True)
        
    def _init_broker(self):
        """Initialize broker API connection"""
        if self.mode == "live":
            self.logger.info("Initializing LIVE trading mode")
            # TODO: Implement real broker API connection
            # Examples: Interactive Brokers, TD Ameritrade, Alpaca, etc.
            self._connect_live_broker()
        else:
            self.logger.info("Initializing PAPER trading mode")
            self._connect_paper_broker()
    
    def _connect_live_broker(self):
        """Connect to live broker API"""
        # Placeholder for live broker implementation
        # Would connect to broker's API here
        self.logger.warning("Live broker connection not implemented - using paper mode")
        self.mode = "paper"
        self._connect_paper_broker()
    
    def _connect_paper_broker(self):
        """Connect to paper trading broker"""
        # Try to use yfinance for price data in paper mode
        try:
            import yfinance as yf
            self.price_fetcher = lambda: yf.Ticker("CL=F").history(period="1d").iloc[-1]['Close']
            self.logger.info("Using yfinance for paper trading prices")
        except:
            self.price_fetcher = lambda: 75.0  # Fallback
            self.logger.warning("yfinance not available - using mock prices")
    
    def get_current_price(self, symbol: str = "CL=F") -> float:
        """Get current market price"""
        try:
            return self.price_fetcher()
        except:
            self.logger.error("Failed to fetch price")
            return 0.0
    
    def place_order(self, symbol: str, side: OrderSide, quantity: int,
                    order_type: OrderType = OrderType.MARKET,
                    price: Optional[float] = None,
                    stop_price: Optional[float] = None) -> Optional[Order]:
        """
        Place a new order.
        
        Args:
            symbol: Trading symbol (e.g., "CL=F" for oil)
            side: BUY or SELL
            quantity: Number of contracts
            order_type: MARKET, LIMIT, STOP, STOP_LIMIT
            price: Limit price (for limit orders)
            stop_price: Stop price (for stop orders)
            
        Returns:
            Order object if successful
        """
        # Validate inputs
        if quantity <= 0:
            self.logger.error(f"Invalid quantity: {quantity}")
            return None
        
        # Generate order ID
        order_id = f"ORD_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.orders)}"
        
        order = Order(
            id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            order_type=order_type,
            price=price,
            stop_price=stop_price,
            status="pending"
        )
        
        # Execute order (in paper mode, fill immediately)
        if self.mode == "paper":
            order = self._execute_paper_order(order)
        else:
            order = self._submit_live_order(order)
        
        if order:
            self.orders[order_id] = order
            self.logger.info(f"Order placed: {order_id} - {side.value.upper()} {quantity} {symbol}")
        
        return order
    
    def _execute_paper_order(self, order: Order) -> Order:
        """Execute order in paper trading mode"""
        current_price = self.get_current_price(order.symbol)
        
        # Simulate fill
        if order.order_type == OrderType.MARKET:
            fill_price = current_price
        elif order.order_type == OrderType.LIMIT:
            if order.side == OrderSide.BUY and current_price <= order.price:
                fill_price = order.price
            elif order.side == OrderSide.SELL and current_price >= order.price:
                fill_price = order.price
            else:
                order.status = "pending"
                return order
        else:
            fill_price = current_price
        
        order.filled_price = fill_price
        order.filled_time = datetime.now()
        order.status = "filled"
        
        return order
    
    def _submit_live_order(self, order: Order) -> Order:
        """Submit order to live broker"""
        # TODO: Implement real broker API submission
        self.logger.warning("Live order submission not implemented")
        order.status = "rejected"
        return order
    
    def enter_position(self, side: PositionSide, quantity: int,
                       stop_loss: Optional[float] = None,
                       take_profit: Optional[float] = None,
                       signals_used: List[str] = None) -> Optional[Position]:
        """
        Enter a new position.
        
        Args:
            side: LONG or SHORT
            quantity: Number of contracts
            stop_loss: Stop loss price level
            take_profit: Take profit price level
            signals_used: List of signals that triggered entry
        """
        # Check position limits
        if len(self.positions) >= 3:
            self.logger.warning(f"Max positions ({len(self.positions)}) reached")
            return None
        
        # Map position side to order side
        if side == PositionSide.LONG:
            order_side = OrderSide.BUY
        else:
            order_side = OrderSide.SELL
        
        # Place entry order
        order = self.place_order("CL=F", order_side, quantity)
        
        if order and order.status == "filled":
            # Create position
            pos_id = f"POS_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.positions)}"
            
            position = Position(
                id=pos_id,
                symbol="CL=F",
                side=side,
                entry_price=order.filled_price,
                quantity=quantity,
                entry_time=datetime.now(),
                stop_loss=stop_loss,
                take_profit=take_profit,
                current_price=order.filled_price
            )
            
            self.positions[pos_id] = position
            
            self.logger.info(
                f"Position opened: {pos_id} {side.value.upper()} "
                f"{quantity} @ ${order.filled_price:.2f}"
            )
            
            return position
        
        return None
    
    def exit_position(self, position_id: str, reason: str = "manual",
                      signals_used: List[str] = None) -> Optional[Trade]:
        """
        Exit an open position.
        
        Args:
            position_id: Position to close
            reason: Exit reason (stop_loss, take_profit, manual, signal)
            signals_used: Signals that triggered exit
        """
        if position_id not in self.positions:
            self.logger.error(f"Position not found: {position_id}")
            return None
        
        position = self.positions.pop(position_id)
        
        # Determine exit order side
        if position.side == PositionSide.LONG:
            exit_side = OrderSide.SELL
        else:
            exit_side = OrderSide.BUY
        
        # Place exit order
        order = self.place_order(position.symbol, exit_side, position.quantity)
        
        if order and order.status == "filled":
            # Calculate P&L
            position.update_price(order.filled_price)
            pnl = position.unrealized_pnl
            
            # Estimate fees ($2.50 per contract per side typical for futures)
            fees = position.quantity * 2.50 * 2  # Entry and exit
            
            # Create trade record
            trade = Trade(
                id=position.id,
                symbol=position.symbol,
                side=position.side,
                entry_price=position.entry_price,
                exit_price=order.filled_price,
                quantity=position.quantity,
                entry_time=position.entry_time,
                exit_time=datetime.now(),
                pnl=pnl - fees,
                exit_reason=reason,
                signals_used=signals_used or [],
                fees=fees
            )
            
            self.trade_history.append(trade)
            
            # Update statistics
            self.total_trades += 1
            self.total_pnl += trade.pnl
            self.total_fees += fees
            
            if trade.pnl > 0:
                self.winning_trades += 1
            else:
                self.losing_trades += 1
            
            self.logger.info(
                f"Position closed: {position_id} | P&L: ${trade.pnl:+.2f} | Reason: {reason}"
            )
            
            return trade
        
        return None
    
    def check_position_exits(self) -> List[Trade]:
        """
        Check all positions for stop loss / take profit triggers.
        Returns list of closed trades.
        """
        closed_trades = []
        current_price = self.get_current_price()
        
        for pos_id in list(self.positions.keys()):
            position = self.positions[pos_id]
            
            # Update unrealized P&L
            position.update_price(current_price)
            
            # Check stops
            exit_reason = None
            
            if position.side == PositionSide.LONG:
                if position.stop_loss and current_price <= position.stop_loss:
                    exit_reason = "stop_loss"
                elif position.take_profit and current_price >= position.take_profit:
                    exit_reason = "take_profit"
            else:  # SHORT
                if position.stop_loss and current_price >= position.stop_loss:
                    exit_reason = "stop_loss"
                elif position.take_profit and current_price <= position.take_profit:
                    exit_reason = "take_profit"
            
            if exit_reason:
                trade = self.exit_position(pos_id, exit_reason)
                if trade:
                    closed_trades.append(trade)
        
        return closed_trades
    
    def close_all_positions(self, reason: str = "session_end") -> List[Trade]:
        """Close all open positions"""
        closed = []
        for pos_id in list(self.positions.keys()):
            trade = self.exit_position(pos_id, reason)
            if trade:
                closed.append(trade)
        return closed
    
    def get_account_summary(self) -> Dict:
        """Get current account status"""
        current_price = self.get_current_price()
        
        total_unrealized = 0
        for position in self.positions.values():
            position.update_price(current_price)
            total_unrealized += position.unrealized_pnl
        
        return {
            'mode': self.mode,
            'open_positions': len(self.positions),
            'unrealized_pnl': total_unrealized,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': self.winning_trades / self.total_trades if self.total_trades > 0 else 0,
            'total_realized_pnl': self.total_pnl,
            'total_fees': self.total_fees,
            'current_price': current_price
        }
    
    def get_performance_report(self) -> str:
        """Generate performance report"""
        stats = self.get_account_summary()
        
        lines = [
            "=" * 60,
            f"TRADING ENGINE REPORT - {self.mode.upper()} MODE",
            "=" * 60,
            f"",
            f"Open Positions:         {stats['open_positions']}",
            f"Unrealized P&L:         ${stats['unrealized_pnl']:,.2f}",
            f"",
            f"Trading Statistics:",
            f"  Total Trades:         {stats['total_trades']}",
            f"  Winning Trades:       {stats['winning_trades']}",
            f"  Losing Trades:        {stats['losing_trades']}",
            f"  Win Rate:             {stats['win_rate']:.1%}",
            f"  Total Realized P&L:   ${stats['total_realized_pnl']:,.2f}",
            f"  Total Fees:           ${stats['total_fees']:,.2f}",
            f"  Net P&L:              ${stats['total_realized_pnl'] - stats['total_fees']:,.2f}",
            f"",
            f"Current Oil Price:      ${stats['current_price']:.2f}",
            "=" * 60
        ]
        
        return "\n".join(lines)
    
    def save_trade_history(self, filename: str = "data/live_trades.json"):
        """Save trade history to file"""
        data = {
            'timestamp': datetime.now().isoformat(),
            'mode': self.mode,
            'trades': [t.to_dict() for t in self.trade_history],
            'statistics': {
                'total_trades': self.total_trades,
                'winning_trades': self.winning_trades,
                'losing_trades': self.losing_trades,
                'total_pnl': self.total_pnl,
                'total_fees': self.total_fees
            }
        }
        
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)


if __name__ == "__main__":
    # Test trading engine
    print("=" * 60)
    print("TRADING ENGINE TEST")
    print("=" * 60)
    
    engine = TradingEngine(mode="paper")
    
    print("\n1. Initial state:")
    print(engine.get_performance_report())
    
    print("\n2. Opening positions:")
    price = engine.get_current_price()
    print(f"Current price: ${price:.2f}")
    
    # Open long
    engine.enter_position(
        side=PositionSide.LONG,
        quantity=1,
        stop_loss=price * 0.98,
        take_profit=price * 1.03,
        signals_used=['technical', 'trend']
    )
    
    # Open short
    engine.enter_position(
        side=PositionSide.SHORT,
        quantity=1,
        stop_loss=price * 1.02,
        take_profit=price * 0.97,
        signals_used=['mean_reversion']
    )
    
    print(f"\nOpen positions: {len(engine.positions)}")
    
    print("\n3. Checking exits:")
    engine.check_position_exits()
    
    print("\n4. Closing all positions:")
    engine.close_all_positions("test_end")
    
    print("\n5. Final performance:")
    print(engine.get_performance_report())
    
    print("\n" + "=" * 60)
    print("TRADING ENGINE TEST COMPLETE")
    print("=" * 60)
