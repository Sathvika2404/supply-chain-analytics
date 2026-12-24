"""Independent checks: recompute headline figures from the extracted Parquet with pandas (no SQL), and check the
Snowflake path. Run after python/run_pipeline.py:  pytest -q
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import sqlglot

ROOT = Path(__file__).resolve().parents[1]
X = ROOT / "data" / "extract"
RES = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
SNAPSHOT = pd.Timestamp("2016-05-31")


def rd(name):
    return pd.read_parquet(X / f"{name}.parquet")


@pytest.fixture(scope="module")
def ledger():
    tx = rd("stock_item_transactions")
    h = rd("stock_item_holdings").set_index("StockItemID")
    net = tx.groupby("StockItemID")["Quantity"].sum()
    out = pd.DataFrame({"on_hand": h["QuantityOnHand"], "net": net}).fillna({"net": 0})
    out["opening"] = out["on_hand"] - out["net"]
    return out


@pytest.fixture(scope="module")
def exception_items(ledger):
    return set(ledger.index[ledger["opening"] < 0])


@pytest.fixture(scope="module")
def orders():
    o = rd("orders")
    parent = {b: p for p, b in o.loc[o.BackorderOrderID.notna(), ["OrderID", "BackorderOrderID"]]
              .astype(int).itertuples(index=False)}

    def root(i):
        while i in parent:
            i = parent[i]
        return i
    o["root"] = o["OrderID"].map(root)
    o["is_backorder"] = o["OrderID"].isin(parent.keys())
    return o


def test_ledger_exceptions(exception_items):
    assert len(exception_items) == 9 == RES["ledger_exception_items"]


def test_backorder_share_from_exception_items(orders, exception_items):
    ol = rd("order_lines")
    bo = ol[ol.OrderID.isin(orders.loc[orders.is_backorder, "OrderID"])]
    share = bo.StockItemID.isin(exception_items).mean()
    assert len(bo) == RES["backorder_lines"]
    assert share == pytest.approx(RES["backorder_line_share_exception_items"], abs=1e-12)


def test_otif_and_in_full(orders):
    o, inv = orders, rd("invoices")
    delivered = inv.set_index("OrderID")["ConfirmedDeliveryTime"]
    roots = o[~o.is_backorder].copy()
    split_roots = set(o.loc[o.is_backorder, "root"])
    roots["split"] = roots.OrderID.isin(split_roots)
    d = pd.to_datetime(roots.OrderID.map(delivered)).dt.normalize()
    exp = pd.to_datetime(roots.ExpectedDeliveryDate)
    otif = np.where(roots.split, 0.0,
                    np.where(d.isna() & (exp >= SNAPSHOT), np.nan, np.where(d <= exp, 1.0, 0.0)))
    assert 1 - roots.split.mean() == pytest.approx(RES["in_full_rate"], abs=1e-12)
    assert np.nanmean(otif) == pytest.approx(RES["otif_rate"], abs=1e-12)


def test_open_backorders(orders):
    inv = rd("invoices")
    open_bo = orders[orders.is_backorder & ~orders.OrderID.isin(inv.OrderID)]
    assert len(open_bo) == RES["open_backorders"] == 3080


def test_procurement_spend(exception_items):
    pol = rd("purchase_order_lines")
    pol["spend"] = pol.OrderedOuters * pol.ExpectedUnitPricePerOuter
    assert pol.spend.sum() == pytest.approx(RES["procurement_spend"], rel=1e-12)
    share = pol.loc[pol.StockItemID.isin(exception_items), "spend"].sum() / pol.spend.sum()
    assert share == pytest.approx(RES["procurement_spend_share_exception_items"], abs=1e-12)


def test_days_of_supply_median(ledger, exception_items):
    tx = rd("stock_item_transactions")
    tx["d"] = pd.to_datetime(tx.TransactionOccurredWhen).dt.normalize()
    iss = -tx[(tx.TransactionTypeID == 10) & (tx.d > SNAPSHOT - pd.Timedelta(days=365))].groupby("StockItemID")["Quantity"].sum()
    rec = ledger.drop(index=list(exception_items))
    dos = rec["on_hand"] / (iss.reindex(rec.index) / 365.0)
    assert dos.median() == pytest.approx(RES["median_days_of_supply_reconciling"], rel=1e-9)


def test_lead_time_gap():
    po, pol = rd("purchase_orders"), rd("purchase_order_lines")
    m = pol.merge(po, on="PurchaseOrderID")
    lead = (pd.to_datetime(m.LastReceiptDate) - pd.to_datetime(m.OrderDate)).dt.days
    assert lead.mean() == pytest.approx(RES["avg_actual_lead_days"], abs=1e-9)
    assert lead.max() <= 3


def test_rebuilt_stock_matches_on_hand():
    f = pd.read_parquet(ROOT / "data" / "processed" / "fact_inventory_monthly.parquet")
    i = pd.read_parquet(ROOT / "data" / "processed" / "dim_stock_item.parquet").set_index("stock_item_id")
    last = f[f.month_start == pd.Timestamp("2016-05-01").date()].set_index("stock_item_id")
    ok = i.ledger_status == "Reconciles"
    assert (last.loc[ok[ok].index, "closing_units"] == i.loc[ok, "on_hand_units"]).all()


def test_snowflake_sql_parses_and_is_current():
    for f in ["01_load.sql", "02_build.sql"]:
        stmts = sqlglot.parse((ROOT / "snowflake" / "sql" / f).read_text(encoding="utf-8"), read="snowflake")
        assert len([s for s in stmts if s]) > 10
    before = (ROOT / "snowflake" / "sql" / "02_build.sql").read_text(encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "snowflake" / "build_snowflake_sql.py")], check=True, capture_output=True)
    assert (ROOT / "snowflake" / "sql" / "02_build.sql").read_text(encoding="utf-8") == before, \
        "snowflake/sql is out of date: run python snowflake/build_snowflake_sql.py and commit"
