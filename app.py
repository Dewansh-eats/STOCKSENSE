"""
StockSense: Intelligent Portfolio Analytics & Financial Literacy Platform
Strictly adheres to CS3CO40 Software Engineering Lab Journal Specifications.
Presentation Tier: Streamlit Multipage Web UI & Plotly Visualizations.
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Persistence & Business Logic Imports
from database.db_manager import (
    init_db,
    get_holdings,
    get_watchlist,
    add_to_watchlist,
    remove_from_watchlist,
    is_in_watchlist,
    get_all_cached_quotes
)
from services.auth_manager import (
    init_session,
    register_user,
    authenticate_user,
    login_user,
    logout_user,
    get_current_user,
    is_authenticated
)
from services.market_provider import (
    fetch_quote,
    get_available_universe,
    load_price_master
)
from services.analytics_engine import (
    calculate_weighted_average_price,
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
    record_quiz_completion,
    get_user_learning_profile
)
from services.trading_journal import (
    log_trade_service,
    close_trade_service,
    delete_trade_service,
    calculate_journal_metrics,
    generate_journal_csv
)

# Set page configuration
st.set_page_config(
    page_title="StockSense - Intelligent Portfolio & Trading Hub",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for crisp, modern fintech UI and stunning sidebar navigation
st.markdown("""
<style>
    /* Global Styles */
    .metric-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 20px;
        box-shadow: 0 2px 4px 0 rgba(0, 0, 0, 0.04);
        margin-bottom: 15px;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px 0 rgba(0, 0, 0, 0.08);
    }
    .metric-title {
        color: #64748b;
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 8px;
    }
    .metric-value {
        color: #0f172a;
        font-size: 1.85rem;
        font-weight: 800;
        margin-bottom: 4px;
        letter-spacing: -0.02em;
    }
    .metric-delta-pos {
        color: #16a34a;
        font-weight: 700;
        font-size: 0.95rem;
    }
    .metric-delta-neg {
        color: #dc2626;
        font-weight: 700;
        font-size: 0.95rem;
    }
    .badge-pill {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-blue { background: #dbeafe; color: #1e40af; }
    .badge-green { background: #dcfce7; color: #166534; }
    .badge-purple { background: #f3e8ff; color: #6b21a8; }
    .badge-amber { background: #fef3c7; color: #92400e; }
    .badge-red { background: #fee2e2; color: #991b1b; }

    /* Prevent metric truncation / ellipses */
    div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] * {
        font-size: 1.45rem !important;
        white-space: nowrap !important;
        overflow: visible !important;
        text-overflow: clip !important;
    }
    div[data-testid="stMetric"] {
        min-width: 0 !important;
    }

    /* ========================================================= */
    /* ULTRA-ATTRACTIVE MODERN SIDEBAR STYLING                    */
    /* ========================================================= */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0b1120 0%, #0f172a 40%, #1e293b 100%) !important;
        border-right: 1px solid rgba(51, 65, 85, 0.6) !important;
        box-shadow: 4px 0 24px rgba(0, 0, 0, 0.3) !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span {
        color: #e2e8f0;
    }

    /* Brand Header in Sidebar */
    .sidebar-brand-box {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.9) 0%, rgba(15, 23, 42, 0.95) 100%);
        border: 1px solid rgba(56, 189, 248, 0.35);
        border-radius: 16px;
        padding: 18px 16px;
        margin-bottom: 18px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.1);
        text-align: center;
    }
    .brand-glow-title {
        background: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 1.7rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .brand-tagline {
        color: #94a3b8;
        font-size: 0.78rem;
        font-weight: 500;
        margin-top: 4px;
        letter-spacing: 0.04em;
    }
    .brand-version-chip {
        display: inline-block;
        background: rgba(56, 189, 248, 0.15);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.3);
        padding: 2px 8px;
        border-radius: 9999px;
        font-size: 0.68rem;
        font-weight: 700;
        margin-top: 8px;
        letter-spacing: 0.05em;
    }

    /* User Profile Card */
    .sidebar-user-card {
        background: rgba(30, 41, 59, 0.55);
        border: 1px solid rgba(71, 85, 105, 0.5);
        border-radius: 14px;
        padding: 12px 14px;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        gap: 12px;
        backdrop-filter: blur(8px);
    }
    .user-avatar-circle {
        width: 42px;
        height: 42px;
        border-radius: 50%;
        background: linear-gradient(135deg, #0284c7 0%, #38bdf8 100%);
        color: #ffffff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 1rem;
        box-shadow: 0 2px 10px rgba(2, 132, 199, 0.45);
        flex-shrink: 0;
    }
    .user-info-text {
        overflow: hidden;
    }
    .user-name-title {
        color: #f8fafc;
        font-weight: 700;
        font-size: 0.92rem;
        margin: 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .user-email-subtitle {
        color: #94a3b8;
        font-size: 0.75rem;
        margin: 2px 0 0 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }

    /* Navigation Radio Items Styling */
    [data-testid="stSidebar"] [data-testid="stRadio"] > div {
        gap: 8px;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        background: rgba(30, 41, 59, 0.45) !important;
        border: 1px solid rgba(71, 85, 105, 0.4) !important;
        border-radius: 12px !important;
        padding: 10px 14px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        color: #cbd5e1 !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: rgba(56, 189, 248, 0.12) !important;
        border-color: rgba(56, 189, 248, 0.5) !important;
        color: #ffffff !important;
        transform: translateX(4px);
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label[data-checked="true"],
    [data-testid="stSidebar"] [data-testid="stRadio"] input:checked + div {
        background: linear-gradient(135deg, rgba(2, 132, 199, 0.3) 0%, rgba(56, 189, 248, 0.18) 100%) !important;
        border-color: #38bdf8 !important;
        color: #38bdf8 !important;
        font-weight: 700 !important;
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.25) !important;
    }

    /* Market Pulse Card */
    .market-pulse-box {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(71, 85, 105, 0.45);
        border-radius: 14px;
        padding: 14px;
        margin-top: 18px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05);
    }
    .pulse-indicator-dot {
        height: 8px;
        width: 8px;
        background-color: #22c55e;
        border-radius: 50%;
        display: inline-block;
        box-shadow: 0 0 8px #22c55e;
        margin-right: 6px;
    }
    .pulse-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.82rem;
        padding: 4px 0;
        border-bottom: 1px solid rgba(51, 65, 85, 0.4);
    }
    .pulse-row:last-child {
        border-bottom: none;
    }
</style>
""", unsafe_allow_html=True)


def main():
    # Initialize DB (creates D1-D6 tables and seeds demo account if not exists)
    init_db()

    # Initialize auth session state
    init_session()

    # Route view based on authentication state
    if not is_authenticated():
        render_auth_view()
    else:
        render_app_shell()


# ============================================================================
# AUTHENTICATION & ONBOARDING VIEW (UC01, UC09)
# ============================================================================

def render_auth_view():
    st.markdown("""
    <div style="text-align: center; margin-top: 20px; margin-bottom: 30px;">
        <h1 style="color: #0284c7; font-size: 2.8rem; font-weight: 800; margin-bottom: 5px;">
            📈 StockSense
        </h1>
        <p style="color: #475569; font-size: 1.15rem; font-weight: 500;">
            Intelligent Portfolio Analytics & Financial Literacy Platform
        </p>
        <span class="badge-pill badge-blue">CS3CO40 Lab Journal Specification Compliant</span>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        # Instant Demo Login Callout
        st.info("💡 **Examiner / Demo Quick Access:** Click below for instant one-click login to the pre-seeded demo portfolio.")
        if st.button("⚡ Instant Demo Login (demo@stocksense.in)", type="primary", width="stretch"):
            success, msg, user = authenticate_user("demo@stocksense.in", "Demo@1234")
            if success and user:
                login_user(user)
                st.success("Welcome, Demo Analyst! Loading portfolio...")
                st.rerun()

        st.markdown("<hr style='margin: 25px 0;'>", unsafe_allow_html=True)

        auth_tab1, auth_tab2 = st.tabs(["🔐 Sign In", "📝 Create Account"])

        with auth_tab1:
            st.subheader("Login to Your Account")
            with st.form("login_form"):
                email = st.text_input("Email Address", placeholder="user@domain.com")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Sign In", width="stretch")

                if submitted:
                    success, msg, user = authenticate_user(email, password)
                    if success and user:
                        login_user(user)
                        st.success(f"Welcome back, {user['name']}!")
                        st.rerun()
                    else:
                        st.error(msg)

        with auth_tab2:
            st.subheader("Register New Account")
            with st.form("register_form"):
                reg_name = st.text_input("Full Name", placeholder="e.g. Rahul Verma")
                reg_email = st.text_input("Email Address", placeholder="e.g. rahul@example.com")
                reg_pass = st.text_input("Password (min 6 characters)", type="password", placeholder="••••••••")
                reg_submit = st.form_submit_button("Register Account", width="stretch")

                if reg_submit:
                    success, msg, user = register_user(reg_name, reg_email, reg_pass)
                    if success and user:
                        login_user(user)
                        st.success("Account created successfully! Redirecting...")
                        st.rerun()
                    else:
                        st.error(msg)


# ============================================================================
# APP SHELL & NAVIGATION (Visually Attractive Navbar)
# ============================================================================

def render_app_shell():
    user = get_current_user()
    user_id = user["user_id"]

    # Extract initials for avatar
    name_parts = (user.get("name") or "User").strip().split()
    initials = (name_parts[0][0] + name_parts[-1][0]).upper() if len(name_parts) > 1 else name_parts[0][:2].upper()

    # Visually Attractive Sidebar Navigation
    with st.sidebar:
        # 1. Sleek Brand Header Box
        st.markdown("""
        <div class="sidebar-brand-box">
            <h2 class="brand-glow-title">📈 StockSense</h2>
            <div class="brand-tagline">Intelligent Portfolio & Trading Hub</div>
            <span class="brand-version-chip">⚡ TERMINAL PRO</span>
        </div>
        """, unsafe_allow_html=True)

        # 2. Modern User Profile Card with Avatar
        demo_badge = "<span style='color: #22c55e; font-size: 0.72rem; font-weight: 700;'>● DEMO PRO</span>" if user["email"] == "demo@stocksense.in" else "<span style='color: #38bdf8; font-size: 0.72rem; font-weight: 700;'>● ACTIVE TRADER</span>"

        st.markdown(f"""
        <div class="sidebar-user-card">
            <div class="user-avatar-circle">{initials}</div>
            <div class="user-info-text">
                <div class="user-name-title">{user['name']}</div>
                <div class="user-email-subtitle">{user['email']}</div>
                <div style="margin-top: 3px;">{demo_badge}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 3. Modern Navigation Menu
        nav_options = [
            "📊 Portfolio Dashboard",
            "💼 Manage Holdings",
            "📓 Trading Journal",
            "🔍 Stock Explorer & Watchlist",
            "📚 Financial Literacy Hub"
        ]
        selected_nav = st.radio("Navigation Menu", nav_options, index=0)

        # 4. Live Market Pulse Widget in Sidebar
        st.markdown("""
        <div class="market-pulse-box">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 0.75rem; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em;">Market Pulse</span>
                <span style="font-size: 0.75rem; color: #22c55e; font-weight: 700;"><span class="pulse-indicator-dot"></span>NSE Live</span>
            </div>
            <div class="pulse-row">
                <span style="color: #cbd5e1; font-weight: 600;">NIFTY 50</span>
                <span style="color: #22c55e; font-weight: 700;">24,180.80 ▲ +0.45%</span>
            </div>
            <div class="pulse-row">
                <span style="color: #cbd5e1; font-weight: 600;">SENSEX</span>
                <span style="color: #22c55e; font-weight: 700;">79,475.20 ▲ +0.38%</span>
            </div>
            <div class="pulse-row">
                <span style="color: #cbd5e1; font-weight: 600;">BANK NIFTY</span>
                <span style="color: #22c55e; font-weight: 700;">51,890.40 ▲ +0.62%</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # 5. Logout Button
        st.markdown("<div style='margin-top: 25px;'></div>", unsafe_allow_html=True)
        if st.button("🚪 Sign Out", width="stretch"):
            logout_user()
            st.rerun()

    # Route according to selected page
    if selected_nav == "📊 Portfolio Dashboard":
        render_dashboard_view(user_id)
    elif selected_nav == "💼 Manage Holdings":
        render_manage_holdings_view(user_id)
    elif selected_nav == "📓 Trading Journal":
        render_trading_journal_view(user_id)
    elif selected_nav == "🔍 Stock Explorer & Watchlist":
        render_stock_explorer_view(user_id)
    elif selected_nav == "📚 Financial Literacy Hub":
        render_financial_literacy_view(user_id)


# ============================================================================
# 1. PORTFOLIO DASHBOARD & VISUAL ANALYTICS (UC03, UC08)
# ============================================================================

def render_dashboard_view(user_id: int):
    st.title("📊 Portfolio Dashboard")
    st.markdown("Real-time valuation, net unrealized P&L, sector allocation, and interactive analytics.")

    # Refresh market quote trigger
    col_t1, col_t2 = st.columns([4, 1])
    with col_t2:
        force_refresh = st.button("🔄 Refresh Quotes", width="stretch")

    # Compute metrics via Analytics Engine
    portfolio = calculate_portfolio_metrics(user_id, force_refresh=force_refresh)

    if not portfolio["has_holdings"]:
        st.info("👋 You do not have any active stock holdings yet. Head to **'Manage Holdings'** to record your first stock purchase, or explore tickers in **'Stock Explorer'**!")
        return

    # Top KPI Metrics Cards
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    with kpi1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Total Invested Capital</div>
            <div class="metric-value">₹{portfolio['total_invested']:,.2f}</div>
            <div style="color: #64748b; font-size: 0.85rem;">Across {portfolio['holdings_count']} positions</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Current Portfolio Value</div>
            <div class="metric-value">₹{portfolio['current_value']:,.2f}</div>
            <div style="color: #64748b; font-size: 0.85rem;">Live Market Value</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi3:
        pnl = portfolio['unrealized_pnl']
        pnl_pct = portfolio['pnl_percentage']
        pnl_class = "metric-delta-pos" if pnl >= 0 else "metric-delta-neg"
        pnl_sign = "+" if pnl >= 0 else ""
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Net Unrealized P&L</div>
            <div class="metric-value {pnl_class}">{pnl_sign}₹{pnl:,.2f}</div>
            <div class="{pnl_class}">{pnl_sign}{pnl_pct:.2f}% Total Return</div>
        </div>
        """, unsafe_allow_html=True)

    with kpi4:
        top = portfolio["top_performer"]
        if top:
            top_ticker = top["ticker"]
            top_ret = top["return_pct"]
            top_class = "metric-delta-pos" if top_ret >= 0 else "metric-delta-neg"
            top_sign = "+" if top_ret >= 0 else ""
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">Top Performing Stock</div>
                <div class="metric-value" style="font-size: 1.4rem;">{top_ticker}</div>
                <div class="{top_class}">{top_sign}{top_ret:.2f}% Return</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="metric-card">
                <div class="metric-title">Top Performing Stock</div>
                <div class="metric-value" style="font-size: 1.4rem;">N/A</div>
            </div>
            """, unsafe_allow_html=True)

    # Visual Analytics Charts
    st.markdown("### 📈 Interactive Visual Analytics")
    chart_col1, chart_col2 = st.columns(2)

    df = portfolio["df"]

    with chart_col1:
        st.markdown("#### Sector Allocation (Donut Chart)")
        if portfolio["sector_allocation"]:
            sector_names = list(portfolio["sector_allocation"].keys())
            sector_values = [v["value"] for v in portfolio["sector_allocation"].values()]

            fig_donut = px.pie(
                names=sector_names,
                values=sector_values,
                hole=0.45,
                color_discrete_sequence=px.colors.qualitative.Prism
            )
            fig_donut.update_traces(
                textposition='inside',
                textinfo='percent+label',
                hovertemplate="<b>%{label}</b><br>Value: ₹%{value:,.2f}<br>Share: %{percent}<extra></extra>"
            )
            fig_donut.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig_donut, width="stretch")
        else:
            st.info("No sector data available.")

    with chart_col2:
        st.markdown("#### Invested Capital vs. Current Value (Bar Chart)")
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=df["ticker"],
            y=df["invested_value"],
            name="Invested (₹)",
            marker_color="#94a3b8"
        ))
        fig_bar.add_trace(go.Bar(
            x=df["ticker"],
            y=df["current_value"],
            name="Current Value (₹)",
            marker_color="#0284c7"
        ))
        fig_bar.update_layout(
            barmode="group",
            margin=dict(t=10, b=10, l=10, r=10),
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
            xaxis_title="Stock Ticker",
            yaxis_title="Amount (₹)"
        )
        st.plotly_chart(fig_bar, width="stretch")

    # Detailed Holdings Table
    st.markdown("### 📑 Detailed Portfolio Holdings")
    display_df = df[[
        "ticker", "company_name", "sector", "quantity", "buy_price",
        "current_price", "invested_value", "current_value", "unrealized_pnl", "return_pct", "purchase_date"
    ]].copy()

    display_df.columns = [
        "Ticker", "Company Name", "Sector", "Quantity", "Avg Buy Price (₹)",
        "Current Price (₹)", "Invested (₹)", "Current Value (₹)", "P&L (₹)", "Return (%)", "Purchased On"
    ]

    st.dataframe(
        display_df.style.format({
            "Quantity": "{:.2f}",
            "Avg Buy Price (₹)": "₹{:,.2f}",
            "Current Price (₹)": "₹{:,.2f}",
            "Invested (₹)": "₹{:,.2f}",
            "Current Value (₹)": "₹{:,.2f}",
            "P&L (₹)": "{:+,.2f}",
            "Return (%)": "{:+.2f}%"
        }),
        width="stretch",
        hide_index=True
    )

    # Export CSV Button (UC08)
    csv_content = generate_portfolio_csv(portfolio)
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.download_button(
        label="📥 Export Portfolio CSV (UC08)",
        data=csv_content,
        file_name=f"StockSense_Portfolio_{timestamp_str}.csv",
        mime="text/csv",
        help="Export all active holdings with calculated P&L metrics as a CSV file."
    )


