"""
StockSense Trading Journal Service
Provides trade logging, risk/reward calculations, trade closeout processing,
performance analytics (Win Rate, Profit Factor, Strategy breakdown), and CSV export.
"""

from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime
import pandas as pd
from database.db_manager import (
    insert_trade,
    get_trades,
    get_trade_by_id,
    update_trade,
    close_trade,
    delete_trade
)


def validate_trade_inputs(ticker: str, entry_price: float, quantity: float) -> Tuple[bool, str]:
    """Validate core trade inputs."""
    clean_ticker = (ticker or "").strip().upper()
    if not clean_ticker:
        return False, "Ticker symbol cannot be empty."
    try:
        p = float(entry_price)
        q = float(quantity)
    except (ValueError, TypeError):
        return False, "Entry Price and Quantity must be valid numbers."
    if p <= 0:
        return False, "Entry price must be greater than ₹0.00."
    if q <= 0:
        return False, "Quantity must be greater than 0."
    return True, "Valid"


def calculate_trade_pnl(trade_type: str, entry_price: float, exit_price: float, quantity: float) -> Tuple[float, str]:
    """
    Calculate realized P&L and status.
    For BUY: PnL = (exit_price - entry_price) * quantity
    For SELL/SHORT: PnL = (entry_price - exit_price) * quantity
    """
    trade_type = (trade_type or "BUY").upper()
    if trade_type == "BUY":
        pnl = (float(exit_price) - float(entry_price)) * float(quantity)
    else:  # SELL / SHORT
        pnl = (float(entry_price) - float(exit_price)) * float(quantity)

    pnl = round(pnl, 2)
    if pnl > 0:
        status = "CLOSED_WIN"
    elif pnl < 0:
        status = "CLOSED_LOSS"
    else:
        status = "CLOSED_EVEN"
    return pnl, status


def log_trade_service(
    user_id: int,
    ticker: str,
    trade_type: str,
    entry_date: str,
    entry_price: float,
    quantity: float,
    stop_loss: Optional[float] = None,
    target_price: Optional[float] = None,
    exit_date: Optional[str] = None,
    exit_price: Optional[float] = None,
    strategy: Optional[str] = None,
    notes: Optional[str] = None
) -> Tuple[bool, str, Optional[int]]:
    """Log a new trade entry with automatic P&L calculation if already exited."""
    valid, msg = validate_trade_inputs(ticker, entry_price, quantity)
    if not valid:
        return False, msg, None

    realized_pnl = 0.0
    status = "OPEN"

    if exit_price is not None and float(exit_price) > 0:
        realized_pnl, status = calculate_trade_pnl(trade_type, entry_price, exit_price, quantity)
        if not exit_date:
            exit_date = datetime.now().strftime("%Y-%m-%d")

    trade_id = insert_trade(
        user_id=user_id,
        ticker=ticker.strip().upper(),
        trade_type=trade_type.strip().upper(),
        entry_date=entry_date,
        entry_price=entry_price,
        quantity=quantity,
        stop_loss=stop_loss,
        target_price=target_price,
        exit_date=exit_date,
        exit_price=exit_price,
        status=status,
        realized_pnl=realized_pnl,
        strategy=strategy,
        notes=notes
    )
    return True, f"Trade for {ticker.strip().upper()} logged successfully!", trade_id


def close_trade_service(
    trade_id: int,
    user_id: int,
    exit_date: str,
    exit_price: float
) -> Tuple[bool, str]:
    """Close an open trade and calculate final realized P&L."""
    trade = get_trade_by_id(trade_id, user_id)
    if not trade:
        return False, "Trade not found or access denied."

    try:
        p_exit = float(exit_price)
    except (ValueError, TypeError):
        return False, "Exit price must be a valid number."

    if p_exit <= 0:
        return False, "Exit price must be greater than zero."

    realized_pnl, status = calculate_trade_pnl(
        trade_type=trade["trade_type"],
        entry_price=trade["entry_price"],
        exit_price=p_exit,
        quantity=trade["quantity"]
    )

    success = close_trade(
        trade_id=trade_id,
        user_id=user_id,
        exit_date=exit_date,
        exit_price=p_exit,
        realized_pnl=realized_pnl,
        status=status
    )
    if success:
        pnl_str = f"+₹{realized_pnl:,.2f}" if realized_pnl >= 0 else f"-₹{abs(realized_pnl):,.2f}"
        return True, f"Trade closed with realized P&L of {pnl_str} ({status})."
    return False, "Failed to close trade."


def delete_trade_service(trade_id: int, user_id: int) -> Tuple[bool, str]:
    """Delete a trade entry scoped by user_id."""
    success = delete_trade(trade_id, user_id)
    if success:
        return True, "Trade record deleted successfully."
    return False, "Trade not found or access denied."


