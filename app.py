"""US Retail Market Strategy Dashboard: a mock consulting engagement."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analysis as an

st.set_page_config(page_title="Retail Growth Strategy", page_icon="🛍️", layout="wide")

NAVY, TEAL, GREY, RED, GOLD, LIGHT = "#1f3b73", "#2a9d8f", "#8d99ae", "#c8553d", "#e9c46a", "#dfe5ef"
QUAD_COLORS = {"Scale & growth": TEAL, "Emerging growth": GOLD, "Mature core": NAVY, "Structural decline": RED}


@st.cache_data
def get_data():
    sales, macro, ecom, meta = an.load()
    table = an.category_table(sales, macro["CPI (all items)"])
    return sales, macro, ecom, meta, table


sales, macro, ecom, meta, table = get_data()
cats = table.drop(index=an.TOTAL)
store_cats = cats.drop(index=an.ONLINE)
as_of = pd.Timestamp(meta["retail_through"])
mac = an.macro_snapshot(macro)
inflation_now = float(mac.loc["CPI (all items)", "inflation_yoy"])


def md(text):
    """Markdown with literal dollar signs (Streamlit treats $...$ as LaTeX)."""
    st.markdown(text.replace("$", "\\$"))


def pct(x, signed=True):
    return f"{x:+.1%}" if signed else f"{x:.1%}"


# ---------------------------------------------------------------- sidebar: client profile
with st.sidebar:
    st.header("Client profile")
    st.caption("Illustrative client: a store-based specialty retailer deciding where to invest growth capital.")
    core = st.selectbox("Core category", store_cats.index.tolist(),
                        index=store_cats.index.get_loc("Furniture & home furnishings"))
    revenue = st.number_input("Annual revenue ($bn)", 0.1, 50.0, 2.0, 0.1)
    online_mix = st.slider("Online share of revenue today", 0.0, 0.8, 0.15, 0.01, format="%.2f")
    adj_options = [c for c in store_cats.index if c != core]
    default_adj = "Miscellaneous store retailers" if "Miscellaneous store retailers" in adj_options else adj_options[0]
    adjacency = st.selectbox("Adjacent category to evaluate", adj_options, index=adj_options.index(default_adj))
    st.divider()
    st.header("Planning assumptions")
    horizon = st.slider("Planning horizon (years)", 2, 8, 4)
    inflation = st.slider("Inflation assumption (annual)", 0.0, 0.06, round(min(max(inflation_now, 0.0), 0.06), 3), 0.0025,
                          format="%.4f", help=f"Latest CPI inflation: {inflation_now:.1%}")
    online_target = st.slider("Target online share at horizon", 0.0, 0.9, 0.35, 0.01, format="%.2f")
    adj_share = st.slider("Target share of adjacent category", 0.0, 0.01, 0.001, 0.0005, format="%.4f")
    st.divider()
    st.caption(f"Data: {meta['source']}. Retail sales through **{as_of:%b %Y}**.")

core_row, total_row = table.loc[core], table.loc[an.TOTAL]
online_row = table.loc[an.ONLINE]
share_cut = cats["share"].median()
growth_cut = total_row["real_cagr_since_2019"]
cats = cats.assign(quadrant=[an.quadrant(r, share_cut, growth_cut) for _, r in cats.iterrows()])
end_year = as_of.year + horizon
opp = an.opportunity(table, core, adjacency, revenue, online_mix, online_target, adj_share, horizon, inflation)
hist, proj, slope = an.ecommerce_projection(ecom, horizon=f"{end_year}-10-01")

# ---------------------------------------------------------------- header
st.title("Where should a store-based retailer grow next?")
st.markdown(f"**US retail market review and growth options** · Client core category: **{core}** · "
            f"Data through {as_of:%B %Y}")

k = st.columns(5)
k[0].metric("US retail & food services (TTM)", f"${total_row.ttm_sales_bn / 1000:,.2f}T",
            f"{pct(total_row.growth_yoy)} nominal YoY")
k[1].metric("Real growth (YoY)", pct(total_row.real_growth_yoy), "after inflation", delta_color="off", delta_arrow="off")
k[2].metric("E-commerce share", f"{hist.iloc[-1]:.1f}%", f"{hist.iloc[-1] - hist.loc['2019-10-01']:+.1f} pts since Q4 2019")
k[3].metric(f"{core} (TTM)", f"${core_row.ttm_sales_bn:,.0f}bn", f"{pct(core_row.real_cagr_since_2019)} real CAGR since 2019")
k[4].metric("Consumer sentiment", f"{mac.loc['Consumer sentiment (Univ. of Michigan)', 'latest']:.0f}",
            f"vs {mac.loc['Consumer sentiment (Univ. of Michigan)', 'pre_covid_avg']:.0f} pre-COVID avg", delta_color="off", delta_arrow="off")

tabs = st.tabs(["Executive summary", "Market map", "Channel shift", "Consumer outlook", "Growth options", "Methodology"])

# ---------------------------------------------------------------- executive summary
with tabs[0]:
    fastest = store_cats.sort_values("real_cagr_since_2019", ascending=False)
    losers = store_cats.sort_values("share_change_pp")
    rank = int(fastest.index.get_loc(core)) + 1
    st.subheader("Situation")
    md(f"US consumers spent **${total_row.ttm_sales_bn / 1000:,.2f} trillion** at retailers and restaurants over the last twelve "
       f"months, up {pct(total_row.growth_yoy)} on the prior year. After inflation the market has grown only "
       f"**{pct(total_row.real_cagr_since_2019)} a year since 2019** and **{pct(total_row.real_cagr_3y)} a year over the last three "
       f"years**: growth is now almost entirely price, not volume.")
    st.subheader("Complication")
    md(f"Growth is concentrated in two places: **online** (nonstore retailers, {pct(online_row.real_cagr_since_2019)} real a year, "
       f"**+{online_row.share_change_pp:.1f} points** of total share since 2019) and a few store categories such as "
       f"**{fastest.index[0].lower()}** ({pct(fastest.iloc[0].real_cagr_since_2019)}). **{core}** ranks **#{rank} of "
       f"{len(store_cats)}** store categories, at **{pct(core_row.real_cagr_since_2019)}** real a year since 2019 and "
       f"**{core_row.share_change_pp:+.2f} points** of share. On current trends the client's store business "
       f"{'shrinks' if opp['g_core'] < 0 else 'grows only'} **{pct(opp['g_core'])}** a year in nominal terms.")
    st.subheader("Resolution: recommended priorities")
    recs = []
    recs.append(("1 · Shift the channel mix online",
                 f"Lift online from {online_mix:.0%} to {online_target:.0%} of revenue by {end_year}. Worth "
                 f"**+${opp['pivot_gain'] * 1000:,.0f}m** of revenue in {end_year} versus the status quo, but it needs online sales to "
                 f"compound at **{opp['required_online_cagr']:.0%}** a year against a market growing "
                 f"{opp['g_online']:.0%}. {'Achievable only with share gains: fund it as a priority investment.' if opp['required_online_cagr'] > 2 * opp['g_online'] else 'In line with market growth: an execution priority, not a moonshot.'}"))
    recs.append((f"2 · Test an adjacency: {adjacency.lower()}",
                 f"This category is growing **{pct(table.loc[adjacency, 'real_cagr_3y'])}** real a year (3-year). Reaching "
                 f"{adj_share:.2%} share by {end_year} would add **${opp['adjacency_gain'] * 1000:,.0f}m**. Pilot it in "
                 "existing stores before committing capital."))
    recs.append(("3 · Right-size the store base",
                 f"With store sales in the core category {'shrinking' if opp['g_core'] < 0 else 'growing slowly'} "
                 f"({pct(opp['g_core'])} nominal), hold store capex to maintenance, prioritise remodels over new openings, and "
                 "redeploy space to the adjacency and to omnichannel services (buy-online-pick-up-in-store, returns)."))
    cols = st.columns(3)
    for col, (title, body) in zip(cols, recs):
        with col.container(border=True):
            st.markdown(f"**{title}**")
            md(body)
    md(f"**Bottom line.** Status quo revenue in {end_year}: **${opp['status_quo']:,.2f}bn** "
       f"({pct(opp['status_quo_cagr'])} a year). With both levers: **${opp['with_levers']:,.2f}bn** "
       f"({pct((opp['with_levers'] / revenue) ** (1 / horizon) - 1)} a year).")

# ---------------------------------------------------------------- market map
with tabs[1]:
    st.markdown("Each bubble is a Census retail category; size is annual sales. The dashed lines mark the median category "
                "share and the market's real growth rate, splitting categories into four strategic groups.")
    d = cats.reset_index(names="category")
    fig = px.scatter(d, x="share", y="real_cagr_since_2019", size="ttm_sales_bn", color="quadrant", text="category",
                     size_max=45, color_discrete_map=QUAD_COLORS, hover_data={"ttm_sales_bn": ":,.0f", "share": ":.1%",
                                                                              "real_cagr_since_2019": ":.1%", "quadrant": False})
    fig.add_vline(x=share_cut, line=dict(color=GREY, dash="dash"))
    fig.add_hline(y=growth_cut, line=dict(color=GREY, dash="dash"),
                  annotation_text=f"Market real growth {growth_cut:.1%}", annotation_position="top left")
    label_pos = {"General merchandise": "bottom left", "Food & beverage stores": "bottom center",
                 "Health & personal care": "bottom left", "Building materials & garden": "top left",
                 "Gasoline stations": "top left", "Food services & drinking places": "top center",
                 "Motor vehicles & parts": "top center", "Clothing & accessories": "bottom center"}
    for tr in fig.data:
        tr.textposition = [label_pos.get(t, "top center") for t in tr.text]
        tr.textfont = dict(size=11)
    sel = d[d.category == core]
    fig.add_trace(go.Scatter(x=sel.share, y=sel.real_cagr_since_2019, mode="markers", name="Client core",
                             marker=dict(size=22, color="rgba(0,0,0,0)", line=dict(color="black", width=3))))
    fig.update_layout(xaxis=dict(type="log", tickformat=".0%", title="Share of US retail & food services (log scale)"),
                      yaxis=dict(tickformat=".0%", title="Real sales CAGR since 2019"), height=600, legend_title=None,
                      legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("Category scorecard")
        show = cats.sort_values("real_cagr_since_2019", ascending=False)[
            ["quadrant", "ttm_sales_bn", "share", "share_change_pp", "growth_yoy", "real_growth_yoy", "real_cagr_3y",
             "real_cagr_since_2019", "momentum_3m_yoy"]].copy()
        for c in ("share", "growth_yoy", "real_growth_yoy", "real_cagr_3y", "real_cagr_since_2019", "momentum_3m_yoy"):
            show[c] *= 100
        show.columns = ["Group", "Sales TTM ($bn)", "Share", "Share Δ since 2019 (pts)", "Nominal YoY", "Real YoY",
                        "Real 3-yr CAGR", "Real CAGR since 2019", "Last 3 months YoY"]
        st.dataframe(show, width="stretch", height=520, column_config={
            "Sales TTM ($bn)": st.column_config.NumberColumn(format="$%.0f"),
            "Share Δ since 2019 (pts)": st.column_config.NumberColumn(format="%+.2f"),
            **{c: st.column_config.NumberColumn(format="%.1f%%") for c in
               ("Share", "Nominal YoY", "Real YoY", "Real 3-yr CAGR", "Real CAGR since 2019", "Last 3 months YoY")}})
        st.download_button("Download scorecard (CSV)", show.to_csv().encode(), "retail_category_scorecard.csv")
    with c2:
        st.subheader("Who took share since 2019?")
        sh = cats["share_change_pp"].sort_values()
        fig = go.Figure(go.Bar(x=sh.values, y=sh.index, orientation="h",
                               marker_color=[TEAL if v > 0 else RED for v in sh.values],
                               text=[f"{v:+.2f}" for v in sh.values], textposition="outside"))
        fig.update_layout(height=520, xaxis_title="Change in share of total (percentage points)", margin=dict(l=10, r=30))
        st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- channel shift
with tabs[2]:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist.index, y=hist.values, name="Actual", line=dict(color=NAVY, width=3)))
    fig.add_trace(go.Scatter(x=list(proj.index) + list(proj.index[::-1]), y=list(proj.high) + list(proj.low[::-1]),
                             fill="toself", fillcolor="rgba(42,157,143,0.15)", line=dict(width=0), name="Projection range"))
    fig.add_trace(go.Scatter(x=proj.index, y=proj.projection, name="Trend projection", line=dict(color=TEAL, dash="dash", width=3)))
    fig.add_vrect(x0="2020-01-01", x1="2021-12-31", fillcolor=LIGHT, opacity=0.5, line_width=0,
                  annotation_text="Pandemic spike", annotation_position="top left")
    fig.update_layout(title="E-commerce share of US retail sales (%)", height=460, yaxis_ticksuffix="%",
                      legend=dict(orientation="h", y=-0.12))
    st.plotly_chart(fig, width="stretch")
    md(f"**Read-out.** After the pandemic spike and pull-back, e-commerce resumed a steady climb of **{slope:.1f} points a year** "
       f"(trend fitted from 2022). Extending that trend puts online at **{proj.projection.iloc[-1]:.0f}%** of retail by "
       f"{end_year} (range {proj.low.iloc[-1]:.0f}–{proj.high.iloc[-1]:.0f}%). A retailer at {online_mix:.0%} online today "
       f"{'is behind' if online_mix * 100 < hist.iloc[-1] else 'is ahead of'} the market average.")

    nom = an.ttm(sales)
    real = an.deflate(nom, macro["CPI (all items)"])
    idx = real.loc[an.BASE:] / real.loc[an.BASE] * 100
    stores = (real[an.TOTAL] - real[an.ONLINE] - real["Food services & drinking places"]).loc[an.BASE:]
    comp = pd.DataFrame({"Online (nonstore)": idx[an.ONLINE], "Store-based retail": stores / stores.iloc[0] * 100,
                         "Restaurants & bars": idx["Food services & drinking places"], core: idx[core]})
    fig = px.line(comp, color_discrete_sequence=[TEAL, NAVY, GOLD, RED])
    fig.update_layout(title="Real sales, trailing twelve months (Dec 2019 = 100)", yaxis_title=None, xaxis_title=None,
                      legend_title=None, height=420, legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- consumer outlook
with tabs[3]:
    st.markdown("Leading indicators of consumer spending. Retail volume follows real income; sentiment and the saving rate "
                "show how willing households are to spend it.")
    m = macro.loc["2015-01-01":]
    cpi_yoy = macro["CPI (all items)"].pct_change(12) * 100
    real_inc_yoy = macro["Real disposable personal income ($bn, 2017 dollars)"].pct_change(12) * 100
    nom_ttm = an.ttm(sales)
    real_ttm = an.deflate(nom_ttm, macro["CPI (all items)"])
    retail_real_yoy = real_ttm[an.TOTAL].pct_change(12) * 100
    panels = {
        "Inflation (CPI, % YoY)": cpi_yoy.loc["2015-01-01":],
        "Real disposable income (% YoY)": real_inc_yoy.loc["2015-01-01":],
        "Real retail & food services sales (TTM, % YoY)": retail_real_yoy.loc["2015-01-01":],
        "Personal saving rate (%)": m["Personal saving rate (%)"],
        "Consumer sentiment (index)": m["Consumer sentiment (Univ. of Michigan)"],
        "Unemployment rate (%)": m["Unemployment rate (%)"],
    }
    cols = st.columns(3)
    for i, (title, s) in enumerate(panels.items()):
        s = s.dropna()
        f = go.Figure(go.Scatter(x=s.index, y=s.values, line=dict(color=NAVY, width=2), fill="tozeroy" if s.min() >= 0 else None,
                                 fillcolor="rgba(31,59,115,0.08)"))
        pre = s.loc["2015-01-01":"2019-12-31"].mean()
        f.add_hline(y=pre, line=dict(color=GREY, dash="dot"), annotation_text=f"2015–19 avg {pre:.1f}",
                    annotation_position="top left", annotation_font_size=10)
        f.update_layout(title=dict(text=f"{title}<br><sup>Latest {s.iloc[-1]:.1f} ({s.index[-1]:%b %Y})</sup>", font_size=14),
                        height=280, margin=dict(t=60, b=20, l=10, r=10), showlegend=False)
        cols[i % 3].plotly_chart(f, width="stretch")
    sent = mac.loc["Consumer sentiment (Univ. of Michigan)"]
    save = mac.loc["Personal saving rate (%)"]
    md(f"**Read-out.** Inflation is running at **{inflation_now:.1%}**, real retail volumes are "
       f"**{pct(total_row.real_growth_yoy)}** year on year, and consumer sentiment (**{sent.latest:.0f}**) sits far below its "
       f"pre-COVID average of {sent.pre_covid_avg:.0f}. The saving rate (**{save.latest:.1f}%** vs {save.pre_covid_avg:.1f}% before "
       "COVID) leaves households little cushion. Plan for a value-seeking consumer: price-led growth, little volume tailwind, "
       "and categories with discretionary big-ticket purchases most exposed.")

# ---------------------------------------------------------------- growth options
with tabs[4]:
    st.markdown(f"Revenue bridge from today to **{end_year}** for a **${revenue:,.1f}bn** retailer in "
                f"{core.lower()} (adjust the client profile and assumptions in the sidebar).")
    steps = [("Revenue today", revenue), ("Market drift: stores", opp["store_end"] - revenue * (1 - online_mix)),
             ("Market drift: online", opp["online_end"] - revenue * online_mix),
             ("Channel pivot", opp["pivot_gain"]), (f"Adjacency: {adjacency}", opp["adjacency_gain"])]
    fig = go.Figure(go.Waterfall(
        x=[s[0] for s in steps] + [f"Revenue {end_year}"], measure=["absolute"] + ["relative"] * 4 + ["total"],
        y=[s[1] for s in steps] + [0],
        text=[f"${v:,.2f}bn" if v >= 0 else f"−${-v:,.2f}bn" for _, v in steps] + [f"${opp['with_levers']:,.2f}bn"],
        textposition="outside", connector=dict(line=dict(color=GREY)),
        increasing=dict(marker_color=TEAL), decreasing=dict(marker_color=RED), totals=dict(marker_color=NAVY)))
    fig.update_layout(title="Revenue bridge ($bn)", height=480, yaxis_title=None, showlegend=False)
    st.plotly_chart(fig, width="stretch")

    c = st.columns(4)
    c[0].metric(f"Status quo {end_year}", f"${opp['status_quo']:,.2f}bn", f"{pct(opp['status_quo_cagr'])} / yr")
    c[1].metric("Channel pivot", f"+${opp['pivot_gain'] * 1000:,.0f}m", f"needs {opp['required_online_cagr']:.0%} online CAGR",
                delta_color="off", delta_arrow="off")
    c[2].metric("Adjacency", f"+${opp['adjacency_gain'] * 1000:,.0f}m", f"{adj_share:.2%} of a ${opp['adjacency_market_end']:,.0f}bn market",
                delta_color="off", delta_arrow="off")
    c[3].metric(f"With levers {end_year}", f"${opp['with_levers']:,.2f}bn",
                f"{pct((opp['with_levers'] / revenue) ** (1 / horizon) - 1)} / yr")

    st.subheader(f"Sensitivity: {end_year} revenue ($bn) vs. market growth and online target")
    shifts = [-0.03, -0.015, 0.0, 0.015, 0.03]
    t_grid = [0.2, 0.3, 0.4, 0.5]
    sens = pd.DataFrame(index=[f"{d * 100:+.1f} pts" for d in shifts], columns=[f"{t:.0%} online" for t in t_grid], dtype=float)
    for d in shifts:
        for t in t_grid:
            o = an.opportunity(table, core, adjacency, revenue, online_mix, max(t, online_mix), adj_share, horizon, inflation + d)
            sens.loc[f"{d * 100:+.1f} pts", f"{t:.0%} online"] = o["with_levers"]
    fig = px.imshow(sens.astype(float), text_auto=".2f", color_continuous_scale="Blues", aspect="auto")
    fig.update_layout(height=340, coloraxis_showscale=False, xaxis_title="Online share target",
                      yaxis_title="Market growth vs. base case")
    st.plotly_chart(fig, width="stretch")
    st.caption("Market growth assumptions: each category's 3-year real CAGR plus the inflation assumption. The channel pivot keeps "
               "store sales on the status-quo path and lifts online sales to the target share of total revenue. Illustrative "
               "planning model, not a forecast.")

# ---------------------------------------------------------------- methodology
with tabs[5]:
    st.markdown(f"""
### Engagement framing
A mock engagement for an **illustrative client**: a store-based specialty retailer whose leadership asks, *"Where should we
invest growth capital over the next {horizon} years?"* The dashboard follows a standard consulting arc: **market
diagnostic → channel and consumer trends → sized growth options → recommendation**. Every number is computed live from
public data, so changing the client's core category re-runs the whole storyline.

### Data
| Source | Series | Use |
|---|---|---|
| US Census Bureau, Monthly Retail Trade Survey (via FRED) | Sales by NAICS category, seasonally adjusted, monthly since 2010 | Market size, growth, share |
| US Census Bureau, Quarterly E-Commerce Report (via FRED) | E-commerce share of retail sales | Channel shift and projection |
| BLS CPI-U · BEA real disposable income & saving rate · Univ. of Michigan sentiment · BLS unemployment | Monthly | Inflation adjustment and consumer outlook |

### Definitions
* **TTM**: trailing twelve months, which removes seasonality and month-to-month noise.
* **Real growth**: TTM sales deflated by the 12-month average CPI-U and expressed in today's dollars.
* **Share change since 2019**: category share of total retail & food services, TTM to Dec 2019 vs. the latest TTM.
* **Strategic groups**: share above/below the median category and real growth above/below the total market.
* **E-commerce projection**: linear trend fitted to quarterly data since Q1 2022, with a band of ±2 standard errors that widens over time.

### Limitations
* Census categories are **store types** (NAICS), not products: online sales of furniture sit in *nonstore retailers*, not
  *furniture stores*. Category store sales therefore understate total category demand where online penetration is high.
* A single CPI deflator is used for every category; category-specific prices (e.g. gasoline) move differently.
* The growth-option model is an illustrative planning tool, not a forecast of any real company.
""")
