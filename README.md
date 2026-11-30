# StockSense: Intelligent Portfolio Analytics & Financial Literacy Platform

[![Course](https://img.shields.io/badge/Course-CS3CO40%20Software%20Engineering%20Lab-0284c7.svg)](#)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](#)
[![Framework](https://img.shields.io/badge/UI-Streamlit%20%2B%20Plotly-red.svg)](#)
[![Database](https://img.shields.io/badge/Database-SQLite3%20(D1--D7)-green.svg)](#)
[![Testing](https://img.shields.io/badge/Tests-Pytest%20(TC--01%20to%20TC--06)-brightgreen.svg)](#)

---

## 📌 Executive Summary

**StockSense** is an enterprise-grade, full-stack financial web application engineered strictly according to the **Software Engineering Lab Journal (`CS3CO40`)** specifications. It bridges the critical divide between active personal portfolio tracking, a disciplined **Basic Trading Journal**, and structured financial literacy for retail investors in the Indian equities market (NSE).

The platform couples real-time portfolio valuation with automatic weighted-average price accounting, interactive Plotly visualization, strict user-data relational isolation, a dedicated execution-level trading journal with win-rate analytics, and a pedagogical financial literacy hub with instant multiple-choice quiz feedback.

---

## 🏛️ Modular Three-Tier Architecture

StockSense adheres to a strict three-tier decoupled architectural pattern:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   PRESENTATION TIER (UI Layer)                         │
│  - app.py (Visually Attractive Terminal Sidebar & 3-Click Navigation)  │
│  - Interactive Plotly Visualizations (Sector Donut, P&L Bar Charts)   │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Calls Business Services
┌───────────────────────────────────▼────────────────────────────────────┐
│                  BUSINESS LOGIC TIER (Services Layer)                  │
│  - auth_manager.py: Password Hashing (SHA-256), Session Verification   │
│  - analytics_engine.py: Weighted Avg Buy Price, P&L, Valuation Math    │
│  - trading_journal.py: Trade Logging, Win Rate, Profit Factor & Export │
│  - market_provider.py: yfinance Live Feed + Offline Fallback Cascade   │
│  - learning_module.py: Educational Curricula, Interactive MCQs & Badges│
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Parameterized SQL Queries
┌───────────────────────────────────▼────────────────────────────────────┐
│                   PERSISTENCE TIER (Database Layer)                    │
│  - db_manager.py: SQLite3 Connection, Foreign Key Constraints          │
│  - Stores D1-D7 (users, holdings, watchlist, quiz_results, trades, etc)│
└────────────────────────────────────────────────────────────────────────┘
```

---

## 🗄️ Relational Database Schema (`stocksense.db` — Stores D1–D6)

The database schema directly maps to Data Flow Diagram (DFD) data stores **D1 through D6**:

1. **`users` (Store D1):**
   - `user_id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `name` TEXT NOT NULL
   - `email` TEXT UNIQUE NOT NULL
   - `password_hash` TEXT NOT NULL (SHA-256 salted)
   - `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

2. **`holdings` (Store D2):**
   - `holding_id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `user_id` INTEGER NOT NULL (FK -> `users.user_id` ON DELETE CASCADE)
   - `ticker` TEXT NOT NULL (e.g., `TCS.NS`)
   - `buy_price` REAL NOT NULL
   - `quantity` REAL NOT NULL
   - `purchase_date` TEXT NOT NULL

3. **`watchlist` (Store D3):**
   - `watchlist_id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `user_id` INTEGER NOT NULL (FK -> `users.user_id` ON DELETE CASCADE)
   - `ticker` TEXT NOT NULL
   - `added_date` TEXT NOT NULL
   - `UNIQUE(user_id, ticker)` to prevent duplicate bookmarks

4. **`quiz_results` (Store D4):**
   - `result_id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `user_id` INTEGER NOT NULL (FK -> `users.user_id` ON DELETE CASCADE)
   - `quiz_topic` TEXT NOT NULL
   - `score` INTEGER NOT NULL
   - `total_questions` INTEGER NOT NULL
   - `completion_date` TEXT NOT NULL

5. **`market_data_cache` (Store D5):**
   - `ticker` TEXT PRIMARY KEY
   - `company_name` TEXT NOT NULL
   - `current_price` REAL NOT NULL
   - `pe_ratio` REAL
   - `high_52w` REAL
   - `low_52w` REAL
   - `sector` TEXT
   - `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

6. **`valuation_cache` (Store D6):**
   - `valuation_id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `user_id` INTEGER NOT NULL (FK -> `users.user_id` ON DELETE CASCADE)
   - `total_invested` REAL NOT NULL
   - `current_value` REAL NOT NULL
   - `unrealized_pnl` REAL NOT NULL
   - `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

7. **`trading_journal` (Store D7):**
   - `trade_id` INTEGER PRIMARY KEY AUTOINCREMENT
   - `user_id` INTEGER NOT NULL (FK -> `users.user_id` ON DELETE CASCADE)
   - `ticker` TEXT NOT NULL
   - `trade_type` TEXT NOT NULL DEFAULT 'BUY'
   - `entry_date` TEXT NOT NULL
   - `entry_price` REAL NOT NULL
   - `quantity` REAL NOT NULL
   - `stop_loss` REAL
   - `target_price` REAL
   - `exit_date` TEXT
   - `exit_price` REAL
   - `status` TEXT NOT NULL DEFAULT 'OPEN' ('OPEN', 'CLOSED_WIN', 'CLOSED_LOSS', 'CLOSED_EVEN')
   - `realized_pnl` REAL DEFAULT 0.0
   - `strategy` TEXT
   - `notes` TEXT
   - `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

---

## ⚡ Core Functional Modules & Use Cases (UC01–UC10)

| Use Case | Module | Description |
|---|---|---|
| **UC01** | User Registration | Register user account with client & server-side validation and SHA-256 password hashing. |
| **UC02** | Add Stock Holding | Record stock purchase. If holding exists, recalculates **Weighted Average Buy Price**: $$P_{\text{avg}} = \frac{(Q_1 \times P_1) + (Q_2 \times P_2)}{Q_1 + Q_2}$$ |
| **UC03** | View Portfolio Valuation | Real-time valuation joining active holdings with live/cached market prices. Computes Net Unrealized P&L (₹ and %). |
| **UC04** | Search Stock Quotes | Live ticker search inspecting Company Name, Sector, Current Price, P/E Ratio, 52W High, and 52W Low. |
| **UC05** | Add to Watchlist | One-click bookmarking of stocks into persistent SQLite Store D3. |
| **UC06** | Study Financial Literacy | Four modular learning topics covering Equities, Valuation Multiples, Risk Management, and Technical Ranges. |
| **UC07** | Take Interactive Quiz | Interactive MCQs with automatic grading, explanation feedback, and logging to Store D4. |
| **UC08** | Export Portfolio CSV | One-click download button generating a structured `.csv` summary of all active positions. |
| **UC09** | User Authentication & Logout | Secure session management in Streamlit with login, logout, and protected view routing. |
| **UC10** | Remove from Watchlist | Manage and clean up watchlist bookmarks. |

---

## 🛡️ Offline-Resilient Market Feed (Zero-Crash Fallback)

To ensure the application functions seamlessly in offline environments, rate-limited sandboxes, or during network disruptions, `services/market_provider.py` implements a four-tiered fallback cascade:

```
[1. In-Memory Session Cache] 
            │ (Sub-second dashboard load)
            ▼
[2. Live yfinance API Query] 
            │ (Updates SQLite D5 on success)
            ▼ (On timeout / rate limit / network error)
[3. SQLite D5 market_data_cache] 
            │ (Returns last-known validated quote)
            ▼ (If ticker uncached)
[4. Local data/price_master.csv]
            │ (Authoritative baseline for Indian NSE equities)
            ▼ (If unknown ticker)
[5. Synthetic Baseline Fallback]
```

---

## 🚀 Quickstart & Setup Guide

### 1. Prerequisites
- Python 3.10+ installed on macOS/Linux/Windows.

### 2. Environment Setup
```bash
# Clone or navigate into directory
cd StockSense

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Launching the Web Application
```bash
streamlit run app.py
```
The application will open automatically at `http://localhost:8501`.

### Deploy a public demo

StockSense is a Streamlit app and needs a Python app host (GitHub Pages cannot run it). Deploy the repository on [Streamlit Community Cloud](https://share.streamlit.io/):

1. Sign in with GitHub and choose **Create app**.
2. Select `Dewansh-eats/STOCKSENSE`, branch `main`, and entrypoint `app.py`.
3. Choose a public app URL and deploy.

The app's demo login is shown below. It uses fictional portfolio data and is intended for demonstration only. Do not enter real financial or account information.

### 4. Pre-Seeded Demo Account
For rapid grading and examination, the database is pre-seeded with:
- **Email:** `demo@stocksense.in`
- **Password:** `Demo@1234`
- **Pre-loaded Holdings:** `TCS.NS`, `INFY.NS`, `HDFCBANK.NS`
- **Pre-loaded Watchlist:** `RELIANCE.NS`, `ICICIBANK.NS`
- *Or simply click the one-click **"⚡ Instant Demo Login"** button on the home screen.*

---

## 🧪 Automated Testing Suite (`pytest`)

The project includes unit and integration tests verifying all critical paths (`TC-01` through `TC-06`):

```bash
pytest tests/test_stocksense.py -v
```

### Test Case Verification Summary:
- **TC-01:** Verifies SHA-256 password hashing and strict relational data isolation between different users.
- **TC-02:** Verifies holdings CRUD operations and mathematical accuracy of the weighted average buy price formula.
- **TC-03:** Verifies portfolio valuation arithmetic, unrealized P&L calculations, and top performer identification.
- **TC-04:** Verifies watchlist CRUD operations, querying, and unique constraint enforcement.
- **TC-05:** Verifies financial literacy quiz scoring, instant feedback generation, and Store D4 persistence.
- **TC-06:** Verifies Trading Journal trade execution logging, realized P&L calculations (Wins/Losses), Win Rate %, and CSV export.

---

## 📂 Project Directory Structure

```
StockSense/
├── app.py                      # Presentation Tier: Streamlit Multipage Web App with Visually Attractive Navbar
├── requirements.txt            # Python dependencies (Streamlit, Plotly, Pandas, yfinance, pytest)
├── README.md                   # Complete Engineering Documentation
├── .gitignore                  # Git ignore rules
├── database/
│   ├── __init__.py
│   └── db_manager.py           # Persistence Tier: SQLite3 schema, connections, queries (D1-D7)
├── services/
│   ├── __init__.py
│   ├── auth_manager.py         # Business Tier: Authentication & Session Management (UC01, UC09)
│   ├── analytics_engine.py     # Business Tier: Weighted Avg Price, Valuation & P&L (UC02, UC03, UC08)
│   ├── trading_journal.py      # Business Tier: Trade Logging, Win Rate & P&L Analytics
│   ├── market_provider.py      # Business Tier: yfinance & Offline Price Master Fallback
│   └── learning_module.py      # Business Tier: Financial Literacy & Quizzes (UC06, UC07)
├── data/
│   └── price_master.csv        # Local Offline Price Master for Indian NSE equities
└── tests/
    ├── __init__.py
    └── test_stocksense.py      # Pytest Unit & Integration Tests (TC-01 through TC-06)
```

---

*Developed for the Software Engineering Lab Journal (`CS3CO40`). All rights reserved.*