# ============================================================================
# 2. MANAGE HOLDINGS CRUD (UC02)
# ============================================================================

def render_manage_holdings_view(user_id: int):
    st.title("💼 Manage Portfolio Holdings")
    st.markdown("Add new stock purchases, calculate weighted average buy price automatically, or edit/delete holdings.")

    tab_add, tab_view = st.tabs(["➕ Add Stock Purchase", "✏️ Edit / Delete Holdings"])

    with tab_add:
        st.subheader("Record a Stock Purchase")
        st.markdown("""
        > **Weighted Average Buy Price Principle:** If you purchase additional shares of a stock you already hold, 
        > StockSense automatically recalculates your **weighted average buy price** and increases total quantity.
        """)

        universe = get_available_universe()
        universe_options = [f"{u['ticker']} - {u['company_name']}" for u in universe]
        universe_options.insert(0, "-- Select from Indian Universe or type custom below --")

        selected_choice = st.selectbox("Quick Select Stock (NSE)", universe_options, index=0)

        default_ticker = ""
        default_price = 100.0
        if selected_choice and not selected_choice.startswith("--"):
            default_ticker = selected_choice.split(" - ")[0].strip()
            # Fetch current price for default
            quote = fetch_quote(default_ticker)
            default_price = float(quote.get("current_price", 100.0))

        with st.form("add_holding_form"):
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                input_ticker = st.text_input("Ticker Symbol (e.g. TCS.NS, INFY.NS)", value=default_ticker)
                input_qty = st.number_input("Quantity of Shares", min_value=0.01, max_value=100000.0, value=10.0, step=1.0)
            with col_f2:
                input_price = st.number_input("Purchase / Buy Price per Share (₹)", min_value=0.01, max_value=1000000.0, value=default_price, step=0.5)
                input_date = st.date_input("Purchase Date", value=datetime.today())

            submitted = st.form_submit_button("Commit Purchase to Portfolio", type="primary", width="stretch")

            if submitted:
                success, msg, holding_id = add_or_update_holding_service(
                    user_id=user_id,
                    ticker=input_ticker,
                    quantity=input_qty,
                    buy_price=input_price,
                    purchase_date=input_date.strftime("%Y-%m-%d")
                )
                if success:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with tab_view:
        st.subheader("Existing Holdings Management")
        holdings = get_holdings(user_id)
        if not holdings:
            st.info("No holdings found to edit or delete.")
            return

        for h in holdings:
            with st.expander(f"📦 {h['ticker']} | {h['quantity']} shares @ ₹{h['buy_price']:,.2f} (Bought: {h['purchase_date']})"):
                col_e1, col_e2 = st.columns(2)
                with col_e1:
                    new_q = st.number_input(f"Quantity ({h['ticker']})", value=float(h['quantity']), min_value=0.01, key=f"edit_qty_{h['holding_id']}")
                    new_p = st.number_input(f"Avg Buy Price ₹ ({h['ticker']})", value=float(h['buy_price']), min_value=0.01, key=f"edit_p_{h['holding_id']}")
                    new_d = st.text_input(f"Purchase Date ({h['ticker']})", value=h['purchase_date'], key=f"edit_d_{h['holding_id']}")

                    if st.button(f"💾 Save Changes for {h['ticker']}", key=f"save_btn_{h['holding_id']}"):
                        success, msg = edit_holding_service(
                            holding_id=h["holding_id"],
                            user_id=user_id,
                            quantity=new_q,
                            buy_price=new_p,
                            purchase_date=new_d
                        )
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

                with col_e2:
                    st.warning("⚠️ Deleting will permanently remove this stock from your portfolio.")
                    if st.button(f"🗑️ Delete Holding ({h['ticker']})", type="secondary", key=f"del_btn_{h['holding_id']}"):
                        success, msg = delete_holding_service(h["holding_id"], user_id)
                        if success:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)


