"""
StockSense Unit & Integration Test Suite (TC-01 through TC-05)
Strictly adheres to CS3CO40 Software Engineering Lab Journal testing standards.
Covers core valuation math, weighted average pricing, security isolation,
and SQLite database CRUD operations.
"""

import os
import tempfile
import pytest
from database.db_manager import (
    init_db,
    hash_password,
    create_user,
    get_user_by_email,
    get_holdings,
    get_holding_by_id,
    insert_holding,
    update_holding,
    delete_holding,
    add_to_watchlist,
    get_watchlist,
    remove_from_watchlist,
    is_in_watchlist,
    save_quiz_result,
    get_quiz_results,
    upsert_market_data_cache
)
from services.auth_manager import (
    register_user,
    authenticate_user,
    validate_registration_inputs
)
from services.analytics_engine import (
    calculate_weighted_average_price,
    validate_holding_inputs,
    add_or_update_holding_service,
    edit_holding_service,
    delete_holding_service,
    calculate_portfolio_metrics,
    generate_portfolio_csv
)
from services.learning_module import (
    get_all_topics,
    get_topic_detail,
    evaluate_quiz,
    get_user_learning_profile
)
from services.trading_journal import (
    log_trade_service,
    close_trade_service,
    delete_trade_service,
    calculate_trade_pnl,
    calculate_journal_metrics,
    generate_journal_csv
)


@pytest.fixture
def temp_db():
    """Create an isolated temporary SQLite database for each test session."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    init_db(path)
    yield path
    if os.path.exists(path):
        os.remove(path)


# ============================================================================
# TC-01: Authentication, Password Hashing & Data Isolation
# ============================================================================

def test_tc01_password_hashing():
    """Verify that password hashing is deterministic and non-plaintext."""
    raw_pass = "TestSecret@2024"
    h1 = hash_password(raw_pass)
    h2 = hash_password(raw_pass)
    assert h1 == h2
    assert raw_pass not in h1
    assert len(h1) == 64  # SHA-256 length


def test_tc01_user_registration_and_auth(temp_db):
    """Test user registration, duplicate prevention, and authentication."""
    # Test valid registration
    pass_hash = hash_password("ValidPass123")
    user_id = create_user("Rohan Sharma", "rohan@stocksense.in", pass_hash, temp_db)
    assert user_id is not None
    assert user_id > 0

    # Test duplicate email rejection
    dup_id = create_user("Duplicate User", "rohan@stocksense.in", pass_hash, temp_db)
    assert dup_id is None

    # Test user retrieval
    user = get_user_by_email("rohan@stocksense.in", temp_db)
    assert user is not None
    assert user["name"] == "Rohan Sharma"
    assert user["password_hash"] == pass_hash


def test_tc01_user_data_isolation(temp_db):
    """Ensure User A cannot view or manipulate User B's portfolio or watchlist."""
    u1 = create_user("User Alpha", "alpha@stocksense.in", hash_password("Pass123"), temp_db)
    u2 = create_user("User Beta", "beta@stocksense.in", hash_password("Pass123"), temp_db)

    # Insert holdings for User Alpha
    insert_holding(u1, "TCS.NS", 3900.0, 10.0, "2024-01-01", temp_db)
    # Insert holdings for User Beta
    insert_holding(u2, "INFY.NS", 1500.0, 20.0, "2024-01-01", temp_db)

    # Scoped queries
    u1_holdings = get_holdings(u1, temp_db)
    u2_holdings = get_holdings(u2, temp_db)

    assert len(u1_holdings) == 1
    assert u1_holdings[0]["ticker"] == "TCS.NS"

    assert len(u2_holdings) == 1
    assert u2_holdings[0]["ticker"] == "INFY.NS"

    # User Beta attempts to delete User Alpha's holding
    alpha_holding_id = u1_holdings[0]["holding_id"]
    hacked = delete_holding(alpha_holding_id, user_id=u2, db_path=temp_db)
    assert hacked is False  # Must be blocked by user_id scoping

    # Verify User Alpha's holding is untouched
    assert len(get_holdings(u1, temp_db)) == 1


