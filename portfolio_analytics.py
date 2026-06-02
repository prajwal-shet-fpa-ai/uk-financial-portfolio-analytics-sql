"""
UK Financial Portfolio Analytics in SQL
========================================
A SQL-based analytical tool over a SQLite database (finance.db) containing two
parallel UK finance datasets — listed-supermarket financials (FY2022-2025) and a
20-company UK SME credit panel — plus a sectors lookup table that enriches the
SME data with risk-band, payment-day and regulator information.

Each section frames a real credit-analyst question and answers it with SQL.
Run this file to see the output of every query printed to the terminal.

Author: Prajwal Shet
GitHub: github.com/prajwal-shet-fpa-ai
"""

import sqlite3
import pandas as pd


# ============================================================
# CONNECT TO DATABASE
# ============================================================
conn = sqlite3.connect("finance.db")


# ============================================================
# SECTION 1: BUILD THE SECTORS LOOKUP TABLE
# ------------------------------------------------------------
# In real databases, descriptive sector metadata lives in its own table.
# This avoids repeating risk-band labels on every SME row and lets us join
# in extra context (payment days, regulators) without redesigning the
# main table. The sectors_data below is a credit-analyst's view of how
# each UK industry behaves on average.
# ============================================================
sectors_data = pd.DataFrame({
    "sector": ["Manufacturing", "Logistics", "Food & Bev", "Retail",
               "Healthcare", "Construction", "Technology", "Wholesale", "Services"],
    "risk_band": ["Medium", "Medium", "High", "Medium-High",
                  "Medium", "High", "Low", "Medium-High", "Low"],
    "typical_payment_days": [60, 45, 30, 30, 45, 90, 30, 60, 30],
    "regulator": ["HSE", "DVSA", "FSA", "FCA",
                  "CQC", "HSE", "FCA", "FCA", "FCA"]
})
sectors_data.to_sql("sectors", conn, if_exists="replace", index=False)
print("Sectors lookup table created.\n")


# ============================================================
# SECTION 2: SUPERMARKET SECTOR ANALYSIS
# ============================================================

# ------------------------------------------------------------
# Q1: Which year was the worst for each supermarket on operating margin?
# Pulls every row and ranks them top-to-bottom by margin — answers the
# basic credit-monitor question "is profitability eroding?"
# ------------------------------------------------------------
query = """
SELECT 
    company,
    fiscal_year,
    revenue_m,
    operating_profit_m,
    ROUND(operating_profit_m * 100.0 / revenue_m, 2) AS operating_margin_pct
FROM supermarkets
ORDER BY operating_margin_pct ASC
LIMIT 5
"""
result = pd.read_sql(query, conn)
print("Q1: Five worst supermarket-years on operating margin")
print(result)
print()


# ------------------------------------------------------------
# Q2: Per-company financial profile across the four years
# Average / max / min revenue plus average operating margin — the
# "tell me about this company at a glance" summary.
# ------------------------------------------------------------
query = """
SELECT 
    company,
    COUNT(*) AS years_of_data,
    AVG(revenue_m) AS avg_revenue,
    MAX(revenue_m) AS max_revenue,
    MIN(revenue_m) AS min_revenue,
    ROUND(AVG(operating_profit_m * 100.0 / revenue_m), 2) AS avg_op_margin_pct
FROM supermarkets
GROUP BY company
ORDER BY avg_op_margin_pct DESC
"""
result = pd.read_sql(query, conn)
print("Q2: Per-company financial summary")
print(result)
print()
# FINDING: M&S leads on operating margin (~5.3%) despite being the smallest
# by revenue. Tesco's margin is mid-range (~3.7%) on the largest revenue base.
# Sainsbury's sits between the two on size but bottom on margin (~2.8%).
# Different business models, different margins — exactly what a credit
# committee wants to see surfaced.


# ------------------------------------------------------------
# Q3: Total operating profit pool per company
# Margin tells one story, absolute profit tells another. Tesco's small-margin
# business throws off the largest absolute profit pool — relevant when a
# lender sizes loan capacity against earnings.
# ------------------------------------------------------------
query = """
SELECT 
    company,
    SUM(operating_profit_m) AS total_operating_profit,
    SUM(revenue_m) AS total_revenue
FROM supermarkets
GROUP BY company
ORDER BY total_operating_profit DESC
"""
result = pd.read_sql(query, conn)
print("Q3: Total operating profit pool by company")
print(result)
print()


# ============================================================
# SECTION 3: SME PORTFOLIO RISK ANALYSIS
# ============================================================