# ============================================================================
# 3. STOCK EXPLORER & WATCHLIST (UC04, UC05, UC10)
# ============================================================================

def render_stock_explorer_view(user_id: int):
    st.title("🔍 Stock Explorer & Watchlist")
    st.markdown("Search Indian NSE & global equities, inspect fundamental multiples, and manage your watchlist.")

    tab_explore, tab_watch = st.tabs(["🔎 Stock Quote Inspector", "⭐ My Watchlist"])

    with tab_explore:
        st.subheader("Stock Fundamental Inspector")

        universe = get_available_universe()
        tickers_list = [u["ticker"] for u in universe]

        col_s1, col_s2 = st.columns([3, 1])
        with col_s1:
            search_input = st.selectbox(
                "Select or Type Ticker (NSE)",
                options=tickers_list,
                index=0
            )
        with col_s2:
            custom_ticker = st.text_input("Or enter custom symbol:", placeholder="e.g. WIPRO.NS")

        target_ticker = custom_ticker.strip().upper() if custom_ticker.strip() else search_input

        # Fetch Quote
        quote = fetch_quote(target_ticker)

        st.markdown("<hr style='margin: 15px 0;'>", unsafe_allow_html=True)

        # Stock Header & Actions Bar
        head_c1, head_c2 = st.columns([3, 1])
        with head_c1:
            st.markdown(f"### {quote['company_name']} (`{quote['ticker']}`)")
            st.markdown(f"**Sector:** `{quote['sector']}` | **Data Source:** `{quote['source']}`")
        with head_c2:
            st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
            in_watch = is_in_watchlist(user_id, quote["ticker"])
            if in_watch:
                if st.button("❌ Remove from Watchlist", width="stretch"):
                    remove_from_watchlist(user_id, quote["ticker"])
                    st.success(f"Removed {quote['ticker']} from Watchlist!")
                    st.rerun()
            else:
                if st.button("⭐ Add to Watchlist", type="primary", width="stretch"):
                    add_to_watchlist(user_id, quote["ticker"])
                    st.success(f"Added {quote['ticker']} to Watchlist!")
                    st.rerun()

        # Full-Width 4 Metric Cards with Dedicated Space - Zero Price Truncation
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">Current Market Price</div>
                <div class="metric-value" style="color: #0284c7; font-size: 1.7rem;">₹{quote['current_price']:,.2f}</div>
                <div style="color: #64748b; font-size: 0.8rem;">Live / Cached Feed</div>
            </div>
            """, unsafe_allow_html=True)

        with m2:
            pe_val = f"{quote['pe_ratio']:.2f}" if quote.get('pe_ratio') else "N/A"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">P/E Ratio</div>
                <div class="metric-value" style="font-size: 1.7rem;">{pe_val}</div>
                <div style="color: #64748b; font-size: 0.8rem;">Valuation Multiple</div>
            </div>
            """, unsafe_allow_html=True)

        with m3:
            h52_val = f"₹{quote['high_52w']:,.2f}" if quote.get('high_52w') else "N/A"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">52-Week High</div>
                <div class="metric-value" style="color: #16a34a; font-size: 1.7rem;">{h52_val}</div>
                <div style="color: #64748b; font-size: 0.8rem;">Peak 1-Yr Price</div>
            </div>
            """, unsafe_allow_html=True)

        with m4:
            l52_val = f"₹{quote['low_52w']:,.2f}" if quote.get('low_52w') else "N/A"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-title">52-Week Low</div>
                <div class="metric-value" style="color: #dc2626; font-size: 1.7rem;">{l52_val}</div>
                <div style="color: #64748b; font-size: 0.8rem;">Trough 1-Yr Price</div>
            </div>
            """, unsafe_allow_html=True)

        # 52W range progress bar
        if quote['high_52w'] and quote['low_52w'] and (quote['high_52w'] > quote['low_52w']):
            range_span = quote['high_52w'] - quote['low_52w']
            current_offset = max(0.0, min(quote['current_price'] - quote['low_52w'], range_span))
            progress_ratio = current_offset / range_span
            st.caption(f"52-Week Range Progress: Low ₹{quote['low_52w']:,.2f} ─── Current ₹{quote['current_price']:,.2f} ─── High ₹{quote['high_52w']:,.2f}")
            st.progress(progress_ratio)

    with tab_watch:
        st.subheader("⭐ Active Watchlist (Store D3)")
        watchlist = get_watchlist(user_id)

        if not watchlist:
            st.info("Your watchlist is currently empty. Use the Stock Explorer to add stocks to track!")
            return

        watch_records = []
        for w in watchlist:
            q = fetch_quote(w["ticker"])
            watch_records.append({
                "Ticker": w["ticker"],
                "Company Name": q.get("company_name", w["ticker"]),
                "Sector": q.get("sector", "General"),
                "Current Price (₹)": q.get("current_price", 0.0),
                "P/E Ratio": q.get("pe_ratio"),
                "52W High (₹)": q.get("high_52w"),
                "52W Low (₹)": q.get("low_52w"),
                "Date Added": w["added_date"]
            })

        w_df = pd.DataFrame(watch_records)
        st.dataframe(
            w_df.style.format({
                "Current Price (₹)": "₹{:,.2f}",
                "52W High (₹)": "₹{:,.2f}",
                "52W Low (₹)": "₹{:,.2f}",
                "P/E Ratio": lambda x: f"{x:.2f}" if pd.notnull(x) else "N/A"
            }),
            width="stretch",
            hide_index=True
        )

        st.markdown("#### Remove Tickers from Watchlist")
        cols = st.columns(min(len(watchlist), 4))
        for idx, w in enumerate(watchlist):
            with cols[idx % len(cols)]:
                if st.button(f"🗑️ Remove {w['ticker']}", key=f"wl_del_{w['ticker']}"):
                    remove_from_watchlist(user_id, w["ticker"])
                    st.success(f"Removed {w['ticker']}")
                    st.rerun()


