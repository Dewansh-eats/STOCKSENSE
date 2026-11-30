"""
StockSense Financial Literacy Hub & Interactive Quizzes (UC06, UC07)
Adheres to CS3CO40 Software Engineering Specifications.
Provides structured learning content, interactive MCQs with instant feedback,
and persists student scores in SQLite Store D4 (quiz_results).
"""

from typing import Dict, Any, List, Optional
from database.db_manager import save_quiz_result, get_quiz_results

MODULES: Dict[str, Dict[str, Any]] = {
    "equity_basics": {
        "title": "Equity Basics & Market Fundamentals",
        "description": "Master the core building blocks of the stock market: shares, exchanges, market cap, and order types.",
        "icon": "📈",
        "estimated_read_time": "5 mins",
        "content": [
            {
                "section": "1. What is an Equity Share?",
                "text": (
                    "When you buy a share of a publicly listed company (such as TCS or Reliance), you become a fractional owner "
                    "of that corporation. As an equity holder, you are entitled to voting rights, capital appreciation (rising share price), "
                    "and periodic dividend payouts declared from company profits."
                )
            },
            {
                "section": "2. Primary vs. Secondary Markets",
                "text": (
                    "In the **Primary Market**, companies issue new shares to raise capital from the public for the first time via "
                    "an **Initial Public Offering (IPO)**. Once listed, these shares trade among retail and institutional investors "
                    "on the **Secondary Market** (such as the National Stock Exchange - NSE or Bombay Stock Exchange - BSE) without the company receiving cash for each trade."
                )
            },
            {
                "section": "3. Market Capitalization Categorization",
                "text": (
                    "Market Capitalization = *Total Outstanding Shares × Current Market Price*.\n"
                    "- **Large Cap:** Established leaders (Top 100 stocks, Market Cap > ₹20,000 Cr). High stability, steady dividends.\n"
                    "- **Mid Cap:** High-growth medium-sized enterprises (Rank 101–250). Higher growth potential with moderate risk.\n"
                    "- **Small Cap:** Early-stage or niche companies (Rank 251+). High growth potential but elevated volatility."
                )
            },
            {
                "section": "4. Order Types for Prudent Execution",
                "text": (
                    "- **Market Order:** Executes immediately at the best currently available market price.\n"
                    "- **Limit Order:** Executes only at your specified target price or better, protecting you from sudden slippage.\n"
                    "- **Stop-Loss Order:** Triggers an automatic sell when the price drops to a safety threshold, capping potential downside."
                )
            }
        ],
        "quiz": [
            {
                "id": "eb_q1",
                "question": "What does owning an equity share of a company represent?",
                "options": [
                    "A guaranteed monthly salary from the company",
                    "A loan made to the government",
                    "Fractional ownership in the company and rights to its residual profits",
                    "A fixed deposit insurance contract"
                ],
                "correct_index": 2,
                "explanation": "Equity shares represent proportionate fractional ownership in the company, entitling the owner to voting rights, dividends, and capital gains."
            },
            {
                "id": "eb_q2",
                "question": "Where does trading occur when investors buy and sell existing shares between themselves?",
                "options": [
                    "Primary Market",
                    "Secondary Market (NSE / BSE)",
                    "Debt Syndicate",
                    "Reserve Bank Auction"
                ],
                "correct_index": 1,
                "explanation": "The secondary market is where investors trade already-issued securities among themselves without company involvement."
            },
            {
                "id": "eb_q3",
                "question": "Which order type guarantees execution price rather than immediate execution speed?",
                "options": [
                    "Market Order",
                    "Limit Order",
                    "Immediate-or-Cancel (IOC) Order",
                    "At-the-Opening Order"
                ],
                "correct_index": 1,
                "explanation": "A Limit Order guarantees you buy/sell at your specified price or better, whereas a Market Order guarantees immediate execution at prevailing prices."
            },
            {
                "id": "eb_q4",
                "question": "How is a company's Market Capitalization computed?",
                "options": [
                    "Annual Net Profit divided by Total Employees",
                    "Total Outstanding Shares multiplied by Current Market Price",
                    "Total Debt plus Current Assets",
                    "Gross Annual Revenue multiplied by Book Value"
                ],
                "correct_index": 1,
                "explanation": "Market Capitalization is the total aggregate market value of a company, equal to total shares outstanding times the current market share price."
            }
        ]
    },
    "pe_valuation": {
        "title": "P/E Ratio & Fundamental Valuation",
        "description": "Demystify Price-to-Earnings, Earnings Per Share (EPS), and how to assess if a stock is cheap or expensive.",
        "icon": "⚖️",
        "estimated_read_time": "6 mins",
        "content": [
            {
                "section": "1. What is the P/E Ratio?",
                "text": (
                    "The **Price-to-Earnings (P/E) Ratio** is the most widely quoted valuation metric in finance. "
                    "It shows how much investors are willing to pay for every ₹1 of company earnings.\n\n"
                    "$$\\text{P/E Ratio} = \\frac{\\text{Current Market Price}}{\\text{Earnings Per Share (EPS)}}$$\n\n"
                    "For instance, if Infosys trades at ₹1,500 and its annual EPS is ₹60, its P/E ratio is $1500 / 60 = 25.0$."
                )
            },
            {
                "section": "2. Trailing vs. Forward P/E",
                "text": (
                    "- **Trailing P/E (TTM):** Calculated using actual historical net earnings over the past 12 months. Verifiable and objective.\n"
                    "- **Forward P/E:** Calculated using forecasted earnings for the upcoming fiscal year. Sensitive to analyst estimates and business cycles."
                )
            },
            {
                "section": "3. The Danger of Absolute P/E Comparisons",
                "text": (
                    "Never evaluate a P/E in isolation! A P/E of 30 might be cheap for an IT company growing at 25% annually, "
                    "whereas a P/E of 12 might be expensive for a sunset steel firm with declining revenue. "
                    "Always compare a stock's P/E against its **industry peer group** and **historical 5-year average**."
                )
            },
            {
                "section": "4. Complementary Valuation Multiples",
                "text": (
                    "- **Price-to-Book (P/B):** Useful for capital-heavy sectors like Banking & NBFCs.\n"
                    "- **PEG Ratio (P/E to Growth):** Relates P/E to annual EPS growth rate. A PEG < 1.0 often indicates undervalued growth."
                )
            }
        ],
        "quiz": [
            {
                "id": "pe_q1",
                "question": "If a stock trades at ₹2,000 and has an Earnings Per Share (EPS) of ₹50, what is its P/E ratio?",
                "options": [
                    "20.0",
                    "40.0",
                    "100.0",
                    "10.0"
                ],
                "correct_index": 1,
                "explanation": "P/E = Market Price / EPS = 2,000 / 50 = 40.0."
            },
            {
                "id": "pe_q2",
                "question": "Why is it flawed to directly compare the P/E ratio of a software firm with a public sector bank?",
                "options": [
                    "Banks are illegal to compare with IT companies",
                    "Different industries have drastically different capital requirements, growth rates, and margins",
                    "P/E ratios only exist for American companies",
                    "Software firms do not report earnings per share"
                ],
                "correct_index": 1,
                "explanation": "Different sectors operate under vastly distinct capital structures, profit margins, and growth expectations, making cross-industry P/E comparisons misleading."
            },
            {
                "id": "pe_q3",
                "question": "What does a PEG Ratio of less than 1.0 typically signify to a value investor?",
                "options": [
                    "The company has gone bankrupt",
                    "The stock may be undervalued relative to its expected earnings growth rate",
                    "The company has zero debt",
                    "The stock should be immediately sold"
                ],
                "correct_index": 1,
                "explanation": "A PEG ratio below 1.0 suggests that the company's valuation multiple is conservative given its strong earnings growth rate."
            }
        ]
    },
    "diversification_risk": {
        "title": "Diversification & Risk Management",
        "description": "Protect your capital with asset allocation, unsystematic vs. systematic risk, and portfolio rebalancing.",
        "icon": "🛡️",
        "estimated_read_time": "5 mins",
        "content": [
            {
                "section": "1. Why Diversification Matters",
                "text": (
                    "Nobel laureate Harry Markowitz termed diversification as *'the only free lunch in finance'*. "
                    "By spreading capital across non-correlated sectors (e.g. IT, Banking, Pharma, FMCG), you reduce overall portfolio volatility "
                    "without sacrificing long-term expected returns."
                )
            },
            {
                "section": "2. Systematic vs. Unsystematic Risk",
                "text": (
                    "- **Unsystematic Risk (Diversifiable):** Specific to an individual company or sector (e.g. CEO resignation, product recall). "
                    "This risk can be almost entirely eliminated by holding 15–20 diversified stocks across 5+ sectors.\n"
                    "- **Systematic Risk (Market-wide):** Macro factors affecting all assets (e.g. interest rate hikes, war, inflation). Cannot be diversified away."
                )
            },
            {
                "section": "3. The 10-15% Rule of Thumb",
                "text": (
                    "A disciplined retail investor should avoid allocating more than **10% to 15%** of their total portfolio to any single stock, "
                    "and no more than **25% to 30%** to any single sector. This guards against catastrophic single-event drawdowns."
                )
            }
        ],
        "quiz": [
            {
                "id": "dr_q1",
                "question": "Which type of financial risk can be substantially mitigated by holding a diversified portfolio of 15-20 stocks across different sectors?",
                "options": [
                    "Systematic Risk (Macroeconomic shocks)",
                    "Unsystematic Risk (Company-specific risk)",
                    "Global Currency Devaluation Risk",
                    "Sovereign Interest Rate Risk"
                ],
                "correct_index": 1,
                "explanation": "Unsystematic (company-specific or sector-specific) risk can be diversified away, whereas systematic risk affects the entire market."
            },
            {
                "id": "dr_q2",
                "question": "If an investor puts 80% of their total wealth into a single tech stock, what rule of prudent portfolio construction have they broken?",
                "options": [
                    "Sector & Single-Stock Allocation Cap (Over-concentration risk)",
                    "The Dividend Yield Principle",
                    "The High-Frequency Arbitrage Rule",
                    "The Book Value Constraint"
                ],
                "correct_index": 0,
                "explanation": "Allocating 80% to one stock exposes the investor to extreme concentration risk, violating prudent single-stock limits (10-15%)."
            }
        ]
    },
    "technical_52w": {
        "title": "Reading 52-Week Ranges & Price Action",
        "description": "Understand 52-week highs, lows, price channels, and behavioral biases like price anchoring.",
        "icon": "📊",
        "estimated_read_time": "5 mins",
        "content": [
            {
                "section": "1. What is the 52-Week Range?",
                "text": (
                    "The **52-Week Range** records the highest and lowest price at which a stock has traded over the preceding 52 weeks (one full year). "
                    "It acts as a primary barometer for long-term price action and market sentiment."
                )
            },
            {
                "section": "2. Beware of the 'Anchoring Bias' (Falling Knives)",
                "text": (
                    "Many beginner investors assume that because a stock dropped from ₹2,000 to ₹1,000 (near its 52-week low), it must be 'cheap'. "
                    "If the company's fundamentals, debt levels, or governance have deteriorated, a stock near its 52-week low can easily fall another 50%!"
                )
            },
            {
                "section": "3. 52-Week High Breakouts",
                "text": (
                    "Contrary to intuition, stocks hitting fresh 52-week highs often continue to outperform because new highs signify institutional accumulation, "
                    "earnings surprise, and the absence of overhead resistance from trapped sellers."
                )
            }
        ],
        "quiz": [
            {
                "id": "tech_q1",
                "question": "What psychological trap causes investors to buy a deteriorating company simply because its price dropped 60% from its 52-week high?",
                "options": [
                    "Anchoring Bias (Falling Knife Fallacy)",
                    "Confirmation Bias",
                    "Survivorship Bias",
                    "Hindsight Bias"
                ],
                "correct_index": 0,
                "explanation": "Anchoring bias causes traders to fixate on the peak price as 'fair value', ignoring deteriorated fundamentals."
            },
            {
                "id": "tech_q2",
                "question": "Why do institutional analysts pay close attention when a stock breaks out above its previous 52-week high on high trading volume?",
                "options": [
                    "It means the stock is automatically shut down by SEBI",
                    "It indicates strong underlying demand and absence of overhead supply from trapped sellers",
                    "It guarantees the stock will crash within 24 hours",
                    "It means the company has canceled all dividend programs"
                ],
                "correct_index": 1,
                "explanation": "A high-volume breakout above 52-week highs indicates robust institutional buying pressure and positive momentum."
            }
        ]
    },
    "corporate_actions_delisting": {
        "title": "Corporate Actions, Mergers & Delisting",
        "description": "Understand what happens during delisting, stock splits, bonus issues, buybacks, and investor rights.",
        "icon": "🏢",
        "estimated_read_time": "6 mins",
        "content": [
            {
                "section": "1. What is Delisting from the Stock Market?",
                "text": (
                    "**Delisting** is the permanent removal of a listed company's shares from a stock exchange (such as the NSE or BSE). "
                    "Once delisted, public trading of the stock on exchange order books ceases entirely.\n\n"
                    "- **Voluntary Delisting:** The company promoters or parent entity choose to take the company private (e.g. buying back public shares via SEBI's Reverse Book Building process).\n"
                    "- **Compulsory Delisting:** The stock exchange forcibly removes the company due to non-compliance with listing norms, prolonged trading suspension, financial fraud, or insolvency/bankruptcy (IBC proceedings)."
                )
            },
            {
                "section": "2. What Happens to Shareholders & Their Shares Upon Delisting?",
                "text": (
                    "- **You Still Own the Shares:** Delisting does **not** erase your fractional ownership. The shares remain in your Demat account as unlisted equity.\n"
                    "- **Loss of Exchange Liquidity:** You cannot execute standard buy/sell market or limit orders through your broker app.\n"
                    "- **Exit Window in Voluntary Delisting:** Promoters must provide an exit window (under SEBI regulations, remaining public shareholders can tender shares at the discovered delisting price for at least 1 year).\n"
                    "- **Compulsory Delisting Outcome:** Promoters are mandated to purchase shares at a fair value evaluated by independent valuers. However, if the firm is insolvent, recovery can be minimal.\n"
                    "- **Off-Market / OTC Trading:** Unlisted shares can only be sold privately through unlisted share portals or via off-market Delivery Instruction Slips (DIS)."
                )
            },
            {
                "section": "3. Stock Splits vs. Bonus Shares",
                "text": (
                    "- **Stock Split:** The face value is divided (e.g., a 10-for-1 split turns one ₹10 face value share into ten ₹1 face value shares). Stock price drops proportionately, but total invested value stays identical.\n"
                    "- **Bonus Shares:** Free additional shares issued from accumulated company reserves (e.g., 1:1 bonus). Face value remains unchanged."
                )
            }
        ],
        "quiz": [
            {
                "id": "cad_q1",
                "question": "What happens to retail investors' shares in their Demat account if a company gets delisted from the stock exchange?",
                "options": [
                    "The shares are deleted and their cash balance becomes zero automatically",
                    "Shareholders retain legal equity ownership, but shares lose exchange liquidity and become unlisted private shares",
                    "The shares automatically convert into Reserve Bank of India fixed deposits",
                    "The government freezes all investor bank accounts"
                ],
                "correct_index": 1,
                "explanation": "Delisting eliminates public trading liquidity on the exchange, but shareholders legally remain owners of unlisted shares in their Demat account."
            },
            {
                "id": "cad_q2",
                "question": "In a voluntary delisting under SEBI regulations in India, how is the exit price for public shareholders determined?",
                "options": [
                    "It is fixed unilaterally by the company's CEO without voting",
                    "Through Reverse Book Building (RBB), where public shareholders tender shares at their desired exit price",
                    "It is automatically set to the 52-week low price",
                    "By an arbitrary auction conducted by the state government"
                ],
                "correct_index": 1,
                "explanation": "Under SEBI delisting regulations, voluntary delisting uses Reverse Book Building (RBB) to discover a market-driven exit price from public tenders."
            },
            {
                "id": "cad_q3",
                "question": "How does a 1:1 Bonus Share issue fundamentally differ from a 1:2 Stock Split?",
                "options": [
                    "Bonus shares capitalize company reserves without altering the Face Value, whereas a Stock Split reduces the share's Face Value",
                    "Bonus shares reduce the company's total market cap by 50%",
                    "Stock splits deposit cash directly into the investor's bank account",
                    "There is no legal or financial difference between them"
                ],
                "correct_index": 0,
                "explanation": "Bonus shares are funded from the company's free reserves while keeping the Face Value constant; a Stock Split divides the nominal Face Value of each share."
            }
        ]
    }
}