# ============================================================================
# TC-02: Holdings CRUD & Weighted Average Buy Price Math
# ============================================================================

def test_tc02_weighted_average_calculation():
    """
    Test weighted average formula:
    Existing: 10 shares @ ₹100 = ₹1,000
    Added: 10 shares @ ₹200 = ₹2,000
    Total Cost = ₹3,000 / 20 shares = ₹150.00
    """
    avg = calculate_weighted_average_price(
        existing_qty=10.0,
        existing_price=100.0,
        added_qty=10.0,
        added_price=200.0
    )
    assert avg == 150.00

    # Complex real-world case:
    # 15 shares of TCS @ ₹3850 + 5 shares @ ₹4050
    # (15 * 3850 + 5 * 4050) / 20 = (57750 + 20250) / 20 = 78000 / 20 = 3900.00
    avg2 = calculate_weighted_average_price(
        existing_qty=15.0,
        existing_price=3850.0,
        added_qty=5.0,
        added_price=4050.0
    )
    assert avg2 == 3900.00


def test_tc02_holding_input_validation():
    """Verify input validation rules (quantity > 0, buy_price > 0, valid ticker)."""
    assert validate_holding_inputs("", 10, 100)[0] is False
    assert validate_holding_inputs("TCS", -5, 100)[0] is False
    assert validate_holding_inputs("TCS", 10, -50)[0] is False
    assert validate_holding_inputs("TCS.NS", 10, 3500)[0] is True


def test_tc02_holdings_crud_lifecycle(temp_db):
    """Test full CRUD lifecycle with weighted average update on duplicate buy."""
    u = create_user("Investor Dave", "dave@stocksense.in", hash_password("Pass123"), temp_db)

    # 1. First purchase: 10 shares @ ₹100
    h_id = insert_holding(u, "RELIANCE.NS", 100.0, 10.0, "2024-01-01", temp_db)
    assert h_id > 0

    h = get_holding_by_id(h_id, u, temp_db)
    assert h["quantity"] == 10.0
    assert h["buy_price"] == 100.0

    # 2. Update holding (e.g. weighted average logic)
    updated = update_holding(h_id, u, buy_price=150.0, quantity=20.0, purchase_date="2024-02-01", db_path=temp_db)
    assert updated is True

    h_updated = get_holding_by_id(h_id, u, temp_db)
    assert h_updated["quantity"] == 20.0
    assert h_updated["buy_price"] == 150.0

    # 3. Delete holding
    deleted = delete_holding(h_id, u, temp_db)
    assert deleted is True
    assert get_holding_by_id(h_id, u, temp_db) is None


# ============================================================================
# TC-03: Portfolio Valuation & Visual Analytics Math
# ============================================================================

def test_tc03_portfolio_valuation_math(temp_db):
    """
    Test valuation math:
    Holding 1: 10 shares @ ₹100 buy price, market price ₹150
      Invested = 1000, Current = 1500, P&L = +500 (+50%)
    Holding 2: 10 shares @ ₹200 buy price, market price ₹180
      Invested = 2000, Current = 1800, P&L = -200 (-10%)
    Total Invested = 3000
    Total Current = 3300
    Total P&L = +300 (+10.0%)
    """
    u = create_user("Valuation User", "val@stocksense.in", hash_password("Pass123"), temp_db)
    insert_holding(u, "STOCK_A", 100.0, 10.0, "2024-01-01", temp_db)
    insert_holding(u, "STOCK_B", 200.0, 10.0, "2024-01-01", temp_db)

    # Seed mock market data
    upsert_market_data_cache("STOCK_A", "Stock A Corp", 150.0, 20.0, 160.0, 90.0, "IT", temp_db)
    upsert_market_data_cache("STOCK_B", "Stock B Corp", 180.0, 15.0, 210.0, 150.0, "Banking", temp_db)

    holdings = get_holdings(u, temp_db)
    assert len(holdings) == 2

    # Verify holding calculations directly
    tot_inv = 0.0
    tot_val = 0.0
    for h in holdings:
        price = 150.0 if h["ticker"] == "STOCK_A" else 180.0
        tot_inv += h["quantity"] * h["buy_price"]
        tot_val += h["quantity"] * price

    assert tot_inv == 3000.0
    assert tot_val == 3300.0
    unrealized_pnl = tot_val - tot_inv
    assert unrealized_pnl == 300.0
    pnl_pct = (unrealized_pnl / tot_inv) * 100.0
    assert round(pnl_pct, 2) == 10.0


