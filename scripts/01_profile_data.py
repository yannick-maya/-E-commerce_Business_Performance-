"""Profile the raw Maven Fuzzy Factory extracts.

Produces a data-quality report before any transformation, so that cleaning
decisions are evidence-based rather than assumed.

Usage
-----
    python scripts/01_profile_data.py

Outputs
-------
    reports/exports/profiling_report.csv
    reports/exports/quality_checks.csv
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "reports" / "exports"

# file -> primary key
TABLES = {
    "website_sessions": ("website_sessions.csv", "website_session_id"),
    "website_pageviews": ("website_pageviews.csv", "website_pageview_id"),
    "orders": ("orders_mav.csv", "order_id"),
    "order_items": ("order_items.csv", "order_item_id"),
    "order_item_refunds": ("order_item_refunds.csv", "order_item_refund_id"),
    "products": ("products.csv", "product_id"),
}


def load(name: str) -> pd.DataFrame | None:
    filename, _ = TABLES[name]
    path = RAW / filename
    if not path.exists():
        print(f"  [skip] {filename} not found in data/raw/")
        return None
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def profile_table(name: str, df: pd.DataFrame) -> dict:
    _, pk = TABLES[name]
    date_col = next((c for c in ("created_at", "created", "date") if c in df.columns), None)
    row = {
        "table": name,
        "rows": len(df),
        "columns": df.shape[1],
        "duplicate_pk": int(df[pk].duplicated().sum()) if pk in df.columns else "PK missing",
        "null_cells": int(df.isna().sum().sum()),
    }
    if date_col:
        dates = pd.to_datetime(df[date_col], errors="coerce")
        row["min_date"] = dates.min()
        row["max_date"] = dates.max()
        row["bad_dates"] = int(dates.isna().sum())
    return row


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    frames: dict[str, pd.DataFrame] = {}

    print("Profiling raw extracts ...")
    profiles = []
    for name in TABLES:
        df = load(name)
        if df is None:
            continue
        frames[name] = df
        profiles.append(profile_table(name, df))
        print(f"  {name:<22} {len(df):>8,} rows  x {df.shape[1]:>2} cols")

    if not frames:
        print("\nNo raw files found. Place the CSVs in data/raw/ (see data/README.md).")
        return 1

    profile_df = pd.DataFrame(profiles)
    profile_df.to_csv(OUT / "profiling_report.csv", index=False)

    # --- Referential integrity ------------------------------------------------
    checks: list[dict] = []

    def check(label: str, value, expected: str) -> None:
        checks.append({"check": label, "value": value, "expected": expected})

    if {"website_pageviews", "website_sessions"} <= frames.keys():
        orphan = (~frames["website_pageviews"]["website_session_id"]
                  .isin(frames["website_sessions"]["website_session_id"])).sum()
        check("pageviews with unknown session", int(orphan), "0")

    if {"orders", "website_sessions"} <= frames.keys():
        orphan = (~frames["orders"]["website_session_id"]
                  .isin(frames["website_sessions"]["website_session_id"])).sum()
        check("orders with unknown session", int(orphan), "0")

    if {"order_items", "orders"} <= frames.keys():
        orphan = (~frames["order_items"]["order_id"]
                  .isin(frames["orders"]["order_id"])).sum()
        check("order_items with unknown order", int(orphan), "0")

    if {"order_item_refunds", "order_items"} <= frames.keys():
        orphan = (~frames["order_item_refunds"]["order_item_id"]
                  .isin(frames["order_items"]["order_item_id"])).sum()
        check("refunds with unknown order_item", int(orphan), "0")

    if "orders" in frames:
        o = frames["orders"]
        check("orders with price_usd <= 0", int((o["price_usd"] <= 0).sum()), "0")
        check("orders with items_purchased < 1", int((o["items_purchased"] < 1).sum()), "0")
        check("orders with cogs > price", int((o["cogs_usd"] > o["price_usd"]).sum()), "0")

    if "website_sessions" in frames:
        s = frames["website_sessions"]
        check("sessions with null utm_source (direct traffic)",
              int(s["utm_source"].isna().sum()), "informational")
        check("distinct device_type values", sorted(s["device_type"].dropna().unique().tolist()),
              "low cardinality")

    checks_df = pd.DataFrame(checks)
    checks_df.to_csv(OUT / "quality_checks.csv", index=False)

    print("\nQuality checks")
    for row in checks:
        print(f"  {row['check']:<42} {str(row['value']):<28} expected: {row['expected']}")

    print(f"\nSaved: {OUT / 'profiling_report.csv'}")
    print(f"Saved: {OUT / 'quality_checks.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