def get_all_topics() -> List[Dict[str, Any]]:
    """Return list of available educational topics."""
    topics = []
    for topic_id, data in MODULES.items():
        topics.append({
            "id": topic_id,
            "title": data["title"],
            "description": data["description"],
            "icon": data["icon"],
            "estimated_read_time": data["estimated_read_time"],
            "question_count": len(data["quiz"])
        })
    return topics


def get_topic_detail(topic_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full content and quiz for a specific topic."""
    return MODULES.get(topic_id)


def evaluate_quiz(topic_id: str, submitted_answers: Dict[str, int]) -> Dict[str, Any]:
    """
    Grade user responses to an interactive topic quiz.
    submitted_answers format: {question_id: selected_option_index}
    """
    topic_data = MODULES.get(topic_id)
    if not topic_data:
        return {"error": "Invalid topic"}

    quiz = topic_data["quiz"]
    total = len(quiz)
    correct_count = 0
    feedback = []

    for q in quiz:
        qid = q["id"]
        chosen = submitted_answers.get(qid)
        is_correct = (chosen == q["correct_index"])
        if is_correct:
            correct_count += 1

        feedback.append({
            "id": qid,
            "question": q["question"],
            "options": q["options"],
            "selected_index": chosen,
            "correct_index": q["correct_index"],
            "is_correct": is_correct,
            "explanation": q["explanation"]
        })

    score_pct = round((correct_count / total * 100.0), 1) if total > 0 else 0.0

    return {
        "topic_id": topic_id,
        "topic_title": topic_data["title"],
        "score": correct_count,
        "total": total,
        "percentage": score_pct,
        "feedback": feedback
    }


def record_quiz_completion(user_id: int, topic_title: str, score: int, total: int) -> int:
    """Store quiz attempt in Store D4 quiz_results."""
    return save_quiz_result(user_id, topic_title, score, total)


def get_user_learning_profile(user_id: int) -> Dict[str, Any]:
    """Summarize user's quiz history and mastery level."""
    results = get_quiz_results(user_id)
    total_quizzes = len(results)
    if total_quizzes == 0:
        return {
            "total_quizzes": 0,
            "avg_score_pct": 0.0,
            "badge": "Beginner Student",
            "history": []
        }

    total_pct = sum([(r["score"] / r["total_questions"] * 100.0) for r in results if r["total_questions"] > 0])
    avg_pct = round(total_pct / total_quizzes, 1)

    if avg_pct >= 90.0 and total_quizzes >= 3:
        badge = "🏆 Financial Wizard"
    elif avg_pct >= 75.0:
        badge = "🥈 Pro Portfolio Analyst"
    elif avg_pct >= 50.0:
        badge = "🥉 Financial Explorer"
    else:
        badge = "🌱 Novice Investor"

    return {
        "total_quizzes": total_quizzes,
        "avg_score_pct": avg_pct,
        "badge": badge,
        "history": results
    }
