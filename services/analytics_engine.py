"""
StockSense Portfolio Analytics Engine (UC02, UC03, UC08)
Adheres to CS3CO40 Software Engineering Specifications.
Performs weighted average buy price calculations, portfolio valuation,
P&L analysis, sector allocation breakdown, and CSV reporting.
"""

from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
import pandas as pd
from database.db_manager import (
    get_holdings,
    get_holding_by_ticker,
    get_holding_by_id,
    insert_holding,
    update_holding,
    delete_holding,
    upsert_valuation_cache
)
from services.market_provider import fetch_quote, get_quotes_batch


def calculate_weighted_average_price(
    existing_qty: float,
    existing_price: float,
    added_qty: float,
    added_price: float
) -> float:
    """
    Compute weighted average buy price according to the formula:
    P_avg = ((Q_existing * P_existing) + (Q_added * P_added)) / (Q_existing + Q_added)
    """
    total_qty = existing_qty + added_qty
    if total_qty <= 0:
        return 0.0
    total_cost = (existing_qty * existing_price) + (added_qty * added_price)
    return round(total_cost / total_qty, 2)


def validate_holding_inputs(ticker: str, quantity: float, buy_price: float) -> Tuple[bool, str]:
    """Validate holding inputs before committing to SQLite."""
    clean_ticker = (ticker or "").strip().upper()
    if not clean_ticker or len(clean_ticker) < 1:
        return False, "Ticker symbol cannot be empty."
    try:
        q = float(quantity)
        p = float(buy_price)
    except (ValueError, TypeError):
        return False, "Quantity and Buy Price must be numeric values."

    if q <= 0:
        return False, "Quantity must be strictly greater than 0."
    if p <= 0:
        return False, "Buy Price must be strictly greater than ₹0.00."
    return True, "Valid"


def add_or_update_holding_service(
    user_id: int,
    ticker: str,
    quantity: float,
    buy_price: float,
    purchase_date: Optional[str] = None
) -> Tuple[bool, str, Optional[int]]:
    """
    Add a stock purchase for a user.
    If the ticker is already in user's holdings, computes the weighted average
    buy price and increments total quantity. Otherwise creates a new holding.
    """
    valid, msg = validate_holding_inputs(ticker, quantity, buy_price)
    if not valid:
        return False, msg, None

    clean_ticker = ticker.strip().upper()
    qty = float(quantity)
    price = float(buy_price)
    date_str = purchase_date or datetime.now().strftime("%Y-%m-%d")

    existing = get_holding_by_ticker(user_id, clean_ticker)
    if existing:
        # Compute weighted average
        new_qty = existing["quantity"] + qty
        new_avg_price = calculate_weighted_average_price(
            existing_qty=existing["quantity"],
            existing_price=existing["buy_price"],
            added_qty=qty,
            added_price=price
        )
        success = update_holding(
            holding_id=existing["holding_id"],
            user_id=user_id,
            buy_price=new_avg_price,
            quantity=new_qty,
            purchase_date=date_str
        )
        if success:
            return True, (
                f"Updated existing holding for {clean_ticker}: New Total Quantity = {new_qty:.2f}, "
                f"Weighted Avg Price = ₹{new_avg_price:.2f}"
            ), existing["holding_id"]
        return False, "Failed to update existing holding.", None
    else:
        new_id = insert_holding(
            user_id=user_id,
            ticker=clean_ticker,
            buy_price=price,
            quantity=qty,
            purchase_date=date_str
        )
        return True, f"Successfully added {qty:.2f} shares of {clean_ticker} at ₹{price:.2f}.", new_id


def edit_holding_service(
    holding_id: int,
    user_id: int,
    quantity: float,
    buy_price: float,
    purchase_date: str
) -> Tuple[bool, str]:
    """Edit an existing holding record."""
    try:
        q = float(quantity)
        p = float(buy_price)
    except (ValueError, TypeError):
        return False, "Quantity and Buy Price must be valid numbers."

    if q <= 0:
        return False, "Quantity must be greater than zero."
    if p <= 0:
        return False, "Buy price must be greater than zero."

    success = update_holding(
        holding_id=holding_id,
        user_id=user_id,
        buy_price=p,
        quantity=q,
        purchase_date=purchase_date
    )
    if success:
        return True, "Holding updated successfully."
    return False, "Holding record not found or permission denied."


def delete_holding_service(holding_id: int, user_id: int) -> Tuple[bool, str]:
    """Delete a holding record scoped strictly by user_id."""
    success = delete_holding(holding_id, user_id)
    if success:
        return True, "Holding deleted successfully."
    return False, "Unable to delete holding (record not found or access denied)."


