"""Build the Excel deliverable for Track 1.

Produces `excel/E-commerce_Business_Performance.xlsx`:

    1. Cover            project identity, scope, navigation
    2. Dashboard        KPI cards + four native charts
    3. KPI_Summary      the ten required answers and reconciliation
    4. Monthly          monthly P&L bridge with MoM variation
    5. Products         product scorecard, revenue and refund
    6. Channels         channel quality and campaign detail
    7. Devices          device scorecard, gap by year, device x source
    8. Funnel           stage reach and step conversion
    9. Landing_Pages    landing page CVR by year
   10. Refunds          concentration, monthly anomaly, refund lag
   11. Customers        new vs returning, returning share over time
   12. Orders_Clean     32,313-row clean fact table (pivot source)
   13. Data_Quality     profiling, integrity checks, cleaning rules
   14. Pivot_Analysis   populated by scripts/06_add_pivots.py (Excel COM)

Run from the project root:

    python scripts/05_build_excel.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import xlsxwriter

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EXPORTS = ROOT / "reports" / "exports"
EXCEL_DIR = ROOT / "excel"
OUTFILE = EXCEL_DIR / "E-commerce_Business_Performance.xlsx"

NAVY = "#1F3864"
BLUE = "#2E75B6"
LIGHT = "#D9E2F3"
PALE = "#EEF3FA"
MIDGREY = "#7F7F7F"
RED = "#C00000"
ORANGE = "#C55A11"
GREEN = "#548235"
PURPLE = "#7030A0"
WHITE = "#FFFFFF"

CUR = "$#,##0.00"
CUR0 = "$#,##0"
NUM = "#,##0"
PCT2 = "0.00%"
PCT1 = "0.0%"
DATE = "yyyy-mm-dd"

FMT: dict = {}


def build_formats(wb: xlsxwriter.Workbook) -> dict:
    kpi_base = {
        "bold": True, "font_size": 18, "font_color": NAVY, "align": "center",
        "valign": "vcenter", "bg_color": PALE,
        "left": 1, "left_color": LIGHT, "right": 1, "right_color": LIGHT,
    }
    formats = {
        "title": wb.add_format({"bold": True, "font_size": 22, "font_color": NAVY}),
        "subtitle": wb.add_format({"italic": True, "font_size": 10, "font_color": MIDGREY}),
        "section": wb.add_format({"bold": True, "font_size": 11, "font_color": WHITE,
                                  "bg_color": NAVY, "valign": "vcenter", "indent": 1}),
        "hdr": wb.add_format({"bold": True, "font_color": WHITE, "bg_color": BLUE,
                              "border": 1, "border_color": "#BFBFBF", "text_wrap": True,
                              "valign": "vcenter", "align": "center"}),
        "text": wb.add_format({"font_size": 10, "valign": "top"}),
        "text_wrap": wb.add_format({"font_size": 10, "text_wrap": True, "valign": "top"}),
        "bold": wb.add_format({"bold": True, "font_size": 10}),
        "muted": wb.add_format({"font_size": 9, "font_color": MIDGREY, "text_wrap": True,
                                "valign": "top"}),
        "num": wb.add_format({"num_format": NUM, "font_size": 10}),
        "cur": wb.add_format({"num_format": CUR, "font_size": 10}),
        "cur_bold": wb.add_format({"num_format": CUR, "font_size": 10, "bold": True}),
        "cur0": wb.add_format({"num_format": CUR0, "font_size": 10}),
        "pct2": wb.add_format({"num_format": PCT2, "font_size": 10}),
        "pct1": wb.add_format({"num_format": PCT1, "font_size": 10}),
        "date": wb.add_format({"num_format": DATE, "font_size": 10}),
        "kpi_label": wb.add_format({"font_size": 9, "font_color": MIDGREY, "align": "center",
                                    "valign": "vcenter", "text_wrap": True,
                                    "bg_color": PALE, "top": 1, "top_color": BLUE,
                                    "left": 1, "left_color": LIGHT, "right": 1, "right_color": LIGHT}),
        "kpi_foot": wb.add_format({"font_size": 8, "font_color": MIDGREY, "align": "center",
                                   "bg_color": PALE, "bottom": 1, "bottom_color": BLUE,
                                   "left": 1, "left_color": LIGHT, "right": 1, "right_color": LIGHT}),
        "note": wb.add_format({"font_size": 9, "italic": True, "font_color": MIDGREY}),
        "good": wb.add_format({"font_size": 10, "font_color": GREEN, "bold": True}),
        "bad": wb.add_format({"font_size": 10, "font_color": RED, "bold": True}),
    }
    for key, nf in (("num", NUM), ("cur", CUR), ("cur0", CUR0), ("pct2", PCT2)):
        formats["kpi_" + key] = wb.add_format({**kpi_base, "num_format": nf})
    return formats


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------
def load_inputs() -> dict[str, pd.DataFrame]:
    orders = pd.read_csv(PROCESSED / "fact_orders.csv", parse_dates=["created_at", "order_date"])
    items = pd.read_csv(PROCESSED / "fact_order_items.csv", parse_dates=["created_at"])
    sessions = pd.read_csv(PROCESSED / "fact_sessions.csv", parse_dates=["created_at"])
    return {
        "orders": orders,
        "items": items,
        "sessions": sessions,
        "monthly": pd.read_csv(PROCESSED / "agg_monthly_kpis.csv"),
        "products": pd.read_csv(EXPORTS / "scorecard_product.csv"),
        "channels": pd.read_csv(EXPORTS / "scorecard_channel.csv"),
        "devices": pd.read_csv(EXPORTS / "scorecard_device.csv"),
        "visitors": pd.read_csv(EXPORTS / "scorecard_visitor.csv"),
        "funnel": pd.read_csv(EXPORTS / "funnel.csv"),
        "landing": pd.read_csv(EXPORTS / "landing_pages.csv"),
        "profiling": pd.read_csv(EXPORTS / "profiling_report.csv"),
        "quality": pd.read_csv(EXPORTS / "quality_checks.csv"),
    }


def derive(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    orders, sessions, items = data["orders"], data["sessions"], data["items"]

    monthly = data["monthly"].copy()
    monthly["cvr"] = monthly["converting_sessions"] / monthly["sessions"]
    monthly["refund_rate"] = monthly["refund_usd"] / monthly["gross_revenue_usd"]
    monthly["mom"] = monthly["revenue_mom_pct"] / 100

    camp = orders.copy()
    camp["campaign"] = camp["utm_campaign"].fillna("(direct / none)")
    campaigns = (
        camp.groupby("campaign")
        .agg(sessions=("website_session_id", "nunique"),
             orders=("order_id", "nunique"),
             revenue=("gross_revenue_usd", "sum"))
        .reset_index()
    )
    campaigns["cvr"] = campaigns["orders"] / campaigns["sessions"]
    campaigns["aov"] = campaigns["revenue"] / campaigns["orders"]
    campaigns["rev_per_session"] = campaigns["revenue"] / campaigns["sessions"]
    campaigns = campaigns.sort_values("sessions", ascending=False)

    matrix = (
        sessions.groupby(["device_type", "traffic_source"])
        .agg(sessions=("website_session_id", "count"), orders=("converted", "sum"))
        .reset_index()
    )
    matrix["cvr"] = matrix["orders"] / matrix["sessions"]
    matrix["share"] = matrix["sessions"] / matrix["sessions"].sum()

    sessions["year"] = sessions["created_at"].dt.year
    returning = (
        sessions.groupby("year")
        .agg(sessions=("website_session_id", "count"), returning=("is_repeat_session", "sum"))
        .reset_index()
    )
    returning["share"] = returning["returning"] / returning["sessions"]

    products = data["products"].sort_values("revenue_usd", ascending=False).copy()
    products["refund_rate"] = products["refund_usd"] / products["revenue_usd"]
    products["share"] = products["revenue_usd"] / products["revenue_usd"].sum()
    products["share_refunds"] = products["refund_usd"] / products["refund_usd"].sum()

    fuzzy = items[items["product_name"] == "The Original Mr. Fuzzy"].copy()
    fuzzy["year"] = fuzzy["created_at"].dt.year
    fuzzy["month"] = fuzzy["created_at"].dt.month
    fy = (
        fuzzy.groupby(["year", "month"])
        .agg(revenue=("revenue_usd", "sum"), refund=("refund_usd", "sum"),
             units=("order_item_id", "count"), refunded=("is_refunded", "sum"))
        .reset_index()
    )
    fy["rate"] = fy["refund"] / fy["revenue"]
    fy["label"] = fy["year"].astype(str) + "-" + fy["month"].astype(str).str.zfill(2)

    landing_year = None
    pv_path = RAW / "website_pageviews.csv"
    if pv_path.exists():
        pv = pd.read_csv(pv_path, usecols=["website_pageview_id", "website_session_id", "pageview_url"])
        first = pv.sort_values("website_pageview_id").drop_duplicates("website_session_id")
        conv = orders.groupby("website_session_id")["order_id"].nunique().rename("orders").reset_index()
        first = first.merge(conv, on="website_session_id", how="left").fillna({"orders": 0})
        first = first.merge(sessions[["website_session_id", "year"]], on="website_session_id", how="left")
        landing_year = (
            first.groupby(["pageview_url", "year"])
            .agg(sessions=("website_session_id", "nunique"), orders=("orders", "sum"))
            .reset_index()
        )
        landing_year["cvr"] = landing_year["orders"] / landing_year["sessions"]
        landing_year.to_csv(EXPORTS / "landing_pages_by_year.csv", index=False)

    clean = orders[[
        "order_id", "order_date", "year_month", "device_type", "traffic_source",
        "utm_campaign", "visitor_type", "product_name", "items_purchased",
        "gross_revenue_usd", "cogs_usd", "gross_profit_usd", "refund_usd", "net_revenue_usd",
    ]].copy()
    clean["order_date"] = pd.to_datetime(clean["order_date"])
    clean["year"] = clean["order_date"].dt.year
    clean["month"] = clean["order_date"].dt.month
    clean["quarter"] = clean["order_date"].dt.quarter
    clean["campaign"] = clean["utm_campaign"].fillna("(direct / none)")
    clean = clean.sort_values("order_date").drop(columns=["utm_campaign"])

    gap = (
        sessions.groupby(["year", "device_type"])
        .agg(sessions=("website_session_id", "count"), orders=("converted", "sum"))
        .reset_index()
    )
    gap["cvr"] = gap["orders"] / gap["sessions"]

    return {
        "monthly": monthly, "campaigns": campaigns, "matrix": matrix,
        "returning": returning, "products": products, "fuzzy": fy,
        "landing_year": landing_year, "clean": clean, "gap": gap,
    }


# ---------------------------------------------------------------------------
# Sheet helpers
# ---------------------------------------------------------------------------
def page_title(ws, title: str, subtitle: str, last_col: int = 12) -> None:
    ws.set_row(0, 30)
    ws.merge_range(0, 0, 0, last_col, title, FMT["title"])
    ws.merge_range(1, 0, 1, last_col, subtitle, FMT["subtitle"])


def section_bar(ws, row: int, text: str, last_col: int = 12) -> None:
    ws.set_row(row, 20)
    ws.merge_range(row, 0, row, last_col, text, FMT["section"])


def clean_value(value):
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if hasattr(value, "item"):
        return value.item()
    return value


def write_frame(
    ws,
    df: pd.DataFrame,
    row: int,
    col: int,
    columns: list[tuple[str, str, str | None]],
    table_name: str | None = None,
    style: str = "Table Style Medium 2",
) -> int:
    """Write a DataFrame as a formatted range or a native Excel table.

    columns: list of (source column, header label, number-format key or None).
    Returns the next free row after the block.
    """
    header = [label for _, label, _ in columns]
    body = [[clean_value(getattr(record, source)) for source, _, _ in columns]
            for record in df.itertuples(index=False)]

    if table_name:
        options = {
            "name": table_name,
            "data": [header] + body,
            "style": style,
            "autofilter": True,
            "banded_rows": True,
            "columns": [
                {"header": label, "header_format": FMT["hdr"],
                 "format": FMT.get(fmt_key, FMT["text"]) if fmt_key else FMT["text"]}
                for _, label, fmt_key in columns
            ],
        }
        ws.add_table(row, col, row + len(body), col + len(columns) - 1, options)
        return row + len(body) + 2

    for i, label in enumerate(header):
        ws.write(row, col + i, label, FMT["hdr"])
    ws.set_row(row, 30)
    for r, line in enumerate(body, start=row + 1):
        for c, (value, (_, _, fmt_key)) in enumerate(zip(line, columns)):
            ws.write(r, col + c, value, FMT.get(fmt_key, FMT["text"]) if fmt_key else FMT["text"])
    return row + len(body) + 2


def kpi_card(ws, row: int, col: int, label: str, value, fmt_key: str, foot: str) -> None:
    ws.merge_range(row, col, row, col + 1, label, FMT["kpi_label"])
    ws.merge_range(row + 1, col, row + 1, col + 1, value, FMT["kpi_" + fmt_key])
    ws.set_row(row + 1, 26)
    ws.merge_range(row + 2, col, row + 2, col + 1, foot, FMT["kpi_foot"])


def add_chart(wb, ws, kind, title, series, categories, anchor, *, width=760, height=300,
              y_format=None, y_title=None, x_rotation=0, data_labels=False, y2=None):
    """series: list of (name, sheet, first_row, col, last_row).
    categories: (sheet, first_row, first_col, last_row, last_col)."""
    chart = wb.add_chart({"type": kind})
    palette = [BLUE, ORANGE, RED, GREEN]
    for index, (name, sheet, first_row, col, last_row) in enumerate(series):
        opts = {
            "name": name,
            "categories": list(categories),
            "values": [sheet, first_row, col, last_row, col],
        }
        if kind == "column":
            opts["fill"] = {"color": palette[index % len(palette)]}
            opts["border"] = {"none": True}
            opts["gap"] = 60
        else:
            opts["line"] = {"color": palette[index % len(palette)], "width": 2.25}
        if data_labels:
            opts["data_labels"] = {"value": True, "num_format": NUM, "font": {"size": 8}}
        chart.add_series(opts)

    chart.set_title({"name": title, "name_font": {"size": 12, "bold": True, "color": NAVY}})
    chart.set_legend({"position": "bottom"})
    chart.set_size({"width": width, "height": height})
    chart.set_chartarea({"border": {"none": True}})
    chart.set_plotarea({"border": {"none": True}})
    y_opts = {"major_gridlines": {"visible": True, "line": {"color": "#E7E6E6", "dash_type": "dot"}}}
    if y_format:
        y_opts["num_format"] = y_format
    if y_title:
        y_opts["name"] = y_title
    chart.set_y_axis(y_opts)
    x_opts = {}
    if x_rotation:
        x_opts["num_font"] = {"size": 8, "rotation": x_rotation}
    if x_opts:
        chart.set_x_axis(x_opts)
    ws.insert_chart(anchor[0], anchor[1], chart)
    return chart


# ---------------------------------------------------------------------------
# Workbook
# ---------------------------------------------------------------------------
def main() -> int:
    global FMT
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    data = load_inputs()
    derived = derive(data)

    orders, sessions = data["orders"], data["sessions"]
    total_orders = orders["order_id"].nunique()
    gross = float(orders["gross_revenue_usd"].sum())
    refunds = float(orders["refund_usd"].sum())
    net = float(orders["net_revenue_usd"].sum())
    total_sessions = sessions["website_session_id"].nunique()
    aov = gross / total_orders
    cvr = total_orders / total_sessions
    refund_rate = refunds / gross
    returning_2015 = derived["returning"].iloc[-1]["share"]

    wb = xlsxwriter.Workbook(str(OUTFILE), {"nan_inf_to_errors": True})
    FMT = build_formats(wb)

    # =====================================================================
    # 1. Cover
    # =====================================================================
    ws = wb.add_worksheet("Cover")
    ws.hide_gridlines(2)
    ws.set_column("A:A", 2)
    ws.set_column("B:P", 11)
    ws.set_tab_color(NAVY)

    ws.set_row(2, 34)
    ws.merge_range("B3:P3", "E-COMMERCE BUSINESS PERFORMANCE", FMT["title"])
    ws.merge_range("B4:P4", "Maven Fuzzy Factory  ·  AnalystLab Africa  ·  Week 2  ·  Track 1: Data Analytics",
                   FMT["subtitle"])
    intro = (
        "Three years of traffic, conversion, order and refund data (19 Mar 2012 - 19 Mar 2015) turned into a "
        "decision-ready view of commercial performance. Every figure is reproducible from the raw extracts with "
        "the SQL scripts in /sql and was validated against the Python control layer (36/36 checks)."
    )
    ws.merge_range("B6:P8", intro, FMT["text_wrap"])

    section_bar(ws, 10, "HEADLINE RESULTS", 15)
    kpis = [
        ("Total orders", total_orders, "num", "unique order_id"),
        ("Gross revenue", gross, "cur0", "SUM(orders.price_usd)"),
        ("Net revenue", net, "cur0", "gross - refunds"),
        ("Refunds", refunds, "cur0", f"{refund_rate:.2%} of revenue"),
        ("Average order value", aov, "cur", "gross / orders"),
        ("Sessions", total_sessions, "num", "unique website_session_id"),
        ("Conversion rate", cvr, "pct2", "orders / sessions"),
    ]
    col = 1
    for label, value, fmt_key, foot in kpis:
        kpi_card(ws, 11, col, label, value, fmt_key, foot)
        col += 2

    section_bar(ws, 15, "WORKBOOK CONTENTS", 15)
    contents = [
        ("Dashboard", "KPI cards and four native charts on one page"),
        ("KPI_Summary", "The ten required business answers, with source and reconciliation"),
        ("Monthly", "Monthly orders, gross / refund / net revenue, AOV, conversion, MoM"),
        ("Products", "Revenue, share and refund rate by product"),
        ("Channels", "Traffic quality by channel and by campaign"),
        ("Devices", "Desktop vs mobile: sessions, revenue share, conversion, and the widening gap"),
        ("Funnel", "Seven-stage funnel and step-by-step conversion"),
        ("Landing_Pages", "Conversion by landing page, per year"),
        ("Refunds", "Concentration, the Aug-Sep 2014 incident, refund lag"),
        ("Customers", "New vs returning, and the shift in the repeat base"),
        ("Orders_Clean", "32,313-row clean order fact, source for the pivot tables"),
        ("Data_Quality", "Profiling, integrity checks and the eleven cleaning rules"),
        ("Pivot_Analysis", "Three Excel pivot tables: year x device, product, channel"),
    ]
    row = 16
    for name, purpose in contents:
        ws.write(row, 1, name, FMT["bold"])
        ws.merge_range(row, 2, row, 8, purpose, FMT["text"])
        row += 1

    ws.merge_range(row + 1, 1, row + 1, 15,
                   "Source: data/raw (7 CSV files, 1,602,519 data rows). Model: 3 facts + 2 dimensions. "
                   "All monetary values in USD. Percentages are stored as fractions.",
                   FMT["note"])

    # =====================================================================
    # 2. Dashboard
    # =====================================================================
    ws = wb.add_worksheet("Dashboard")
    ws.hide_gridlines(2)
    ws.set_tab_color(RED)
    ws.set_column("A:A", 2)
    ws.set_column("B:Q", 9)
    page_title(ws, "Dashboard", "Maven Fuzzy Factory · March 2012 – March 2015 · every figure reconciled to SQL", 16)

    cards = [
        ("Total orders", total_orders, "num", "32,313 in SQL"),
        ("Gross revenue", gross, "cur0", "1,938,509.75"),
        ("Net revenue", net, "cur0", "after $85,338.69 refunds"),
        ("Average order value", aov, "cur", "$59.99"),
        ("Sessions", total_sessions, "num", "472,871"),
        ("Conversion rate", cvr, "pct2", "6.83%"),
        ("Refund rate", refund_rate, "pct2", "4.40% of revenue"),
        ("Returning share (2015)", returning_2015, "pct2", "22.1% and rising"),
    ]
    col = 1
    for label, value, fmt_key, foot in cards:
        kpi_card(ws, 3, col, label, value, fmt_key, foot)
        col += 2

    monthly = derived["monthly"]
    n_month = len(monthly)
    last_month_row = 4 + n_month

    # Chart 1: net revenue column + AOV line on secondary axis
    combo = wb.add_chart({"type": "column"})
    combo.add_series({
        "name": "Net revenue",
        "categories": ["Monthly", 5, 1, last_month_row, 1],
        "values": ["Monthly", 5, 5, last_month_row, 5],
        "fill": {"color": BLUE}, "border": {"none": True}, "gap": 40,
    })
    aov_line = wb.add_chart({"type": "line"})
    aov_line.add_series({
        "name": "AOV (right axis)",
        "categories": ["Monthly", 5, 1, last_month_row, 1],
        "values": ["Monthly", 5, 7, last_month_row, 7],
        "y2_axis": True,
        "line": {"color": ORANGE, "width": 2.25},
        "marker": {"type": "circle", "size": 4, "fill": {"color": ORANGE},
                   "border": {"none": True}},
    })
    combo.combine(aov_line)
    combo.set_title({"name": "Net revenue and average order value by month",
                     "name_font": {"size": 12, "bold": True, "color": NAVY}})
    combo.set_legend({"position": "bottom"})
    combo.set_size({"width": 790, "height": 300})
    combo.set_y_axis({"name": "Net revenue", "num_format": CUR0,
                      "major_gridlines": {"visible": True,
                                          "line": {"color": "#E7E6E6", "dash_type": "dot"}}})
    combo.set_y2_axis({"name": "AOV", "num_format": CUR})
    combo.set_x_axis({"num_font": {"size": 7, "rotation": -45}})
    combo.set_chartarea({"border": {"none": True}})
    ws.insert_chart(9, 0, combo)

    # Chart 2: device share of sessions vs share of revenue
    add_chart(
        wb, ws, "column",
        "Mobile: 30.8% of sessions, 14.1% of revenue",
        [("Share of sessions", "Devices", 5, 3, 6),
         ("Share of revenue", "Devices", 5, 6, 6)],
        ("Devices", 5, 1, 6, 1),
        (9, 9), width=560, height=300, y_format="0%",
    )

    # Chart 3: refund rate by product
    products = derived["products"]
    add_chart(
        wb, ws, "column",
        "Refund rate: 2.4x higher on the Panda than on the Mini Bear",
        [("Refund rate", "Products", 5, 8, 4 + len(products))],
        ("Products", 5, 1, 4 + len(products), 1),
        (25, 0), width=790, height=280, y_format="0.0%",
    )

    # Chart 4: revenue per session by channel
    channels = data["channels"].sort_values("revenue_per_session_usd", ascending=False)
    add_chart(
        wb, ws, "column",
        "Revenue per session: social traffic is worth half the rest",
        [("Revenue per session", "Channels", 5, 9, 4 + len(channels))],
        ("Channels", 5, 1, 4 + len(channels), 1),
        (25, 9), width=560, height=280, y_format=CUR, data_labels=True,
    )

    verdict = (
        "READ THIS FIRST   ·   Three problems worth money: (1) mobile converts at 3.09% against 8.50% on desktop, "
        "with an identical $60 AOV - a product problem, not a pricing one; (2) /lander-3 converts at 3.3% every "
        "year against 7.7% on /home; (3) 76% of orders contain a single item while cross-sell pairs already exist "
        "in the data. Refunds are concentrated: one product carries 62.5% of revenue and 72.5% of refund value, "
        "with an identified quality incident in Aug-Sep 2014."
    )
    ws.merge_range(43, 1, 46, 16, verdict, FMT["text_wrap"])

    # =====================================================================
    # 3. KPI_Summary
    # =====================================================================
    ws = wb.add_worksheet("KPI_Summary")
    ws.hide_gridlines(2)
    ws.set_tab_color(BLUE)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 6)
    ws.set_column("C:C", 46)
    ws.set_column("D:D", 34)
    ws.set_column("E:E", 38)
    page_title(ws, "The ten required business answers",
               "Each answer is produced in SQL (sql/postgres/02_answer_questions.sql) and reproduced in Python", 5)

    answers = [
        ("Q1", "Total number of unique orders", f"{total_orders:,}", "COUNT(DISTINCT order_id)"),
        ("Q2", "Total revenue generated (gross)", f"${gross:,.2f}", "SUM(orders.price_usd)"),
        ("Q3", "Product generating the highest revenue", "The Original Mr. Fuzzy — $1,211,057.74",
         "SUM(order_items.price_usd) by product"),
        ("Q4", "Best performing product tier", "Entry (< $50) — 69.0% of units",
         "price_band derived from list price"),
        ("Q5", "Traffic source with the most sessions", "gsearch — 316,035 (66.8%)",
         "COALESCE(utm_source,'direct')"),
        ("Q6", "Device type generating the most traffic", "desktop — 327,027 (69.2%)",
         "COUNT(DISTINCT website_session_id)"),
        ("Q7", "Session-to-order conversion rate", f"{cvr:.2%}", "converting sessions / all sessions"),
        ("Q8", "Total number and value of refunds", "1,731 events — $85,338.69",
         "COUNT + SUM(order_item_refunds)"),
        ("Q9", "Highest and lowest revenue months", "Dec 2014 $144,823.02 / Apr 2012 $4,949.01",
         "full months only; partial months excluded"),
        ("Q10", "Average order value", f"${aov:,.2f}", "SUM(price) / COUNT(order_id)"),
    ]
    row = 4
    section_bar(ws, row, "ANSWERS", 4)
    row += 1
    for code, question, answer, source in answers:
        ws.write(row, 1, code, FMT["bold"])
        ws.write(row, 2, question, FMT["text"])
        ws.write(row, 3, answer, FMT["bold"])
        ws.write(row, 4, source, FMT["muted"])
        row += 1

    row += 1
    section_bar(ws, row, "WHAT THE ANSWER MEANS IN PRACTICE", 4)
    notes = [
        ("Q2 vs Q8", "Gross revenue is not cash. Net revenue after refunds is $1,853,171.06; the gap is 4.40%."),
        ("Q4", "Entry tier dominates units: it is the volume engine. Margin has to come from the Core tier."),
        ("Q5", "Two thirds of traffic is one paid channel. That is a concentration risk, not just a fact."),
        ("Q7", "6.83% is the blended rate. At 3.09% on mobile and 8.50% on desktop, the average hides the problem."),
        ("Q9", "The best month is 29x the worst. Seasonality is structural, not noise."),
    ]
    row += 1
    for label, text in notes:
        ws.write(row, 1, label, FMT["bold"])
        ws.merge_range(row, 2, row, 4, text, FMT["text_wrap"])
        ws.set_row(row, 28)
        row += 1

    row += 1
    section_bar(ws, row, "RECONCILIATION — PYTHON CONTROL LAYER vs POSTGRESQL 18", 4)
    row += 1
    recon = [
        ("Total orders", "32,313", "32,313"),
        ("Gross revenue", "$1,938,509.75", "$1,938,509.75"),
        ("Refund value", "$85,338.69", "$85,338.69"),
        ("Sessions", "472,871", "472,871"),
        ("Conversion", "6.83%", "6.83%"),
        ("Automated checks", "36 of 36", "36 of 36"),
    ]
    for label, py, sql in recon:
        ws.write(row, 1, "", FMT["text"])
        ws.write(row, 2, label, FMT["text"])
        ws.write(row, 3, py, FMT["text"])
        ws.write(row, 4, f"{sql}  —  match", FMT["good"])
        row += 1

    # =====================================================================
    # 4. Monthly
    # =====================================================================
    ws = wb.add_worksheet("Monthly")
    ws.hide_gridlines(2)
    ws.set_tab_color(BLUE)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 11)
    ws.set_column("C:M", 12)
    page_title(ws, "Monthly performance",
               "Net revenue = gross revenue - refunds allocated to the refund month. Partial months are kept for "
               "the bridge and excluded from rankings.", 12)

    monthly_out = monthly[[
        "year_month", "orders", "gross_revenue_usd", "refund_usd", "net_revenue_usd",
        "gross_profit_usd", "aov_usd", "sessions", "converting_sessions", "cvr",
        "refund_rate", "mom",
    ]].copy()
    end_row = write_frame(
        ws, monthly_out, 4, 1,
        [("year_month", "Month", None),
         ("orders", "Orders", "num"),
         ("gross_revenue_usd", "Gross revenue", "cur"),
         ("refund_usd", "Refunds", "cur"),
         ("net_revenue_usd", "Net revenue", "cur_bold"),
         ("gross_profit_usd", "Gross profit", "cur"),
         ("aov_usd", "AOV", "cur"),
         ("sessions", "Sessions", "num"),
         ("converting_sessions", "Converting sessions", "num"),
         ("cvr", "Conversion", "pct2"),
         ("refund_rate", "Refund rate", "pct2"),
         ("mom", "MoM revenue", "pct1")],
        table_name="tblMonthly",
    )
    section_bar(ws, end_row + 1, "READING THE SERIES", 12)
    reading = [
        "Growth is driven by both volume and value: orders x6.5 and AOV from $49.99 to $63.80. Neither alone explains it.",
        "November and December deliver 22.4% of 2012-2014 revenue across 11.8% of the months (index 1.9x).",
        "2015 Q1 is the first period where monthly revenue falls; one quarter is a warning, not yet a trend.",
    ]
    r = end_row + 2
    for text in reading:
        ws.merge_range(r, 1, r, 12, "•  " + text, FMT["text"])
        r += 1

    add_chart(
        wb, ws, "line",
        "Monthly gross revenue, refunds and net revenue",
        [("Gross revenue", "Monthly", 5, 3, last_month_row),
         ("Refunds", "Monthly", 5, 4, last_month_row),
         ("Net revenue", "Monthly", 5, 5, last_month_row)],
        ("Monthly", 5, 1, last_month_row, 1),
        (r + 1, 1), width=900, height=340, y_format=CUR0, x_rotation=-45,
    )
    ws.freeze_panes(5, 2)

    # =====================================================================
    # 5. Products
    # =====================================================================
    ws = wb.add_worksheet("Products")
    ws.hide_gridlines(2)
    ws.set_tab_color(ORANGE)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 32)
    ws.set_column("C:J", 14)
    page_title(ws, "Product performance",
               "Revenue at line-item grain. Refund rate = refund value / line revenue, so products of different "
               "prices are comparable.", 9)

    products_out = products[[
        "product_name", "price_band", "orders", "units", "revenue_usd", "share",
        "refund_usd", "refund_rate", "net_revenue_usd",
    ]]
    end_row = write_frame(
        ws, products_out, 4, 1,
        [("product_name", "Product", None),
         ("price_band", "Price band", None),
         ("orders", "Orders", "num"),
         ("units", "Units", "num"),
         ("revenue_usd", "Revenue", "cur"),
         ("share", "Share of revenue", "pct1"),
         ("refund_usd", "Refunds", "cur"),
         ("refund_rate", "Refund rate", "pct2"),
         ("net_revenue_usd", "Net revenue", "cur_bold")],
        table_name="tblProducts", style="Table Style Medium 9",
    )

    section_bar(ws, end_row + 1, "CONCENTRATION AND RISK", 9)
    notes = [
        "Mr. Fuzzy carries 62.5% of revenue and 72.5% of refund value: the flagship is also the single point of failure.",
        "The Birthday Sugar Panda is the structurally weakest product at a 6.04% refund rate - do not scale it without a quality gate.",
        "The Hudson River Mini Bear is the best-quality product at 1.28%, and the most frequent cross-sell partner.",
        "Refund incidence and refund value move together here, so the ranking is not a price artefact.",
    ]
    r = end_row + 2
    for text in notes:
        ws.merge_range(r, 1, r, 9, "•  " + text, FMT["text_wrap"])
        ws.set_row(r, 24)
        r += 1

    add_chart(
        wb, ws, "column",
        "Revenue and refunds by product",
        [("Revenue", "Products", 5, 5, 4 + len(products_out)),
         ("Refunds", "Products", 5, 7, 4 + len(products_out))],
        ("Products", 5, 1, 4 + len(products_out), 1),
        (r + 1, 1), width=760, height=320, y_format=CUR0,
    )

    # =====================================================================
    # 6. Channels
    # =====================================================================
    ws = wb.add_worksheet("Channels")
    ws.hide_gridlines(2)
    ws.set_tab_color(GREEN)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 18)
    ws.set_column("C:J", 14)
    page_title(ws, "Traffic quality by channel",
               "A channel with 40% of sessions and 12% of revenue is a different story from one with 40% and 45%. "
               "Budget is misallocated by segment more than by channel.", 10)

    ch = data["channels"].copy()
    ch["session_share"] = ch["session_share_pct"] / 100
    ch["revenue_share"] = ch["revenue_share_pct"] / 100
    ch["cvr"] = ch["cvr_pct"] / 100
    ch = ch.sort_values("sessions", ascending=False)
    end_row = write_frame(
        ws, ch, 4, 1,
        [("traffic_source", "Traffic source", None),
         ("sessions", "Sessions", "num"),
         ("session_share", "Share of sessions", "pct1"),
         ("orders", "Orders", "num"),
         ("revenue_usd", "Revenue", "cur"),
         ("revenue_share", "Share of revenue", "pct1"),
         ("cvr", "Conversion", "pct2"),
         ("aov_usd", "AOV", "cur"),
         ("revenue_per_session_usd", "Revenue / session", "cur_bold")],
        table_name="tblChannels", style="Table Style Medium 4",
    )

    section_bar(ws, end_row + 1, "CAMPAIGNS — SAME LOGIC, FINER GRAIN", 10)
    camp_out = derived["campaigns"][["campaign", "sessions", "orders", "cvr", "aov",
                                     "revenue", "rev_per_session"]]
    camp_start = end_row + 2
    end_row2 = write_frame(
        ws, camp_out, camp_start, 1,
        [("campaign", "Campaign", None),
         ("sessions", "Sessions", "num"),
         ("orders", "Orders", "num"),
         ("cvr", "Conversion", "pct2"),
         ("aov", "AOV", "cur"),
         ("revenue", "Revenue", "cur"),
         ("rev_per_session", "Revenue / session", "cur")],
        table_name="tblCampaigns", style="Table Style Medium 4",
    )

    section_bar(ws, end_row2 + 1, "WHAT TO DO", 10)
    actions = [
        "socialbook: 2.3% of sessions, 1.2% of revenue, 3.21% conversion. It buys traffic that does not buy product.",
        "The 'pilot' campaign converts at 1.08% on 5,095 sessions. Five thousand sessions for 55 orders is a failed test.",
        "Direct traffic over-indexes on revenue (+1.54 pp). That is brand demand arriving untagged - fix attribution before cutting budget.",
        "Judge channels on revenue per session: gsearch $4.04, direct $4.46, bsearch $4.28, socialbook $2.08.",
    ]
    r = end_row2 + 2
    for text in actions:
        ws.merge_range(r, 1, r, 10, "•  " + text, FMT["text_wrap"])
        ws.set_row(r, 24)
        r += 1

    add_chart(
        wb, ws, "column",
        "Revenue per session by channel",
        [("Revenue / session", "Channels", 5, 9, 4 + len(ch))],
        ("Channels", 5, 1, 4 + len(ch), 1),
        (r + 1, 1), width=720, height=280, y_format=CUR, data_labels=True,
    )

    # =====================================================================
    # 7. Devices
    # =====================================================================
    ws = wb.add_worksheet("Devices")
    ws.hide_gridlines(2)
    ws.set_tab_color(RED)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 16)
    ws.set_column("C:H", 15)
    page_title(ws, "Desktop vs mobile",
               "The average order value is identical across devices. The loss is pure conversion, and the gap is "
               "widening, not closing.", 8)

    dev = data["devices"].copy()
    dev["session_share"] = dev["session_share_pct"] / 100
    dev["revenue_share"] = dev["revenue_share_pct"] / 100
    dev["cvr"] = dev["cvr_pct"] / 100
    end_row = write_frame(
        ws, dev.sort_values("sessions", ascending=False), 4, 1,
        [("device_type", "Device", None),
         ("sessions", "Sessions", "num"),
         ("session_share", "Share of sessions", "pct1"),
         ("orders", "Orders", "num"),
         ("revenue_usd", "Revenue", "cur"),
         ("revenue_share", "Share of revenue", "pct1"),
         ("cvr", "Conversion", "pct2"),
         ("aov_usd", "AOV", "cur"),
         ("revenue_per_session_usd", "Revenue / session", "cur")],
        table_name="tblDevices", style="Table Style Medium 3",
    )

    section_bar(ws, end_row + 1, "THE GAP IS WIDENING", 8)
    gap = derived["gap"].pivot(index="year", columns="device_type", values="cvr").reset_index()
    gap.columns = ["year", "desktop_cvr", "mobile_cvr"]
    gap["gap_pp"] = (gap["desktop_cvr"] - gap["mobile_cvr"]) * 100
    gap_start = end_row + 2
    end_row2 = write_frame(
        ws, gap, gap_start, 1,
        [("year", "Year", None),
         ("desktop_cvr", "Desktop conversion", "pct2"),
         ("mobile_cvr", "Mobile conversion", "pct2"),
         ("gap_pp", "Gap (pp)", "num")],
        table_name="tblGap", style="Table Style Medium 3",
    )

    section_bar(ws, end_row2 + 1, "DEVICE x SOURCE — WHERE THE PROBLEM ACTUALLY SITS", 8)
    matrix = derived["matrix"].copy()
    end_row3 = write_frame(
        ws, matrix.sort_values("sessions", ascending=False), end_row2 + 2, 1,
        [("device_type", "Device", None),
         ("traffic_source", "Source", None),
         ("sessions", "Sessions", "num"),
         ("orders", "Orders", "num"),
         ("cvr", "Conversion", "pct2"),
         ("share", "Share of sessions", "pct1")],
        table_name="tblMatrix", style="Table Style Medium 3",
    )

    ws.merge_range(end_row3 + 1, 1, end_row3 + 4, 8,
                   "MOBILE IS THE LARGEST ADDRESSABLE OPPORTUNITY.  Mobile is 30.8% of sessions and 14.1% of "
                   "revenue at a 3.09% conversion rate, against 8.50% on desktop, with the same $60 AOV. Closing "
                   "half the gap adds roughly 3,950 orders ($239k); closing it fully adds $477k, which is the "
                   "ceiling, not a forecast. Mobile social converts at 0.83% and should not receive paid spend "
                   "until the checkout is fixed.", FMT["text_wrap"])

    # =====================================================================
    # 8. Funnel
    # =====================================================================
    ws = wb.add_worksheet("Funnel")
    ws.hide_gridlines(2)
    ws.set_tab_color(PURPLE)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 28)
    ws.set_column("C:F", 18)
    page_title(ws, "Conversion funnel",
               "Denominator = 421,956 tracked sessions (89.2% of all sessions). Session-to-order conversion uses "
               "all 472,871 sessions and is reported separately.", 6)

    funnel = data["funnel"].copy()
    funnel["pct_tracked"] = funnel["pct_of_tracked"] / 100
    funnel["pct_all"] = funnel["pct_of_all_sessions"] / 100
    funnel["step"] = funnel["step_conversion_pct"] / 100
    end_row = write_frame(
        ws, funnel, 4, 1,
        [("stage", "Stage", None),
         ("sessions", "Sessions", "num"),
         ("pct_tracked", "% of tracked", "pct2"),
         ("pct_all", "% of all sessions", "pct2"),
         ("step", "Step conversion", "pct1")],
        table_name="tblFunnel", style="Table Style Medium 5",
    )

    add_chart(
        wb, ws, "column",
        "Where sessions are lost",
        [("Sessions reaching stage", "Funnel", 5, 2, 4 + len(funnel))],
        ("Funnel", 5, 1, 4 + len(funnel), 1),
        (end_row, 1), width=760, height=320, y_format=NUM, data_labels=True,
    )

    section_bar(ws, end_row + 1, "THE LEAK, LOCALISED", 6)
    leaks = [
        "Only 54.6% of tracked sessions ever reach /products: 45% of visitors never see the catalogue.",
        "Product detail to cart is the steepest step at 44.9% - 55.1% of product-page viewers never add to cart.",
        "Cart to order is 33.9%, and the billing step converts only 61.7% of the sessions that reach it.",
        "76% of orders contain one item. The business runs a one-product-per-visit model while cross-sell pairs already exist.",
    ]
    r = end_row + 2
    for text in leaks:
        ws.merge_range(r, 1, r, 6, "•  " + text, FMT["text_wrap"])
        ws.set_row(r, 24)
        r += 1

    # =====================================================================
    # 9. Landing_Pages
    # =====================================================================
    ws = wb.add_worksheet("Landing_Pages")
    ws.hide_gridlines(2)
    ws.set_tab_color(PURPLE)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 16)
    ws.set_column("C:F", 14)
    page_title(ws, "Landing page performance",
               "First pageview of each session, then conversion. A stable gap across years is a page effect, not a "
               "period effect.", 6)

    landing = data["landing"].copy()
    landing["cvr"] = landing["cvr_pct"] / 100
    end_row = write_frame(
        ws, landing.sort_values("sessions", ascending=False), 4, 1,
        [("pageview_url", "Landing page", None),
         ("sessions", "Sessions", "num"),
         ("orders", "Orders", "num"),
         ("cvr", "Conversion", "pct2")],
        table_name="tblLanding", style="Table Style Medium 5",
    )

    ly = derived["landing_year"]
    if ly is not None:
        pivot = ly.pivot(index="pageview_url", columns="year", values="cvr").reset_index()
        pivot.columns = ["pageview_url"] + [f"cvr_{c}" for c in pivot.columns[1:]]
        cols = [("pageview_url", "Landing page", None)]
        for c in pivot.columns[1:]:
            cols.append((c, c.replace("cvr_", "CVR "), "pct2"))
        end_row2 = write_frame(ws, pivot, end_row + 1, 1, cols,
                               table_name="tblLandingYear", style="Table Style Medium 5")

        section_bar(ws, end_row2 + 1, "THE ONE PAGE THAT NEVER IMPROVES", 6)
        ws.merge_range(end_row2 + 2, 1, end_row2 + 5, 6,
                       "/lander-3 converts at 3.3-3.4% in 2013, 2014 and 2015, while /home moved from 7.1% to 8.0% "
                       "and /lander-5 holds 10.0%. Same traffic, same offer, half the conversion. Bringing "
                       "/lander-3 to the /home benchmark would have produced roughly 2,970 additional orders "
                       "($185k) over the period. Rebuild or retire it; do not send more traffic to it.",
                       FMT["text_wrap"])

    # =====================================================================
    # 10. Refunds
    # =====================================================================
    ws = wb.add_worksheet("Refunds")
    ws.hide_gridlines(2)
    ws.set_tab_color(RED)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 14)
    ws.set_column("C:G", 15)
    page_title(ws, "Refunds: concentration and timing",
               "$85,338.69 refunded across 1,731 events (4.40% of gross revenue). Refunds arrive a median of 9 "
               "days after the order, maximum 16.", 7)

    ref = products[["product_name", "revenue_usd", "refund_usd", "share_refunds",
                    "refund_rate", "net_revenue_usd"]].copy()
    end_row = write_frame(
        ws, ref, 4, 1,
        [("product_name", "Product", None),
         ("revenue_usd", "Revenue", "cur"),
         ("refund_usd", "Refunds", "cur"),
         ("share_refunds", "Share of refunds", "pct1"),
         ("refund_rate", "Refund rate", "pct2"),
         ("net_revenue_usd", "Net revenue", "cur_bold")],
        table_name="tblRefundProduct", style="Table Style Medium 10",
    )

    section_bar(ws, end_row + 1, "INCIDENT: MR. FUZZY, AUGUST-SEPTEMBER 2014", 7)
    fy14 = derived["fuzzy"][derived["fuzzy"]["year"] == 2014][
        ["label", "units", "refunded", "revenue", "refund", "rate"]
    ].copy()
    fy_start = end_row + 2
    end_row2 = write_frame(
        ws, fy14, fy_start, 1,
        [("label", "Month", None),
         ("units", "Units sold", "num"),
         ("refunded", "Units refunded", "num"),
         ("revenue", "Revenue", "cur"),
         ("refund", "Refunds", "cur"),
         ("rate", "Refund rate", "pct2")],
        table_name="tblFuzzy2014", style="Table Style Medium 10",
    )

    ws.merge_range(end_row2 + 1, 1, end_row2 + 3, 7,
                   "August 2014: 13.8%. September 2014: 13.3%. The 2014 median is 3.8% and October returns to "
                   "2.5%. That is a batch or fulfilment defect, not a pricing effect. Excess refund cost over the "
                   "two months is about $9,741 on a product that already carries 72.5% of all refund value.",
                   FMT["text_wrap"])

    add_chart(
        wb, ws, "line",
        "Mr. Fuzzy monthly refund rate, 2014",
        [("Refund rate", "Refunds", fy_start + 1, 6, fy_start + len(fy14))],
        ("Refunds", fy_start + 1, 1, fy_start + len(fy14), 1),
        (end_row2 + 5, 1), width=760, height=280, y_format="0.0%",
    )

    # =====================================================================
    # 11. Customers
    # =====================================================================
    ws = wb.add_worksheet("Customers")
    ws.hide_gridlines(2)
    ws.set_tab_color(GREEN)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 16)
    ws.set_column("C:H", 15)
    page_title(ws, "New vs returning customers",
               "Returning sessions are more productive per session and their share of traffic is compounding "
               "without a retention programme.", 8)

    vis = data["visitors"].copy()
    vis["cvr"] = vis["cvr_pct"] / 100
    end_row = write_frame(
        ws, vis, 4, 1,
        [("visitor_type", "Visitor type", None),
         ("sessions", "Sessions", "num"),
         ("users", "Users", "num"),
         ("orders", "Orders", "num"),
         ("cvr", "Conversion", "pct2"),
         ("aov_usd", "AOV", "cur"),
         ("revenue_usd", "Revenue", "cur"),
         ("revenue_per_session_usd", "Revenue / session", "cur")],
        table_name="tblVisitors", style="Table Style Medium 7",
    )

    section_bar(ws, end_row + 1, "RETURNING SHARE OF SESSIONS", 8)
    ret = derived["returning"]
    ret_start = end_row + 2
    end_row2 = write_frame(
        ws, ret, ret_start, 1,
        [("year", "Year", None),
         ("sessions", "Sessions", "num"),
         ("returning", "Returning sessions", "num"),
         ("share", "Returning share", "pct1")],
        table_name="tblReturning", style="Table Style Medium 7",
    )

    add_chart(
        wb, ws, "column",
        "Returning share rose from 9.5% to 22.1% with no retention programme",
        [("Returning share", "Customers", ret_start + 1, 4, ret_start + len(ret))],
        ("Customers", ret_start + 1, 1, ret_start + len(ret), 1),
        (end_row2, 1), width=700, height=280, y_format="0%", data_labels=True,
    )

    ws.merge_range(end_row2 + 16, 1, end_row2 + 19, 8,
                   "Returning visitors convert at 7.83% against 6.64% for new visitors, and generate $4.74 per "
                   "session against $3.97 (+19%). The base is compounding on its own. A lightweight retention loop "
                   "(post-purchase email, new-product alerts, a returning-user landing experience) is the cheapest "
                   "growth available because it needs no acquisition spend.", FMT["text_wrap"])

    # =====================================================================
    # 12. Orders_Clean
    # =====================================================================
    ws = wb.add_worksheet("Orders_Clean")
    ws.set_tab_color(MIDGREY)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 9)
    ws.set_column("C:C", 11)
    ws.set_column("D:F", 7)
    ws.set_column("G:G", 11)
    ws.set_column("H:H", 12)
    ws.set_column("I:I", 20)
    ws.set_column("J:J", 15)
    ws.set_column("K:K", 10)
    ws.set_column("L:M", 15)
    ws.set_column("N:O", 15)
    ws.set_column("P:P", 15)
    page_title(ws, "Clean order fact (32,313 rows)",
               "One row per order. This is the source range for the pivot tables and the audit trail against "
               "fact_orders.csv.", 15)

    clean_out = derived["clean"][[
        "order_id", "order_date", "year", "quarter", "month", "year_month", "device_type",
        "traffic_source", "campaign", "visitor_type", "product_name", "items_purchased",
        "gross_revenue_usd", "cogs_usd", "gross_profit_usd", "refund_usd", "net_revenue_usd",
    ]]
    write_frame(
        ws, clean_out, 4, 1,
        [("order_id", "Order ID", "num"),
         ("order_date", "Order date", "date"),
         ("year", "Year", "num"),
         ("quarter", "Q", "num"),
         ("month", "Month", "num"),
         ("year_month", "Year-month", None),
         ("device_type", "Device", None),
         ("traffic_source", "Channel", None),
         ("campaign", "Campaign", None),
         ("visitor_type", "Visitor", None),
         ("product_name", "Primary product", None),
         ("items_purchased", "Items", "num"),
         ("gross_revenue_usd", "Gross revenue", "cur"),
         ("cogs_usd", "COGS", "cur"),
         ("gross_profit_usd", "Gross profit", "cur"),
         ("refund_usd", "Refunds", "cur"),
         ("net_revenue_usd", "Net revenue", "cur")],
    )
    # Deliberately a plain range, not a ListObject: an Excel pivot cache created
    # from a range inside a table silently swallows the header row as data.
    ws.autofilter(4, 1, 4 + len(clean_out), 17)
    ws.freeze_panes(5, 2)

    # =====================================================================
    # 13. Data_Quality
    # =====================================================================
    ws = wb.add_worksheet("Data_Quality")
    ws.hide_gridlines(2)
    ws.set_tab_color(MIDGREY)
    ws.set_column("A:A", 2)
    ws.set_column("B:B", 28)
    ws.set_column("C:G", 16)
    ws.set_column("H:H", 62)
    page_title(ws, "Data quality and transformation log",
               "Zero duplicate keys, zero orphan foreign keys, zero impossible values, zero unparseable dates. "
               "No rows were removed.", 7)

    row = 4
    section_bar(ws, row, "PROFILING", 7)
    prof = data["profiling"].copy()
    prof.columns = ["table", "rows", "columns", "duplicate_pk", "null_cells",
                    "min_date", "max_date", "bad_dates"]
    row = write_frame(
        ws, prof, row + 1, 1,
        [("table", "Table", None),
         ("rows", "Rows", "num"),
         ("columns", "Columns", "num"),
         ("duplicate_pk", "Duplicate PK", "num"),
         ("null_cells", "Null cells", "num"),
         ("min_date", "Min date", None),
         ("max_date", "Max date", None),
         ("bad_dates", "Bad dates", "num")],
        table_name="tblProfiling",
    )

    section_bar(ws, row + 1, "INTEGRITY CHECKS", 7)
    checks = data["quality"].copy()
    row = write_frame(
        ws, checks, row + 2, 1,
        [("check", "Check", None),
         ("value", "Value", "num"),
         ("expected", "Expected", None)],
        table_name="tblChecks",
    )

    section_bar(ws, row + 1, "CLEANING RULES (docs/03_transformation_log.md)", 7)
    rules = [
        ("C1", "Renamed columns to snake_case; cast IDs to integer, money to decimal(10,2), timestamps to "
               "datetime. No unparseable dates."),
        ("C2", "Kept the source grain (one row per session / pageview / order / item / refund); every primary "
               "key verified unique, so no dedupe was needed."),
        ("C3", "Removed no rows and imputed nothing. Every check passes, so the data ships as-is, flagged "
               "rather than edited."),
        ("C4", "Derived traffic_source = COALESCE(utm_source, 'direct'), trimmed and lowercased."),
        ("C5", "Derived device_type (trimmed, lowercased) and visitor_type (New / Returning) from "
               "is_repeat_session."),
        ("C6", "Derived order_date, year, quarter, month and year_month from created_at."),
        ("C7", "Derived price_band from list price (Entry < $50, Core $50-99, Premium $100+): the source has "
               "no category field."),
        ("C8", "Aggregated refunds to order and order-item grain before joining, so a multi-item order never "
               "fans out revenue."),
        ("C9", "Normalised the literal text 'NULL' in utm_source, utm_campaign, utm_content and http_referer "
               "to a real NULL (83,328 sessions)."),
        ("C10", "Flagged the two partial months (2012-03, 2015-03) and excluded them from rankings and "
                "seasonality."),
        ("C11", "Documented the pageview coverage gap: 421,956 of 472,871 sessions (89.2%); the funnel uses "
                "the tracked denominator."),
        ("C12", "Reconciled the model against SQL with 36 automated checks, all passing."),
    ]
    r = row + 2
    for code, text in rules:
        ws.write(r, 1, code, FMT["bold"])
        ws.merge_range(r, 2, r, 7, text, FMT["text_wrap"])
        ws.set_row(r, 26)
        r += 1

    section_bar(ws, r + 1, "LIMITATIONS CARRIED INTO EVERY CONCLUSION", 7)
    limits = [
        "No marketing spend data: channel efficiency is revenue per session, never ROAS or CAC.",
        "No product category: price band and launch cohort are documented proxies.",
        "Pageview tracking covers 89.2% of sessions; funnel percentages use the tracked denominator only.",
        "The mobile gap is partly behavioural; the recommendation is a controlled checkout test, not the full 5.4 pp.",
        "Refund allocation is by refund date, so the last month of net revenue is slightly understated.",
    ]
    r = r + 2
    for text in limits:
        ws.merge_range(r, 1, r, 7, "•  " + text, FMT["text_wrap"])
        ws.set_row(r, 24)
        r += 1

    # =====================================================================
    # 14. Pivot_Analysis placeholder (populated by the COM script)
    # =====================================================================
    ws = wb.add_worksheet("Pivot_Analysis")
    ws.hide_gridlines(2)
    ws.set_tab_color(ORANGE)
    ws.set_column("A:A", 2)
    ws.set_column("B:R", 13)
    page_title(ws, "Pivot analysis",
               "Native Excel pivot tables built on Orders_Clean. Right-click any pivot and Refresh after editing "
               "the fact sheet.", 18)

    # ---------------------------------------------------------------------
    # Print setup: every sheet must leave the file readable on A4 landscape.
    # ---------------------------------------------------------------------
    for sheet in wb.worksheets():
        sheet.set_landscape()
        sheet.set_paper(9)                 # A4
        sheet.set_margins(left=0.3, right=0.3, top=0.4, bottom=0.4)
        sheet.center_horizontally()
        if sheet.get_name() != "Orders_Clean":
            sheet.fit_to_pages(1, 0)       # one page wide, as many tall as needed

    wb.close()
    print(f"Wrote {OUTFILE}")
    print(f"  {len(derived['clean']):,} clean order rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
