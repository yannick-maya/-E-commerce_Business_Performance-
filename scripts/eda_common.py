"""Shared loading, cleaning and model-building helpers.

Single source of truth for both the EDA notebook (Track 2) and the scripts, so
that a figure produced in the notebook and a figure produced by
`03_eda_visuals.py` cannot disagree.

Cleaning rules implemented here are the ones documented in
docs/03_transformation_log.md (C1-C9).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "exports" / "figures"

FILES = {
    "sessions": "website_sessions.csv",
    "pageviews": "website_pageviews.csv",
    "orders": "orders_mav.csv",
    "items": "order_items.csv",
    "refunds": "order_item_refunds.csv",
    "products": "products.csv",
}

PRICE_BANDS = [0, 50, 100, float("inf")]
PRICE_BAND_LABELS = ["Entry (< $50)", "Core ($50-$99)", "Premium ($100+)"]

# Consistent, colour-blind-safe palette reused by every figure.
PALETTE = {
    "primary": "#1F4E79",
    "accent": "#2E86AB",
    "danger": "#C0392B",
    "muted": "#95A5A6",
    "success": "#1E8449",
    "warm": "#D68910",
}


class MissingDataError(RuntimeError):
    """Raised when data/raw is not populated."""


def _read(filename: str) -> pd.DataFrame:
    path = RAW / filename
    if not path.exists():
        raise MissingDataError(f"Missing {path}. See data/README.md.")
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    return df


def load_raw() -> dict[str, pd.DataFrame]:
    """Load and lightly normalise every source table."""
    frames = {name: _read(fn) for name, fn in FILES.items()}

    s = frames["sessions"]
    s["traffic_source"] = s["utm_source"].fillna("direct").str.strip().str.lower()
    s["device_type"] = s["device_type"].astype(str).str.strip().str.lower()
    s["visitor_type"] = s["is_repeat_session"].map({1: "Returning", 0: "New"}).fillna("Unknown")
    s["session_date"] = s["created_at"].dt.normalize()
    s["year_month"] = s["created_at"].dt.strftime("%Y-%m")

    # C7: economically impossible rows are dropped, never silently imputed.
    o = frames["orders"]
    frames["orders"] = o[(o["price_usd"] > 0) & (o["items_purchased"] >= 1)].copy()

    for key in ("orders", "items", "refunds"):
        frames[key]["year_month"] = frames[key]["created_at"].dt.strftime("%Y-%m")

    return frames


def build_facts(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Order-level and session-level facts plus product attribution."""
    sessions, pageviews = frames["sessions"], frames["pageviews"]
    orders, items, refunds = frames["orders"], frames["items"], frames["refunds"]
    products = frames["products"]

    depth = pageviews.groupby("website_session_id").size().rename("pageviews")
    per_session = orders.groupby("website_session_id").agg(
        orders=("order_id", "nunique"),
        revenue_usd=("price_usd", "sum"),
    )

    fact_sessions = (
        sessions.merge(depth, on="website_session_id", how="left")
        .merge(per_session, on="website_session_id", how="left")
    )
    fact_sessions[["pageviews", "orders", "revenue_usd"]] = (
        fact_sessions[["pageviews", "orders", "revenue_usd"]].fillna(0)
    )
    fact_sessions["converted"] = (fact_sessions["orders"] > 0).astype(int)

    refund_value = refunds.groupby("order_id").agg(
        refund_events=("order_item_refund_id", "nunique"),
        refund_usd=("refund_amount_usd", "sum"),
    )
    fact_orders = (
        orders.merge(refund_value, on="order_id", how="left")
        .merge(products[["product_id", "product_name"]],
               left_on="primary_product_id", right_on="product_id", how="left")
        .merge(sessions[["website_session_id", "device_type", "traffic_source",
                         "visitor_type", "year_month"]],
               on="website_session_id", how="left", suffixes=("", "_session"))
    )
    fact_orders["refund_usd"] = fact_orders["refund_usd"].fillna(0.0)
    fact_orders["refund_events"] = fact_orders["refund_events"].fillna(0).astype(int)
    fact_orders["net_revenue_usd"] = fact_orders["price_usd"] - fact_orders["refund_usd"]
    fact_orders["gross_profit_usd"] = fact_orders["price_usd"] - fact_orders["cogs_usd"]
    fact_orders["order_date"] = fact_orders["created_at"].dt.normalize()

    refund_item = refunds.groupby("order_item_id")["refund_amount_usd"].sum().rename("refund_usd")
    fact_items = (
        items.merge(refund_item, on="order_item_id", how="left")
        .merge(products[["product_id", "product_name"]], on="product_id", how="left")
    )
    fact_items["refund_usd"] = fact_items["refund_usd"].fillna(0.0)
    fact_items["is_refunded"] = (fact_items["refund_usd"] > 0).astype(int)
    fact_items["price_band"] = pd.cut(
        fact_items["price_usd"], bins=PRICE_BANDS, labels=PRICE_BAND_LABELS, right=False
    )

    return {
        "fact_sessions": fact_sessions,
        "fact_orders": fact_orders,
        "fact_items": fact_items,
    }


def monthly_kpis(fact_orders: pd.DataFrame, fact_sessions: pd.DataFrame) -> pd.DataFrame:
    o = fact_orders.groupby("year_month").agg(
        orders=("order_id", "nunique"),
        gross_revenue_usd=("price_usd", "sum"),
        refund_usd=("refund_usd", "sum"),
        net_revenue_usd=("net_revenue_usd", "sum"),
        aov_usd=("price_usd", "mean"),
    )
    s = fact_sessions.groupby("year_month").agg(
        sessions=("website_session_id", "nunique"),
        converting_sessions=("converted", "sum"),
    )
    out = o.join(s, how="outer").sort_index()
    out["conversion_rate_pct"] = 100 * out["converting_sessions"] / out["sessions"]
    out["revenue_per_session_usd"] = out["gross_revenue_usd"] / out["sessions"]
    out["revenue_mom_pct"] = 100 * out["gross_revenue_usd"].pct_change()
    return out.reset_index()


def ensure_dirs() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