def calculate_portfolio_metrics(user_id: int, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Perform complete portfolio valuation, P&L aggregation, and sector allocation.
    Updates D6 valuation_cache for fast subsequent retrieval.
    """
    holdings = get_holdings(user_id)
    if not holdings:
        empty_res = {
            "has_holdings": False,
            "holdings_count": 0,
            "total_invested": 0.0,
            "current_value": 0.0,
            "unrealized_pnl": 0.0,
            "pnl_percentage": 0.0,
            "top_performer": None,
            "worst_performer": None,
            "holdings_details": [],
            "sector_allocation": {},
            "df": pd.DataFrame()
        }
        upsert_valuation_cache(user_id, 0.0, 0.0, 0.0)
        return empty_res

    tickers = [h["ticker"] for h in holdings]
    quotes = get_quotes_batch(tickers)

    total_invested = 0.0
    total_current_value = 0.0
    holdings_details = []
    sector_totals: Dict[str, float] = {}

    for h in holdings:
        ticker = h["ticker"]
        qty = float(h["quantity"])
        buy_price = float(h["buy_price"])
        quote = quotes.get(ticker, fetch_quote(ticker))

        current_price = float(quote.get("current_price", buy_price))
        invested = qty * buy_price
        curr_val = qty * current_price
        pnl = curr_val - invested
        ret_pct = (pnl / invested * 100.0) if invested > 0 else 0.0
        sector = quote.get("sector") or "General"

        total_invested += invested
        total_current_value += curr_val

        sector_totals[sector] = sector_totals.get(sector, 0.0) + curr_val

        holdings_details.append({
            "holding_id": h["holding_id"],
            "ticker": ticker,
            "company_name": quote.get("company_name", ticker),
            "sector": sector,
            "quantity": qty,
            "buy_price": buy_price,
            "current_price": current_price,
            "invested_value": round(invested, 2),
            "current_value": round(curr_val, 2),
            "unrealized_pnl": round(pnl, 2),
            "return_pct": round(ret_pct, 2),
            "purchase_date": h["purchase_date"],
            "pe_ratio": quote.get("pe_ratio"),
            "high_52w": quote.get("high_52w"),
            "low_52w": quote.get("low_52w"),
        })

    total_unrealized_pnl = total_current_value - total_invested
    total_pnl_pct = (total_unrealized_pnl / total_invested * 100.0) if total_invested > 0 else 0.0

    # Sort holdings to find top and worst performers
    sorted_by_ret = sorted(holdings_details, key=lambda x: x["return_pct"], reverse=True)
    top_performer = sorted_by_ret[0] if sorted_by_ret else None
    worst_performer = sorted_by_ret[-1] if sorted_by_ret else None

    # Compute sector allocation percentages
    sector_allocation = {}
    if total_current_value > 0:
        for sec, val in sector_totals.items():
            sector_allocation[sec] = {
                "value": round(val, 2),
                "weight_pct": round((val / total_current_value) * 100.0, 2)
            }

    # Save to D6 valuation_cache
    upsert_valuation_cache(
        user_id=user_id,
        total_invested=round(total_invested, 2),
        current_value=round(total_current_value, 2),
        unrealized_pnl=round(total_unrealized_pnl, 2)
    )

    df = pd.DataFrame(holdings_details)

    return {
        "has_holdings": True,
        "holdings_count": len(holdings),
        "total_invested": round(total_invested, 2),
        "current_value": round(total_current_value, 2),
        "unrealized_pnl": round(total_unrealized_pnl, 2),
        "pnl_percentage": round(total_pnl_pct, 2),
        "top_performer": top_performer,
        "worst_performer": worst_performer,
        "holdings_details": holdings_details,
        "sector_allocation": sector_allocation,
        "df": df
    }


def generate_portfolio_csv(portfolio_data: Dict[str, Any]) -> str:
    """
    Format user's active holdings and valuation into CSV string (UC08).
    """
    if not portfolio_data.get("has_holdings") or portfolio_data.get("df").empty:
        return "Ticker,Company Name,Sector,Quantity,Buy Price (INR),Current Price (INR),Invested (INR),Current Value (INR),Unrealized P&L (INR),Return (%)\n"

    df = portfolio_data["df"].copy()
    export_df = pd.DataFrame({
        "Ticker": df["ticker"],
        "Company Name": df["company_name"],
        "Sector": df["sector"],
        "Quantity": df["quantity"],
        "Avg Buy Price (INR)": df["buy_price"],
        "Current Price (INR)": df["current_price"],
        "Total Invested (INR)": df["invested_value"],
        "Current Value (INR)": df["current_value"],
        "Unrealized P&L (INR)": df["unrealized_pnl"],
        "Return (%)": df["return_pct"],
        "Purchase Date": df["purchase_date"]
    })
    return export_df.to_csv(index=False)
