"""Compute the ten required business answers and the diagnostic scorecards.

Runs on the model produced by `02_build_model.py` (single source of truth) and
writes both a human-readable markdown summary and machine-readable CSVs.

This is the control layer for Track 1: the figures it prints must match the SQL
outputs and the Power BI KPI cards.

Usage
-----
    python scripts/01_profile_data.py
    python scripts/02_build_model.py
    python scripts/03_business_answers.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "reports" / "exports"

FUNNEL_STAGES = {
    "1. Landing": ["/home", "/lander-1", "/lander-2", "/lander-3", "/lander-4", "/lander-5"],
    "2. Product listing": ["/products"],
    "3. Product detail": ["/the-original-mr-fuzzy", "/the-forever-love-bear",
                          "/the-birthday-sugar-panda", "/the-hudson-river-mini-bear"],
    "4. Cart": ["/cart"],
    "5. Shipping": ["/shipping"],
    "6. Billing": ["/billing", "/billing-2"],
    "7. Order confirmation": ["/thank-you-for-your-order"],
}


def money(value: float) -> str:
    return f"${value:,.2f}"


def pct(value: float) -> str:
    return f"{value:.2f}%"


def load_model() -> dict[str, pd.DataFrame]:
    missing = [f for f in ("fact_orders.csv", "fact_sessions.csv") if not (PROCESSED / f).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing {missing} in data/processed. Run scripts/02_build_model.py first."
        )
    return {
        "orders": pd.read_csv(PROCESSED / "fact_orders.csv", parse_dates=["created_at", "order_date"]),
        "sessions": pd.read_csv(PROCESSED / "fact_sessions.csv", parse_dates=["created_at"]),
        "items": pd.read_csv(PROCESSED / "fact_order_items.csv", parse_dates=["created_at"]),
        "monthly": pd.read_csv(PROCESSED / "agg_monthly_kpis.csv"),
        "channel": pd.read_csv(PROCESSED / "agg_channel_performance.csv"),
        "product": pd.read_csv(PROCESSED / "agg_product_performance.csv"),
    }


def q_answers(m: dict[str, pd.DataFrame]) -> list[tuple[str, str]]:
    o, s, i = m["orders"], m["sessions"], m["items"]
    total_orders = o["order_id"].nunique()
    revenue = o["gross_revenue_usd"].sum()
    refunds = o["refund_usd"].sum()
    sessions = s["website_session_id"].nunique()

    monthly = m["monthly"].copy()
    # 2012-03 and 2015-03 are partial months: exclude them from "best/worst month".
    full_months = monthly[(monthly["year_month"] > "2012-03") & (monthly["year_month"] < "2015-03")]
    best = full_months.loc[full_months["gross_revenue_usd"].idxmax()]
    worst = full_months.loc[full_months["gross_revenue_usd"].idxmin()]

    return [
        ("Q1. Total unique orders", f"{total_orders:,}"),
        ("Q2. Total revenue (gross)", money(revenue)),
        ("Q3. Top product by revenue",
         f"{m['product'].iloc[0]['product_name']} — {money(m['product'].iloc[0]['revenue_usd'])}"),
        ("Q4. Best performing product tier",
         f"{i.groupby('price_band', observed=True)['revenue_usd'].sum().idxmax()}"),
        ("Q5. Top traffic source",
         f"{m['channel'].sort_values('sessions', ascending=False).iloc[0]['traffic_source']}"),
        ("Q6. Dominant device",
         f"{s.groupby('device_type')['website_session_id'].nunique().idxmax()}"),
        ("Q7. Session-to-order conversion", pct(100 * total_orders / sessions)),
        ("Q8. Refunds", f"{len(pd.read_csv(RAW / 'order_item_refunds.csv')):,} events — {money(refunds)}"),
        ("Q9. Highest / lowest revenue month",
         f"{best['year_month']} ({money(best['gross_revenue_usd'])}) / "
         f"{worst['year_month']} ({money(worst['gross_revenue_usd'])})"),
        ("Q10. Average order value", money(revenue / total_orders)),
    ]


def channel_scorecard(s: pd.DataFrame) -> pd.DataFrame:
    out = (
        s.groupby("traffic_source")
        .agg(sessions=("website_session_id", "nunique"),
             users=("user_id", "nunique"),
             orders=("converted", "sum"),
             revenue_usd=("session_revenue_usd", "sum"))
        .reset_index()
    )
    out["session_share_pct"] = 100 * out["sessions"] / out["sessions"].sum()
    out["revenue_share_pct"] = 100 * out["revenue_usd"] / out["revenue_usd"].sum()
    out["cvr_pct"] = 100 * out["orders"] / out["sessions"]
    out["aov_usd"] = out["revenue_usd"] / out["orders"].replace(0, pd.NA)
    out["revenue_per_session_usd"] = out["revenue_usd"] / out["sessions"]
    out["share_gap_pp"] = out["revenue_share_pct"] - out["session_share_pct"]
    return out.sort_values("sessions", ascending=False).round(2)


def device_scorecard(s: pd.DataFrame) -> pd.DataFrame:
    out = (
        s.groupby("device_type")
        .agg(sessions=("website_session_id", "nunique"),
             orders=("converted", "sum"),
             revenue_usd=("session_revenue_usd", "sum"),
             pageviews=("pageviews", "mean"))
        .reset_index()
    )
    out["cvr_pct"] = 100 * out["orders"] / out["sessions"]
    out["aov_usd"] = out["revenue_usd"] / out["orders"].replace(0, pd.NA)
    out["revenue_per_session_usd"] = out["revenue_usd"] / out["sessions"]
    out["session_share_pct"] = 100 * out["sessions"] / out["sessions"].sum()
    out["revenue_share_pct"] = 100 * out["revenue_usd"] / out["revenue_usd"].sum()
    return out.round(2)


def visitor_scorecard(s: pd.DataFrame) -> pd.DataFrame:
    out = (
        s.groupby("visitor_type")
        .agg(sessions=("website_session_id", "nunique"),
             users=("user_id", "nunique"),
             orders=("converted", "sum"),
             revenue_usd=("session_revenue_usd", "sum"))
        .reset_index()
    )
    out["cvr_pct"] = 100 * out["orders"] / out["sessions"]
    out["aov_usd"] = out["revenue_usd"] / out["orders"].replace(0, pd.NA)
    out["revenue_per_session_usd"] = out["revenue_usd"] / out["sessions"]
    return out.round(2)


def product_scorecard(i: pd.DataFrame) -> pd.DataFrame:
    out = (
        i.groupby(["product_id", "product_name", "price_band"], observed=True)
        .agg(orders=("order_id", "nunique"),
             units=("order_item_id", "nunique"),
             revenue_usd=("revenue_usd", "sum"),
             refund_usd=("refund_usd", "sum"),
             units_refunded=("is_refunded", "sum"))
        .reset_index()
    )
    out["net_revenue_usd"] = out["revenue_usd"] - out["refund_usd"]
    out["revenue_share_pct"] = 100 * out["revenue_usd"] / out["revenue_usd"].sum()
    out["refund_rate_pct"] = 100 * out["refund_usd"] / out["revenue_usd"]
    out["refund_incidence_pct"] = 100 * out["units_refunded"] / out["units"]
    return out.sort_values("revenue_usd", ascending=False).round(2)


def funnel(sessions: pd.DataFrame) -> pd.DataFrame:
    """Stage reach counts. Denominator is explicitly stated because pageview
    tracking does not cover every session, and pretending otherwise would
    overstate the drop-off."""
    pv = pd.read_csv(RAW / "website_pageviews.csv",
                     usecols=["website_session_id", "pageview_url"])
    tracked = pv["website_session_id"].nunique()
    all_sessions = sessions["website_session_id"].nunique()

    rows = []
    for stage, urls in FUNNEL_STAGES.items():
        reached = pv.loc[pv["pageview_url"].isin(urls), "website_session_id"].nunique()
        rows.append({
            "stage": stage,
            "sessions": reached,
            "pct_of_tracked": round(100 * reached / tracked, 2),
            "pct_of_all_sessions": round(100 * reached / all_sessions, 2),
        })
    out = pd.DataFrame(rows)
    out["step_conversion_pct"] = (100 * out["sessions"] / out["sessions"].shift(1)).round(1)
    return out


def landing_pages() -> pd.DataFrame:
    pv = pd.read_csv(RAW / "website_pageviews.csv",
                     usecols=["website_pageview_id", "website_session_id", "pageview_url"])
    first = pv.sort_values("website_pageview_id").drop_duplicates("website_session_id")
    orders = pd.read_csv(PROCESSED / "fact_orders.csv", usecols=["website_session_id", "order_id"])
    landing = (
        first.merge(orders.drop_duplicates("website_session_id"), on="website_session_id", how="left")
        .groupby("pageview_url")
        .agg(sessions=("website_session_id", "nunique"),
             orders=("order_id", "nunique"))
        .reset_index()
    )
    landing["cvr_pct"] = 100 * landing["orders"] / landing["sessions"]
    return landing.sort_values("sessions", ascending=False).round(2)


def cross_sell(i: pd.DataFrame) -> pd.DataFrame:
    pairs = (
        i.merge(i, on="order_id", suffixes=("_a", "_b"))
        .query("product_id_a < product_id_b")
        .groupby(["product_name_a", "product_name_b"])
        .size()
        .reset_index(name="orders_together")
        .sort_values("orders_together", ascending=False)
    )
    return pairs


def refund_lag() -> pd.DataFrame:
    refunds = pd.read_csv(RAW / "order_item_refunds.csv", parse_dates=["created_at"])
    orders = pd.read_csv(RAW / "orders_mav.csv", usecols=["order_id", "created_at"],
                         parse_dates=["created_at"])
    lag = refunds.merge(orders, on="order_id", suffixes=("_refund", "_order"))
    # Date difference, not timestamp difference: matches the SQL engine exactly
    # (a refund at 09:00 for an order at 10:42 nine days earlier is 9 days).
    lag["days_to_refund"] = (
        lag["created_at_refund"].dt.normalize() - lag["created_at_order"].dt.normalize()
    ).dt.days
    return lag


def campaign_scorecard(s: pd.DataFrame, o: pd.DataFrame) -> pd.DataFrame:
    sessions = s[["website_session_id", "utm_campaign"]].copy()
    sessions["utm_campaign"] = sessions["utm_campaign"].fillna("(none / direct)")
    conv = o.groupby("website_session_id")["order_id"].nunique().gt(0).rename("converted")
    sessions = sessions.merge(conv, on="website_session_id", how="left")
    sessions["converted"] = sessions["converted"].fillna(False).astype(int)
    out = (
        sessions.groupby("utm_campaign")
        .agg(sessions=("website_session_id", "nunique"),
             orders=("converted", "sum"))
        .reset_index()
    )
    out["cvr_pct"] = 100 * out["orders"] / out["sessions"]
    return out.sort_values("sessions", ascending=False).round(2)


def year_comparison(o: pd.DataFrame, s: pd.DataFrame) -> pd.DataFrame:
    o = o.assign(year=o["created_at"].dt.year)
    s = s.assign(year=s["created_at"].dt.year)
    rev = o.groupby("year").agg(orders=("order_id", "nunique"),
                                revenue_usd=("gross_revenue_usd", "sum"),
                                aov_usd=("gross_revenue_usd", "mean"),
                                refund_usd=("refund_usd", "sum"))
    ses = s.groupby("year").agg(sessions=("website_session_id", "nunique"),
                                converting=("converted", "sum"))
    out = rev.join(ses).reset_index()
    out["cvr_pct"] = 100 * out["converting"] / out["sessions"]
    out["revenue_per_session_usd"] = out["revenue_usd"] / out["sessions"]
    return out.round(2)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    model = load_model()

    print("=" * 78)
    print("TEN REQUIRED BUSINESS ANSWERS")
    print("=" * 78)
    answers = q_answers(model)
    for question, answer in answers:
        print(f"{question:<45} {answer}")

    channel = channel_scorecard(model["sessions"])
    device = device_scorecard(model["sessions"])
    visitors = visitor_scorecard(model["sessions"])
    products = product_scorecard(model["items"])
    funnel_df = funnel(model["sessions"])
    landing = landing_pages()
    pairs = cross_sell(model["items"])
    lag = refund_lag()
    campaigns = campaign_scorecard(model["sessions"], model["orders"])
    years = year_comparison(model["orders"], model["sessions"])

    exports = {
        "scorecard_channel.csv": channel,
        "scorecard_device.csv": device,
        "scorecard_visitor.csv": visitors,
        "scorecard_product.csv": products,
        "funnel.csv": funnel_df,
        "landing_pages.csv": landing,
        "cross_sell.csv": pairs,
        "scorecard_campaign.csv": campaigns,
        "year_comparison.csv": years,
    }
    for name, frame in exports.items():
        frame.to_csv(OUT / name, index=False)

    lag_stats = lag["days_to_refund"].describe()
    lag[["order_id", "order_item_id", "refund_amount_usd", "days_to_refund"]].to_csv(
        OUT / "refund_lag.csv", index=False
    )

    with open(OUT / "business_answers.md", "w", encoding="utf-8") as fh:
        fh.write("# Business Answers — Maven Fuzzy Factory\n\n")
        fh.write("Generated by `scripts/03_business_answers.py` from `data/processed/`.\n\n")
        fh.write("## Ten required answers\n\n| Question | Answer |\n|---|---|\n")
        for question, answer in answers:
            fh.write(f"| {question} | {answer} |\n")

        confirmed = int(funnel_df.loc[
            funnel_df["stage"] == "7. Order confirmation", "sessions"].iloc[0])
        tracked = int((model["sessions"]["pageviews"] > 0).sum())
        total_sessions = model["sessions"]["website_session_id"].nunique()
        fh.write("\n## Data coverage caveat\n\n")
        fh.write(
            f"Pageview tracking covers {tracked:,} of {total_sessions:,} sessions "
            f"({100 * tracked / total_sessions:.1f}%), and {confirmed:,} sessions reach the "
            f"order-confirmation page against {model['orders']['order_id'].nunique():,} orders "
            f"recorded ({100 * confirmed / model['orders']['order_id'].nunique():.1f}%). "
            "Funnel percentages therefore use the tracked-session denominator, while "
            "conversion-rate KPIs use all sessions and all orders. The gap is a tracking "
            "limitation, not lost revenue.\n"
        )

        for title, frame in (
            ("Traffic sources", channel),
            ("Devices", device),
            ("New vs returning", visitors),
            ("Products", products),
            ("Conversion funnel", funnel_df),
            ("Landing pages", landing.head(10)),
            ("Campaigns", campaigns),
            ("Year comparison", years),
            ("Cross-sell pairs", pairs.head(10)),
        ):
            fh.write(f"\n## {title}\n\n{frame.to_markdown(index=False)}\n")

        fh.write("\n## Refund lag (days between order and refund)\n\n")
        fh.write(lag_stats.to_frame("value").round(1).to_markdown())

    print("\n" + "=" * 78)
    print("SCORECARDS")
    print("=" * 78)
    print("\nChannel\n", channel.to_string(index=False))
    print("\nDevice\n", device.to_string(index=False))
    print("\nVisitor type\n", visitors.to_string(index=False))
    print("\nProducts\n", products.to_string(index=False))
    print("\nFunnel\n", funnel_df.to_string(index=False))
    print("\nCampaign\n", campaigns.to_string(index=False))
    print("\nYear comparison\n", years.to_string(index=False))
    print("\nCross-sell top 5\n", pairs.head(5).to_string(index=False))
    print("\nRefund lag\n", lag_stats.round(1).to_string())
    print(f"\nWrote {OUT / 'business_answers.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