# ------------------------------------------------------------
# Q4: Companies failing the basic liquidity threshold
# Current ratio < 1.0 means a business cannot cover short-term liabilities
# with short-term assets. These are first-pass review cases.
# ------------------------------------------------------------
query = """
SELECT 
    company_name,
    sector,
    revenue,
    ROUND(current_assets * 1.0 / current_liabilities, 2) AS current_ratio
FROM smes
WHERE (current_assets * 1.0 / current_liabilities) < 1.0
ORDER BY current_ratio ASC
"""
result = pd.read_sql(query, conn)
print("Q4: SMEs with sub-1.0 current ratio (liquidity stress)")
print(result)
print()


# ------------------------------------------------------------
# Q5: Companies with double trouble — high leverage AND weak debt service
# debt-to-equity above 3.0 (heavy leverage) AND interest coverage below 2.0
# (struggling to service it). This is the classic distress profile.
# ------------------------------------------------------------
query = """
SELECT 
    company_name,
    sector,
    revenue,
    ROUND(total_debt * 1.0 / total_equity, 2) AS debt_to_equity,
    ROUND(operating_profit * 1.0 / interest_expense, 2) AS interest_coverage
FROM smes
WHERE (total_debt * 1.0 / total_equity) > 3.0
  AND (operating_profit * 1.0 / interest_expense) < 2.0
ORDER BY debt_to_equity DESC
"""
result = pd.read_sql(query, conn)
print("Q5: SMEs with high leverage AND weak debt service")
print(result)
print()
# FINDING: A short, very specific list of priority-review companies. In a
# real credit committee these are the names that go to manual deep-dive.


# ============================================================
# SECTION 4: JOINED ANALYSIS — SECTOR RISK BANDS
# ============================================================

# ------------------------------------------------------------
# Q6: Portfolio shape by risk band
# Joining the SME table to the sectors lookup table — how the 20-company
# panel is distributed across risk bands by count and revenue.
# ------------------------------------------------------------
query = """
SELECT 
    sectors.risk_band,
    COUNT(*) AS num_companies,
    SUM(smes.revenue) AS total_revenue,
    ROUND(AVG(smes.revenue), 2) AS avg_revenue
FROM smes
INNER JOIN sectors 
    ON smes.sector = sectors.sector
GROUP BY sectors.risk_band
ORDER BY total_revenue DESC
"""
result = pd.read_sql(query, conn)
print("Q6: Portfolio shape by risk band")
print(result)
print()


# ------------------------------------------------------------
# Q7: Does risk-band classification actually predict financial profile?
# The key analytical question. We aggregate margin and leverage by
# risk band — if the lookup table's assignments are sensible, "High" risk
# bands should show lower margins and higher leverage.
# ------------------------------------------------------------
query = """
SELECT 
    sectors.risk_band,
    ROUND(AVG(smes.operating_profit * 100.0 / smes.revenue), 2) AS avg_op_margin_pct,
    ROUND(AVG(smes.total_debt * 1.0 / smes.total_equity), 2) AS avg_debt_to_equity,
    COUNT(*) AS num_companies
FROM smes
INNER JOIN sectors 
    ON smes.sector = sectors.sector
GROUP BY sectors.risk_band
ORDER BY avg_op_margin_pct DESC
"""
result = pd.read_sql(query, conn)
print("Q7: Profitability and leverage by risk band")
print(result)
print()
# FINDING: Risk-band labels correctly predict margin and leverage in the
# data. Low risk sectors averaged ~17% operating margin and 0.33 debt-to-equity;
# High risk sectors at ~7.7% / 4.1 — an order-of-magnitude spread that
# justifies different credit pricing across the segments.


# ------------------------------------------------------------
# Q8: High-risk-band SMEs ranked by revenue (the "biggest names in the
# danger zone" list — useful for a portfolio manager doing concentration
# review)
# ------------------------------------------------------------
query = """
SELECT 
    smes.company_name,
    smes.sector,
    sectors.risk_band,
    smes.revenue,
    smes.total_debt,
    ROUND(smes.total_debt * 1.0 / smes.total_equity, 2) AS debt_to_equity
FROM smes
INNER JOIN sectors 
    ON smes.sector = sectors.sector
WHERE sectors.risk_band = 'High'
ORDER BY smes.revenue DESC
"""
result = pd.read_sql(query, conn)
print("Q8: High-risk-band SMEs ranked by revenue")
print(result)
print()


# ============================================================
# CLOSE CONNECTION
# ============================================================
conn.close()
print("Analysis complete. Connection closed.")