# ============================================================================
# 4. FINANCIAL LITERACY HUB & INTERACTIVE QUIZZES (UC06, UC07)
# ============================================================================

def render_financial_literacy_view(user_id: int):
    st.title("📚 Financial Literacy Hub")
    st.markdown("Learn essential equity valuation principles, test your knowledge with interactive MCQs, and earn mastery badges.")

    tab_learn, tab_profile = st.tabs(["📖 Study & Take Quizzes", "🏆 My Learning Profile"])

    with tab_learn:
        topics = get_all_topics()
        topic_titles = [f"{t['icon']} {t['title']}" for t in topics]
        topic_map = {f"{t['icon']} {t['title']}": t['id'] for t in topics}

        selected_title = st.selectbox("Select Learning Module", topic_titles, index=0)
        topic_id = topic_map[selected_title]
        detail = get_topic_detail(topic_id)

        if not detail:
            st.error("Topic not found.")
            return

        st.markdown(f"## {detail['title']}")
        st.caption(f"Estimated read time: {detail['estimated_read_time']} | Questions: {len(detail['quiz'])}")
        st.markdown(f"*{detail['description']}*")
        st.markdown("<hr style='margin: 15px 0;'>", unsafe_allow_html=True)

        # Learning content sections
        for sec in detail["content"]:
            st.markdown(f"### {sec['section']}")
            st.markdown(sec["text"])
            st.markdown("")

        # Interactive Quiz Form
        st.markdown("<hr style='margin: 25px 0;'>", unsafe_allow_html=True)
        st.subheader("✍️ Interactive Knowledge Check (Quiz)")
        st.markdown("Test your understanding below. Explanations and scores will be logged in your profile upon submission.")

        with st.form(f"quiz_form_{topic_id}"):
            user_answers = {}
            for idx, q in enumerate(detail["quiz"], start=1):
                st.markdown(f"**Q{idx}. {q['question']}**")
                choice = st.radio(
                    label=f"Options for Q{idx}",
                    options=range(len(q["options"])),
                    format_func=lambda i: q["options"][i],
                    key=f"{topic_id}_q_{q['id']}",
                    label_visibility="collapsed"
                )
                user_answers[q["id"]] = choice
                st.markdown("<br>", unsafe_allow_html=True)

            submitted = st.form_submit_button("Submit Quiz for Instant Grading", type="primary", width="stretch")

            if submitted:
                eval_result = evaluate_quiz(topic_id, user_answers)

                # Persist to Store D4 quiz_results
                record_quiz_completion(
                    user_id=user_id,
                    topic_title=detail["title"],
                    score=eval_result["score"],
                    total=eval_result["total"]
                )

                score_pct = eval_result["percentage"]
                if score_pct >= 75.0:
                    st.success(f"🎉 Outstanding! You scored {eval_result['score']} / {eval_result['total']} ({score_pct}%).")
                elif score_pct >= 50.0:
                    st.warning(f"👍 Good effort! You scored {eval_result['score']} / {eval_result['total']} ({score_pct}%). Review explanations below.")
                else:
                    st.error(f"📖 Keep learning! You scored {eval_result['score']} / {eval_result['total']} ({score_pct}%). Read explanations below.")

                # Render feedback
                for f in eval_result["feedback"]:
                    if f["is_correct"]:
                        st.markdown(f"✅ **{f['question']}**")
                        st.markdown(f"*Correct Answer:* {f['options'][f['correct_index']]}")
                    else:
                        st.markdown(f"❌ **{f['question']}**")
                        st.markdown(f"*Your Answer:* {f['options'][f['selected_index']]}")
                        st.markdown(f"*Correct Answer:* **{f['options'][f['correct_index']]}**")
                    st.info(f"💡 **Explanation:** {f['explanation']}")
                    st.markdown("---")

    with tab_profile:
        st.subheader("🏆 Learning Performance & Mastery Badges")
        profile = get_user_learning_profile(user_id)

        col_p1, col_p2, col_p3 = st.columns(3)
        col_p1.metric("Total Quizzes Attempted", profile["total_quizzes"])
        col_p2.metric("Average Quiz Score", f"{profile['avg_score_pct']}%")
        col_p3.metric("Current Mastery Badge", profile["badge"])

        st.markdown("### 📜 Past Quiz Attempts (Store D4)")
        if profile["history"]:
            h_df = pd.DataFrame(profile["history"])
            h_df["percentage"] = (h_df["score"] / h_df["total_questions"] * 100).round(1).astype(str) + "%"
            display_h = h_df[["quiz_topic", "score", "total_questions", "percentage", "completion_date"]].copy()
            display_h.columns = ["Quiz Topic", "Score", "Total Questions", "Percentage", "Completed On"]
            st.dataframe(display_h, width="stretch", hide_index=True)
        else:
            st.info("No completed quizzes recorded yet. Take your first quiz above!")


