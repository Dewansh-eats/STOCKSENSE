"""
StockSense Persistence Tier (Database Manager)
Adheres to CS3CO40 Software Engineering Specifications.
Handles SQLite3 connections, schema initialization (Stores D1-D6),
and parameterized SQL queries to prevent SQL injection.
"""

import os
import sqlite3
import hashlib
from datetime import datetime
from typing import Optional, List, Dict, Any

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.environ.get(
    "STOCKSENSE_DB_PATH",
    os.path.join(PROJECT_ROOT, "stocksense.db"),
)
PRICE_MASTER_CSV = os.path.join(PROJECT_ROOT, "data", "price_master.csv")


def hash_password(password: str) -> str:
    """Hash password using SHA-256 with a project salt."""
    salt = "StockSense_CS3CO40_SecureSalt_2024"
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Get an SQLite connection with row factory enabled and foreign keys active."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """
    Initialize SQLite3 schema corresponding to DFD Stores D1-D6:
    D1: users
    D2: holdings
    D3: watchlist
    D4: quiz_results
    D5: market_data_cache
    D6: valuation_cache
    Also seeds the default demo account and initial market cache.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # D1: users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # D2: holdings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS holdings (
        holding_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        ticker TEXT NOT NULL,
        buy_price REAL NOT NULL,
        quantity REAL NOT NULL,
        purchase_date TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );
    """)

    # D3: watchlist table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS watchlist (
        watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        ticker TEXT NOT NULL,
        added_date TEXT NOT NULL,
        UNIQUE(user_id, ticker),
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );
    """)

    # D4: quiz_results table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_results (
        result_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        quiz_topic TEXT NOT NULL,
        score INTEGER NOT NULL,
        total_questions INTEGER NOT NULL,
        completion_date TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );
    """)

    # D5: market_data_cache table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS market_data_cache (
        ticker TEXT PRIMARY KEY,
        company_name TEXT NOT NULL,
        current_price REAL NOT NULL,
        pe_ratio REAL,
        high_52w REAL,
        low_52w REAL,
        sector TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # D6: valuation_cache table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS valuation_cache (
        valuation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        total_invested REAL NOT NULL,
        current_value REAL NOT NULL,
        unrealized_pnl REAL NOT NULL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );
    """)

    # D7: trading_journal table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trading_journal (
        trade_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        ticker TEXT NOT NULL,
        trade_type TEXT NOT NULL DEFAULT 'BUY',
        entry_date TEXT NOT NULL,
        entry_price REAL NOT NULL,
        quantity REAL NOT NULL,
        stop_loss REAL,
        target_price REAL,
        exit_date TEXT,
        exit_price REAL,
        status TEXT NOT NULL DEFAULT 'OPEN',
        realized_pnl REAL DEFAULT 0.0,
        strategy TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    );
    """)

    conn.commit()

    # Seed market cache from price_master.csv if available
    _seed_market_cache_from_csv(conn)

    # Seed demo user and sample portfolio
    _seed_demo_account(conn)

    conn.close()


def _seed_market_cache_from_csv(conn: sqlite3.Connection) -> None:
    """Pre-populate D5 market_data_cache from local CSV master."""
    if not os.path.exists(PRICE_MASTER_CSV):
        return

    import csv
    with open(PRICE_MASTER_CSV, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            conn.execute("""
            INSERT OR REPLACE INTO market_data_cache
            (ticker, company_name, current_price, pe_ratio, high_52w, low_52w, sector, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                row["ticker"].strip().upper(),
                row["company_name"].strip(),
                float(row["current_price"]),
                float(row["pe_ratio"]) if row["pe_ratio"] else None,
                float(row["high_52w"]) if row["high_52w"] else None,
                float(row["low_52w"]) if row["low_52w"] else None,
                row["sector"].strip()
            ))
    conn.commit()


