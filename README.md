# Retail Growth Strategy Dashboard: a mock consulting engagement

**An executive dashboard that diagnoses the $8.7 trillion US retail market and sizes growth options for a store-based retailer, built entirely on public Census and Federal Reserve data.**

**[▶ Open the live app](https://retail-growth-strategy.streamlit.app)** · Built with Python, Streamlit and Plotly · Data: US Census Bureau, BLS, BEA, University of Michigan (via FRED)

![Executive summary](docs/executive-summary.png)

---

## The engagement

**Client (illustrative):** a $2bn store-based specialty retailer in furniture & home furnishings with 15% of sales online.
**Question from leadership:** *"Where should we invest growth capital over the next four years?"*

The dashboard follows a standard consulting arc: **market diagnostic → channel and consumer trends → sized growth options → recommendation**. Every figure is computed live from public data. Changing the client's core category, revenue or online mix in the sidebar re-runs the whole storyline, including the written executive summary.

## Executive summary

*Data through October 2026 (retail sales), Q3 2026 (e-commerce).*

**Situation.** US consumers spent **$8.69 trillion** at retailers and restaurants over the last twelve months, up 4.6%. After inflation, the market has grown **1.5% a year since 2019 and 0.0% a year over the last three years**: recent growth is price, not volume.

**Complication.** Growth has concentrated in two places:

* **Online.** Nonstore retailers grew **7.1% a year in real terms** since 2019 and took **+5.2 points** of total retail share, more than every other category combined. E-commerce reached **17.9%** of retail sales and is rising about **1 point a year**. On trend it reaches **~22% by 2030** (range 21–24%).
* **A few store formats.** Only miscellaneous store retailers (pet, gift, hobby and specialty formats; **+2.8%** real a year) and restaurants (**+1.7%**) beat the market.

The client's core, **furniture & home furnishings, ranks 11th of 12 store categories**: **−2.6% a year in real terms since 2019**, −4.2% over the last three years, and **−0.47 points** of share. The consumer backdrop is weak. Sentiment is **48 against a pre-COVID average of 95**, the saving rate is **4.1% against 6.1%**, and inflation is **3.7%**. Big-ticket discretionary categories like home furnishings are the most exposed.

**Resolution: three priorities.**

| Priority | Impact by 2030 | What it takes |
|---|---|---|
| **1. Shift the channel mix online** (15% → 35% of revenue) | **+$508m** revenue vs. status quo | Online sales compounding ~32% a year against a market growing ~7%: a share-gain play that needs dedicated investment |
| **2. Pilot an adjacency** in miscellaneous store retail (0.1% share) | **+$241m** | Test in existing stores and reuse space freed from the core |
| **3. Right-size the store base** | Protects margin | Maintenance capex only in the core, remodels over openings, space redeployed to the adjacency and omnichannel services |

**Bottom line:** on current trends the client's revenue is essentially flat (**$2.06bn in 2030, +0.7% a year**). With both growth levers it reaches **$2.81bn (+8.8% a year)**. The sensitivity table shows how much of that depends on the online target versus market growth.

---

## What's in the dashboard

| Tab | Content |
|---|---|
| **Executive summary** | Situation, complication, resolution with three recommendation cards and a bottom line, all generated from the data and the client profile |
| **Market map** | Growth-share bubble chart that sorts 13 categories into *scale & growth*, *emerging growth*, *mature core* and *structural decline*; category scorecard (CSV export); share winners and losers since 2019 |
| **Channel shift** | E-commerce share with a trend projection and uncertainty band; real sales indexed to 2019 for online vs. store-based retail vs. restaurants vs. the client's category |
| **Consumer outlook** | Six leading indicators (inflation, real income, real retail volume, saving rate, sentiment, unemployment) against their 2015–19 averages |
| **Growth options** | Revenue bridge waterfall (market drift → channel pivot → adjacency); sensitivity heat map of end-year revenue vs. market growth and online target |
| **Methodology** | Data sources, definitions and limitations |

![Market map](docs/market-map.png)
![Channel shift](docs/channel-shift.png)
![Growth options](docs/growth-options.png)
![Consumer outlook](docs/consumer-outlook.png)

---

## Approach

* **Data.** `scripts/build_data.py` pulls 13 Census Monthly Retail Trade categories (NAICS 441–454 and 722, seasonally adjusted), the Census quarterly e-commerce share, CPI-U, real disposable income, the saving rate, Michigan sentiment and unemployment from FRED. No API key is needed.
* **Market sizing.** Trailing-twelve-month sales remove seasonality. Real growth deflates by the 12-month average CPI. Share shifts are measured against the pre-pandemic 2019 baseline.
* **Segmentation.** Categories are split by share (above or below the median category) and by real growth (above or below the total market), adapting the growth-share matrix to market categories.
* **Projection.** The e-commerce share is fitted with a linear trend from 2022, after the pandemic spike unwound, with a ±2 standard-error band that widens over time.
* **Opportunity model.** Store sales follow the core category's 3-year real growth plus an inflation assumption, and online sales follow the e-commerce market. The channel pivot lifts online to a target share of revenue; the adjacency captures a target share of a second category's projected sales.
* **Testing.** Unit tests check that categories reconcile to the total, shares sum to 100%, the deflator leaves the latest month unchanged, and the revenue bridge and channel-mix math are internally consistent.

## Limitations

* Census categories are **store types**, not products: online furniture sales are counted in *nonstore retailers*. Store-category figures therefore understate total demand where online penetration is high, which is exactly why the channel pivot matters.
* A single CPI deflator is applied to every category.
* The client and its figures are illustrative. The growth model is a planning tool, not a forecast.

---

## Run it locally

```bash
git clone https://github.com/silverrrsurferrr/retail-strategy-dashboard.git
cd retail-strategy-dashboard
pip install -r requirements.txt
streamlit run app.py
```

Refresh the data with `pip install -r scripts/requirements-build.txt && python scripts/build_data.py`. Run the tests with `pip install pytest && pytest`.

## Project structure

```
app.py                  Streamlit dashboard (six tabs)
analysis.py             market sizing, real growth, segmentation, e-commerce projection, opportunity model
scripts/build_data.py   FRED download pipeline
data/                   retail_sales.csv, ecommerce.csv, macro.csv, categories.csv, meta.json
tests/test_analysis.py  reconciliation and model-consistency tests
```

## Skills demonstrated

Market sizing and segmentation · structuring an executive storyline (situation, complication, resolution) · growth strategy and opportunity sizing · scenario and sensitivity analysis · working with government economic data · Python (pandas) · dashboard design for executives
