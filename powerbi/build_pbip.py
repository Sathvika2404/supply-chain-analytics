"""Generate the native Power BI Project for the supply chain & procurement report.

    python powerbi/build_pbip.py            # writes powerbi/SupplyChainOps/

Sources of truth (edit these, then regenerate):
  * powerbi/power_query/*.m   Power Query (M) for each table
  * powerbi/measures.dax      DAX measure library
  * powerbi/theme.json        report theme
Open powerbi/SupplyChainOps/SupplyChainOps.pbip in Power BI Desktop, then Home > Refresh.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from pbip_lib import (C, M, Column, Measure, Model, Page, Report, Table, color, in_filter, lit,  # noqa: E402
                      page_filter, parse_dax_library, textbox, uid, visual, write_project)

NAME = "SupplyChainOps"
OUT = HERE / NAME
DATA = REPO / "data" / "processed"
MS = "_Measures"
NAVY, MUTED = "#0B1F3A", "#5B6B82"

USD = "$#,0;($#,0);$#,0"
USD2 = "$#,0.00;($#,0.00);$#,0.00"
SHARE = "0.0%"
INT = "#,0"
DEC1 = "#,0.0"
DEC3 = "0.000"

TABLES = ["dim_date", "dim_supplier", "dim_customer", "dim_stock_item", "fact_order_lines", "fact_customer_orders",
          "fact_purchase_lines", "fact_sales_lines", "fact_inventory_monthly", "a04_inventory_health",
          "a06_lead_time_gap", "a08_late_delivery_distribution", "a09_inventory_turnover"]
HIDDEN = {"dim_date": {"date_key", "year_month_number", "month_number"},
          "fact_order_lines": {"order_line_id", "stock_item_id", "customer_id", "order_date"},
          "fact_customer_orders": {"customer_id", "order_date"},
          "fact_purchase_lines": {"po_line_id", "supplier_id", "stock_item_id", "order_date"},
          "fact_sales_lines": {"invoice_line_id", "stock_item_id", "customer_id", "invoice_date"},
          "fact_inventory_monthly": {"stock_item_id", "month_start"}}
SORT_BY = {("dim_date", "year_month"): "year_month_number", ("dim_date", "month_short"): "month_number"}
MONEY = {"unit_price", "unit_cost", "inventory_value", "excess_value", "line_value", "order_value", "ordered_spend",
         "received_spend", "price_per_outer", "revenue", "gross_profit", "cogs", "closing_value",
         "excess_value", "cost_of_issues_365", "avg_inventory_value"}


def measure_format(name: str) -> str | None:
    if name == "Oldest Open Backorder":
        return "yyyy-mm-dd"
    if name in ("Inventory Turnover", "Annualised Turnover", "Receipts per Unit Issued"):
        return "0.000"
    if "Lead Days" in name or "Days" in name:
        return DEC1
    if any(k in name for k in ("Rate", "Share", "%")):
        return SHARE
    if any(k in name for k in ("Value", "Spend", "Revenue", "COGS", "Profit", "Cost")):
        return USD
    return INT


def arrow_type(t) -> str:
    s = str(t)
    if s.startswith(("int", "uint")):
        return "int64"
    if s.startswith(("decimal", "double", "float")):
        return "double"
    if s.startswith(("date", "timestamp")):
        return "dateTime"
    if s == "bool":
        return "boolean"
    return "string"


# ----------------------------------------------------------------------------- model
def build_model() -> Model:
    model = Model(NAME)
    model.expressions.append((
        "DataFolder",
        f'"{DATA}\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        "Folder holding the processed Parquet files (ends with a backslash)."))
    for t in TABLES:
        schema = pq.read_schema(DATA / f"{t}.parquet")
        cols = []
        for n, typ in zip(schema.names, schema.types):
            dt = arrow_type(typ)
            fmt = USD if n in MONEY else ("yyyy-mm-dd" if dt == "dateTime" else None)
            if n in ("gross_margin_pct",):
                fmt = SHARE
            if n in ("days_of_supply", "avg_daily_demand"):
                fmt = DEC1
            cols.append(Column(n, dt, hidden=n in HIDDEN.get(t, set()), summarize="none", fmt=fmt,
                               sort_by=SORT_BY.get((t, n)), key=(t == "dim_date" and n == "date")))
        m = (HERE / "power_query" / f"{t}.m").read_text(encoding="utf-8")
        model.tables.append(Table(t, cols, m, date_table=(t == "dim_date")))
    model.tables.append(Table("param_carrying_cost", [Column("carrying_cost_rate", "double", fmt="0%")],
                              (HERE / "power_query" / "param_carrying_cost.m").read_text(encoding="utf-8"),
                              description="What-if: assumed annual carrying-cost rate (not data)."))
    measures = [Measure(x["name"], x["expr"], fmt=measure_format(x["name"]), folder=x["folder"])
                for x in parse_dax_library(HERE / "measures.dax")]
    model.tables.append(Table(
        MS, [Column("Placeholder", "string", hidden=True)],
        'let\n    Source = #table(type table [Placeholder = text], {})\nin\n    Source',
        measures=measures, description="Home table for every report measure (see powerbi/measures.dax)."))
    model.relationships += [
        ("fact_order_lines", "order_date", "dim_date", "date"),
        ("fact_order_lines", "stock_item_id", "dim_stock_item", "stock_item_id"),
        ("fact_order_lines", "customer_id", "dim_customer", "customer_id"),
        ("fact_customer_orders", "order_date", "dim_date", "date"),
        ("fact_customer_orders", "customer_id", "dim_customer", "customer_id"),
        ("fact_purchase_lines", "order_date", "dim_date", "date"),
        ("fact_purchase_lines", "supplier_id", "dim_supplier", "supplier_id"),
        ("fact_purchase_lines", "stock_item_id", "dim_stock_item", "stock_item_id"),
        ("fact_sales_lines", "invoice_date", "dim_date", "date"),
        ("fact_sales_lines", "stock_item_id", "dim_stock_item", "stock_item_id"),
        ("fact_sales_lines", "customer_id", "dim_customer", "customer_id"),
        ("fact_inventory_monthly", "month_start", "dim_date", "date"),
        ("fact_inventory_monthly", "stock_item_id", "dim_stock_item", "stock_item_id"),
    ]
    return model


# ----------------------------------------------------------------------------- report helpers
W, H, PAD, GAP = 1280, 720, 24, 12
H1 = {"fontWeight": "bold", "fontSize": "20pt", "color": NAVY, "fontFamily": "Segoe UI Semibold"}
SUB = {"fontSize": "11pt", "color": MUTED}
BODY = {"fontSize": "10.5pt", "color": NAVY}
BOLD = {"fontSize": "10.5pt", "color": NAVY, "fontWeight": "bold"}
NOTE = {"fontSize": "8.5pt", "color": MUTED, "fontStyle": "italic"}
FOOTER = ("Source: WideWorldImporters sample database (Microsoft, MIT License): simulated wholesale data, "
          "Jan 2013 – May 2016, USD. Stock position as of 31 May 2016. Built by Sathvika Bolishetty.")


def slicer(x, y, w, h, field, label, selected=None, z=0, mode="Dropdown"):
    objects = {"data": [{"properties": {"mode": lit(mode)}}],
               "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(MUTED)}}]}
    if selected:
        objects["general"] = [{"properties": {"filter": {"filter": in_filter(field[1], field[2], selected)}}}]
    return visual("slicer", x, y, w, h, roles={"Values": [field]}, objects=objects, z=z, sync_group=label,
                  alt=f"{label} filter",
                  container={"border": [{"properties": {"show": lit(False)}}],
                             "background": [{"properties": {"show": lit(False)}}]})


def header(page: Page, title: str, question: str, slicers=()):
    page.add(textbox(PAD, 10, 860, 64, [[(title, H1)], [(question, SUB)]], z=1))
    out = {}
    x = W - PAD
    for key, field, label, sel in reversed(slicers):
        x -= 180
        out[key] = page.add(slicer(x, 14, 180, 60, field, label, sel, z=2 + len(out)))
        x -= GAP
    page.add(textbox(PAD, H - 26, W - 2 * PAD, 22, [[(FOOTER, NOTE)]], z=99))
    return out


def thousands():
    return {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1000D"}}},
            "labelPrecision": {"expr": {"Literal": {"Value": "0L"}}}}


def millions():
    return {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}},
            "labelPrecision": {"expr": {"Literal": {"Value": "2L"}}}}


def card(x, y, w, h, measure, label, *, z=0, size=21, units=None):
    props = {"color": color(NAVY), "fontSize": lit(float(size))}
    if units == "M":
        props |= millions()
    elif units == "K":
        props |= thousands()
    objects = {"labels": [{"properties": props}], "categoryLabels": [{"properties": {"show": lit(False)}}]}
    return visual("card", x, y, w, h, roles={"Values": [M(MS, measure)]}, objects=objects, z=z,
                  title=label, alt=f"{label} KPI card")


def kpi_row(page: Page, y: int, tiles, h=100):
    n = len(tiles)
    w = (W - 2 * PAD - (n - 1) * GAP) // n
    out = []
    for i, t in enumerate(tiles):
        m, lab = t[0], t[1]
        units = t[2] if len(t) > 2 else None
        out.append(page.add(card(PAD + i * (w + GAP), y, w, h, m, lab, z=10 + i, units=units)))
    return out


def labels(units=None):
    props = {"show": lit(True)}
    if units == "K":
        props |= thousands()
    elif units == "M":
        props |= millions()
    return {"labels": [{"properties": props}]}


def bool_filter(entity, prop, value, name):
    return page_filter(entity, prop, [value], name=uid(name))


# ----------------------------------------------------------------------------- pages
def build_report() -> Report:
    rep = Report(NAME, HERE / "theme.json", HERE / "_pbip_assets" / "Fluent2-CY26SU12.json")
    year = ("year", C("dim_date", "year"), "Year", None)
    exc = page_filter("dim_stock_item", "ledger_status", ["Ledger exception"], name=uid("exc"))

    # 1 ---------------------------------------------------------------- Executive overview
    p = Page("Executive Overview")
    header(p, "Supply Chain: Executive Overview",
           "Are customers getting their orders in full and on time, and is inventory working for us?", (year,))
    kpi_row(p, 84, [("OTIF Rate", "Orders on time in full"), ("In-Full Rate", "Shipped in full"),
                    ("Open Backorders", "Open backorders"), ("Inventory Value", "Inventory value", "M"),
                    ("Excess Share", "Excess stock share"), ("Procurement Spend", "Procurement spend", "M")])
    p.add(visual("lineChart", PAD, 196, 610, 290, z=40,
                 roles={"Category": [C("dim_date", "year_month")], "Y": [M(MS, "OTIF Rate")]},
                 sort=(C("dim_date", "year_month"), "Ascending"),
                 title="OTIF rate by order month", alt="Line chart of on-time-in-full rate by month"))
    p.add(visual("columnChart", 646, 196, 610, 290, z=41,
                 roles={"Category": [C("dim_date", "year_month")], "Y": [M(MS, "Backordered Lines")],
                        "Series": [C("dim_stock_item", "ledger_status")]},
                 sort=(C("dim_date", "year_month"), "Ascending"),
                 title="Backordered lines per month, by whether the item's stock ledger reconciles",
                 alt="Stacked columns of backordered lines by month and ledger status"))
    p.add(textbox(PAD, 498, W - 2 * PAD, 190, [
        [("Key findings (validated against SQL and pandas)", BOLD)],
        [("1. 88.9% of customer orders ship on time and in full. Almost every failure is a backorder: 97.8% of "
          "backordered lines come from 9 of 227 items (4%).", BODY)],
        [("2. Those 9 items take 99.97% of procurement spend, yet their stock ledger records 139M units received "
          "against 379K issued, while only 251 units are on hand. Receipts are not reaching available stock.", BODY)],
        [("3. 3,080 backorders for those items are still open (median age 393 days), affecting 653 of 663 customers.", BODY)],
        [("4. The other 218 items are heavily overstocked: median 15.7 years of supply; $449M (94.5%) of inventory "
          "value sits beyond 12 months of demand. Suppliers deliver in 1–3 days; the item master says 7–20.", BODY)],
        [("Simulated data. The ledger exception is reported as an anomaly to investigate; its cause cannot be "
          "determined from the data.", NOTE)],
    ], z=43, bg="#FFFFFF"))
    rep.pages.append(p)

    # 2 ---------------------------------------------------------------- Fulfilment and backorders
    p = Page("Fulfilment & Backorders")
    header(p, "Fulfilment & Backorders", "Which items cause backorders, and how long do customers wait?", (year,))
    kpi_row(p, 84, [("Customer Orders", "Customer orders"), ("Split Orders", "Split orders"),
                    ("Median Days to Complete (split)", "Median days to complete"),
                    ("Open Backorders", "Open backorders"),
                    ("Open Backorder Value", "Open backorder value", "M"), ("Customers Waiting", "Customers waiting")])
    p.add(visual("clusteredBarChart", PAD, 196, 610, 300, z=40,
                 roles={"Category": [C("dim_stock_item", "stock_item_name")], "Y": [M(MS, "Backorder Line Share")]},
                 sort=(M(MS, "Backorder Line Share"), "Descending"), objects=labels(),
                 title="Share of backordered lines by item (top items first)",
                 alt="Bar chart of each item's share of backordered lines"))
    p.add(visual("clusteredColumnChart", 646, 196, 610, 300, z=41,
                 roles={"Category": [C("a08_late_delivery_distribution", "lateness_band")],
                        "Y": [M(MS, "Delivered Orders (band)")],
                        "Series": [C("a08_late_delivery_distribution", "order_type")]},
                 sort=(C("a08_late_delivery_distribution", "lateness_band"), "Ascending"),
                 title="Delivered orders by days late (all years)",
                 alt="Delivered orders by lateness band and order type"))
    p.add(visual("tableEx", PAD, 508, W - 2 * PAD, 180, z=42,
                 roles={"Values": [C("dim_stock_item", "stock_item_name"), C("dim_stock_item", "ledger_status"),
                                   M(MS, "Backordered Lines"), M(MS, "Open Backorders"),
                                   M(MS, "Open Backorder Value"), M(MS, "Oldest Open Backorder")]},
                 sort=(M(MS, "Backordered Lines"), "Descending"),
                 title="Items with backorders", alt="Table of items with backorders"))
    rep.pages.append(p)

    # 3 ---------------------------------------------------------------- Inventory health
    p = Page("Inventory Health")
    cc = ("cc", C("param_carrying_cost", "carrying_cost_rate"), "Carrying cost (assumption)", None)
    header(p, "Inventory Health", "How much stock do we hold relative to demand, and what does excess cost?", (cc,))
    kpi_row(p, 84, [("Inventory Value", "Inventory value", "M"), ("Excess Inventory Value", "Excess (beyond 12 months)", "M"),
                    ("Median Days of Supply", "Median days of supply"),
                    ("Annual Carrying Cost of Excess (scenario)", "Carrying cost / yr", "M"),
                    ("Ledger Exception Items", "Ledger exceptions")])
    p.add(visual("clusteredBarChart", PAD, 196, 610, 300, z=40,
                 roles={"Category": [C("dim_stock_item", "stock_cover_band")],
                        "Y": [M(MS, "Inventory Value"), M(MS, "Excess Inventory Value")]},
                 sort=(C("dim_stock_item", "stock_cover_band"), "Ascending"), objects=labels("M"),
                 title="Inventory value and excess by stock cover (days of supply at last-365-day demand)",
                 alt="Inventory value and excess value by stock cover band"))
    p.add(visual("tableEx", 646, 196, 610, 180, z=41,
                 roles={"Values": [C("dim_date", "year"), M(MS, "COGS (reconciling items)"),
                                   M(MS, "Avg Inventory Value (month-end)"), M(MS, "Annualised Turnover"),
                                   M(MS, "Days Inventory Outstanding")]},
                 sort=(C("dim_date", "year"), "Ascending"),
                 objects={"total": [{"properties": {"totals": lit(False)}}]},
                 title="Inventory turnover by year (218 reconciling items; 2016 = Jan–May, annualised)",
                 alt="Inventory turnover by year"))
    p.add(textbox(646, 388, 610, 108, [
        [("Reading the page", BOLD)],
        [("Turnover of 0.04–0.06× a year means stock on hand would last 18–25 years at current sales. The carrying "
          "cost uses the rate on the slicer: an assumption for sizing, not an observed cost.", BODY)],
    ], z=42))
    p.add(visual("tableEx", PAD, 508, W - 2 * PAD, 180, z=43,
                 roles={"Values": [C("dim_stock_item", "stock_item_name"), C("dim_stock_item", "primary_stock_group"),
                                   C("dim_stock_item", "on_hand_units"), C("dim_stock_item", "issue_units_365"),
                                   C("dim_stock_item", "days_of_supply"), C("dim_stock_item", "inventory_value"),
                                   C("dim_stock_item", "excess_value")]},
                 sort=(C("dim_stock_item", "excess_value"), "Descending"),
                 title="Items by excess inventory value", alt="Items sorted by excess inventory value"))
    rep.pages.append(p)

    # 4 ---------------------------------------------------------------- Procurement and suppliers
    p = Page("Procurement & Suppliers")
    header(p, "Procurement & Suppliers", "Where does spend go, and do suppliers deliver as planned?", (year,))
    kpi_row(p, 84, [("Procurement Spend", "Procurement spend", "M"), ("Exception Spend Share", "Exception-item spend"),
                    ("Supplier On-Time Rate", "Supplier on-time rate"), ("Avg Actual Lead Days", "Actual lead (days)"),
                    ("Avg Promised Lead Days", "Promised lead (days)"), ("Avg Master Lead Days", "Master lead (days)")])
    p.add(visual("tableEx", PAD, 196, W - 2 * PAD, 200, z=40,
                 roles={"Values": [C("dim_supplier", "supplier_name"), C("dim_supplier", "supplier_category"),
                                   M(MS, "Purchase Orders"), M(MS, "Procurement Spend"), M(MS, "Supplier Spend Share"),
                                   M(MS, "Spend on Ledger Exception Items"), M(MS, "Supplier On-Time Rate"),
                                   M(MS, "Avg Actual Lead Days"), M(MS, "Avg Master Lead Days"), M(MS, "Unit Fill Rate")]},
                 sort=(M(MS, "Procurement Spend"), "Descending"),
                 title="Supplier scorecard", alt="Supplier scorecard table"))
    p.add(visual("clusteredColumnChart", PAD, 408, 610, 280, z=41,
                 roles={"Category": [C("fact_purchase_lines", "master_lead_days")],
                        "Y": [M(MS, "Avg Master Lead Days"), M(MS, "Avg Promised Lead Days"), M(MS, "Avg Actual Lead Days")]},
                 sort=(C("fact_purchase_lines", "master_lead_days"), "Ascending"), objects=labels(),
                 title="Lead time: item master vs supplier promise vs actual (by item-master lead time)",
                 alt="Lead time comparison by item-master lead time"))
    p.add(visual("columnChart", 646, 408, 610, 280, z=42,
                 roles={"Category": [C("dim_date", "year_month")], "Y": [M(MS, "Procurement Spend")],
                        "Series": [C("dim_stock_item", "ledger_status")]},
                 sort=(C("dim_date", "year_month"), "Ascending"),
                 title="Monthly procurement spend by item ledger status",
                 alt="Stacked columns of monthly procurement spend by ledger status"))
    rep.pages.append(p)

    # 5 ---------------------------------------------------------------- Stock ledger exceptions
    p = Page("Stock Ledger Exceptions", filters=[exc])
    header(p, "Stock Ledger Exceptions",
           "Nine items: bought in huge volumes, always backordered. Where does the stock go?")
    kpi_row(p, 84, [("Received Units (ledger)", "Units received", "M"), ("Issued Units (ledger)", "Units issued", "K"),
                    ("On Hand Units", "Units on hand"), ("Spend on Ledger Exception Items", "Spend", "M"),
                    ("Open Backorders", "Open backorders")])
    p.add(visual("tableEx", PAD, 196, W - 2 * PAD, 260, z=40,
                 roles={"Values": [C("dim_stock_item", "stock_item_name"), M(MS, "Received Units (ledger)"),
                                   M(MS, "Issued Units (ledger)"), M(MS, "Receipts per Unit Issued"),
                                   M(MS, "On Hand Units"), M(MS, "Procurement Spend"), M(MS, "Backordered Lines"),
                                   M(MS, "Open Backorders")]},
                 sort=(M(MS, "Procurement Spend"), "Descending"),
                 title="Ledger reconciliation by item: receipts − issues ± adjustments should equal the change in stock",
                 alt="Ledger reconciliation table for the nine exception items"))
    p.add(textbox(PAD, 468, W - 2 * PAD, 220, [
        [("What the data shows", BOLD)],
        [("For 218 items, opening stock + receipts − issues ± stocktake adjustments equals today's on-hand stock. "
          "For these 9 it cannot: the ledger records 103 to 811 units received for every unit sold, yet stock on "
          "hand is 3 to 50 units and customers wait months. No opening balance makes the ledger reconcile.", BODY)],
        [("What to do (proposals)", BOLD)],
        [("1. Hold new purchase orders for these items until receiving is reconciled (three-way match: PO, goods "
          "receipt, supplier invoice). 2. Physical count of the 9 items. 3. Trace receipts into putaway: are goods "
          "booked to the wrong item or location? 4. Release the 3,080 open backorders as stock is found.", BODY)],
        [("WideWorldImporters is simulated, so the cause here is an artefact of the generator. In a real business "
          "this pattern points to receiving errors, mis-keyed units of measure, or loss, and is escalated.", NOTE)],
    ], z=41))
    rep.pages.append(p)

    # 6 ---------------------------------------------------------------- Item detail (drill-through)
    p = Page("Item Detail", drillthrough=("dim_stock_item", "stock_item_id"))
    header(p, "Item Detail", "Drill-through: right-click an item on another page.")
    kpi_row(p, 84, [("On Hand Units", "On hand"), ("Median Days of Supply", "Days of supply"),
                    ("Inventory Value", "Inventory value"), ("Backordered Lines", "Backordered lines"),
                    ("Open Backorders", "Open backorders"), ("Procurement Spend", "Procurement spend")])
    p.add(visual("lineChart", PAD, 196, 820, 300, z=40,
                 roles={"Category": [C("dim_date", "year_month")],
                        "Y": [M(MS, "Monthly Receipts (units)"), M(MS, "Monthly Issues (units)")]},
                 sort=(C("dim_date", "year_month"), "Ascending"),
                 title="Units received and issued per month", alt="Monthly receipts and issues for the item"))
    p.add(visual("tableEx", 856, 196, 400, 470, z=41,
                 roles={"Values": [C("dim_stock_item", "stock_item_name"), C("dim_stock_item", "ledger_status"),
                                   C("dim_stock_item", "stock_cover_band"), C("dim_stock_item", "master_lead_days"),
                                   C("dim_stock_item", "unit_price"), C("dim_stock_item", "unit_cost"),
                                   C("dim_stock_item", "reorder_level")]},
                 title="Item profile", alt="Item profile"))
    p.add(visual("tableEx", PAD, 508, 820, 158, z=42,
                 roles={"Values": [C("dim_date", "year"), M(MS, "Revenue"), M(MS, "Gross Margin %"),
                                   M(MS, "Order Lines"), M(MS, "Backorder Line Rate")]},
                 sort=(C("dim_date", "year"), "Ascending"),
                 title="Sales and backorders by year", alt="Sales and backorders by year"))
    rep.pages.append(p)

    # 7 ---------------------------------------------------------------- QA (hidden)
    p = Page("QA - Reconciliation", hidden=True)
    header(p, "QA – Reconciliation", "Compare with powerbi/KPI_RECONCILIATION_CHECKLIST.md (hidden page).")
    p.add(visual("tableEx", PAD, 84, W - 2 * PAD, 280, z=40,
                 roles={"Values": [C("dim_date", "year"), M(MS, "Customer Orders"), M(MS, "OTIF Rate"),
                                   M(MS, "In-Full Rate"), M(MS, "Backordered Lines"), M(MS, "Procurement Spend"),
                                   M(MS, "Revenue"), M(MS, "Annualised Turnover")]},
                 sort=(C("dim_date", "year"), "Ascending"),
                 title="Yearly KPIs (compare with outputs/tables/a01, a07, a09)", alt="Yearly KPI table"))
    p.add(visual("tableEx", PAD, 376, W - 2 * PAD, 290, z=41,
                 roles={"Values": [C("dim_stock_item", "stock_cover_band"), M(MS, "Items"), M(MS, "Inventory Value"),
                                   M(MS, "Excess Inventory Value")]},
                 sort=(C("dim_stock_item", "stock_cover_band"), "Ascending"),
                 title="Stock cover bands (compare with outputs/tables/a04_inventory_health.csv)", alt="Band check"))
    rep.pages.append(p)
    return rep


def main():
    write_project(OUT, NAME)
    build_model().write(OUT)
    build_report().write(OUT)
    print("Wrote", OUT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
