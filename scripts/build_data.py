"""Download the public data behind the dashboard from FRED (no API key needed).

Writes data/retail_sales.csv (monthly, $ millions, seasonally adjusted), data/macro.csv,
data/ecommerce.csv and data/meta.json.
Run:  python scripts/build_data.py
"""

from __future__ import annotations

import io
import json
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"

# Census Monthly Retail Trade Survey via FRED: (series id, category, NAICS)
CATEGORIES = [
    ("RSMVPD", "Motor vehicles & parts", "441"),
    ("RSFHFS", "Furniture & home furnishings", "442"),
    ("RSEAS", "Electronics & appliances", "443"),
    ("RSBMGESD", "Building materials & garden", "444"),
    ("RSDBS", "Food & beverage stores", "445"),
    ("RSHPCS", "Health & personal care", "446"),
    ("RSGASS", "Gasoline stations", "447"),
    ("RSCCAS", "Clothing & accessories", "448"),
    ("RSSGHBMS", "Sporting goods, hobby, music & books", "451"),
    ("RSGCS", "General merchandise", "452"),
    ("RSMSR", "Miscellaneous store retailers", "453"),
    ("RSNSR", "Nonstore retailers (e-commerce)", "454"),
    ("RSFSDP", "Food services & drinking places", "722"),
]
TOTAL = ("RSAFS", "Total retail & food services", "44X72")
MACRO = {
    "CPIAUCSL": "CPI (all items)",
    "DSPIC96": "Real disposable personal income ($bn, 2017 dollars)",
    "PSAVERT": "Personal saving rate (%)",
    "UMCSENT": "Consumer sentiment (Univ. of Michigan)",
    "UNRATE": "Unemployment rate (%)",
}
ECOM = {"ECOMSA": "E-commerce sales ($ millions, quarterly)", "ECOMPCTSA": "E-commerce share of retail (%)"}


def fred(series_id: str) -> pd.Series:
    for attempt in range(4):
        try:
            r = requests.get(URL.format(series_id), timeout=30)
            r.raise_for_status()
            df = pd.read_csv(io.StringIO(r.text), parse_dates=["observation_date"], na_values=".")
            return df.set_index("observation_date")[series_id].astype(float)
        except Exception as exc:
            print(f"  {series_id} attempt {attempt + 1} failed: {exc}")
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(series_id)


def main():
    DATA.mkdir(exist_ok=True)
    sales = pd.DataFrame({name: fred(sid) for sid, name, _ in CATEGORIES + [TOTAL]})
    sales = sales.loc["2010-01-01":].dropna(how="all")
    sales.index.name = "date"
    sales.to_csv(DATA / "retail_sales.csv")

    macro = pd.DataFrame({name: fred(sid) for sid, name in MACRO.items()}).loc["2010-01-01":]
    macro.index.name = "date"
    macro.to_csv(DATA / "macro.csv")

    ecom = pd.DataFrame({name: fred(sid) for sid, name in ECOM.items()}).loc["2010-01-01":]
    ecom.index.name = "date"
    ecom.to_csv(DATA / "ecommerce.csv")

    pd.DataFrame(CATEGORIES + [TOTAL], columns=["fred_id", "category", "naics"]).to_csv(DATA / "categories.csv", index=False)
    meta = {
        "retail_through": str(sales.dropna().index.max().date()),
        "ecommerce_through": str(ecom.dropna().index.max().date()),
        "macro_through": {c: str(macro[c].dropna().index.max().date()) for c in macro},
        "built_on": str(date.today()),
        "source": "U.S. Census Bureau Monthly Retail Trade Survey and BEA/BLS/UMich series via FRED (St. Louis Fed)",
    }
    (DATA / "meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))
    print(sales.tail(2).T)


if __name__ == "__main__":
    main()
