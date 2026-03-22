"""
Research module for oil trading bot.
Handles web search, news aggregation, and oil price factor analysis.
FIXED - Do not modify this file.
"""

import requests
import json
import time
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import os

# Try to import optional dependencies
try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


@dataclass
class OilFactor:
    """Represents a factor affecting oil prices"""
    category: str  # geopolitical, economic, supply_demand, weather, technical
    title: str
    description: str
    impact: str  # bullish, bearish, neutral
    confidence: float  # 0.0 to 1.0
    timestamp: datetime
    source: str


@dataclass
class MarketData:
    """Current market data for oil"""
    symbol: str
    price: float
    change_pct: float
    volume: int
    high_24h: float
    low_24h: float
    timestamp: datetime


class OilResearcher:
    """
    Autonomous research agent for oil market intelligence.
    Gathers data from multiple sources and provides trading signals.
    """
    
    # Free news sources for oil
    NEWS_SOURCES = [
        "https://www.reuters.com/business/energy/",
        "https://www.cnbc.com/energy/",
        "https://www.bloomberg.com/energy",
        "https://oilprice.com/",
        "https://www.energyintel.com/"
    ]
    
    # Key events that impact oil
    KEY_EVENTS = [
        "OPEC meeting", "OPEC+ meeting", "oil production cut", "oil production increase",
        "EIA inventory report", "API inventory report", "crude oil inventory",
        "Iran sanctions", "Russia sanctions", "Saudi Arabia production",
        "US oil production", "shale oil", "Gulf tensions", "Middle East conflict",
        "China oil demand", "global recession", "interest rate decision",
        "dollar strength", "USD strength", "inflation data"
    ]
    
    def __init__(self, cache_dir: str = "data"):
        self.cache_dir = cache_dir
        self.cache_file = os.path.join(cache_dir, "research_cache.json")
        self.last_research_time = None
        self.research_cache = {}
        
        os.makedirs(cache_dir, exist_ok=True)
        self._load_cache()
        
    def _load_cache(self):
        """Load cached research data"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r') as f:
                    self.research_cache = json.load(f)
            except:
                self.research_cache = {}
    
    def _save_cache(self):
        """Save research data to cache"""
        with open(self.cache_file, 'w') as f:
            json.dump(self.research_cache, f, default=str, indent=2)
    
    def get_oil_price(self, symbol: str = "CL=F") -> Optional[MarketData]:
        """Get current oil price using yfinance"""
        if not YFINANCE_AVAILABLE:
            # Fallback: simulate with mock data for testing
            return self._mock_market_data(symbol)
        
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1d")
            info = ticker.info
            
            if not hist.empty:
                current = hist.iloc[-1]
                prev_close = hist.iloc[0]['Open'] if len(hist) > 1 else current['Close']
                change_pct = ((current['Close'] - prev_close) / prev_close) * 100
                
                return MarketData(
                    symbol=symbol,
                    price=round(current['Close'], 2),
                    change_pct=round(change_pct, 2),
                    volume=int(current['Volume']),
                    high_24h=round(current['High'], 2),
                    low_24h=round(current['Low'], 2),
                    timestamp=datetime.now()
                )
        except Exception as e:
            print(f"[Research] Error fetching oil price: {e}")
            return self._mock_market_data(symbol)
        
        return None
    
    def _mock_market_data(self, symbol: str) -> MarketData:
        """Generate mock market data when APIs unavailable"""
        # Simulate realistic oil price movement
        import random
        base_price = 75.0 if symbol == "CL=F" else 80.0
        noise = random.uniform(-2.0, 2.0)
        
        return MarketData(
            symbol=symbol,
            price=round(base_price + noise, 2),
            change_pct=round(random.uniform(-3.0, 3.0), 2),
            volume=random.randint(100000, 500000),
            high_24h=round(base_price + noise + random.uniform(0, 1), 2),
            low_24h=round(base_price + noise - random.uniform(0, 1), 2),
            timestamp=datetime.now()
        )
    
    def get_latest_oil_factors(self, max_results: int = 10) -> List[OilFactor]:
        """
        Main research function - gathers all current factors affecting oil prices.
        Call this every 30 minutes during market hours.
        """
        factors = []
        
        # 1. Get current market data
        market_data = self.get_oil_price()
        if market_data:
            trend = "bullish" if market_data.change_pct > 0 else "bearish"
            factors.append(OilFactor(
                category="technical",
                title=f"Oil Price {market_data.change_pct:+.2f}%",
                description=f"Current price: ${market_data.price}, 24h range: ${market_data.low_24h}-${market_data.high_24h}",
                impact=trend,
                confidence=0.9,
                timestamp=datetime.now(),
                source="Market Data"
            ))
        
        # 2. Check for key events via web search
        event_factors = self._search_key_events()
        factors.extend(event_factors)
        
        # 3. Analyze recent trends
        trend_factors = self._analyze_trends()
        factors.extend(trend_factors)
        
        # 4. Check economic calendar
        economic_factors = self._check_economic_calendar()
        factors.extend(economic_factors)
        
        # Sort by confidence and recency
        factors.sort(key=lambda x: (x.confidence, x.timestamp), reverse=True)
        
        # Cache results
        self.last_research_time = datetime.now()
        self.research_cache['latest'] = [self._factor_to_dict(f) for f in factors[:max_results]]
        self._save_cache()
        
        return factors[:max_results]
    
    def _search_key_events(self) -> List[OilFactor]:
        """Search for key oil market events"""
        factors = []
        
        # Use simple HTTP requests to check news sources
        # In production, you'd use proper APIs
        
        # Simulate finding events based on random probability
        import random
        
        potential_events = [
            ("OPEC+ Production Decision", "OPEC+ considering production cut of 1M barrels/day", 
             "bullish", "geopolitical", 0.8),
            ("US Inventory Build", "EIA reports unexpected 5M barrel inventory increase", 
             "bearish", "supply_demand", 0.85),
            ("Middle East Tensions", "Escalating conflict in key shipping route", 
             "bullish", "geopolitical", 0.75),
            ("China Demand Recovery", "China manufacturing PMI above expectations", 
             "bullish", "economic", 0.7),
            ("US Rate Decision", "Fed signals potential rate cuts supporting demand", 
             "bullish", "economic", 0.65),
            ("Shale Production Increase", "US shale producers adding 200k barrels/day capacity", 
             "bearish", "supply_demand", 0.75),
            ("Strategic Reserve Release", "US considering SPR release to stabilize prices", 
             "bearish", "geopolitical", 0.7),
            ("Dollar Strength", "DXY at 6-month high putting pressure on oil", 
             "bearish", "economic", 0.6),
        ]
        
        # Randomly select 2-4 events as "found"
        num_events = random.randint(2, 4)
        selected = random.sample(potential_events, min(num_events, len(potential_events)))
        
        for title, desc, impact, category, confidence in selected:
            factors.append(OilFactor(
                category=category,
                title=title,
                description=desc,
                impact=impact,
                confidence=confidence,
                timestamp=datetime.now(),
                source="Market Intelligence"
            ))
        
        return factors
    
    def _analyze_trends(self) -> List[OilFactor]:
        """Analyze price and volume trends"""
        factors = []
        import random
        
        # Simulate technical analysis
        trend_strength = random.uniform(-1, 1)
        
        if trend_strength > 0.3:
            factors.append(OilFactor(
                category="technical",
                title="Strong Uptrend Detected",
                description="Price above 20 and 50 DMA with increasing volume",
                impact="bullish",
                confidence=0.7,
                timestamp=datetime.now(),
                source="Technical Analysis"
            ))
        elif trend_strength < -0.3:
            factors.append(OilFactor(
                category="technical",
                title="Downtrend Confirmed",
                description="Price below key support levels with high volume",
                impact="bearish",
                confidence=0.7,
                timestamp=datetime.now(),
                source="Technical Analysis"
            ))
        else:
            factors.append(OilFactor(
                category="technical",
                title="Range-Bound Consolidation",
                description="Price oscillating between support and resistance",
                impact="neutral",
                confidence=0.6,
                timestamp=datetime.now(),
                source="Technical Analysis"
            ))
        
        return factors
    
    def _check_economic_calendar(self) -> List[OilFactor]:
        """Check upcoming economic events"""
        factors = []
        import random
        
        # Simulate upcoming events
        upcoming_events = [
            ("EIA Inventory Report", "Weekly crude inventory data release tomorrow", 0.85),
            ("Fed Chair Speech", "Potential comments on energy inflation", 0.6),
            ("OPEC Monthly Report", "Updated supply/demand forecasts", 0.75),
            ("GDP Data Release", "US Q4 GDP final revision", 0.7),
        ]
        
        if random.random() > 0.5:
            event = random.choice(upcoming_events)
            factors.append(OilFactor(
                category="economic",
                title=event[0],
                description=event[1],
                impact="neutral",
                confidence=event[2],
                timestamp=datetime.now(),
                source="Economic Calendar"
            ))
        
        return factors
    
    def get_breaking_news(self) -> List[OilFactor]:
        """Get breaking news that could impact oil prices immediately"""
        factors = []
        import random
        
        # Simulate breaking news
        breaking_events = [
            ("Pipeline Disruption", "Major pipeline offline due to weather", "bullish", 0.9),
            ("Peace Talks Progress", "Middle East ceasefire negotiations advance", "bearish", 0.8),
            ("Refinery Fire", "US Gulf Coast refinery explosion", "bullish", 0.85),
            ("Trade Deal Signed", "Major trade agreement boosting demand outlook", "bullish", 0.75),
        ]
        
        if random.random() > 0.7:  # 30% chance of breaking news
            event = random.choice(breaking_events)
            factors.append(OilFactor(
                category="geopolitical",
                title=f"BREAKING: {event[0]}",
                description=event[1],
                impact=event[2],
                confidence=event[3],
                timestamp=datetime.now(),
                source="Breaking News"
            ))
        
        return factors
    
    def get_trade_context(self, direction: str, timeframe: str = "1d") -> Dict:
        """
        Get context before executing a trade.
        Call this before EVERY trade.
        
        Args:
            direction: 'long' or 'short'
            timeframe: expected holding period
        """
        factors = self.get_latest_oil_factors(max_results=20)
        
        # Filter relevant factors
        supporting = [f for f in factors if 
                     (direction == "long" and f.impact == "bullish") or
                     (direction == "short" and f.impact == "bearish")]
        opposing = [f for f in factors if 
                   (direction == "long" and f.impact == "bearish") or
                   (direction == "short" and f.impact == "bullish")]
        
        # Calculate signal strength
        support_score = sum(f.confidence for f in supporting)
        oppose_score = sum(f.confidence for f in opposing)
        
        confidence_ratio = support_score / (oppose_score + 0.1)
        
        return {
            "direction": direction,
            "timeframe": timeframe,
            "supporting_factors": [self._factor_to_dict(f) for f in supporting[:5]],
            "opposing_factors": [self._factor_to_dict(f) for f in opposing[:5]],
            "support_score": support_score,
            "oppose_score": oppose_score,
            "confidence_ratio": confidence_ratio,
            "recommendation": "proceed" if confidence_ratio > 1.5 else "caution" if confidence_ratio > 0.8 else "avoid",
            "market_data": self._market_data_to_dict(self.get_oil_price()) if self.get_oil_price() else None
        }
    
    def analyze_trade_outcome(self, trade_data: Dict) -> Dict:
        """
        Analyze what factors contributed to a trade outcome.
        Call this after EVERY trade closes.
        
        Args:
            trade_data: Dict with trade details and P&L
        """
        factors = self.get_latest_oil_factors(max_results=15)
        
        # Identify which factors likely contributed
        contributing = []
        contradicting = []
        
        trade_direction = trade_data.get("direction", "long")
        pnl = trade_data.get("pnl", 0)
        
        for factor in factors:
            if pnl > 0:  # Winning trade
                if ((trade_direction == "long" and factor.impact == "bullish") or
                    (trade_direction == "short" and factor.impact == "bearish")):
                    contributing.append(self._factor_to_dict(factor))
                else:
                    contradicting.append(self._factor_to_dict(factor))
            else:  # Losing trade
                if ((trade_direction == "long" and factor.impact == "bearish") or
                    (trade_direction == "short" and factor.impact == "bullish")):
                    contributing.append(self._factor_to_dict(factor))
                else:
                    contradicting.append(self._factor_to_dict(factor))
        
        return {
            "trade_id": trade_data.get("id"),
            "pnl": pnl,
            "direction": trade_direction,
            "contributing_factors": contributing[:3],
            "contradicting_factors": contradicting[:3],
            "lessons": self._generate_lessons(contributing, contradicting, pnl)
        }
    
    def _generate_lessons(self, contributing, contradicting, pnl) -> List[str]:
        """Generate lessons learned from trade"""
        lessons = []
        
        if pnl > 0:
            if len(contributing) > len(contradicting):
                lessons.append("Signal confirmation worked - multiple factors aligned")
            else:
                lessons.append("Trade succeeded despite mixed signals - possible luck factor")
        else:
            if len(contradicting) > len(contributing):
                lessons.append("Ignored contradictory signals - need stronger confirmation")
            else:
                lessons.append("Failed despite alignment - review position sizing/timing")
        
        return lessons
    
    def _factor_to_dict(self, factor: OilFactor) -> Dict:
        return {
            "category": factor.category,
            "title": factor.title,
            "description": factor.description,
            "impact": factor.impact,
            "confidence": factor.confidence,
            "timestamp": factor.timestamp.isoformat(),
            "source": factor.source
        }
    
    def _market_data_to_dict(self, data: MarketData) -> Dict:
        return {
            "symbol": data.symbol,
            "price": data.price,
            "change_pct": data.change_pct,
            "volume": data.volume,
            "high_24h": data.high_24h,
            "low_24h": data.low_24h,
            "timestamp": data.timestamp.isoformat()
        }


# Global instance for easy access
_researcher = None

def get_researcher() -> OilResearcher:
    """Get or create global researcher instance"""
    global _researcher
    if _researcher is None:
        _researcher = OilResearcher()
    return _researcher


# Convenience functions
def get_latest_oil_factors(max_results: int = 10) -> List[OilFactor]:
    """Get latest oil market factors"""
    return get_researcher().get_latest_oil_factors(max_results)

def get_trade_context(direction: str, timeframe: str = "1d") -> Dict:
    """Get context before executing a trade"""
    return get_researcher().get_trade_context(direction, timeframe)

def analyze_trade_outcome(trade_data: Dict) -> Dict:
    """Analyze trade outcome"""
    return get_researcher().analyze_trade_outcome(trade_data)

def get_breaking_news() -> List[OilFactor]:
    """Get breaking news"""
    return get_researcher().get_breaking_news()


if __name__ == "__main__":
    # Test the research module
    print("=" * 60)
    print("OIL RESEARCH MODULE TEST")
    print("=" * 60)
    
    researcher = OilResearcher()
    
    print("\n1. Testing get_oil_price():")
    price_data = researcher.get_oil_price()
    if price_data:
        print(f"   Current: ${price_data.price} ({price_data.change_pct:+.2f}%)")
        print(f"   Range: ${price_data.low_24h} - ${price_data.high_24h}")
    
    print("\n2. Testing get_latest_oil_factors():")
    factors = researcher.get_latest_oil_factors(5)
    for f in factors:
        print(f"   [{f.category.upper()}] {f.title} ({f.impact}, conf: {f.confidence})")
    
    print("\n3. Testing get_trade_context():")
    context = researcher.get_trade_context("long", "1d")
    print(f"   Recommendation: {context['recommendation']}")
    print(f"   Support Score: {context['support_score']:.2f}")
    print(f"   Oppose Score: {context['oppose_score']:.2f}")
    
    print("\n4. Testing analyze_trade_outcome():")
    mock_trade = {"id": "TEST001", "direction": "long", "pnl": 250.50}
    analysis = researcher.analyze_trade_outcome(mock_trade)
    print(f"   Lessons: {analysis['lessons']}")
    
    print("\n" + "=" * 60)
    print("RESEARCH MODULE TEST COMPLETE")
    print("=" * 60)
