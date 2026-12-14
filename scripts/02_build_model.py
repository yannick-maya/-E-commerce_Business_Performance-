"""Build the analysis-ready model from the raw extracts.

Reference implementation of the cleaning rules in docs/03_transformation_log.md.
Produces the same star schema that `sql/04_reporting_views.sql` exposes to
Power BI, so the two tools can be reconciled value by value.

Usage
-----
    python scripts/02_build_model.py

Outputs (data/processed/)
--------------------------
    dim_calendar.csv
    dim_product.csv
    fact_orders.csv
    fact_sessions.csv
    fact_order_items.csv
    agg_monthly_kpis.csv
    agg_channel_performance.csv
    agg_product_performance.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

PRICE_BAND_BINS = [0, 50, 100, float("inf")]
PRICE_BAND_LABELS = ["Entry (< $50)", "Core ($50-$99)", "Premium ($100+)"]


def read(filename: str, required: bool = True) -> pd.DataFrame | None:
    path = RAW / filename
    if not path.exists():
        if required:
            raise FileNotFoundError(f"Missing required file: {path}")
        return None
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    for col in ("created_at",):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def price_band(series: pd.Series) -> pd.Series:
    return pd.cut(series, bins=PRICE_BAND_BINS, labels=PRICE_BAND_LABELS, right=False)


def main() -> int:
    PROCESSED.mkdir(parents=True, exist_ok=True)

    sessions = read("website_sessions.csv")
    orders = read("orders_mav.csv")
    items = read("order_items.csv")
    refunds = read("order_item_refunds.csv")
    products = read("products.csv")
    pageviews = read("website_pageviews.csv", required=False)

    # --- Dimensions -----------------------------------------------------------
    dim_product = products.copy()
    dim_product["launch_month"] = dim_product["created_at"].dt.strftime("%Y-%m")

    start, end = orders["created_at"].min().normalize(), orders["created_at"].max().normalize()
    dim_calendar = pd.DataFrame({"date_key": pd.date_range(start, end, freq="D")})
    dim_calendar["year"] = dim_calendar["date_key"].dt.year
    dim_calendar["quarter"] = dim_calendar["date_key"].dt.quarter
    dim_calendar["year_month"] = dim_calendar["date_key"].dt.strftime("%Y-%m")
    dim_calendar["month_name"] = dim_calendar["date_key"].dt.strftime("%B")
    dim_calendar["iso_week"] = dim_calendar["date_key"].dt.isocalendar().week.astype("Int64")
    dim_calendar["day_name"] = dim_calendar["date_key"].dt.day_name()
    dim_calendar["is_weekend"] = dim_calendar["date_key"].dt.day_of_week.isin([5, 6]).astype(int)

    # --- Sessions fact --------------------------------------------------------
    sessions = sessions.copy()
    sessions["traffic_source"] = sessions["utm_source"].fillna("direct").str.strip().str.lower()
    sessions["device_type"] = sessions["device_type"].str.strip().str.lower()
    sessions["visitor_type"] = sessions["is_repeat_session"].map({1: "Returning", 0: "New"})
    sessions["session_date"] = sessions["created_at"].dt.normalize()
    sessions["year_month"] = sessions["created_at"].dt.strftime("%Y-%m")

    if pageviews is not None:
        depth = pageviews.groupby("website_session_id").size().rename("pageviews")
        sessions = sessions.merge(depth, on="website_session_id", how="left")
    else:
        sessions["pageviews"] = pd.NA

    session_orders = (
        orders.groupby("website_session_id")
        .agg(orders=("order_id", "nunique"), session_revenue_usd=("price_usd", "sum"))
    )
    fact_sessions = sessions.merge(session_orders, on="website_session_id", how="left")
    fact_sessions[["orders", "session_revenue_usd"]] = (
        fact_sessions[["orders", "session_revenue_usd"]].fillna(0)
    )
    fact_sessions["converted"] = (fact_sessions["orders"] > 0).astype(int)

    # --- Orders fact (one row per order — never fan out) ----------------------
    refund_value = (
        refunds.groupby("order_id")
        .agg(refund_events=("order_item_refund_id", "nunique"), refund_usd=("refund_amount_usd", "sum"))
    )
    fact_orders = (
        orders.merge(refund_value, on="order_id", how="left")
        .merge(dim_product[["product_id", "product_name"]],
               left_on="primary_product_id", right_on="product_id", how="left")
        .merge(sessions[["website_session_id", "device_type", "traffic_source",
                         "utm_campaign", "is_repeat_session", "visitor_type"]],
               on="website_session_id", how="left")
    )
    fact_orders["refund_events"] = fact_orders["refund_events"].fillna(0).astype(int)
    fact_orders["refund_usd"] = fact_orders["refund_usd"].fillna(0.0)
    fact_orders["gross_revenue_usd"] = fact_orders["price_usd"]
    fact_orders["gross_profit_usd"] = fact_orders["price_usd"] - fact_orders["cogs_usd"]
    fact_orders["net_revenue_usd"] = fact_orders["gross_revenue_usd"] - fact_orders["refund_usd"]
    fact_orders["order_date"] = fact_orders["created_at"].dt.normalize()
    fact_orders["year_month"] = fact_orders["created_at"].dt.strftime("%Y-%m")
    fact_orders = fact_orders.drop(columns=["product_id"])

    # --- Line items fact ------------------------------------------------------
    refund_by_item = refunds.groupby("order_item_id")["refund_amount_usd"].sum().rename("refund_usd")
    fact_items = (
        items.merge(refund_by_item, on="order_item_id", how="left")
        .merge(dim_product[["product_id", "product_name"]], on="product_id", how="left")
    )
    fact_items["refund_usd"] = fact_items["refund_usd"].fillna(0.0)
    fact_items["is_refunded"] = (fact_items["refund_usd"] > 0).astype(int)
    fact_items["price_band"] = price_band(fact_items["price_usd"])
    fact_items["gross_profit_usd"] = fact_items["price_usd"] - fact_items["cogs_usd"]
    fact_items["revenue_usd"] = fact_items["price_usd"]
    fact_items["year_month"] = fact_items["created_at"].dt.strftime("%Y-%m")

    # --- Aggregates -----------------------------------------------------------
    agg_monthly = (
        fact_orders.groupby("year_month")
        .agg(
            orders=("order_id", "nunique"),
            gross_revenue_usd=("gross_revenue_usd", "sum"),
            refund_usd=("refund_usd", "sum"),
            net_revenue_usd=("net_revenue_usd", "sum"),
            gross_profit_usd=("gross_profit_usd", "sum"),
            aov_usd=("gross_revenue_usd", "mean"),
        )
        .reset_index()
    )
    monthly_sessions = fact_sessions.groupby("year_month").agg(
        sessions=("website_session_id", "nunique"),
        converting_sessions=("converted", "sum"),
    ).reset_index()
    agg_monthly = agg_monthly.merge(monthly_sessions, on="year_month", how="left")
    agg_monthly["conversion_rate_pct"] = (
        100 * agg_monthly["converting_sessions"] / agg_monthly["sessions"]
    ).round(2)
    agg_monthly["refund_rate_pct"] = (
        100 * agg_monthly["refund_usd"] / agg_monthly["gross_revenue_usd"]
    ).round(2)
    agg_monthly["revenue_mom_pct"] = (
        100 * agg_monthly["gross_revenue_usd"].pct_change()
    ).round(1)

    agg_channel = (
        fact_sessions.groupby("traffic_source")
        .agg(
            sessions=("website_session_id", "nunique"),
            orders=("converted", "sum"),
            revenue_usd=("session_revenue_usd", "sum"),
        )
        .reset_index()
    )
    agg_channel["conversion_rate_pct"] = (100 * agg_channel["orders"] / agg_channel["sessions"]).round(2)
    agg_channel["revenue_per_session_usd"] = (agg_channel["revenue_usd"] / agg_channel["sessions"]).round(2)

    agg_product = (
        fact_items.groupby(["product_id", "product_name", "price_band"], observed=True)
        .agg(
            orders=("order_id", "nunique"),
            units_sold=("order_item_id", "nunique"),
            revenue_usd=("revenue_usd", "sum"),
            refund_usd=("refund_usd", "sum"),
        )
        .reset_index()
    )
    agg_product["net_revenue_usd"] = agg_product["revenue_usd"] - agg_product["refund_usd"]
    agg_product["refund_rate_pct"] = (100 * agg_product["refund_usd"] / agg_product["revenue_usd"]).round(2)
    agg_product = agg_product.sort_values("revenue_usd", ascending=False)

    # --- Write ----------------------------------------------------------------
    outputs = {
        "dim_calendar.csv": dim_calendar,
        "dim_product.csv": dim_product,
        "fact_orders.csv": fact_orders,
        "fact_sessions.csv": fact_sessions,
        "fact_order_items.csv": fact_items,
        "agg_monthly_kpis.csv": agg_monthly,
        "agg_channel_performance.csv": agg_channel,
        "agg_product_performance.csv": agg_product,
    }
    for filename, frame in outputs.items():
        frame.to_csv(PROCESSED / filename, index=False)
        print(f"  wrote {filename:<32} {len(frame):>8,} rows")

    # --- Reconciliation summary ----------------------------------------------
    total_revenue = fact_orders["gross_revenue_usd"].sum()
    print("\nControl totals (must match sql/04_reporting_views.sql -> vw_kpi_summary)")
    print(f"  total_orders          {fact_orders['order_id'].nunique():>12,}")
    print(f"  total_revenue_usd     {total_revenue:>12,.2f}")
    print(f"  total_refunds_usd     {fact_orders['refund_usd'].sum():>12,.2f}")
    print(f"  net_revenue_usd       {fact_orders['net_revenue_usd'].sum():>12,.2f}")
    print(f"  avg_order_value_usd   {total_revenue / fact_orders['order_id'].nunique():>12,.2f}")
    print(f"  total_sessions        {fact_sessions['website_session_id'].nunique():>12,}")
    print(f"  conversion_rate_pct   {100 * fact_sessions['converted'].mean():>12,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
