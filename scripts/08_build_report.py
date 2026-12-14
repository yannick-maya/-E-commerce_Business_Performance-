"""Build the analytical report (DOCX + PDF) for Maven Fuzzy Factory.

The report is assembled from the validated exports in `reports/exports/` and the
figures in `reports/exports/figures/`. Numbers are hard-coded only where they are
already validated by the pipeline; tables are read from the CSVs so a rebuild
stays consistent with the data.

Usage
-----
    python scripts/08_build_report.py

Outputs
-------
    reports/E-commerce_Business_Performance_Report.docx
    reports/E-commerce_Business_Performance_Report.pdf   (Windows + Word)
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "reports" / "exports"
FIGS = EXPORTS / "figures"
REPORTS = ROOT / "reports"
DOCX_PATH = REPORTS / "E-commerce_Business_Performance_Report.docx"
PDF_PATH = REPORTS / "E-commerce_Business_Performance_Report.pdf"

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
MUTED = RGBColor(0x59, 0x59, 0x59)
RED = RGBColor(0xC0, 0x00, 0x00)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def money(v: float) -> str:
    return f"${v:,.2f}"


def money0(v: float) -> str:
    return f"${v:,.0f}"


def pct(v: float, digits: int = 2) -> str:
    return f"{v:.{digits}f}%"


def set_font(run, size=10, bold=False, italic=False, color=None, name="Calibri"):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def set_para_space(paragraph, before=0, after=6, line=None):
    pf = paragraph.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if line is not None:
        pf.line_spacing = line


def para(doc, text="", size=10, bold=False, italic=False, color=None, align=None,
         before=0, after=6, style="Normal", keep=False, indent=None, space_after=None):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)
    set_para_space(p, before, after)
    if keep:
        p.paragraph_format.keepWithNext = True
    if text:
        run = p.add_run(text)
        set_font(run, size=size, bold=bold, italic=italic, color=color)
    return p


def mixed(doc, parts, size=10, align=None, before=0, after=6, style="Normal",
          indent=None, hanging=None, keep=False):
    p = doc.add_paragraph(style=style)
    if align is not None:
        p.alignment = align
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)
    if hanging is not None:
        p.paragraph_format.hanging_indent = Cm(hanging)
    set_para_space(p, before, after)
    if keep:
        p.paragraph_format.keepWithNext = True
    for text, opts in parts:
        run = p.add_run(text)
        set_font(run, size=size, **opts)
    return p


def bullet(doc, text, size=10, after=2, bold_prefix=None, color=None):
    p = doc.add_paragraph(style="List Bullet")
    set_para_space(p, 0, after)
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.hanging_indent = Cm(0.4)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        set_font(r, size=size, bold=True, color=color or NAVY)
    r = p.add_run(text)
    set_font(r, size=size, color=color)
    return p


def shading(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def set_table_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else tbl.add_tblPr()
    borders = OxmlElement("w:tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{name}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "BFBFBF")
        borders.append(b)
    tblPr.append(borders)


def add_table(doc, headers, rows, col_widths=None, header_fill="1F3864", numeric_cols=None):
    numeric_cols = numeric_cols or set()
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    set_table_borders(t)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        shading(hdr[i], header_fill)
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if i in numeric_cols else WD_ALIGN_PARAGRAPH.LEFT
        set_para_space(p, 2, 2)
        r = p.add_run(h)
        set_font(r, size=9, bold=True, color=WHITE)
    for row in rows:
        rc = t.add_row().cells
        for i, val in enumerate(row):
            shading(rc[i], "F7F9FC" if len(t.rows) % 2 == 0 else "FFFFFF")
            p = rc[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if i in numeric_cols else WD_ALIGN_PARAGRAPH.LEFT
            set_para_space(p, 2, 2)
            r = p.add_run(str(val))
            set_font(r, size=9, color=NAVY)
    if col_widths:
        for row in t.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = width
    para(doc, "", after=2)
    return t


def figure(doc, filename: str, caption: str, width=6.6):
    path = FIGS / filename
    if path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_para_space(p, 2, 2)
        p.add_run().add_picture(str(path), width=Inches(width))
    else:
        para(doc, f"[missing figure: {filename}]", size=9, italic=True, color=RED)
    para(doc, caption, size=8, italic=True, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER, after=8)


def finding(doc, number: int, title: str, body_parts):
    mixed(doc, [(f"Finding {number} — {title}", {"bold": True, "color": NAVY})],
          size=10.5, before=2, after=2, keep=True)
    for label, text in body_parts:
        mixed(doc, [(label + " ", {"bold": True, "color": BLUE}), (text, {"color": None})],
              size=9.5, after=2, indent=0.2)
    para(doc, "", after=2)


def build():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.27)   # A4
    section.page_height = Inches(11.69)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)

    # styles
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(6)
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Calibri"
    h1.font.size = Pt(16)
    h1.font.bold = True
    h1.font.color.rgb = NAVY
    h1.paragraph_format.space_before = Pt(6)
    h1.paragraph_format.space_after = Pt(4)
    h2 = doc.styles["Heading 2"]
    h2.font.name = "Calibri"
    h2.font.size = Pt(12)
    h2.font.bold = True
    h2.font.color.rgb = NAVY
    h2.paragraph_format.space_before = Pt(6)
    h2.paragraph_format.space_after = Pt(3)

    # footer
    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para_space(footer_p, 0, 0)
    run = footer_p.add_run("Maven Fuzzy Factory - E-commerce Business Performance Report | Confidential | ")
    set_font(run, size=8, color=MUTED)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t"); t.text = "1"
    r.append(t); fld.append(r)
    footer_p._p.append(fld)

    # ------------------------------------------------------------------ cover
    for _ in range(2):
        para(doc, "", size=10, after=0)
    para(doc, "MAVEN FUZZY FACTORY", size=11, bold=True, color=BLUE, after=2)
    para(doc, "E-commerce Business Performance\nand Customer Behaviour Analysis",
         size=28, bold=True, color=NAVY, after=6)
    para(doc, "Analytical report - Data Analytics Track 1 (Excel + SQL + Power BI)",
         size=12, color=MUTED, after=18)

    kpis = [
        ("Gross revenue", "$1,938,509.75"),
        ("Net revenue", "$1,853,171.06"),
        ("Orders", "32,313"),
        ("AOV", "$59.99"),
        ("Conversion", "6.83%"),
        ("Refund rate", "4.40%"),
    ]
    table = doc.add_table(rows=2, cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    for i, (label, value) in enumerate(kpis):
        h = table.cell(0, i).paragraphs[0]
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_para_space(h, 2, 2)
        hr = h.add_run(label.upper())
        set_font(hr, size=7.5, bold=True, color=MUTED)
        v = table.cell(1, i).paragraphs[0]
        v.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_para_space(v, 0, 4)
        vr = v.add_run(value)
        set_font(vr, size=13, bold=True, color=NAVY)
        shading(table.cell(0, i), "D6DCE4")
        shading(table.cell(1, i), "EBF1F9")
    set_table_borders(table)

    para(doc, "", after=6)
    meta = [
        ("Period", "19 March 2012 - 19 March 2015 (37 months; 2012-03 and 2015-03 are partial)"),
        ("Scope", "472,871 sessions . 1,048,575 pageviews . 32,313 orders . 40,025 items . 1,731 refunds"),
        ("Stack", "PostgreSQL 18 (validated, 36/36 checks) + Excel workbook + Power BI model spec"),
        ("Prepared", date.today().strftime("%d %B %Y")),
        ("Author", "Yannick Maya  -  AnalystLab Africa, Week 2"),
    ]
    for k, v in meta:
        mixed(doc, [(f"{k}: ", {"bold": True, "color": NAVY}), (v, {"color": MUTED})], size=9, after=2)
    para(doc, "", after=6)
    para(doc, "Confidentiality: internal analytical deliverable. Figures reconcile to the PostgreSQL warehouse, the Python control layer and the Excel workbook.",
         size=8, italic=True, color=MUTED, after=0)
    doc.add_page_break()

    # ----------------------------------------------------- 1. Executive summary
    doc.add_heading("1. Executive summary", 1)
    para(doc, ("Maven Fuzzy Factory grew from $129k gross revenue in 2012 to $1.08M in 2014 by improving every "
               "commercial lever at once: more sessions (62k to 233k), higher conversion (4.14% to 7.22%) and a "
               "higher average order value ($49.99 to $63.80). The 2015 first quarter is already $340k, +78.4% on "
               "Q1 2014, so the latest dip in the monthly series is the normal Q1 trough, not a demand reversal. "
               "The business is healthy; the value now sits in removing conversion waste rather than buying more traffic."),
         size=10, after=6)

    add_table(doc,
              ["KPI", "Value", "Why it matters"],
              [
                  ["Gross revenue", "$1,938,509.75", "Top-line volume generated over the full period."],
                  ["Refunds / net revenue", "$85,338.69 (4.40%) / $1,853,171.06", "Revenue that actually survives after returns."],
                  ["Orders / AOV", "32,313 / $59.99", "Volume x value; AOV rose from $49.99 (2012) to $63.80 (2014)."],
                  ["Sessions / CVR", "472,871 / 6.83%", "The acquisition base and the share that converts."],
                  ["Gross profit", "$1,216,139.50 (62.7% margin)", "Commercial headroom after product cost (no marketing spend data)."],
                  ["Peak / trough month (complete)", "Dec 2014 $144,823 / Apr 2012 $4,949", "29x range; the business is structurally Q4-heavy."],
              ],
              numeric_cols=set())

    doc.add_heading("Three headline findings", 2)
    bullet(doc, " Mobile carries 30.8% of sessions but only 14.1% of revenue because it converts at 3.09% versus 8.50% on desktop, while AOV is identical ($60.50 vs $59.91). The loss is pure checkout friction - roughly 7,900 orders, about $477k gross revenue, left on the table at the observed gap.", bold_prefix="Mobile is the largest leak.")
    bullet(doc, " /lander-3 converts at 3.3-3.4% in every year while /home and /lander-2 convert at 6.9-8.2% and /lander-5 at 10.0%. Same traffic, same offer, a third of the conversion. Bringing its 69,969 sessions to the /home rate is worth $154k-$190k without buying a single extra session.", bold_prefix="One landing page wastes paid traffic.")
    bullet(doc, " The Original Mr. Fuzzy generates 62.5% of revenue and 72.5% of refund value. Its refund rate jumped to 13.8% (Aug 2014) and 13.3% (Sep 2014) against a 3.8% median, then normalised - a contained quality/fulfilment incident costing $9,741 in two months, not a pricing problem.", bold_prefix="Revenue and refund risk are concentrated.")

    doc.add_heading("Three recommendations", 2)
    bullet(doc, " Instrument the mobile funnel separately and run a controlled checkout simplification test. Hold mobile paid spend flat until mobile CVR moves; do not assume the full 5.4-point gap is addressable.", bold_prefix="Fix mobile checkout first.")
    bullet(doc, " Pause or rebuild /lander-3 and stop sending paid traffic to it until an A/B test beats /lander-2. Re-scope the pilot campaign (1.08% CVR, $0.73 revenue/session) and mobile social (0.83%).", bold_prefix="Stop the known leaks.")
    bullet(doc, " Treat Mr. Fuzzy as a single-point-of-failure SKU with a named owner, a monthly refund-rate control and a documented root cause for the Aug-Sep 2014 spike. Quality-gate the Birthday Sugar Panda (6.04% refund rate) before any promotion.", bold_prefix="Protect the margin.")

    # ----------------------------------------------------- 2. Business context
    doc.add_page_break()
    doc.add_heading("2. Business context & objectives", 1)
    para(doc, ("Maven Fuzzy Factory is a direct-to-consumer e-commerce retailer selling a small catalogue of plush "
               "products through its own website. Traffic is acquired through paid campaigns (UTM-tagged), brand/direct "
               "visits and social. The business model is traffic-driven: revenue equals sessions multiplied by conversion "
               "rate multiplied by average order value, minus refunds. Every lever in this report is tied back to that identity."),
         size=10)
    doc.add_heading("Business problem", 2)
    para(doc, "Management could not answer, with evidence:", size=10, after=2)
    for t in [
        "whether revenue growth is real or seasonal noise;",
        "which products, channels and devices deserve more budget;",
        "which traffic is expensive to acquire but does not convert;",
        "how much revenue is eroded by refunds and on which products.",
    ]:
        bullet(doc, " " + t)
    doc.add_heading("Objectives and decision owners", 2)
    add_table(doc,
              ["Stakeholder", "Decision", "Metric"],
              [
                  ["CEO / Management", "Where to grow next quarter; how to plan Q4", "Net revenue trend, AOV, gross profit"],
                  ["Marketing lead", "Which channel / campaign to fund, fix or pause", "CVR and revenue per session by source and campaign"],
                  ["Merchandising / Product", "Which products to push, bundle or gate", "Revenue share, refund rate, items per order"],
                  ["Operations / Supply", "Which products create refund cost and why", "Refund value, refund rate, refund lag"],
                  ["Growth / Web", "Where the funnel and landing pages leak", "Funnel step conversion, landing-page CVR, device CVR"],
              ],
              numeric_cols=set())
    doc.add_heading("Scope and non-goals", 2)
    mixed(doc, [("In scope: ", {"bold": True, "color": NAVY}),
                ("the six operational extracts (sessions, pageviews, orders, order items, refunds, products); "
                 "descriptive and diagnostic analysis; SQL warehouse; Excel workbook; Power BI model spec.", {})], size=9.5, after=2)
    mixed(doc, [("Out of scope: ", {"bold": True, "color": NAVY}),
                ("predictive modelling; marketing spend / ROAS / CAC (no cost data supplied, so channel efficiency is "
                 "measured as revenue per session, never return on ad spend); customer PII analysis.", {})], size=9.5, after=2)

    # ----------------------------------------------------- 3. Data & method
    doc.add_page_break()
    doc.add_heading("3. Data & method", 1)
    para(doc, ("The analysis uses the Maven Fuzzy Factory extract (Maven Analytics). The raw files are kept "
               "untouched in data/raw/; every cleaned output is reproducible from the scripts and SQL in the repository."),
         size=10)
    add_table(doc,
              ["Table", "Rows", "Grain", "Date range", "Role"],
              [
                  ["website_sessions", "472,871", "1 row / session", "2012-03-19 to 2015-03-19", "Acquisition, device, source, repeat flag"],
                  ["website_pageviews", "1,048,575", "1 row / page view", "2012-03-19 to 2015-01-16", "Funnel and landing-page behaviour"],
                  ["orders", "32,313", "1 row / order", "2012-03-19 to 2015-03-19", "Revenue, AOV, margin, primary product"],
                  ["order_items", "40,025", "1 row / item", "2012-03-19 to 2015-03-19", "Basket composition, product-level revenue"],
                  ["order_item_refunds", "1,731", "1 row / refund", "2012-04-06 to 2015-04-01", "Refund value, rate and lag"],
                  ["products", "4", "1 row / product", "launch 2012-2014", "Product name and launch date"],
              ],
              numeric_cols={1})
    doc.add_heading("Quality controls (all passed)", 2)
    for t in [
        "Zero duplicate primary keys across all six tables; zero orphan foreign keys (sessions, orders, items, refunds all resolve).",
        "Zero negative/zero prices, zero orders with cogs > price, zero items_purchased < 1.",
        "83,328 sessions have no UTM source - confirmed as direct traffic, not missing data.",
        "Pageview coverage is 421,956 of 472,871 sessions (89.2%); the confirmation page is reached by 27,972 tracked sessions for 32,313 orders (86.6%). Funnel rates use the tracked denominator; CVR uses all sessions and all orders.",
        "Two partial boundary months (2012-03, 2015-03) are kept in the monthly bridge but excluded from rankings and seasonality.",
    ]:
        bullet(doc, " " + t)
    doc.add_heading("Cleaning rules (C1-C12, applied identically in Python and SQL)", 2)
    rules = [
        "C1  Typed IDs as integer, money as decimal(10,2), timestamps as datetime; 0 unparseable dates.",
        "C2  Preserved the source grain (no row deduped - none needed).",
        "C3  Removed no rows and imputed nothing; the data ships as-is, flagged rather than edited.",
        "C4  traffic_source = COALESCE(utm_source, 'direct'), lowercased/trimmed.",
        "C5  device_type and visitor_type (New / Returning) derived and normalised.",
        "C6  order_date / year / month / year_month derived from created_at.",
        "C7  price_band derived from list price (Entry < $50, Core $50-99, Premium $100+) - a disclosed proxy, not a source field.",
        "C8  Refunds aggregated to item/order grain before joining, so multi-item orders never fan out revenue.",
        "C9  Literal text 'NULL' in UTM/referer fields converted to real NULL (83,328 sessions) - otherwise direct traffic masquerades as a fourth channel.",
        "C10 Partial months 2012-03 and 2015-03 flagged and excluded from rankings/seasonality.",
        "C11 Pageview coverage gap (89.2%) documented; funnel denominator declared.",
        "C12 Reconciled against PostgreSQL: 36/36 checks match the Python control layer.",
    ]
    for r in rules:
        para(doc, r, size=8.5, after=1, indent=0.2)
    para(doc, "Reproducibility: scripts/02_build_model.py builds the model; scripts/03_business_answers.py computes every figure; "
         "scripts/04_load_postgres.py rebuilds and validates the PostgreSQL warehouse (36/36). The Excel workbook is rebuilt by "
         "scripts/05_build_excel.py + scripts/06_add_pivots.py and reconciles to the same totals.", size=9, italic=True, color=MUTED, after=2)


    # ----------------------------------------------------- 4. Performance overview
    doc.add_page_break()
    doc.add_heading("4. Performance overview", 1)
    para(doc, ("Revenue scales on every lever, not on price alone. Comparing 2013 to 2014 (the two complete, comparable "
               "years): sessions grew 2.07x, conversion rose from 6.60% to 7.22%, and AOV rose from $52.81 to $63.80 "
               "(a richer product mix, not a blanket price increase). Gross profit tracks revenue at a stable ~63% margin, "
               "which means the commercial engine is healthy; the question is where it leaks."),
         size=10)
    figure(doc, "fig_04_revenue_trend.png",
           "Figure 1 - Monthly net revenue, refunds and AOV. Growth is 29x from Apr 2012 ($4,699 net) to Dec 2014 ($139,484 net); the Q1 dip is seasonal.")
    year = pd.read_csv(EXPORTS / "year_comparison.csv")
    add_table(doc,
              ["Year", "Orders", "Gross revenue", "AOV", "Refunds", "Sessions", "CVR", "Rev / session"],
              [[int(r.year), f"{int(r.orders):,}", money0(r.revenue_usd), money(r.aov_usd), money0(r.refund_usd),
                f"{int(r.sessions):,}", pct(r.cvr_pct), money(r.revenue_per_session_usd)] for r in year.itertuples()],
              numeric_cols={1,2,3,4,5,6,7})
    figure(doc, "fig_04_yearly_view.png",
           "Figure 2 - Volume and conversion both rose every year. 2015 is a single quarter (Q1 only), not a full year.")
    doc.add_heading("Seasonality", 2)
    para(doc, ("The business is Q4-heavy. On the 2013-2014 comparable window, November-December deliver 25.7% of revenue "
               "in 16.7% of the months (index 1.54x) and Q4 delivers 35.4% against a 25% calendar share (index 1.42x). "
               "The trough is Q1 (17.5%, index 0.70x): January indexes at 63 and February at 76 on a 100-average monthly base, "
               "while December reaches 166. Q1 2015 is +78.4% on Q1 2014, confirming the pattern is seasonal, not structural decay. "
               "Planning implication: stock, support and cash for Q4; retention and reactivation campaigns for Q1-Q2."),
         size=10)

    # ----------------------------------------------------- 5. Product performance
    doc.add_page_break()
    doc.add_heading("5. Product performance", 1)
    para(doc, ("The catalogue is four products and one dominant SKU. Mr. Fuzzy is the growth engine and the risk. "
               "The portfolio is also structurally single-item: 76.1% of orders contain one item and no order contains more than two, "
               "even though cross-sell pairs show clear bundle demand."),
         size=10)
    prod = pd.read_csv(EXPORTS / "scorecard_product.csv")
    add_table(doc,
              ["Product", "Revenue", "Share", "Refund rate", "Refund value", "Net revenue"],
              [[r.product_name, money0(r.revenue_usd), pct(r.revenue_share_pct, 1),
                pct(r.refund_rate_pct, 2), money0(r.refund_usd), money0(r.net_revenue_usd)] for r in prod.itertuples()],
              numeric_cols={1,2,3,4,5})
    figure(doc, "fig_05_products.png",
           "Figure 3 - Revenue, refund rate and net revenue by product. Mr. Fuzzy carries the business; the Birthday Sugar Panda carries the worst refund rate.")
    mixed(doc, [("Margin note: ", {"bold": True, "color": NAVY}),
                ("gross margin is stable at ~63% overall and consistent across products (the store prices above cost at a similar rate). "
                 "The profitability problem is not margin - it is concentration and refund leakage on specific SKUs.", {})], size=9.5, after=6)
    figure(doc, "fig_05_basket.png",
           "Figure 4 - Basket size. 76.1% single-item orders; 23.9% two-item. No order above two items.")
    cross = pd.read_csv(EXPORTS / "cross_sell.csv").head(3)
    para(doc, "Top cross-sell pairs (observed, not assumed): " +
         "; ".join([f"{r.product_name_a} + {r.product_name_b} ({int(r.orders_together):,} orders)" for r in cross.itertuples()]) + ".",
         size=9.5, italic=True, color=MUTED)
    para(doc, ("A 5 percentage-point lift in two-item share equals ~1,600 incremental items; at the $48.43 average item value that is "
               "roughly $78k gross revenue with no additional acquisition cost."), size=9.5, after=4)

    # ----------------------------------------------------- 6. Traffic & conversion
    doc.add_page_break()
    doc.add_heading("6. Traffic & conversion", 1)
    para(doc, ("Acquisition volume is dominated by paid search (gsearch, 66.8% of sessions) and it converts in line with "
               "the site average. The real differences are segment-level: device and a handful of campaigns/landers, not the "
               "channel mix in aggregate. Direct traffic over-indexes on revenue (+1.5 pp share vs session share), which signals "
               "un-tagged brand demand."),
         size=10)
    ch = pd.read_csv(EXPORTS / "scorecard_channel.csv")
    add_table(doc,
              ["Source", "Sessions", "Sess. share", "Revenue share", "CVR", "AOV", "Rev / session"],
              [[r.traffic_source, f"{int(r.sessions):,}", pct(r.session_share_pct, 1), pct(r.revenue_share_pct, 1),
                pct(r.cvr_pct, 2), money(r.aov_usd), money(r.revenue_per_session_usd)] for r in ch.itertuples()],
              numeric_cols={1,2,3,4,5,6})
    figure(doc, "fig_06_channels.png",
           "Figure 5 - Channel value. Socialbook converts at half the paid-search rate and delivers half the revenue per session.")
    camp = pd.read_csv(EXPORTS / "scorecard_campaign.csv")
    add_table(doc,
              ["Campaign", "Sessions", "Orders", "CVR", "Read"],
              [
                  ["brand", "41,243", "3,212", "7.79%", "Best converter; protect."],
                  ["(none / direct)", "83,328", "6,118", "7.34%", "Brand demand arriving un-tagged."],
                  ["nonbrand", "337,615", "22,640", "6.71%", "Volume engine; acceptable."],
                  ["desktop_targeted", "5,590", "288", "5.15%", "Below average; monitor."],
                  ["pilot", "5,095", "55", "1.08%", "Value-destructive: $0.73 rev/session."],
              ],
              numeric_cols={1,2,3})
    doc.add_heading("Device: the largest conversion gap", 2)
    dev = pd.read_csv(EXPORTS / "scorecard_device.csv")
    add_table(doc,
              ["Device", "Sessions", "Session share", "Revenue share", "CVR", "AOV", "Rev / session"],
              [[r.device_type.capitalize(), f"{int(r.sessions):,}", pct(r.session_share_pct, 1), pct(r.revenue_share_pct, 1),
                pct(r.cvr_pct, 2), money(r.aov_usd), money(r.revenue_per_session_usd)] for r in dev.itertuples()],
              numeric_cols={1,2,3,4,5,6})
    figure(doc, "fig_06_device.png",
           "Figure 6 - Device gap. AOV is identical; the 5.4-point CVR gap is the problem. Mobile share of sessions rose to 30.3% in 2015 while the gap widened.")
    para(doc, ("The gap is not explained by basket size ($60.50 mobile AOV vs $59.91 desktop). It widens over time "
               "(3.6 pp in 2012 to 7.1 pp in 2015) as mobile traffic grows. At desktop CVR, the 145,844 mobile sessions "
               "would have produced ~7,900 more orders, about $477k gross revenue. The addressable share must be proven by "
               "a controlled mobile-checkout test; the number sizes the prize, it is not a guarantee."),
         size=9.5)

    doc.add_heading("Funnel and landing pages", 2)
    funnel = pd.read_csv(EXPORTS / "funnel.csv")
    add_table(doc,
              ["Stage", "Sessions", "% of tracked", "Step conversion"],
              [[r.stage, f"{int(r.sessions):,}", pct(r.pct_of_tracked, 1),
                ("-" if pd.isna(r.step_conversion_pct) else pct(r.step_conversion_pct, 1))] for r in funnel.itertuples()],
              numeric_cols={1,2,3})
    figure(doc, "fig_06_funnel.png",
           "Figure 7 - Conversion funnel (tracked sessions). 45% never reach the catalogue; product-to-cart is the steepest step (44.9%).")
    lp = pd.read_csv(EXPORTS / "landing_pages.csv")
    add_table(doc,
              ["Landing page", "Sessions", "Orders", "CVR"],
              [[r.pageview_url, f"{int(r.sessions):,}", f"{int(r.orders):,}", pct(r.cvr_pct, 2)] for r in lp.itertuples()],
              numeric_cols={1,2,3})
    figure(doc, "fig_06_lander.png",
           "Figure 8 - Landing-page CVR by year. /lander-3 is structurally broken (3.3-3.4% every year) while /lander-5 holds ~10%.")
    para(doc, ("/lander-3 received 69,969 sessions at $61.83 AOV. Matched to /home (6.89%) it would yield ~2,490 extra orders "
               "($154k); matched to /lander-2 (7.72%) ~3,065 orders ($190k). The sessions are already bought - this is the cheapest "
               "revenue in the dataset."), size=9.5, italic=True, color=MUTED)

    # ----------------------------------------------------- 7. Refunds
    doc.add_page_break()
    doc.add_heading("7. Refunds", 1)
    para(doc, ("Refunds are material but not systemic: $85,338.69 across 1,731 events (4.40% of gross revenue). "
               "The rate actually improved over time (6.88% in 2012 down to 3.31% in 2015 Q1). The risk is concentration, "
               "not trend: one SKU and one two-month incident explain most of the avoidable cost."),
         size=10)
    add_table(doc,
              ["Metric", "Value", "Read"],
              [
                  ["Refund events / value", "1,731 / $85,338.69", "4.40% of gross revenue; net revenue $1,853,171.06."],
                  ["Refund rate by year", "2012 6.88% / 2013 4.33% / 2014 4.48% / 2015 3.31%", "Improving overall; 2014 hides an incident."],
                  ["Refund lag (order -> refund)", "mean 9.1 days, median 9, min 2, max 16", "Fast, consistent window; easy to monitor."],
                  ["Concentration", "Mr. Fuzzy = 72.5% of refund value", "A single-SKU problem, not a store-wide one."],
              ],
              numeric_cols=set())
    figure(doc, "fig_07_refund_incident.png",
           "Figure 9 - Mr. Fuzzy monthly refund rate. Aug-Sep 2014 spike to 13.8% / 13.3% vs a 3.8% 2014 median; normalises to 2.5% in Oct.")
    para(doc, ("The Aug-Sep 2014 excess on Mr. Fuzzy is ~$9,741 versus the 2014 median rate (about $9,678 versus the 3.9% "
               "pre-incident baseline). That is a batch/fulfilment quality event. The correct response is root-cause tracing and a "
               "refund-rate alert, not a price change. The Birthday Sugar Panda is the structural outlier (6.04% refund rate on a small "
               "base) and should be quality-gated before promotion; the Hudson River Mini bear is the cleanest SKU (1.28%)."),
         size=9.5)
    figure(doc, "fig_07_refund_lag.png",
           "Figure 10 - Refund lag distribution. Every refund lands within 16 days; the 2-16 day window makes a weekly refund-rate alert operationally meaningful.")


    # ----------------------------------------------------- 8. Insights & recommendations
    doc.add_page_break()
    doc.add_heading("8. Insights & recommendations", 1)
    para(doc, ("Seven findings, each tied to a revenue lever (sessions x conversion x AOV - refunds). "
               "Impact is sized from observed data; where the full gap is not addressable, the report states the "
               "test instead of claiming the upside."),
         size=10)

    add_table(doc,
              ["Priority", "Action", "Owner", "Impact (observed)", "Effort", "KPI to watch"],
              [
                  ["P1", "Run a controlled mobile checkout simplification (form, speed, payment). Keep mobile paid spend flat until CVR moves.", "Growth / Product", "~7,900-order / $477k prize at full gap; prove the addressable share via A/B test", "Medium", "Mobile CVR, mobile rev/session"],
                  ["P1", "Pause / rebuild /lander-3; reallocate traffic to /lander-2 or /lander-5 until the page beats /home in test.", "Marketing / Web", "$154k-$190k recoverable on traffic already acquired", "Low", "Landing-page CVR by week"],
                  ["P1", "Pause pilot campaign (1.08% CVR) and mobile social (0.83%); re-tag brand so direct traffic is attributable.", "Marketing", "Stops low-value spend; protects blended CAC proxy (rev/session)", "Low", "CVR & rev/session by campaign"],
                  ["P1", "Mr. Fuzzy: root-cause the Aug-Sep 2014 spike; add a weekly refund-rate alert (>5% = investigate).", "Operations / Supply", "$9.7k excess in 2 months; protects 62.5% of revenue", "Low", "Refund rate by product"],
                  ["P2", "Quality-gate Birthday Sugar Panda (6.04% refund) before any promotion; confirm supplier/batch.", "Operations / Merchandising", "Limits refund leakage on the weakest SKU", "Low", "Panda refund rate, return reasons"],
                  ["P2", "Add cross-sell bundles on product/cart pages using observed pairs (Mr. Fuzzy + Mini Bear = 3,142 orders).", "Merchandising / Product", "~$78k per +5 pp two-item share, no extra sessions", "Medium", "Items/order, cart-add rate"],
                  ["P2", "Launch a lightweight returning-customer loop (post-purchase email, new-product alert).", "CRM / Marketing", "Returning visitors = 22.1% of traffic, 7.83% CVR, $4.74 rev/session", "Medium", "Returning share, returning CVR"],
              ],
              numeric_cols=set())

    doc.add_heading("Finding details (evidence -> action)", 2)

    finding(doc, 1, "Mobile converts at 36% of desktop and the gap is widening",
            [("Evidence.", "Desktop 327,027 sessions, 8.50% CVR, $5.09 revenue/session. Mobile 145,844 sessions, 3.09% CVR, $1.87 revenue/session. AOV is identical ($59.91 vs $60.50). The mobile CVR gap grew from 3.6 pp (2012) to 7.1 pp (2015) while mobile reached 30.3% of traffic."),
             ("Meaning.", "The store pays to acquire mobile visitors and loses them at checkout, not at price. The commercial loss is concentrated in the funnel, not the offer."),
             ("Action.", "Instrument mobile funnel steps separately, A/B test a simplified checkout, and hold mobile paid spend flat until the test reads out. Owner: Growth/Product.")])

    finding(doc, 2, "/lander-3 is a structural underperformer",
            [("Evidence.", "/lander-3 CVR: 3.37% (2013), 3.33% (2014), 3.35% (2015) on 69,969 sessions. /home converts 6.89%, /lander-2 7.72%, /lander-5 9.97% over the same period. The gap is stable across years, so it is a page effect."),
             ("Meaning.", "Traffic already purchased is being routed to a page that converts at roughly half the benchmark. This is recoverable revenue, not a demand problem."),
             ("Action.", "Stop paid traffic to /lander-3, rebuild copy/offer against /lander-5, and relaunch only after a controlled test. Owner: Marketing/Web.")])

    finding(doc, 3, "The catalogue is under-discovered and baskets are single-item",
            [("Evidence.", "Only 54.6% of tracked sessions reach /products (45% never browse). Product-detail to cart is the steepest step at 44.9%. 76.1% of orders contain one item; 23.9% contain two; none contain more. Observed bundles: Mr. Fuzzy + Mini Bear (3,142 orders), Mr. Fuzzy + Sugar Panda (2,036)."),
             ("Meaning.", "Landers push visitors to a single product decision. Cross-sell demand exists but the flow does not surface it."),
             ("Action.", "Add bundle/cross-sell modules on product and cart pages using the observed pairs; test a catalogue step for high-intent lander traffic. Owner: Merchandising/Product.")])

    finding(doc, 4, "Mr. Fuzzy concentrates both revenue and refund risk",
            [("Evidence.", "Mr. Fuzzy = $1,211,058 revenue (62.5%) and $61,838 refunds (72.5% of refund value), 5.11% refund rate. Its monthly refund rate spiked to 13.78% (Aug 2014) and 13.26% (Sep 2014) vs a 3.83% 2014 median, then fell to 2.47% in Oct 2014. Excess cost ~$9,741 over those two months."),
             ("Meaning.", "The flagship SKU is a single point of commercial failure: a quality event on it costs 13x more than the same event on the Mini bear."),
             ("Action.", "Record the Aug-Sep 2014 root cause, set a weekly refund-rate alert, and make Mr. Fuzzy a named-owner SKU in the ops review. Owner: Operations/Supply.")])

    finding(doc, 5, "Growth is real and Q4-heavy; Q1 is a trough, not a collapse",
            [("Evidence.", "2013->2014: sessions x2.07, CVR 6.60% to 7.22%, AOV $52.81 to $63.80, revenue $393k to $1.076M. 2013-2014 seasonality: Nov-Dec = 25.7% of revenue in 16.7% of months (index 1.54x); Q1 = 17.5% (index 0.70x). Q1 2015 is $340k, +78.4% vs Q1 2014."),
             ("Meaning.", "The engine is compounding. The commercial risk is mistaking the Q1 trough for decay and over-reacting with discounting."),
             ("Action.", "Plan inventory/support/cash on Q4; use Q1-Q2 for retention and reactivation, not blanket acquisition discounts. Owner: Management/Finance.")])

    finding(doc, 6, "Channel volume is fine; a few segments destroy value",
            [("Evidence.", "Gsearch carries 66.8% of sessions at 6.75% CVR ($4.04/session) - acceptable. Brand converts best (7.79%). Pilot converts at 1.08% ($0.73/session, 5,095 sessions) and mobile social at 0.83%. Direct traffic over-indexes on revenue share by +1.5 pp, indicating un-tagged brand demand."),
             ("Meaning.", "The problem is not 'which channel' but 'which campaign slice'. Small segments are dragging blended efficiency."),
             ("Action.", "Pause pilot and mobile social, cap desktop_targeted until it beats nonbrand, and enforce UTM tagging on brand campaigns. Owner: Marketing.")])

    finding(doc, 7, "Returning visitors are the highest-quality growth lever",
            [("Evidence.", "Returning visitors: 78,553 sessions (16.6%), 7.83% CVR, $60.54 AOV, $4.74 revenue/session. New visitors: 6.64% CVR, $3.97 revenue/session. Returning share rose from 9.5% (2012) to 22.1% (2015)."),
             ("Meaning.", "The store is accumulating a valuable audience for free. There is no visible retention mechanism capturing it."),
             ("Action.", "Add post-purchase email, back-in-stock/new-product alerts, and a returning-user landing experience. Track returning share and returning revenue/session monthly. Owner: CRM/Marketing.")])


    # ----------------------------------------------------- 9. Limitations & next steps
    doc.add_page_break()
    doc.add_heading("9. Limitations & next steps", 1)
    limitations = [
        ("No marketing spend data.", "Channel efficiency is measured as revenue per session and CVR. CAC, ROAS, contribution margin by channel and payback period cannot be calculated. A cost feed (spend by campaign/day/device) would turn this report into a budget-allocation model."),
        ("No product category / margin hierarchy.", "Price band is a disclosed proxy derived from list price. There is no supplier, return-reason or defect-code field, so the Aug-Sep 2014 Mr. Fuzzy incident can be sized but not root-caused from data alone."),
        ("Pageview coverage gap.", "421,956 of 472,871 sessions (89.2%) have pageviews; 27,972 confirmation-page sessions are tracked for 32,313 orders (86.6%). Funnel rates use the tracked denominator. The gap is a tracking limitation, not lost revenue."),
        ("Partial boundary months.", "2012-03 and 2015-03 are incomplete and excluded from rankings/seasonality. Year 2012 and year 2015 are not full-year comparables."),
        ("Attribution is last-touch by session source.", "Direct traffic likely contains un-tagged brand demand (it over-indexes on revenue share). Multi-touch attribution would reallocate credit across campaigns."),
        ("No customer identifiers beyond user_id.", "Repeat behaviour is measurable (new vs returning) but cohort LTV, purchase frequency and churn cannot be modelled without a stable customer key and longer post-purchase history."),
        ("Observational, not causal.", "The mobile gap and lander-3 underperformance are robust associations. The recommended actions are A/B tests, not assumed uplifts."),
    ]
    for title, body in limitations:
        mixed(doc, [(title + " ", {"bold": True, "color": NAVY}), (body, {})], size=9.5, after=3)

    doc.add_heading("Next steps (prioritised)", 2)
    nexts = [
        "Instrument mobile checkout step events and launch an A/B test (control vs simplified mobile checkout).",
        "Run a landing-page test: /lander-3 vs /lander-2 (or /lander-5) with equal traffic split; retire the loser.",
        "Add campaign cost data and recompute channel scorecards on contribution per dollar, not only per session.",
        "Build the Power BI dashboard from powerbi/README.md (star schema + 25 DAX measures) and publish the 5-page exec view.",
        "Add refund reason codes and supplier/batch keys to make product-quality incidents diagnosable in data.",
        "Implement post-purchase CRM and track 30/60/90-day repeat rate by acquisition cohort.",
    ]
    for i, t in enumerate(nexts, 1):
        para(doc, f"{i}. {t}", size=9.5, after=2, indent=0.2)

    # ----------------------------------------------------- Appendix
    doc.add_page_break()
    doc.add_heading("Appendix - reconciliation & references", 1)
    para(doc, "SQL (PostgreSQL 18) and Python produce identical KPI totals (36/36 checks).", size=10, after=4)
    add_table(doc,
              ["Metric", "Python / Excel", "PostgreSQL", "Status"],
              [
                  ["Total orders", "32,313", "32,313", "Match"],
                  ["Gross revenue", "$1,938,509.75", "$1,938,509.75", "Match"],
                  ["Refunds", "$85,338.69", "$85,338.69", "Match"],
                  ["Net revenue", "$1,853,171.06", "$1,853,171.06", "Match"],
                  ["Sessions", "472,871", "472,871", "Match"],
                  ["Conversion rate", "6.83%", "6.83%", "Match"],
                  ["AOV", "$59.99", "$59.99", "Match"],
                  ["Units / order items", "40,025", "40,025", "Match"],
              ],
              numeric_cols={1,2})

    doc.add_heading("Deliverables", 2)
    refs = [
        ("SQL (MySQL 8, canonical)", "sql/00_schema_ddl.sql -> 05_diagnostic_queries.sql"),
        ("SQL (PostgreSQL 18, validated)", "sql/postgres/00_schema_ddl.sql -> 04_reporting_views.sql"),
        ("Normalisation (C9)", "sql/postgres/01b_normalise.sql  (and sql/01b_normalise.sql)"),
        ("Data model / quality / KPIs", "docs/02_data_model_and_quality.md, docs/03_transformation_log.md, docs/05_kpi_dictionary.md"),
        ("Findings (full detail)", "docs/06_key_findings.md"),
        ("Python pipeline", "scripts/01_profile_data.py -> 06_add_pivots.py + 07_build_report_figures.py + 08_build_report.py"),
        ("Excel workbook", "excel/E-commerce_Business_Performance.xlsx"),
        ("Power BI spec", "powerbi/README.md (star schema + 25 DAX measures + 5 pages)"),
        ("Exports / evidence", "reports/exports/ (scorecards, funnel, SQL validation, figures)"),
    ]
    for name, path in refs:
        mixed(doc, [(name + ": ", {"bold": True, "color": NAVY}), (path, {"color": MUTED})], size=9, after=2)

    para(doc, "", after=6)
    para(doc, "End of report.", size=9, italic=True, color=MUTED, align=WD_ALIGN_PARAGRAPH.CENTER)

    doc.save(str(DOCX_PATH))
    print(f"wrote {DOCX_PATH}")


def export_pdf():
    # Windows + Word COM -> PDF (portable, keeps layout). Graceful fallback.
    try:
        import win32com.client as win32  # type: ignore
    except Exception as e:
        print(f"PDF export skipped (pywin32 not available): {e}")
        return False
    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(str(DOCX_PATH))
        # 17 = wdExportFormatPDF, 0 = wdExportOptimizeForPrint
        doc.ExportAsFixedFormat(str(PDF_PATH), ExportFormat=17, OpenAfterExport=False,
                                OptimizeFor=0, CreateBookmarks=1)
        doc.Close(False)
        print(f"wrote {PDF_PATH}")
        return True
    except Exception as e:
        print(f"PDF export failed: {e}")
        return False
    finally:
        word.Quit()


def main() -> int:
    REPORTS.mkdir(parents=True, exist_ok=True)
    build()
    export_pdf()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
