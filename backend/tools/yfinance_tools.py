import logging
from typing import Dict, Any, Optional
import yfinance as yf

logger = logging.getLogger(__name__)

def clean_value(val: Any) -> Any:
    """Safely format numbers, handling NaN / None."""
    if val is None:
        return "N/A"
    try:
        import numpy as np
        if np.isnan(val):
            return "N/A"
    except Exception:
        pass
    if isinstance(val, (int, float)):
        return round(val, 2)
    return str(val)

def fetch_financial_overview(ticker: str) -> Dict[str, Any]:
    """Fetch high-level company profile and key valuation multiples."""
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
        
        overview = {
            "ticker": ticker.upper(),
            "shortName": info.get("shortName", ticker.upper()),
            "longName": info.get("longName", info.get("shortName", ticker.upper())),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "country": info.get("country", "N/A"),
            "website": info.get("website", "N/A"),
            "summary": info.get("longBusinessSummary", "No summary available."),
            "currency": info.get("currency", "USD"),
            "currentPrice": clean_value(info.get("currentPrice", info.get("regularMarketPrice"))),
            "targetMeanPrice": clean_value(info.get("targetMeanPrice")),
            "recommendationKey": info.get("recommendationKey", "N/A"),
            "numberOfAnalystOpinions": info.get("numberOfAnalystOpinions", "N/A"),
            
            # Valuation Metrics
            "marketCap": clean_value(info.get("marketCap")),
            "enterpriseValue": clean_value(info.get("enterpriseValue")),
            "trailingPE": clean_value(info.get("trailingPE")),
            "forwardPE": clean_value(info.get("forwardPE")),
            "pegRatio": clean_value(info.get("pegRatio")),
            "priceToBook": clean_value(info.get("priceToBook")),
            "priceToSalesTrailing12Months": clean_value(info.get("priceToSalesTrailing12Months")),
            "enterpriseToRevenue": clean_value(info.get("enterpriseToRevenue")),
            "enterpriseToEbitda": clean_value(info.get("enterpriseToEbitda")),
            
            # Profitability & Operating Efficiency
            "profitMargins": clean_value(info.get("profitMargins")),
            "operatingMargins": clean_value(info.get("operatingMargins")),
            "grossMargins": clean_value(info.get("grossMargins")),
            "returnOnAssets": clean_value(info.get("returnOnAssets")),
            "returnOnEquity": clean_value(info.get("returnOnEquity")),
            "revenuePerShare": clean_value(info.get("revenuePerShare")),
            "trailingEps": clean_value(info.get("trailingEps")),
            "forwardEps": clean_value(info.get("forwardEps")),
            
            # Financial Health / Liquidity
            "totalCash": clean_value(info.get("totalCash")),
            "totalDebt": clean_value(info.get("totalDebt")),
            "debtToEquity": clean_value(info.get("debtToEquity")),
            "currentRatio": clean_value(info.get("currentRatio")),
            "quickRatio": clean_value(info.get("quickRatio")),
            "freeCashflow": clean_value(info.get("freeCashflow")),
            "operatingCashflow": clean_value(info.get("operatingCashflow")),
            
            # Market Performance
            "52WeekHigh": clean_value(info.get("fiftyTwoWeekHigh")),
            "52WeekLow": clean_value(info.get("fiftyTwoWeekLow")),
            "52WeekChange": clean_value(info.get("52WeekChange")),
            "beta": clean_value(info.get("beta")),
            "dividendYield": clean_value(info.get("dividendYield")),
        }
        return overview
    except Exception as e:
        logger.error(f"Error fetching overview for {ticker}: {e}")
        return {"ticker": ticker.upper(), "error": str(e)}

