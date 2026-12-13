"""Generate the Track 2 (EDA) figure set as standalone PNGs.

Runs headless, so the analysis is reproducible without opening a notebook.
Every figure answers one of the eight required EDA questions.

Usage
-----
    python scripts/03_eda_visuals.py

Outputs
-------
    reports/exports/figures/fig_01_revenue_trend.png
    ... fig_10_refund_lag.png
"""

from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from eda_common import (
    FIGURES,
    PALETTE,
    MissingDataError,
    build_facts,
    ensure_dirs,
    load_raw,
    monthly_kpis,
)

DPI = 160
sns.set_theme(style="whitegrid", context="talk")
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": DPI, "axes.titleweight": "bold"})


def save(fig: plt.Figure, name: str) -> None:
    path = FIGURES / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  wrote {name}")


def fig_revenue_trend(monthly: pd.DataFrame) -> None:
    fig, ax1 = plt.subplots(figsize=(12, 6))
    ax1.bar(monthly["year_month"], monthly["gross_revenue_usd"],
            color=PALETTE["primary"], alpha=0.85, label="Gross revenue")
    ax1.bar(monthly["year_month"], monthly["refund_usd"],
            color=PALETTE["danger"], alpha=0.9, label="Refunds")
    ax1.set_ylabel("USD")
    ax1.set_xlabel("")
    ax1.tick_params(axis="x", rotation=45)

    ax2 = ax1.twinx()
    ax2.plot(monthly["year_month"], monthly["orders"], color=PALETTE["warm"],
             marker="o", linewidth=2.5, label="Orders")
    ax2.set_ylabel("Orders", color=PALETTE["warm"])
    ax2.grid(False)

    lines = ax1.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    labels = ax1.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
    ax1.legend(lines, labels, loc="upper left", frameon=False)
    ax1.set_title("Revenue grows while refunds take an increasing share")
    save(fig, "fig_01_revenue_trend.png")


def fig_top_products(fact_items: pd.DataFrame) -> None:
    prod = (
        fact_items.groupby("product_name")
        .agg(revenue_usd=("price_usd", "sum"), units=("order_item_id", "count"))
        .sort_values("revenue_usd")
    )
    revenue = prod["revenue_usd"]
    colours = [PALETTE["muted"]] * len(prod)
    if len(colours) >= 2:
        colours[-1] = PALETTE["primary"]
        colours[-2] = PALETTE["accent"]

    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.barh(prod.index, revenue, color=colours)
    ax.bar_label(bars, labels=[f"${v:,.0f}" for v in revenue], padding=4, fontsize=11)
    ax.set_xlabel("Revenue (USD)")
    ax.set_title("Revenue is concentrated: a single product dominates")
    ax.set_xlim(0, revenue.max() * 1.18)
    save(fig, "fig_02_top_products.png")


def fig_channel_mix(fact_sessions: pd.DataFrame) -> None:
    ch = (
        fact_sessions.groupby("traffic_source")
        .agg(sessions=("website_session_id", "nunique"), orders=("converted", "sum"))
        .sort_values("sessions", ascending=False)
        .head(10)
        .reset_index()
    )
    ch["cvr_pct"] = 100 * ch["orders"] / ch["sessions"]

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    sns.barplot(data=ch, y="traffic_source", x="sessions", ax=axes[0],
                color=PALETTE["primary"])
    axes[0].set_title("Sessions by source")
    axes[0].set_xlabel("Sessions")
    axes[0].set_ylabel("")

    sns.barplot(data=ch, y="traffic_source", x="cvr_pct", ax=axes[1],
                color=PALETTE["accent"])
    axes[1].set_title("Conversion rate by source (%)")
    axes[1].set_xlabel("Conversion rate (%)")
    axes[1].set_ylabel("")
    save(fig, "fig_03_channel_mix.png")


