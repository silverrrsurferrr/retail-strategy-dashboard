"""Market analysis for the retail strategy dashboard (UI-free so it can be tested)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
TOTAL = "Total retail & food services"
ONLINE = "Nonstore retailers (e-commerce)"
BASE = pd.Timestamp("2019-12-01")  # pre-pandemic anchor: trailing-12-months to Dec 2019


def load():
    sales = pd.read_csv(DATA / "retail_sales.csv", index_col="date", parse_dates=True)
    macro = pd.read_csv(DATA / "macro.csv", index_col="date", parse_dates=True)
    ecom = pd.read_csv(DATA / "ecommerce.csv", index_col="date", parse_dates=True)
    meta = json.loads((DATA / "meta.json").read_text())
    return sales, macro, ecom, meta


def ttm(sales: pd.DataFrame) -> pd.DataFrame:
    """Trailing-twelve-month sales ($ millions); removes seasonality and month-to-month noise."""
    return sales.rolling(12).sum().dropna(how="all")


def deflate(df: pd.DataFrame, cpi: pd.Series) -> pd.DataFrame:
    """Convert TTM nominal sales to constant dollars of the latest month using the 12-month average CPI."""
    cpi12 = cpi.reindex(df.index.union(cpi.index)).ffill().rolling(12).mean().reindex(df.index)
    return df.mul(cpi12.iloc[-1] / cpi12, axis=0)


def cagr(df: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    years = (end - start).days / 365.25
    return (df.loc[end] / df.loc[start]) ** (1 / years) - 1


def category_table(sales: pd.DataFrame, cpi: pd.Series) -> pd.DataFrame:
    nom = ttm(sales)
    real = deflate(nom, cpi)
    last = nom.index[-1]
    yr1 = last - pd.DateOffset(years=1)
    yr3 = last - pd.DateOffset(years=3)
    share = nom.div(nom[TOTAL], axis=0)
    out = pd.DataFrame({
        "ttm_sales_bn": nom.loc[last] / 1e3,
        "share": share.loc[last],
        "share_change_pp": (share.loc[last] - share.loc[BASE]) * 100,
        "growth_yoy": nom.loc[last] / nom.loc[yr1] - 1,
        "real_growth_yoy": real.loc[last] / real.loc[yr1] - 1,
        "cagr_3y": cagr(nom, yr3, last),
        "real_cagr_3y": cagr(real, yr3, last),
        "real_cagr_since_2019": cagr(real, BASE, last),
    })
    # Momentum: last 3 months vs same 3 months a year earlier (nominal, seasonally adjusted)
    recent = sales.iloc[-3:].sum()
    prior = sales.loc[sales.index[-3] - pd.DateOffset(years=1): sales.index[-1] - pd.DateOffset(years=1)].sum()
    out["momentum_3m_yoy"] = recent / prior - 1
    return out


def quadrant(row: pd.Series, share_cut: float, growth_cut: float) -> str:
    big = row["share"] >= share_cut
    fast = row["real_cagr_since_2019"] >= growth_cut
    return {(True, True): "Scale & growth", (False, True): "Emerging growth",
            (True, False): "Mature core", (False, False): "Structural decline"}[(big, fast)]


def ecommerce_projection(ecom: pd.DataFrame, start: str = "2022-01-01", horizon: str = "2030-10-01"):
    """Linear trend in e-commerce share of retail since the post-pandemic normalisation."""
    s = ecom["E-commerce share of retail (%)"].dropna()
    fit = s.loc[start:]
    x = np.asarray((fit.index - fit.index[0]).days, dtype=float) / 365.25
    slope, intercept = np.polyfit(x, fit.values, 1)
    resid = fit.values - (intercept + slope * x)
    se = resid.std(ddof=2)
    future = pd.date_range(s.index[-1] + pd.offsets.QuarterBegin(startingMonth=1), horizon, freq="QS")
    fx = np.asarray((future - fit.index[0]).days, dtype=float) / 365.25
    proj = pd.DataFrame({"projection": intercept + slope * fx}, index=future)
    proj["low"] = proj["projection"] - 2 * se - 0.25 * slope * (fx - x[-1])
    proj["high"] = proj["projection"] + 2 * se + 0.25 * slope * (fx - x[-1])
    return s, proj, slope


def market_projection(current: float, growth: float, years: int) -> np.ndarray:
    return current * (1 + growth) ** np.arange(years + 1)


def opportunity(table: pd.DataFrame, core: str, adjacency: str | None, revenue_bn: float, online_mix: float,
                online_target: float, adjacency_share: float, years: int, inflation: float) -> dict:
    """Revenue bridge for the client from today to the end year (all $bn, nominal).

    * Status quo: store sales grow with the core category's store sales; online sales grow with the
      e-commerce market. Both use the 3-year real CAGR plus the inflation assumption.
    * Channel pivot: online sales grow fast enough to reach `online_target` of total revenue, while
      store sales stay on the status quo path.
    * Adjacency: the client reaches `adjacency_share` of an adjacent category's projected store sales.
    """
    g_core = table.loc[core, "real_cagr_3y"] + inflation
    g_online = table.loc[ONLINE, "real_cagr_3y"] + inflation
    store0, online0 = revenue_bn * (1 - online_mix), revenue_bn * online_mix
    store_end = store0 * (1 + g_core) ** years
    online_end = online0 * (1 + g_online) ** years
    status_quo = store_end + online_end

    pivot_online = max(online_target / (1 - online_target) * store_end, online_end)
    pivot_gain = pivot_online - online_end
    required_online_cagr = (pivot_online / online0) ** (1 / years) - 1 if online0 > 0 else np.nan

    adj_gain, adj_market_end, g_adj = 0.0, np.nan, np.nan
    if adjacency:
        g_adj = table.loc[adjacency, "real_cagr_3y"] + inflation
        adj_market_end = table.loc[adjacency, "ttm_sales_bn"] * (1 + g_adj) ** years
        adj_gain = adjacency_share * adj_market_end

    return {
        "today": revenue_bn, "g_core": g_core, "g_online": g_online, "g_adj": g_adj,
        "store_end": store_end, "online_end": online_end, "status_quo": status_quo,
        "status_quo_cagr": (status_quo / revenue_bn) ** (1 / years) - 1,
        "pivot_gain": pivot_gain, "required_online_cagr": required_online_cagr,
        "adjacency_gain": adj_gain, "adjacency_market_end": adj_market_end,
        "with_levers": status_quo + pivot_gain + adj_gain,
        "market_share_core": store0 / table.loc[core, "ttm_sales_bn"],
    }


def macro_snapshot(macro: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for col in macro.columns:
        s = macro[col].dropna()
        last, prev = s.iloc[-1], s.loc[: s.index[-1] - pd.DateOffset(years=1)].iloc[-1]
        avg = s.loc["2015-01-01":"2019-12-31"].mean()
        rows[col] = {"latest": last, "as_of": s.index[-1], "year_ago": prev, "pre_covid_avg": avg}
    df = pd.DataFrame(rows).T
    cpi = macro["CPI (all items)"].dropna()
    df.loc["CPI (all items)", "inflation_yoy"] = cpi.iloc[-1] / cpi.iloc[-13] - 1
    return df
