"""
StockSense Market Data Provider Service
Adheres to CS3CO40 Software Engineering Specifications.
Integrates live market quotes via yfinance with automatic offline fallback
to SQLite cache (D5) and local Price Master CSV (data/price_master.csv).
Ensures zero-crash resilience during offline testing, rate limits, or sandbox restrictions.
"""

import os
import csv
import socket
import logging
from typing import Dict, Any, List, Optional
from database.db_manager import (
    get_cached_quote,
    upsert_market_data_cache,
    get_all_cached_quotes
)

logger = logging.getLogger(__name__)

PRICE_MASTER_CSV = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "price_master.csv",
)

# In-memory session cache to support sub-second dashboard metrics
_MEMORY_CACHE: Dict[str, Dict[str, Any]] = {}
_NETWORK_PROBE_CACHE: Optional[bool] = None


def is_network_available(force_check: bool = False) -> bool:
    """Fast network probe with 0.5s timeout to avoid DNS hang when offline."""
    global _NETWORK_PROBE_CACHE
    if not force_check and _NETWORK_PROBE_CACHE is not None:
        return _NETWORK_PROBE_CACHE
    try:
        orig_timeout = socket.getdefaulttimeout()
        socket.setdefaulttimeout(0.5)
        socket.gethostbyname("finance.yahoo.com")
        socket.setdefaulttimeout(orig_timeout)
        _NETWORK_PROBE_CACHE = True
        return True
    except Exception:
        _NETWORK_PROBE_CACHE = False
        return False


def load_price_master() -> Dict[str, Dict[str, Any]]:
    """Load local Price Master CSV into a lookup dictionary."""
    data = {}
    if os.path.exists(PRICE_MASTER_CSV):
        try:
            with open(PRICE_MASTER_CSV, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    t = row["ticker"].strip().upper()
                    data[t] = {
                        "ticker": t,
                        "company_name": row.get("company_name", t).strip(),
                        "current_price": float(row.get("current_price", 100.0)),
                        "pe_ratio": float(row["pe_ratio"]) if row.get("pe_ratio") else None,
                        "high_52w": float(row["high_52w"]) if row.get("high_52w") else None,
                        "low_52w": float(row["low_52w"]) if row.get("low_52w") else None,
                        "sector": row.get("sector", "General").strip(),
                        "source": "Local Price Master (CSV)"
                    }
        except Exception as e:
            logger.warning("Failed to parse Price Master CSV: %s", e)
    return data


def get_available_universe() -> List[Dict[str, Any]]:
    """Return all known tickers from local master and database cache."""
    universe = {}
    # From CSV master
    csv_master = load_price_master()
    for t, q in csv_master.items():
        universe[t] = q

    # From DB cache
    try:
        db_quotes = get_all_cached_quotes()
        for q in db_quotes:
            t = q["ticker"].upper()
            if t not in universe:
                universe[t] = {
                    "ticker": t,
                    "company_name": q.get("company_name", t),
                    "current_price": float(q.get("current_price", 100.0)),
                    "pe_ratio": q.get("pe_ratio"),
                    "high_52w": q.get("high_52w"),
                    "low_52w": q.get("low_52w"),
                    "sector": q.get("sector", "General"),
                    "source": "SQLite Cache (D5)"
                }
    except Exception as e:
        logger.warning("Database cache access error: %s", e)

    return list(universe.values())


def fetch_quote(ticker: str, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Fetch a stock quote for a given ticker symbol.
    Attempt order:
    1. Memory cache (if not force_refresh)
    2. Live market feed via yfinance (with short timeout)
    3. SQLite market_data_cache (D5)
    4. Local data/price_master.csv
    5. Fallback synthetic baseline
    """
    ticker = (ticker or "").strip().upper()
    if not ticker:
        return _fallback_quote("UNKNOWN")

    if not force_refresh and ticker in _MEMORY_CACHE:
        return _MEMORY_CACHE[ticker]

    # Try live yfinance if network is reachable
    if is_network_available(force_check=force_refresh):
        try:
            import yfinance as yf
            yticker = yf.Ticker(ticker)
            info = yticker.info
            if info and ("currentPrice" in info or "regularMarketPrice" in info or "previousClose" in info):
                price = (
                    info.get("currentPrice")
                    or info.get("regularMarketPrice")
                    or info.get("previousClose")
                )
                if price and float(price) > 0:
                    quote = {
                        "ticker": ticker,
                        "company_name": info.get("longName") or info.get("shortName") or ticker,
                        "current_price": float(price),
                        "pe_ratio": float(info["trailingPE"]) if info.get("trailingPE") else None,
                        "high_52w": float(info["fiftyTwoWeekHigh"]) if info.get("fiftyTwoWeekHigh") else None,
                        "low_52w": float(info["fiftyTwoWeekLow"]) if info.get("fiftyTwoWeekLow") else None,
                        "sector": info.get("sector") or "General Equities",
                        "source": "Live Market Feed (yfinance)"
                    }
                    # Persist to SQLite cache D5
                    upsert_market_data_cache(
                        ticker=quote["ticker"],
                        company_name=quote["company_name"],
                        current_price=quote["current_price"],
                        pe_ratio=quote["pe_ratio"],
                        high_52w=quote["high_52w"],
                        low_52w=quote["low_52w"],
                        sector=quote["sector"]
                    )
                    _MEMORY_CACHE[ticker] = quote
                    return quote
        except Exception as e:
            logger.info("Live feed unavailable for %s (%s). Engaging fallback cascade.", ticker, e)

    # Fallback Step 1: SQLite Cache (D5)
    try:
        cached = get_cached_quote(ticker)
        if cached:
            quote = {
                "ticker": cached["ticker"],
                "company_name": cached["company_name"],
                "current_price": float(cached["current_price"]),
                "pe_ratio": cached["pe_ratio"],
                "high_52w": cached["high_52w"],
                "low_52w": cached["low_52w"],
                "sector": cached.get("sector") or "General Equities",
                "source": "SQLite Cache (D5)"
            }
            _MEMORY_CACHE[ticker] = quote
            return quote
    except Exception as e:
        logger.warning("Error reading SQLite market cache: %s", e)

    # Fallback Step 2: Price Master CSV
    price_master = load_price_master()
    if ticker in price_master:
        quote = price_master[ticker]
        _MEMORY_CACHE[ticker] = quote
        return quote

    # Fallback Step 3: Generic synthetic baseline
    quote = _fallback_quote(ticker)
    _MEMORY_CACHE[ticker] = quote
    return quote


def get_quotes_batch(tickers: List[str]) -> Dict[str, Dict[str, Any]]:
    """Batch fetch quotes for multiple tickers."""
    results = {}
    for t in set(tickers):
        results[t.upper()] = fetch_quote(t)
    return results


def _fallback_quote(ticker: str) -> Dict[str, Any]:
    """Provide a reliable synthetic quote when all external sources are unreachable."""
    clean_ticker = ticker.upper()
    return {
        "ticker": clean_ticker,
        "company_name": f"{clean_ticker} Corp",
        "current_price": 1000.00,
        "pe_ratio": 20.0,
        "high_52w": 1250.00,
        "low_52w": 850.00,
        "sector": "Diversified Equities",
        "source": "Offline Fallback Baseline"
    }