def fig_device_gap(fact_sessions: pd.DataFrame) -> None:
    dev = (
        fact_sessions.groupby("device_type")
        .agg(sessions=("website_session_id", "nunique"),
             orders=("converted", "sum"),
             revenue=("revenue_usd", "sum"))
        .reset_index()
    )
    dev["cvr_pct"] = 100 * dev["orders"] / dev["sessions"]
    dev["share_sessions"] = 100 * dev["sessions"] / dev["sessions"].sum()
    dev["share_revenue"] = 100 * dev["revenue"] / dev["revenue"].sum()

    melted = dev.melt(id_vars="device_type",
                      value_vars=["share_sessions", "share_revenue", "cvr_pct"],
                      var_name="metric", value_name="value")
    melted["metric"] = melted["metric"].map({
        "share_sessions": "% of sessions",
        "share_revenue": "% of revenue",
        "cvr_pct": "Conversion rate (%)",
    })

    fig, ax = plt.subplots(figsize=(10, 6))
    sns.barplot(data=melted, x="metric", y="value", hue="device_type", ax=ax,
                palette=[PALETTE["primary"], PALETTE["warm"]])
    ax.set_title("Traffic share vs revenue share vs conversion by device")
    ax.set_ylabel("%")
    ax.set_xlabel("")
    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f", fontsize=10, padding=2)
    ax.legend(title="", frameon=False)
    save(fig, "fig_04_device_gap.png")


def fig_funnel(frames: dict[str, pd.DataFrame]) -> None:
    pv = frames["pageviews"].merge(
        frames["sessions"][["website_session_id"]], on="website_session_id", how="inner"
    )
    stages = pd.Series({
        "Sessions": frames["sessions"]["website_session_id"].nunique(),
        "Viewed product": pv.loc[pv["pageview_url"].str.contains("product", case=False, na=False),
                                 "website_session_id"].nunique(),
        "Viewed cart": pv.loc[pv["pageview_url"].str.contains("cart", case=False, na=False),
                              "website_session_id"].nunique(),
        "Purchased": frames["orders"]["website_session_id"].nunique(),
    })

    fig, ax = plt.subplots(figsize=(11, 6))
    colours = [PALETTE["primary"], PALETTE["accent"], PALETTE["warm"], PALETTE["success"]]
    bars = ax.bar(stages.index, stages.values, color=colours)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in stages.values], padding=5)
    ax.set_ylabel("Sessions")
    ax.set_title("The funnel: where sessions are lost")
    ax.set_ylim(0, stages.max() * 1.2)

    for i in range(1, len(stages)):
        drop = 100 * (1 - stages.iloc[i] / stages.iloc[i - 1])
        ax.annotate(f"−{drop:.0f}%", (i - 0.5, stages.iloc[i] * 1.08),
                    ha="center", color=PALETTE["danger"], fontweight="bold")
    save(fig, "fig_05_funnel.png")


def fig_visitor_type(fact_sessions: pd.DataFrame) -> None:
    vt = (
        fact_sessions.groupby("visitor_type")
        .agg(sessions=("website_session_id", "nunique"),
             orders=("converted", "sum"),
             revenue=("revenue_usd", "sum"))
        .reset_index()
    )
    vt["cvr_pct"] = 100 * vt["orders"] / vt["sessions"]
    vt["aov_usd"] = vt["revenue"] / vt["orders"].replace(0, np.nan)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5.5))
    for ax, col, title, colour in zip(
        axes,
        ["cvr_pct", "aov_usd", "revenue"],
        ["Conversion rate (%)", "Average order value (USD)", "Revenue (USD)"],
        [PALETTE["primary"], PALETTE["accent"], PALETTE["success"]],
    ):
        sns.barplot(data=vt, x="visitor_type", y=col, ax=ax, color=colour)
        ax.set_title(title)
        ax.set_xlabel("")
        for container in ax.containers:
            ax.bar_label(container, fmt="%.1f", fontsize=11, padding=3)
    fig.suptitle("New vs returning visitors: same traffic, different value", fontweight="bold")
    save(fig, "fig_06_visitor_type.png")


def fig_refund_concentration(fact_items: pd.DataFrame) -> None:
    prod = (
        fact_items.groupby("product_name")
        .agg(revenue=("price_usd", "sum"),
             refund=("refund_usd", "sum"),
             units=("order_item_id", "count"),
             refunded=("is_refunded", "sum"))
        .reset_index()
    )
    prod["refund_rate_pct"] = 100 * prod["refund"] / prod["revenue"].replace(0, np.nan)
    prod = prod.sort_values("refund", ascending=False)

    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.bar(prod["product_name"], prod["refund_rate_pct"], color=PALETTE["danger"])
    ax.bar_label(bars, labels=[f"${v:,.0f}" for v in prod["refund"]], padding=3, fontsize=10)
    ax.set_ylabel("Refund rate (% of product revenue)")
    ax.set_title("Refund concentration by product (label = refund value)")
    ax.tick_params(axis="x", rotation=25)
    save(fig, "fig_07_refund_concentration.png")


