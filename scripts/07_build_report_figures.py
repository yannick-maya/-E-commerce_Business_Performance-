"""Build the figures used in the analytical report.

Every figure is written to `reports/exports/figures/` at 300 dpi and named
`fig_<section>_<topic>.png`, so the report can be audited figure by figure.

Each figure carries its conclusion in the title: the reader who only looks at
the pictures still gets the argument.

Usage
-----
    python scripts/07_build_report_figures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EXPORTS = ROOT / "reports" / "exports"
FIGDIR = EXPORTS / "figures"

NAVY = "#1F3864"
BLUE = "#2E75B6"
RED = "#C00000"
ORANGE = "#C55A11"
GREEN = "#548235"
GREY = "#7F7F7F"
LIGHT = "#B4C7E7"
PALE = "#E7E6E6"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "axes.labelsize": 9,
    "axes.edgecolor": "#BFBFBF",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#E7E6E6",
    "grid.linewidth": 0.7,
    "legend.frameon": False,
    "legend.fontsize": 8,
    "xtick.color": "#404040",
    "ytick.color": "#404040",
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def save(fig, name: str) -> None:
    path = FIGDIR / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  {name}")


def money(axis, scale: float = 1.0) -> None:
    axis.yaxis.set_major_formatter(
        mtick.FuncFormatter(lambda v, _: f"${v / scale:,.0f}{'k' if scale > 1 else ''}")
    )


# ---------------------------------------------------------------------------
# Section 4 — performance overview
# ---------------------------------------------------------------------------
def revenue_trend() -> None:
    monthly = pd.read_csv(PROCESSED / "agg_monthly_kpis.csv")
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    x = range(len(monthly))
    ax.bar(x, monthly["net_revenue_usd"], color=BLUE, width=0.72, label="Net revenue")
    ax.bar(x, monthly["refund_usd"], bottom=monthly["net_revenue_usd"],
           color=RED, width=0.72, label="Refunds")

    ax2 = ax.twinx()
    ax2.plot(x, monthly["aov_usd"], color=ORANGE, linewidth=2, marker="o",
             markersize=2.5, label="Average order value")
    ax2.set_ylabel("AOV (USD)", color=ORANGE)
    ax2.tick_params(axis="y", colors=ORANGE)
    ax2.spines["right"].set_visible(True)
    ax2.spines["right"].set_color(ORANGE)
    ax2.grid(False)
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}"))

    ticks = [i for i, m in enumerate(monthly["year_month"]) if m.endswith(("-01", "-07"))]
    ax.set_xticks(ticks)
    ax.set_xticklabels([monthly["year_month"][i] for i in ticks], rotation=0)
    ax.set_ylabel("Monthly revenue (USD)")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v / 1000:,.0f}k"))
    ax.set_title("Monthly net revenue grew 29x from April 2012 to December 2014; the Q1 dip is seasonality")
    fig.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.02))
    save(fig, "fig_04_revenue_trend.png")


def yearly_view() -> None:
    years = pd.read_csv(EXPORTS / "year_comparison.csv")
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.2, 2.9))
    left.bar(years["year"].astype(str), years["orders"], color=BLUE, width=0.6)
    for i, row in years.iterrows():
        left.text(i, row["orders"] * 1.02, f"{row['orders']:,}", ha="center",
                  va="bottom", fontsize=8, color=NAVY)
    left.set_title("Orders per year")
    left.set_ylabel("Orders")
    left.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v / 1000:,.0f}k"))
    left.set_ylim(0, years["orders"].max() * 1.18)
    left.text(0.02, 0.95, "2015 = Q1 only", transform=left.transAxes, fontsize=7,
              color=GREY, style="italic", va="top")

    right.plot(years["year"].astype(str), years["cvr_pct"], color=GREEN, marker="o",
               linewidth=2.2)
    for i, row in years.iterrows():
        right.annotate(f"{row['cvr_pct']:.1f}%", (i, row["cvr_pct"]),
                       textcoords="offset points", xytext=(0, 8), ha="center",
                       fontsize=8, color=GREEN)
    right.set_title("Session-to-order conversion")
    right.set_ylim(0, years["cvr_pct"].max() * 1.3)
    right.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    fig.suptitle("Conversion doubled while order value rose 26%: both levers worked",
                 fontsize=10, fontweight="bold", color=NAVY, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    save(fig, "fig_04_yearly_view.png")


# ---------------------------------------------------------------------------
# Section 5 — products
# ---------------------------------------------------------------------------
def products() -> None:
    prods = pd.read_csv(EXPORTS / "scorecard_product.csv").sort_values("revenue_usd")
    labels = [p.replace("The ", "").replace(" bear", " Bear") for p in prods["product_name"]]
    fig, (left, middle, right) = plt.subplots(1, 3, figsize=(7.2, 2.8),
                                              gridspec_kw={"width_ratios": [1.5, 1, 1]})

    left.barh(labels, prods["revenue_usd"] / 1000, color=BLUE)
    for i, (rev, share) in enumerate(zip(prods["revenue_usd"], prods["revenue_share_pct"])):
        left.text(rev / 1000 * 1.01, i, f"{share:.1f}%", va="center", fontsize=8, color=NAVY)
    left.set_title("Revenue (USD k) and share")
    left.set_xlim(0, prods["revenue_usd"].max() / 1000 * 1.25)

    middle.barh(labels, prods["refund_rate_pct"], color=RED)
    for i, rate in enumerate(prods["refund_rate_pct"]):
        middle.text(rate + 0.1, i, f"{rate:.1f}%", va="center", fontsize=8, color=RED)
    middle.set_title("Refund rate")
    middle.set_xlim(0, prods["refund_rate_pct"].max() * 1.35)
    middle.yaxis.set_ticklabels([])

    right.barh(labels, prods["net_revenue_usd"] / 1000, color=GREEN)
    for i, net in enumerate(prods["net_revenue_usd"] / 1000):
        right.text(net * 1.01, i, f"${net:,.0f}k", va="center", fontsize=8, color=GREEN)
    right.set_title("Net revenue (USD k)")
    right.set_xlim(0, prods["net_revenue_usd"].max() / 1000 * 1.35)
    right.yaxis.set_ticklabels([])

    fig.suptitle("One product carries 62.5% of revenue and 72.5% of refunds",
                 fontsize=10, fontweight="bold", color=NAVY, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig_05_products.png")


def basket() -> None:
    orders = pd.read_csv(PROCESSED / "fact_orders.csv", usecols=["items_purchased"])
    counts = orders["items_purchased"].value_counts().sort_index()
    share = counts / counts.sum() * 100
    fig, ax = plt.subplots(figsize=(4.6, 2.7))
    bars = ax.bar(counts.index.astype(str), share.values, color=BLUE, width=0.62)
    bars[0].set_color(NAVY)
    for bar, pct in zip(bars, share.values):
        ax.text(bar.get_x() + bar.get_width() / 2, pct + 1, f"{pct:.1f}%",
                ha="center", fontsize=8, color=NAVY)
    ax.set_xlabel("Items in the order")
    ax.set_ylabel("% of orders")
    ax.set_ylim(0, share.max() * 1.18)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_title("76% of orders contain a single item")
    save(fig, "fig_05_basket.png")


# ---------------------------------------------------------------------------
# Section 6 — traffic and conversion
# ---------------------------------------------------------------------------
def channels() -> None:
    ch = pd.read_csv(EXPORTS / "scorecard_channel.csv").sort_values("revenue_per_session_usd")
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.2, 2.7))
    left.barh(ch["traffic_source"], ch["revenue_per_session_usd"], color=BLUE)
    for i, (v, share) in enumerate(zip(ch["revenue_per_session_usd"], ch["session_share_pct"])):
        left.text(v * 1.01, i, f"${v:.2f}  ({share:.0f}% of sessions)", va="center",
                  fontsize=8, color=NAVY)
    left.set_xlim(0, ch["revenue_per_session_usd"].max() * 1.45)
    left.set_title("Revenue per session")
    left.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:.0f}"))

    right.barh(ch["traffic_source"], ch["cvr_pct"], color=GREEN)
    for i, v in enumerate(ch["cvr_pct"]):
        right.text(v + 0.06, i, f"{v:.2f}%", va="center", fontsize=8, color=GREEN)
    right.set_xlim(0, ch["cvr_pct"].max() * 1.3)
    right.set_title("Conversion rate")
    right.yaxis.set_ticklabels([])
    right.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))

    fig.suptitle("Social traffic converts at half the rate and is worth half the revenue per session",
                 fontsize=10, fontweight="bold", color=NAVY, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig_06_channels.png")


def device() -> None:
    dev = pd.read_csv(EXPORTS / "scorecard_device.csv").set_index("device_type").loc[["desktop", "mobile"]]
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.2, 2.8),
                                      gridspec_kw={"width_ratios": [1, 1.3]})

    width = 0.36
    x = range(len(dev))
    left.bar([i - width / 2 for i in x], dev["session_share_pct"], width,
             color=LIGHT, label="Share of sessions")
    left.bar([i + width / 2 for i in x], dev["revenue_share_pct"], width,
             color=BLUE, label="Share of revenue")
    for i, (s, r) in enumerate(zip(dev["session_share_pct"], dev["revenue_share_pct"])):
        left.text(i - width / 2, s + 1.5, f"{s:.1f}%", ha="center", fontsize=8, color=GREY)
        left.text(i + width / 2, r + 1.5, f"{r:.1f}%", ha="center", fontsize=8, color=BLUE)
    left.set_xticks(list(x))
    left.set_xticklabels(["Desktop", "Mobile"])
    left.set_ylim(0, 100)
    left.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    left.legend(loc="upper right")
    left.set_title("Traffic share vs revenue share")

    right.bar(["Desktop", "Mobile"], dev["cvr_pct"], color=[BLUE, RED], width=0.5)
    for i, (cvr, aov) in enumerate(zip(dev["cvr_pct"], dev["aov_usd"])):
        right.text(i, cvr + 0.12, f"{cvr:.2f}%\nAOV ${aov:.2f}", ha="center", fontsize=8,
                   color=NAVY)
    right.set_ylim(0, dev["cvr_pct"].max() * 1.45)
    right.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    right.set_title("Conversion rate, identical order value")
    fig.suptitle("Mobile is 31% of traffic and 14% of revenue: the loss is conversion, not basket size",
                 fontsize=10, fontweight="bold", color=NAVY, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, "fig_06_device.png")


def funnel_chart() -> None:
    funnel = pd.read_csv(EXPORTS / "funnel.csv")
    stages = [s.split(". ", 1)[1] if ". " in s else s for s in funnel["stage"]]
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    ypos = range(len(funnel))[::-1]
    colors = [NAVY, BLUE, BLUE, "#4A7EBB", "#6F9CD0", LIGHT, GREY]
    ax.barh(list(ypos), funnel["sessions"], color=colors, height=0.68)
    for y, row in zip(ypos, funnel.itertuples()):
        label = f"{row.sessions:,}  ({row.pct_of_tracked:.1f}% of tracked)"
        if pd.notna(row.step_conversion_pct):
            label += f"   · step {row.step_conversion_pct:.1f}%"
        ax.text(row.sessions * 1.01, y, label, va="center", fontsize=8, color=NAVY)
    ax.set_yticks(list(ypos))
    ax.set_yticklabels(stages)
    ax.set_xlim(0, funnel["sessions"].max() * 1.45)
    ax.set_xlabel("Sessions reaching the stage (421,956 tracked sessions)")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v / 1000:,.0f}k"))
    ax.set_title("45% of visitors never reach the catalogue; product-to-cart is the steepest step")
    save(fig, "fig_06_funnel.png")


def landing_pages() -> None:
    path = EXPORTS / "landing_pages_by_year.csv"
    ly = pd.read_csv(path)
    pivot = ly.pivot(index="pageview_url", columns="year", values="cvr").sort_values(2015)
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    years = [c for c in pivot.columns if c >= 2013]
    width = 0.8 / len(years)
    palette = {2013: LIGHT, 2014: BLUE, 2015: NAVY}
    for i, year in enumerate(years):
        offset = (i - (len(years) - 1) / 2) * width
        bars = ax.bar([j + offset for j in range(len(pivot))], pivot[year] * 100, width,
                      color=palette.get(year, GREY), label=str(year))
    ax.set_xticks(range(len(pivot)))
    ax.set_xticklabels(pivot.index)
    ax.set_ylabel("Conversion rate")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.legend(title="", ncol=3, loc="upper left")
    ax.set_ylim(0, pivot[years].max().max() * 100 * 1.25)
    ax.set_title("/lander-3 converts at half the /home rate in every single year")
    save(fig, "fig_06_lander.png")


# ---------------------------------------------------------------------------
# Section 7 — refunds
# ---------------------------------------------------------------------------
def refund_incident() -> None:
    items = pd.read_csv(PROCESSED / "fact_order_items.csv", parse_dates=["created_at"])
    fuzzy = items[items["product_name"] == "The Original Mr. Fuzzy"].copy()
    fuzzy["ym"] = fuzzy["created_at"].dt.strftime("%Y-%m")
    monthly = fuzzy.groupby("ym").agg(revenue=("revenue_usd", "sum"),
                                      refund=("refund_usd", "sum")).reset_index()
    monthly["rate"] = monthly["refund"] / monthly["revenue"] * 100

    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    ax.plot(monthly["ym"], monthly["rate"], color=RED, linewidth=1.8, marker="o",
            markersize=2.5)
    ax.axvspan(monthly.index[monthly["ym"] == "2014-08"][0] - 0.4,
               monthly.index[monthly["ym"] == "2014-09"][0] + 0.4,
               color=RED, alpha=0.08, zorder=0)
    ax.annotate("Aug-Sep 2014: 13.8% and 13.3% against a 3.9% median",
                xy=(monthly.index[monthly["ym"] == "2014-08"][0], 13.8),
                xytext=(monthly.index[monthly["ym"] == "2013-04"][0], 15.0),
                fontsize=8, color=RED,
                arrowprops={"arrowstyle": "->", "color": RED, "lw": 0.9})
    ticks = [i for i, m in enumerate(monthly["ym"]) if m.endswith(("-01", "-07"))]
    ax.set_xticks(ticks)
    ax.set_xticklabels([monthly["ym"][i] for i in ticks])
    ax.set_ylabel("Refund rate")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_title("Mr. Fuzzy refund rate by month: a two-month quality incident, not a trend")
    save(fig, "fig_07_refund_incident.png")


def refund_lag() -> None:
    lag = pd.read_csv(EXPORTS / "refund_lag.csv")
    days = lag["days_to_refund"]
    fig, ax = plt.subplots(figsize=(4.8, 2.7))
    ax.hist(days, bins=range(int(days.min()), int(days.max()) + 2), color=BLUE,
            edgecolor="white", linewidth=0.6)
    ax.axvline(days.median(), color=RED, linestyle="--", linewidth=1.2)
    ax.text(days.median() + 0.2, ax.get_ylim()[1] * 0.9,
            f"median {days.median():.0f} days\nmean {days.mean():.1f} days",
            fontsize=8, color=RED)
    ax.set_xlabel("Days between order and refund")
    ax.set_ylabel("Refund events")
    ax.set_title("Every refund lands within 16 days")
    save(fig, "fig_07_refund_lag.png")


def main() -> int:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    print(f"Writing figures to {FIGDIR}")
    revenue_trend()
    yearly_view()
    products()
    basket()
    channels()
    device()
    funnel_chart()
    landing_pages()
    refund_incident()
    refund_lag()
    print(f"  {len(list(FIGDIR.glob('*.png')))} figures on disk")
    return 0


if __name__ == "__main__":
    sys.exit(main())