def _seed_demo_account(conn: sqlite3.Connection) -> None:
    """Seed the demo account (demo@stocksense.in / Demo@1234) if not existing."""
    demo_email = "demo@stocksense.in"
    demo_pass_hash = hash_password("Demo@1234")
    demo_name = "Alex Mercer (Demo Analyst)"

    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users WHERE email = ?", (demo_email,))
    row = cursor.fetchone()

    if not row:
        cursor.execute("""
        INSERT INTO users (name, email, password_hash)
        VALUES (?, ?, ?)
        """, (demo_name, demo_email, demo_pass_hash))
        user_id = cursor.lastrowid

        # Seed realistic sample holdings
        sample_holdings = [
            ("TCS.NS", 3850.00, 15.0, "2024-01-15"),
            ("INFY.NS", 1420.00, 25.0, "2024-02-10"),
            ("HDFCBANK.NS", 1530.00, 20.0, "2024-03-05"),
        ]
        for ticker, buy_price, qty, p_date in sample_holdings:
            cursor.execute("""
            INSERT INTO holdings (user_id, ticker, buy_price, quantity, purchase_date)
            VALUES (?, ?, ?, ?, ?)
            """, (user_id, ticker, buy_price, qty, p_date))

        # Seed sample watchlist
        sample_watchlist = ["RELIANCE.NS", "ICICIBANK.NS"]
        today_str = datetime.now().strftime("%Y-%m-%d")
        for ticker in sample_watchlist:
            cursor.execute("""
            INSERT OR IGNORE INTO watchlist (user_id, ticker, added_date)
            VALUES (?, ?, ?)
            """, (user_id, ticker, today_str))

        # Seed sample quiz result
        cursor.execute("""
        INSERT INTO quiz_results (user_id, quiz_topic, score, total_questions, completion_date)
        VALUES (?, ?, ?, ?, ?)
        """, (user_id, "Equity Basics & Market Fundamentals", 4, 4, today_str))
    else:
        user_id = row["user_id"]

    # Seed sample trading journal entries for demo user if none exist
    cursor.execute("SELECT COUNT(*) as cnt FROM trading_journal WHERE user_id = ?", (user_id,))
    t_cnt = cursor.fetchone()["cnt"]
    if t_cnt == 0:
        sample_trades = [
            (
                user_id, "TCS.NS", "BUY", "2024-03-01", 3800.0, 10.0, 3650.0, 4100.0,
                "2024-03-25", 4050.0, "CLOSED_WIN", 2500.0, "Breakout",
                "Daily chart cup-and-handle pattern breakout on high volume. Executed plan with strict profit target."
            ),
            (
                user_id, "RELIANCE.NS", "BUY", "2024-04-10", 1300.0, 15.0, 1250.0, 1420.0,
                "2024-04-18", 1250.0, "CLOSED_LOSS", -750.0, "Swing Trade",
                "Hit stop loss during macroeconomic crude volatility. Disciplined risk management prevented further drawdown."
            ),
            (
                user_id, "INFY.NS", "BUY", "2024-05-02", 1450.0, 20.0, 1380.0, 1600.0,
                None, None, "OPEN", 0.0, "Value Investment",
                "Accumulated on post-earnings selloff at 52-week support with strong FY25 digital pipeline."
            )
        ]
        for tr in sample_trades:
            cursor.execute("""
            INSERT INTO trading_journal
            (user_id, ticker, trade_type, entry_date, entry_price, quantity, stop_loss, target_price,
             exit_date, exit_price, status, realized_pnl, strategy, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, tr)

    conn.commit()


# ============================================================================
# User Queries (D1)
# ============================================================================

def create_user(name: str, email: str, password_hash: str, db_path: str = DEFAULT_DB_PATH) -> Optional[int]:
    """Register a new user and return the generated user_id."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO users (name, email, password_hash)
        VALUES (?, ?, ?)
        """, (name.strip(), email.strip().lower(), password_hash))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_email(email: str, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve user record by email."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve user record by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, name, email, created_at FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


# ============================================================================
# Holdings Queries (D2)
# ============================================================================

def get_holdings(user_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetch all holdings for a specific user."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT holding_id, user_id, ticker, buy_price, quantity, purchase_date
    FROM holdings
    WHERE user_id = ?
    ORDER BY ticker ASC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_holding_by_id(holding_id: int, user_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetch a single holding record scoping by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT holding_id, user_id, ticker, buy_price, quantity, purchase_date
    FROM holdings
    WHERE holding_id = ? AND user_id = ?
    """, (holding_id, user_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_holding_by_ticker(user_id: int, ticker: str, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetch holding by ticker for a user."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT holding_id, user_id, ticker, buy_price, quantity, purchase_date
    FROM holdings
    WHERE user_id = ? AND ticker = ?
    """, (user_id, ticker.strip().upper()))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def insert_holding(user_id: int, ticker: str, buy_price: float, quantity: float,
                   purchase_date: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Insert a new stock holding for a user."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO holdings (user_id, ticker, buy_price, quantity, purchase_date)
    VALUES (?, ?, ?, ?, ?)
    """, (user_id, ticker.strip().upper(), float(buy_price), float(quantity), purchase_date))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def update_holding(holding_id: int, user_id: int, buy_price: float, quantity: float,
                   purchase_date: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Update an existing holding record, scoped by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE holdings
    SET buy_price = ?, quantity = ?, purchase_date = ?
    WHERE holding_id = ? AND user_id = ?
    """, (float(buy_price), float(quantity), purchase_date, holding_id, user_id))
    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()
    return updated


def delete_holding(holding_id: int, user_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Delete a holding record, strictly scoped by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    DELETE FROM holdings
    WHERE holding_id = ? AND user_id = ?
    """, (holding_id, user_id))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted

# ============================================================================
# Watchlist Queries (D3)
# ============================================================================

def get_watchlist(user_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Retrieve all watchlist items for a specific user."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT watchlist_id, user_id, ticker, added_date
    FROM watchlist
    WHERE user_id = ?
    ORDER BY added_date DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_to_watchlist(user_id: int, ticker: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Add a ticker to the user's watchlist."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    today_str = datetime.now().strftime("%Y-%m-%d")
    try:
        cursor.execute("""
        INSERT INTO watchlist (user_id, ticker, added_date)
        VALUES (?, ?, ?)
        """, (user_id, ticker.strip().upper(), today_str))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def remove_from_watchlist(user_id: int, ticker: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Remove a ticker from the user's watchlist."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    DELETE FROM watchlist
    WHERE user_id = ? AND ticker = ?
    """, (user_id, ticker.strip().upper()))
    conn.commit()
    removed = cursor.rowcount > 0
    conn.close()
    return removed


def is_in_watchlist(user_id: int, ticker: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Check if ticker is in user's watchlist."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT 1 FROM watchlist
    WHERE user_id = ? AND ticker = ?
    """, (user_id, ticker.strip().upper()))
    row = cursor.fetchone()
    conn.close()
    return row is not None


# ============================================================================
# Quiz Results Queries (D4)
# ============================================================================

def save_quiz_result(user_id: int, quiz_topic: str, score: int, total_questions: int,
                     db_path: str = DEFAULT_DB_PATH) -> int:
    """Save completed quiz attempt."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    today_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
    INSERT INTO quiz_results (user_id, quiz_topic, score, total_questions, completion_date)
    VALUES (?, ?, ?, ?, ?)
    """, (user_id, quiz_topic, score, total_questions, today_str))
    conn.commit()
    result_id = cursor.lastrowid
    conn.close()
    return result_id


def get_quiz_results(user_id: int, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Retrieve all past quiz attempts for a user."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT result_id, user_id, quiz_topic, score, total_questions, completion_date
    FROM quiz_results
    WHERE user_id = ?
    ORDER BY completion_date DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ============================================================================
# Market Data Cache Queries (D5)
# ============================================================================

def get_cached_quote(ticker: str, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetch cached quote for a single ticker."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT ticker, company_name, current_price, pe_ratio, high_52w, low_52w, sector, updated_at
    FROM market_data_cache
    WHERE ticker = ?
    """, (ticker.strip().upper(),))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_cached_quotes(db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Fetch all cached market records."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT ticker, company_name, current_price, pe_ratio, high_52w, low_52w, sector, updated_at
    FROM market_data_cache
    ORDER BY ticker ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def upsert_market_data_cache(ticker: str, company_name: str, current_price: float,
                             pe_ratio: Optional[float] = None,
                             high_52w: Optional[float] = None,
                             low_52w: Optional[float] = None,
                             sector: Optional[str] = None,
                             db_path: str = DEFAULT_DB_PATH) -> None:
    """Insert or update live/fetched market data in cache table."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO market_data_cache (ticker, company_name, current_price, pe_ratio, high_52w, low_52w, sector, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(ticker) DO UPDATE SET
        company_name = excluded.company_name,
        current_price = excluded.current_price,
        pe_ratio = excluded.pe_ratio,
        high_52w = excluded.high_52w,
        low_52w = excluded.low_52w,
        sector = excluded.sector,
        updated_at = CURRENT_TIMESTAMP
    """, (
        ticker.strip().upper(),
        company_name,
        float(current_price),
        float(pe_ratio) if pe_ratio is not None else None,
        float(high_52w) if high_52w is not None else None,
        float(low_52w) if low_52w is not None else None,
        sector
    ))
    conn.commit()
    conn.close()


# ============================================================================
# Valuation Cache Queries (D6)
# ============================================================================

def upsert_valuation_cache(user_id: int, total_invested: float, current_value: float,
                           unrealized_pnl: float, db_path: str = DEFAULT_DB_PATH) -> int:
    """Store computed valuation snapshot in cache."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO valuation_cache (user_id, total_invested, current_value, unrealized_pnl, updated_at)
    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (user_id, float(total_invested), float(current_value), float(unrealized_pnl)))
    conn.commit()
    val_id = cursor.lastrowid
    conn.close()
    return val_id


def get_latest_valuation_cache(user_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve latest cached valuation for a user."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT valuation_id, user_id, total_invested, current_value, unrealized_pnl, updated_at
    FROM valuation_cache
    WHERE user_id = ?
    ORDER BY updated_at DESC
    LIMIT 1
    """, (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


# ============================================================================
# Trading Journal Queries (D7)
# ============================================================================

def insert_trade(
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
    status: str = "OPEN",
    realized_pnl: float = 0.0,
    strategy: Optional[str] = None,
    notes: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH
) -> int:
    """Insert a new trade log record."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO trading_journal (
        user_id, ticker, trade_type, entry_date, entry_price, quantity,
        stop_loss, target_price, exit_date, exit_price, status, realized_pnl, strategy, notes
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        ticker.strip().upper(),
        trade_type.strip().upper(),
        entry_date,
        float(entry_price),
        float(quantity),
        float(stop_loss) if stop_loss is not None else None,
        float(target_price) if target_price is not None else None,
        exit_date,
        float(exit_price) if exit_price is not None else None,
        status,
        float(realized_pnl),
        strategy,
        notes
    ))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def get_trades(user_id: int, status_filter: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Retrieve trades for a user, optionally filtered by status."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    if status_filter and status_filter.upper() != "ALL":
        cursor.execute("""
        SELECT trade_id, user_id, ticker, trade_type, entry_date, entry_price, quantity,
               stop_loss, target_price, exit_date, exit_price, status, realized_pnl, strategy, notes, created_at
        FROM trading_journal
        WHERE user_id = ? AND status = ?
        ORDER BY entry_date DESC, trade_id DESC
        """, (user_id, status_filter.upper()))
    else:
        cursor.execute("""
        SELECT trade_id, user_id, ticker, trade_type, entry_date, entry_price, quantity,
               stop_loss, target_price, exit_date, exit_price, status, realized_pnl, strategy, notes, created_at
        FROM trading_journal
        WHERE user_id = ?
        ORDER BY entry_date DESC, trade_id DESC
        """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_trade_by_id(trade_id: int, user_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve single trade record scoped by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT trade_id, user_id, ticker, trade_type, entry_date, entry_price, quantity,
           stop_loss, target_price, exit_date, exit_price, status, realized_pnl, strategy, notes, created_at
    FROM trading_journal
    WHERE trade_id = ? AND user_id = ?
    """, (trade_id, user_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_trade(
    trade_id: int,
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
    status: str = "OPEN",
    realized_pnl: float = 0.0,
    strategy: Optional[str] = None,
    notes: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH
) -> bool:
    """Update trade log record scoped by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE trading_journal
    SET ticker = ?, trade_type = ?, entry_date = ?, entry_price = ?, quantity = ?,
        stop_loss = ?, target_price = ?, exit_date = ?, exit_price = ?, status = ?,
        realized_pnl = ?, strategy = ?, notes = ?
    WHERE trade_id = ? AND user_id = ?
    """, (
        ticker.strip().upper(),
        trade_type.strip().upper(),
        entry_date,
        float(entry_price),
        float(quantity),
        float(stop_loss) if stop_loss is not None else None,
        float(target_price) if target_price is not None else None,
        exit_date,
        float(exit_price) if exit_price is not None else None,
        status,
        float(realized_pnl),
        strategy,
        notes,
        trade_id,
        user_id
    ))
    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()
    return updated


def close_trade(
    trade_id: int,
    user_id: int,
    exit_date: str,
    exit_price: float,
    realized_pnl: float,
    status: str,
    db_path: str = DEFAULT_DB_PATH
) -> bool:
    """Mark an open trade as closed with exit details and realized P&L."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE trading_journal
    SET exit_date = ?, exit_price = ?, realized_pnl = ?, status = ?
    WHERE trade_id = ? AND user_id = ?
    """, (exit_date, float(exit_price), float(realized_pnl), status, trade_id, user_id))
    conn.commit()
    closed = cursor.rowcount > 0
    conn.close()
    return closed


def delete_trade(trade_id: int, user_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Delete a trade record scoped strictly by user_id."""
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    DELETE FROM trading_journal
    WHERE trade_id = ? AND user_id = ?
    """, (trade_id, user_id))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted
