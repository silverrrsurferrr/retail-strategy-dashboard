import numpy as np
import pandas as pd
import pytest

import analysis as an


@pytest.fixture(scope="module")
def data():
    sales, macro, ecom, meta = an.load()
    return sales, macro, ecom, an.category_table(sales, macro["CPI (all items)"])


def test_categories_add_up_to_total(data):
    sales, *_ = data
    parts = sales.drop(columns=an.TOTAL).sum(axis=1)
    assert ((parts / sales[an.TOTAL] - 1).abs() < 0.03).all()


def test_shares_sum_to_about_one(data):
    *_, table = data
    assert table.drop(index=an.TOTAL)["share"].sum() == pytest.approx(1.0, abs=0.03)


def test_share_changes_net_to_about_zero(data):
    *_, table = data
    assert abs(table.drop(index=an.TOTAL)["share_change_pp"].sum()) < 3


def test_deflate_leaves_latest_month_unchanged(data):
    sales, macro, *_ = data
    nom = an.ttm(sales)
    real = an.deflate(nom, macro["CPI (all items)"])
    pd.testing.assert_series_equal(real.iloc[-1], nom.iloc[-1], check_names=False)
    assert (real.iloc[0] > nom.iloc[0]).all()  # older dollars are worth more today


def test_ecommerce_projection_continues_trend(data):
    hist, proj, slope = an.ecommerce_projection(data[2])
    assert slope > 0
    assert (proj["low"] <= proj["projection"]).all() and (proj["projection"] <= proj["high"]).all()
    assert proj["projection"].iloc[0] == pytest.approx(hist.iloc[-1], abs=1.5)


def test_status_quo_with_no_levers_is_pure_market_drift(data):
    *_, table = data
    core = "Clothing & accessories"
    o = an.opportunity(table, core, None, revenue_bn=1.0, online_mix=0.0, online_target=0.0,
                       adjacency_share=0.0, years=5, inflation=0.02)
    expected = (1 + table.loc[core, "real_cagr_3y"] + 0.02) ** 5
    assert o["status_quo"] == pytest.approx(expected)
    assert o["with_levers"] == pytest.approx(o["status_quo"])


def test_channel_pivot_hits_target_mix(data):
    *_, table = data
    o = an.opportunity(table, "Furniture & home furnishings", None, 2.0, 0.15, 0.40, 0.0, 4, 0.025)
    online = o["online_end"] + o["pivot_gain"]
    assert online / (online + o["store_end"]) == pytest.approx(0.40)