def fig_purchase_behaviour(fact_orders: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    ax = axes[0]
    sns.histplot(fact_orders["price_usd"], bins=30, ax=ax, color=PALETTE["primary"])
    ax.axvline(fact_orders["price_usd"].mean(), color=PALETTE["danger"], linestyle="--",
               label=f"Mean ${fact_orders['price_usd'].mean():,.0f}")
    ax.set_title("Order value distribution")
    ax.set_xlabel("Order value (USD)")
    ax.legend(frameon=False)

    ax = axes[1]
    basket = fact_orders["items_purchased"].value_counts().sort_index()
    sns.barplot(x=basket.index, y=basket.values, ax=ax, color=PALETTE["accent"])
    ax.set_title("Basket size (items per order)")
    ax.set_xlabel("Items purchased")
    ax.set_ylabel("Orders")
    save(fig, "fig_08_purchase_behaviour.png")


def fig_traffic_vs_revenue(monthly: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.scatter(monthly["sessions"], monthly["gross_revenue_usd"],
               s=90, color=PALETTE["primary"], edgecolor="white", zorder=3)
    if len(monthly) >= 2:
        m, b = np.polyfit(monthly["sessions"], monthly["gross_revenue_usd"], 1)
        x = np.linspace(monthly["sessions"].min(), monthly["sessions"].max(), 50)
        ax.plot(x, m * x + b, color=PALETTE["danger"], linestyle="--", linewidth=2)
        r = monthly["sessions"].corr(monthly["gross_revenue_usd"])
        ax.set_title(f"Monthly sessions vs revenue (r = {r:.2f})")
    for _, row in monthly.iterrows():
        ax.annotate(row["year_month"], (row["sessions"], row["gross_revenue_usd"]),
                    fontsize=8, alpha=0.7, xytext=(4, 4), textcoords="offset points")
    ax.set_xlabel("Sessions")
    ax.set_ylabel("Gross revenue (USD)")
    save(fig, "fig_09_traffic_vs_revenue.png")


def fig_refund_lag(frames: dict[str, pd.DataFrame]) -> None:
    lag = (
        frames["refunds"]
        .merge(frames["orders"][["order_id", "created_at"]], on="order_id",
               how="inner", suffixes=("_refund", "_order"))
    )
    lag["days_to_refund"] = (
        lag["created_at_refund"] - lag["created_at_order"]
    ).dt.days

    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.histplot(lag["days_to_refund"].dropna(), bins=30, ax=ax, color=PALETTE["warm"])
    ax.axvline(lag["days_to_refund"].mean(), color=PALETTE["danger"], linestyle="--",
               label=f"Mean {lag['days_to_refund'].mean():.0f} days")
    ax.set_title("Refund lag: how long after purchase money is returned")
    ax.set_xlabel("Days between order and refund")
    ax.legend(frameon=False)
    save(fig, "fig_10_refund_lag.png")


def main() -> int:
    ensure_dirs()
    try:
        frames = load_raw()
    except MissingDataError as exc:
        print(f"[blocked] {exc}")
        return 1

    facts = build_facts(frames)
    monthly = monthly_kpis(facts["fact_orders"], facts["fact_sessions"])

    print("Generating figures ...")
    fig_revenue_trend(monthly)
    fig_top_products(facts["fact_items"])
    fig_channel_mix(facts["fact_sessions"])
    fig_device_gap(facts["fact_sessions"])
    fig_funnel(frames)
    fig_visitor_type(facts["fact_sessions"])
    fig_refund_concentration(facts["fact_items"])
    fig_purchase_behaviour(facts["fact_orders"])
    fig_traffic_vs_revenue(monthly)
    fig_refund_lag(frames)

    monthly.to_csv(FIGURES.parent / "eda_monthly_kpis.csv", index=False)
    print(f"\nFigures -> {FIGURES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