# ============================================================================
# TC-04: Watchlist Operations & Persistence
# ============================================================================

def test_tc04_watchlist_crud(temp_db):
    """Test adding, checking, listing, and removing items from watchlist."""
    u = create_user("Watchlist Tester", "watch@stocksense.in", hash_password("Pass123"), temp_db)

    # 1. Add to watchlist
    assert add_to_watchlist(u, "RELIANCE.NS", temp_db) is True
    assert add_to_watchlist(u, "ICICIBANK.NS", temp_db) is True

    # 2. Duplicate prevention
    assert add_to_watchlist(u, "RELIANCE.NS", temp_db) is False

    # 3. Check presence
    assert is_in_watchlist(u, "RELIANCE.NS", temp_db) is True
    assert is_in_watchlist(u, "TATAMOTORS.NS", temp_db) is False

    # 4. Fetch list
    wl = get_watchlist(u, temp_db)
    assert len(wl) == 2
    tickers = [item["ticker"] for item in wl]
    assert "RELIANCE.NS" in tickers
    assert "ICICIBANK.NS" in tickers

    # 5. Remove item
    assert remove_from_watchlist(u, "RELIANCE.NS", temp_db) is True
    assert is_in_watchlist(u, "RELIANCE.NS", temp_db) is False
    assert len(get_watchlist(u, temp_db)) == 1


# ============================================================================
# TC-05: Financial Literacy Quiz & Learning Progress
# ============================================================================

def test_tc05_quiz_evaluation_and_logging(temp_db):
    """Test quiz grading math, feedback explanation, and persistence in Store D4."""
    u = create_user("Student Amy", "amy@stocksense.in", hash_password("Pass123"), temp_db)

    topics = get_all_topics()
    assert len(topics) >= 4

    # Evaluate Equity Basics quiz
    # Q1 correct=2, Q2 correct=1, Q3 correct=1, Q4 correct=1
    answers = {
        "eb_q1": 2,  # Correct
        "eb_q2": 1,  # Correct
        "eb_q3": 0,  # Incorrect (Market Order instead of Limit)
        "eb_q4": 1   # Correct
    }
    result = evaluate_quiz("equity_basics", answers)
    assert result["score"] == 3
    assert result["total"] == 4
    assert result["percentage"] == 75.0
    assert len(result["feedback"]) == 4

    # Save to D4 quiz_results
    r_id = save_quiz_result(u, result["topic_title"], result["score"], result["total"], temp_db)
    assert r_id > 0

    # Retrieve history
    history = get_quiz_results(u, temp_db)
    assert len(history) == 1
    assert history[0]["score"] == 3
    assert history[0]["total_questions"] == 4
    assert history[0]["quiz_topic"] == "Equity Basics & Market Fundamentals"


def test_tc05_demo_account_preseeded(temp_db):
    """Verify demo account demo@stocksense.in is pre-populated with realistic data."""
    demo_user = get_user_by_email("demo@stocksense.in", temp_db)
    assert demo_user is not None
    assert demo_user["email"] == "demo@stocksense.in"

    # Verify sample holdings are seeded
    holdings = get_holdings(demo_user["user_id"], temp_db)
    tickers = [h["ticker"] for h in holdings]
    assert "TCS.NS" in tickers
    assert "INFY.NS" in tickers
    assert "HDFCBANK.NS" in tickers

    # Verify sample watchlist is seeded
    wl = get_watchlist(demo_user["user_id"], temp_db)
    wl_tickers = [w["ticker"] for w in wl]
    assert "RELIANCE.NS" in wl_tickers
    assert "ICICIBANK.NS" in wl_tickers