def calculate_journal_metrics(user_id: int, status_filter: Optional[str] = None) -> Dict[str, Any]:
    """
    Compute aggregate trading statistics:
    - Total Trades, Open Trades, Closed Trades
    - Win Count, Loss Count, Even Count
    - Win Rate %
    - Total Realized P&L
    - Average Win, Average Loss, Profit Factor
    - Strategy Breakdown
    """
    all_trades = get_trades(user_id, status_filter=None)
    filtered_trades = get_trades(user_id, status_filter=status_filter)

    if not all_trades:
        return {
            "has_trades": False,
            "total_trades": 0,
            "open_trades": 0,
            "closed_trades": 0,
            "win_trades": 0,
            "loss_trades": 0,
            "even_trades": 0,
            "win_rate": 0.0,
            "total_realized_pnl": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "profit_factor": 0.0,
            "trades_list": [],
            "df": pd.DataFrame(),
            "strategy_breakdown": pd.DataFrame()
        }

    total_trades = len(all_trades)
    open_trades = sum(1 for t in all_trades if t["status"] == "OPEN")
    closed_trades = [t for t in all_trades if t["status"] in ("CLOSED_WIN", "CLOSED_LOSS", "CLOSED_EVEN")]

    win_trades = [t for t in closed_trades if t["status"] == "CLOSED_WIN"]
    loss_trades = [t for t in closed_trades if t["status"] == "CLOSED_LOSS"]
    even_trades = [t for t in closed_trades if t["status"] == "CLOSED_EVEN"]

    total_realized_pnl = sum(t["realized_pnl"] for t in closed_trades)
    win_rate = (len(win_trades) / len(closed_trades) * 100.0) if closed_trades else 0.0

    total_win_val = sum(t["realized_pnl"] for t in win_trades)
    total_loss_val = sum(abs(t["realized_pnl"]) for t in loss_trades)

    avg_win = (total_win_val / len(win_trades)) if win_trades else 0.0
    avg_loss = (total_loss_val / len(loss_trades)) if loss_trades else 0.0
    profit_factor = (total_win_val / total_loss_val) if total_loss_val > 0 else (99.0 if total_win_val > 0 else 0.0)

    # Strategy breakdown
    df = pd.DataFrame(filtered_trades)
    strategy_df = pd.DataFrame()
    if not df.empty and "strategy" in df.columns:
        closed_df = df[df["status"].isin(["CLOSED_WIN", "CLOSED_LOSS", "CLOSED_EVEN"])]
        if not closed_df.empty:
            strategy_df = closed_df.groupby("strategy").agg(
                Trades=("trade_id", "count"),
                Total_PnL=("realized_pnl", "sum"),
                Wins=("status", lambda s: (s == "CLOSED_WIN").sum())
            ).reset_index()
            strategy_df["Win_Rate_%"] = (strategy_df["Wins"] / strategy_df["Trades"] * 100.0).round(1)

    return {
        "has_trades": True,
        "total_trades": total_trades,
        "open_trades": open_trades,
        "closed_trades": len(closed_trades),
        "win_trades": len(win_trades),
        "loss_trades": len(loss_trades),
        "even_trades": len(even_trades),
        "win_rate": round(win_rate, 1),
        "total_realized_pnl": round(total_realized_pnl, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 2),
        "trades_list": filtered_trades,
        "df": df,
        "strategy_breakdown": strategy_df
    }


def generate_journal_csv(trades: List[Dict[str, Any]]) -> str:
    """Format trading journal entries into a clean CSV string."""
    if not trades:
        return "Trade ID,Ticker,Type,Entry Date,Entry Price,Quantity,Stop Loss,Target,Exit Date,Exit Price,Status,Realized PnL,Strategy,Notes\n"

    df = pd.DataFrame(trades)
    export_df = pd.DataFrame({
        "Trade ID": df.get("trade_id", ""),
        "Ticker": df.get("ticker", ""),
        "Trade Type": df.get("trade_type", ""),
        "Entry Date": df.get("entry_date", ""),
        "Entry Price (INR)": df.get("entry_price", ""),
        "Quantity": df.get("quantity", ""),
        "Stop Loss (INR)": df.get("stop_loss", ""),
        "Target Price (INR)": df.get("target_price", ""),
        "Exit Date": df.get("exit_date", ""),
        "Exit Price (INR)": df.get("exit_price", ""),
        "Status": df.get("status", ""),
        "Realized PnL (INR)": df.get("realized_pnl", ""),
        "Strategy": df.get("strategy", ""),
        "Notes": df.get("notes", "")
    })
    return export_df.to_csv(index=False)