def fetch_financial_statements(ticker: str) -> Dict[str, Any]:
    """Fetch annual historical income statement, balance sheet, and cash flow data."""
    try:
        t = yf.Ticker(ticker)
        statements = {"years": [], "income_statement": {}, "balance_sheet": {}, "cash_flow": {}}
        
        # 1. Income Statement
        fin = t.financials
        if fin is not None and not fin.empty:
            cols = [str(c.year) if hasattr(c, 'year') else str(c)[:4] for c in fin.columns[:4]]
            statements["years"] = cols
            
            for key in ["Total Revenue", "Operating Revenue", "Gross Profit", "Operating Income", "Net Income", "EBITDA"]:
                if key in fin.index:
                    statements["income_statement"][key] = {
                        cols[i]: clean_value(fin.loc[key].iloc[i]) for i in range(min(len(cols), len(fin.columns)))
                    }
        
        # 2. Balance Sheet
        bs = t.balance_sheet
        if bs is not None and not bs.empty:
            bs_cols = [str(c.year) if hasattr(c, 'year') else str(c)[:4] for c in bs.columns[:4]]
            for key in ["Total Assets", "Total Liabilities Net Minority Interest", "Total Debt", "Cash And Cash Equivalents", "Stockholders Equity"]:
                if key in bs.index:
                    statements["balance_sheet"][key] = {
                        bs_cols[i]: clean_value(bs.loc[key].iloc[i]) for i in range(min(len(bs_cols), len(bs.columns)))
                    }
                    
        # 3. Cash Flow
        cf = t.cashflow
        if cf is not None and not cf.empty:
            cf_cols = [str(c.year) if hasattr(c, 'year') else str(c)[:4] for c in cf.columns[:4]]
            for key in ["Operating Cash Flow", "Capital Expenditure", "Free Cash Flow"]:
                if key in cf.index:
                    statements["cash_flow"][key] = {
                        cf_cols[i]: clean_value(cf.loc[key].iloc[i]) for i in range(min(len(cf_cols), len(cf.columns)))
                    }
                    
        return statements
    except Exception as e:
        logger.error(f"Error fetching statements for {ticker}: {e}")
        return {"error": str(e)}

def fetch_chart_data(ticker: str) -> Dict[str, Any]:
    """Fetch 1-year daily price history and 4-year annual revenue & margin trajectories for charts."""
    try:
        import pandas as pd
        t = yf.Ticker(ticker)

        # 1. Price History (1y)
        hist = t.history(period="1y")
        price_dates = []
        close_prices = []
        volumes = []

        if hist is not None and not hist.empty:
            for idx, row in hist.iterrows():
                date_str = idx.strftime("%b %d, %Y") if hasattr(idx, 'strftime') else str(idx)[:10]
                price_dates.append(date_str)
                close_prices.append(round(float(row['Close']), 2))
                volumes.append(int(row['Volume']))

        # 2. Annual Financials & Margins (chronological order)
        fin = t.financials
        years = []
        revenues = []
        gross_profits = []
        operating_incomes = []
        net_incomes = []
        gross_margins = []
        operating_margins = []
        net_margins = []

        if fin is not None and not fin.empty:
            cols = list(fin.columns[:4])
            cols.reverse()  # Sort from oldest to newest
            for c in cols:
                yr_str = str(c.year) if hasattr(c, 'year') else str(c)[:4]
                years.append(yr_str)

                rev = fin.loc["Total Revenue", c] if "Total Revenue" in fin.index else 0
                gp = fin.loc["Gross Profit", c] if "Gross Profit" in fin.index else 0
                op = fin.loc["Operating Income", c] if "Operating Income" in fin.index else 0
                ni = fin.loc["Net Income", c] if "Net Income" in fin.index else 0

                rev_val = float(rev) if rev and not pd.isna(rev) else 0.0
                gp_val = float(gp) if gp and not pd.isna(gp) else 0.0
                op_val = float(op) if op and not pd.isna(op) else 0.0
                ni_val = float(ni) if ni and not pd.isna(ni) else 0.0

                # In billions USD
                revenues.append(round(rev_val / 1e9, 2))
                gross_profits.append(round(gp_val / 1e9, 2))
                operating_incomes.append(round(op_val / 1e9, 2))
                net_incomes.append(round(ni_val / 1e9, 2))

                # Profitability Margins %
                gm = round((gp_val / rev_val) * 100, 1) if rev_val > 0 else 0.0
                om = round((op_val / rev_val) * 100, 1) if rev_val > 0 else 0.0
                nm = round((ni_val / rev_val) * 100, 1) if rev_val > 0 else 0.0

                gross_margins.append(gm)
                operating_margins.append(om)
                net_margins.append(nm)

        info = t.info or {}
        return {
            "price_history": {
                "dates": price_dates,
                "prices": close_prices,
                "volumes": volumes,
                "currency": info.get("currency", "USD")
            },
            "financial_trends": {
                "years": years,
                "revenues_billions": revenues,
                "gross_profits_billions": gross_profits,
                "operating_incomes_billions": operating_incomes,
                "net_incomes_billions": net_incomes,
                "gross_margins": gross_margins,
                "operating_margins": operating_margins,
                "net_margins": net_margins
            }
        }
    except Exception as e:
        logger.error(f"Error fetching chart data for {ticker}: {e}")
        return {
            "price_history": {"dates": [], "prices": [], "volumes": [], "currency": "USD"},
            "financial_trends": {"years": [], "revenues_billions": [], "gross_margins": [], "operating_margins": [], "net_margins": []}
        }