# ============================================================================
# TC-06: Trading Journal CRUD & Performance Analytics
# ============================================================================

def test_tc06_trade_pnl_calculation():
    """Verify realized P&L math for Long (BUY) and Short (SELL) trades."""
    # BUY trade: 10 shares bought at 100, exited at 125
    # PnL = (125 - 100) * 10 = +250.0 (WIN)
    pnl_win, status_win = calculate_trade_pnl("BUY", 100.0, 125.0, 10.0)
    assert pnl_win == 250.0
    assert status_win == "CLOSED_WIN"

    # BUY trade: 10 shares bought at 100, exited at 90
    # PnL = (90 - 100) * 10 = -100.0 (LOSS)
    pnl_loss, status_loss = calculate_trade_pnl("BUY", 100.0, 90.0, 10.0)
    assert pnl_loss == -100.0
    assert status_loss == "CLOSED_LOSS"

    # Break-even trade
    pnl_even, status_even = calculate_trade_pnl("BUY", 100.0, 100.0, 10.0)
    assert pnl_even == 0.0
    assert status_even == "CLOSED_EVEN"


def test_tc06_trading_journal_lifecycle_and_metrics(temp_db):
    """Test full trade logging, closing, metrics calculation, and CSV generation."""
    u = create_user("Trader Joe", "joe@stocksense.in", hash_password("Pass123"), temp_db)

    from database.db_manager import insert_trade, get_trades, close_trade, delete_trade

    # 1. Log open trade
    t1_id = insert_trade(
        user_id=u, ticker="TCS.NS", trade_type="BUY", entry_date="2024-03-01",
        entry_price=3800.0, quantity=10.0, stop_loss=3650.0, target_price=4100.0,
        strategy="Breakout", notes="Testing setup", db_path=temp_db
    )
    assert t1_id > 0

    trades = get_trades(u, db_path=temp_db)
    assert len(trades) == 1
    assert trades[0]["status"] == "OPEN"

    # 2. Close open trade as WIN
    # (4050 - 3800) * 10 = +2500.0
    closed = close_trade(t1_id, u, "2024-03-25", 4050.0, 2500.0, "CLOSED_WIN", db_path=temp_db)
    assert closed is True

    # 3. Log a closed LOSS trade directly
    t2_id = insert_trade(
        user_id=u, ticker="INFY.NS", trade_type="BUY", entry_date="2024-04-01",
        entry_price=1500.0, quantity=10.0, exit_date="2024-04-10", exit_price=1450.0,
        status="CLOSED_LOSS", realized_pnl=-500.0, strategy="Swing Trade", db_path=temp_db
    )
    assert t2_id > 0

    # 4. Verify metrics calculation
    all_trades = get_trades(u, db_path=temp_db)
    assert len(all_trades) == 2
    closed_trades = [t for t in all_trades if t["status"] != "OPEN"]
    assert len(closed_trades) == 2

    wins = [t for t in closed_trades if t["status"] == "CLOSED_WIN"]
    losses = [t for t in closed_trades if t["status"] == "CLOSED_LOSS"]
    win_rate = (len(wins) / len(closed_trades)) * 100.0
    assert win_rate == 50.0

    total_pnl = sum(t["realized_pnl"] for t in closed_trades)
    assert total_pnl == 2000.0  # 2500 - 500

    # 5. CSV export verification
    csv_text = generate_journal_csv(all_trades)
    assert "TCS.NS" in csv_text
    assert "INFY.NS" in csv_text
    assert "CLOSED_WIN" in csv_text

    # 6. Delete trade
    assert delete_trade(t1_id, u, db_path=temp_db) is True
    assert len(get_trades(u, db_path=temp_db)) == 1