# ============================================================================
# 5. BASIC TRADING JOURNAL & EXECUTION LOG
# ============================================================================

def render_trading_journal_view(user_id: int):
    st.title("📓 Basic Trading Journal & Execution Log")
    st.markdown("Track your trades, analyze win rates, record technical setups, and build systematic trading discipline.")

    # Fetch journal summary
    summary = calculate_journal_metrics(user_id)

    # Top KPI Metrics Cards
    k1, k2, k3, k4 = st.columns(4)

    with k1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Total Logged Trades</div>
            <div class="metric-value">{summary['total_trades']}</div>
            <div style="color: #64748b; font-size: 0.85rem;">{summary['open_trades']} Open | {summary['closed_trades']} Closed</div>
        </div>
        """, unsafe_allow_html=True)

    with k2:
        win_rate = summary["win_rate"]
        wr_class = "metric-delta-pos" if win_rate >= 50.0 else "metric-delta-neg"
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Win Rate</div>
            <div class="metric-value {wr_class}">{win_rate:.1f}%</div>
            <div style="color: #64748b; font-size: 0.85rem;">{summary['win_trades']} Wins / {summary['loss_trades']} Losses</div>
        </div>
        """, unsafe_allow_html=True)

    with k3:
        rpnl = summary["total_realized_pnl"]
        pnl_class = "metric-delta-pos" if rpnl >= 0 else "metric-delta-neg"
        sign = "+" if rpnl >= 0 else ""
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Total Realized P&L</div>
            <div class="metric-value {pnl_class}">{sign}₹{rpnl:,.2f}</div>
            <div style="color: #64748b; font-size: 0.85rem;">Profit Factor: {summary['profit_factor']:.2f}</div>
        </div>
        """, unsafe_allow_html=True)

    with k4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Avg Win vs Avg Loss</div>
            <div class="metric-value" style="font-size: 1.4rem;">
                <span style="color: #16a34a;">₹{summary['avg_win']:,.0f}</span> / <span style="color: #dc2626;">₹{summary['avg_loss']:,.0f}</span>
            </div>
            <div style="color: #64748b; font-size: 0.85rem;">Historical Risk-to-Reward</div>
        </div>
        """, unsafe_allow_html=True)

    tab_log, tab_new, tab_analytics = st.tabs(["📋 Trade Log & Orders", "➕ Log New Trade Entry", "📊 Performance & Analytics"])

    # TAB 1: Trade Log
    with tab_log:
        col_flt, col_btn = st.columns([3, 1])
        with col_flt:
            filter_status = st.selectbox("Filter by Status", ["ALL", "OPEN", "CLOSED_WIN", "CLOSED_LOSS", "CLOSED_EVEN"], index=0)

        active_summary = calculate_journal_metrics(user_id, status_filter=filter_status) if filter_status != "ALL" else summary
        trades = active_summary["trades_list"]

        if not trades:
            st.info(f"No trade records found with status '{filter_status}'. Log your first trade in the '➕ Log New Trade Entry' tab!")
        else:
            for t in trades:
                status = t["status"]
                if status == "CLOSED_WIN":
                    status_badge = f"<span class='badge-pill badge-green'>🟢 WIN (+₹{t['realized_pnl']:,.2f})</span>"
                elif status == "CLOSED_LOSS":
                    status_badge = f"<span class='badge-pill badge-red'>🔴 LOSS (-₹{abs(t['realized_pnl']):,.2f})</span>"
                elif status == "CLOSED_EVEN":
                    status_badge = "<span class='badge-pill badge-blue'>⚪ BREAK-EVEN (₹0.00)</span>"
                else:
                    status_badge = "<span class='badge-pill badge-amber'>🟡 OPEN POSITION</span>"

                card_title = f"📈 {t['trade_type']} {t['ticker']} | Qty: {t['quantity']} @ ₹{t['entry_price']:,.2f} ({t['entry_date']}) - {t['status']}"
                with st.expander(card_title, expanded=(status == "OPEN")):
                    col_d1, col_d2, col_d3 = st.columns(3)
                    with col_d1:
                        st.markdown(f"**Ticker:** `{t['ticker']}`")
                        st.markdown(f"**Type:** `{t['trade_type']}`")
                        st.markdown(f"**Strategy:** `{t['strategy'] or 'General'}`")
                    with col_d2:
                        sl_str = f"₹{t['stop_loss']:,.2f}" if t.get('stop_loss') else "None"
                        tp_str = f"₹{t['target_price']:,.2f}" if t.get('target_price') else "None"
                        st.markdown(f"**Entry Price:** ₹{t['entry_price']:,.2f}")
                        st.markdown(f"**Stop Loss:** {sl_str}")
                        st.markdown(f"**Target:** {tp_str}")
                    with col_d3:
                        st.markdown(f"**Status:** {status_badge}", unsafe_allow_html=True)
                        if t["exit_price"]:
                            st.markdown(f"**Exit:** ₹{t['exit_price']:,.2f} on {t['exit_date']}")
                            st.markdown(f"**Realized P&L:** ₹{t['realized_pnl']:,.2f}")

                    if t["notes"]:
                        st.info(f"💡 **Trade Rationale & Notes:** {t['notes']}")

                    # Open Trade Actions: Closeout or Delete
                    if status == "OPEN":
                        st.markdown("##### 🏁 Record Trade Exit / Close Position")
                        with st.form(f"close_form_{t['trade_id']}"):
                            c_c1, c_c2 = st.columns(2)
                            with c_c1:
                                exit_d = st.date_input("Exit Date", value=datetime.today(), key=f"exit_d_{t['trade_id']}")
                            with c_c2:
                                exit_p = st.number_input("Exit Price per Share (₹)", value=float(t["entry_price"]), min_value=0.01, step=0.5, key=f"exit_p_{t['trade_id']}")

                            submitted_exit = st.form_submit_button("✅ Commit Trade Exit", type="primary", width="stretch")
                            if submitted_exit:
                                c_ok, c_msg = close_trade_service(
                                    trade_id=t["trade_id"],
                                    user_id=user_id,
                                    exit_date=exit_d.strftime("%Y-%m-%d"),
                                    exit_price=exit_p
                                )
                                if c_ok:
                                    st.success(c_msg)
                                    st.rerun()
                                else:
                                    st.error(c_msg)

                    # Delete option
                    if st.button(f"🗑️ Delete Trade Record ({t['ticker']})", key=f"del_trade_{t['trade_id']}"):
                        d_ok, d_msg = delete_trade_service(t["trade_id"], user_id)
                        if d_ok:
                            st.success(d_msg)
                            st.rerun()
                        else:
                            st.error(d_msg)

    # TAB 2: Log New Trade
    with tab_new:
        st.subheader("➕ Log a New Trade Execution")
        universe = get_available_universe()
        tickers = [u["ticker"] for u in universe]
        tickers.insert(0, "-- Select Stock or Type Custom Below --")

        quick_select = st.selectbox("Quick Stock Select (NSE)", tickers, index=0)
        default_tick = ""
        default_price = 100.0
        if quick_select and not quick_select.startswith("--"):
            default_tick = quick_select.split()[0]
            q = fetch_quote(default_tick)
            default_price = float(q.get("current_price", 100.0))

        with st.form("new_trade_form"):
            f_c1, f_c2 = st.columns(2)
            with f_c1:
                f_ticker = st.text_input("Ticker Symbol (e.g. TCS.NS, RELIANCE.NS)", value=default_tick)
                f_type = st.selectbox("Order Action", ["BUY (Long)", "SELL (Short)"], index=0)
                f_qty = st.number_input("Quantity of Shares", min_value=1.0, value=10.0, step=1.0)
                f_entry_price = st.number_input("Entry Price per Share (₹)", min_value=0.01, value=default_price, step=0.5)

            with f_c2:
                f_entry_date = st.date_input("Entry Date", value=datetime.today())
                f_sl = st.number_input("Stop Loss (₹) - Optional", min_value=0.0, value=round(default_price * 0.95, 2), step=0.5)
                f_tp = st.number_input("Target Price (₹) - Optional", min_value=0.0, value=round(default_price * 1.10, 2), step=0.5)
                f_strategy = st.selectbox("Strategy Setup", [
                    "Breakout", "Swing Trade", "Pullback / Reversal",
                    "Value Investment", "Momentum / Trend Following", "Chart Pattern", "General / Discretionary"
                ], index=0)

            f_notes = st.text_area("Trade Rationale & Psychology Notes", placeholder="Why did you take this trade? What technical level or catalyst was observed? What is the risk plan?")

            # Checkbox for already exited trade
            is_closed = st.checkbox("This is a past/historical trade (already closed)")
            f_exit_date = None
            f_exit_price = None
            if is_closed:
                c_c1, c_c2 = st.columns(2)
                with c_c1:
                    f_exit_date = st.date_input("Exit Date", value=datetime.today())
                with c_c2:
                    f_exit_price = st.number_input("Exit Price (₹)", min_value=0.01, value=default_price, step=0.5)

            submit_trade = st.form_submit_button("Log Trade to Journal", type="primary", width="stretch")
            if submit_trade:
                clean_action = "BUY" if "BUY" in f_type else "SELL"
                exit_date_str = f_exit_date.strftime("%Y-%m-%d") if is_closed and f_exit_date else None
                t_ok, t_msg, new_tid = log_trade_service(
                    user_id=user_id,
                    ticker=f_ticker,
                    trade_type=clean_action,
                    entry_date=f_entry_date.strftime("%Y-%m-%d"),
                    entry_price=f_entry_price,
                    quantity=f_qty,
                    stop_loss=f_sl if f_sl > 0 else None,
                    target_price=f_tp if f_tp > 0 else None,
                    exit_date=exit_date_str,
                    exit_price=f_exit_price if is_closed else None,
                    strategy=f_strategy,
                    notes=f_notes
                )
                if t_ok:
                    st.success(t_msg)
                    st.rerun()
                else:
                    st.error(t_msg)

    # TAB 3: Analytics & Export
    with tab_analytics:
        st.subheader("📊 Trade Performance Analytics")
        if not summary["has_trades"]:
            st.info("No trading data available yet for performance analytics.")
        else:
            c_a1, c_a2 = st.columns(2)

            # P&L by Trade chart
            with c_a1:
                st.markdown("#### Realized P&L by Trade (₹)")
                df_trades = summary["df"]
                closed_df = df_trades[df_trades["status"].isin(["CLOSED_WIN", "CLOSED_LOSS", "CLOSED_EVEN"])]

                if not closed_df.empty:
                    bar_colors = ["#16a34a" if p >= 0 else "#dc2626" for p in closed_df["realized_pnl"]]
                    fig_pnl = go.Figure(data=[
                        go.Bar(
                            x=closed_df["ticker"] + " (#" + closed_df["trade_id"].astype(str) + ")",
                            y=closed_df["realized_pnl"],
                            marker_color=bar_colors,
                            text=closed_df["realized_pnl"].apply(lambda x: f"₹{x:+,.2f}"),
                            textposition='auto'
                        )
                    ])
                    fig_pnl.update_layout(
                        margin=dict(t=10, b=10, l=10, r=10),
                        xaxis_title="Trade",
                        yaxis_title="Realized P&L (₹)"
                    )
                    st.plotly_chart(fig_pnl, width="stretch")
                else:
                    st.info("No closed trades yet. Close open positions to see P&L bar analytics.")

            with c_a2:
                st.markdown("#### Strategy Performance Breakdown")
                strat_df = summary["strategy_breakdown"]
                if not strat_df.empty:
                    st.dataframe(
                        strat_df.style.format({
                            "Total_PnL": "₹{:,.2f}",
                            "Win_Rate_%": "{:.1f}%"
                        }),
                        width="stretch",
                        hide_index=True
                    )
                else:
                    st.info("Strategy breakdown will appear once trades are closed.")

            # Export CSV
            st.markdown("<hr style='margin: 20px 0;'>", unsafe_allow_html=True)
            csv_data = generate_journal_csv(summary["trades_list"])
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.download_button(
                label="📥 Export Trading Journal (.CSV)",
                data=csv_data,
                file_name=f"StockSense_Trading_Journal_{ts}.csv",
                mime="text/csv",
                help="Download all your logged trades and performance records as CSV."
            )


if __name__ == "__main__":
    main()
