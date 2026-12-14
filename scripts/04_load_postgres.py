"""Build the PostgreSQL database, load the six raw extracts and validate SQL.

This script is the execution proof for the SQL deliverable: it creates the
database, loads the CSVs with client-side COPY, runs the four PostgreSQL
script files, then re-computes the headline metrics and compares them with the
Python control layer already produced by `scripts/03_business_answers.py`.

Usage
-----
    python scripts/04_load_postgres.py

Connection settings default to the local PostgreSQL 18 instance and can be
overridden with the PG* environment variables (PGHOST, PGPORT, PGUSER,
PGPASSWORD).
"""

from __future__ import annotations

import csv
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SQL = ROOT / "sql" / "postgres"
OUT = ROOT / "reports" / "exports"
SQL_OUT = OUT / "sql_results"

PSQL = Path(r"C:\Program Files\PostgreSQL\18\bin\psql.exe")
DB = "maven_fuzzy_factory"
HOST = os.environ.get("PGHOST", "127.0.0.1")
PORT = os.environ.get("PGPORT", "5432")
USER = os.environ.get("PGUSER", "postgres")
PASSWORD = os.environ.get("PGPASSWORD", "0000")

TABLES = [
    ("products", "products.csv"),
    ("website_sessions", "website_sessions.csv"),
    ("website_pageviews", "website_pageviews.csv"),
    ("orders", "orders_mav.csv"),
    ("order_items", "order_items.csv"),
    ("order_item_refunds", "order_item_refunds.csv"),
]

ENV = {**os.environ, "PGPASSWORD": PASSWORD, "PGCLIENTENCODING": "UTF8"}


def run(args: list[str], *, capture: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        args,
        cwd=ROOT,
        env=ENV,
        capture_output=capture,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def psql(*args: str, database: str = DB) -> subprocess.CompletedProcess:
    return run([str(PSQL), "-X", "-q", "-v", "ON_ERROR_STOP=1",
                "-h", HOST, "-p", PORT, "-U", USER, "-d", database, *args])


def scalar(sql: str) -> str:
    proc = psql("-A", "-t", "-F", "|", "-c", sql)
    if proc.returncode != 0:
        raise RuntimeError(f"Query failed:\n{sql}\n{proc.stderr}")
    return proc.stdout.strip()


def rows(sql: str) -> list[list[str]]:
    proc = psql("-A", "-t", "-F", "|", "-c", sql)
    if proc.returncode != 0:
        raise RuntimeError(f"Query failed:\n{sql}\n{proc.stderr}")
    return [line.split("|") for line in proc.stdout.strip().splitlines() if line]


def python_metric(path: Path, **filters: str) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as fh:
        return {row[filters["key"]]: row for row in csv.DictReader(fh)}


def main() -> int:
    if not PSQL.exists():
        print(f"psql not found at {PSQL}")
        return 1
    SQL_OUT.mkdir(parents=True, exist_ok=True)

    print("1/4  Recreating database ...")
    proc = psql("-c", f'DROP DATABASE IF EXISTS "{DB}" WITH (FORCE);', database="postgres")
    if proc.returncode != 0:
        print(proc.stderr)
        return 1
    proc = psql("-c", f'CREATE DATABASE "{DB}";', database="postgres")
    if proc.returncode != 0:
        print(proc.stderr)
        return 1

    print("2/4  Creating schema ...")
    proc = psql("-f", str(SQL / "01_schema_ddl.sql"))
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        return 1

    print("3/4  Loading CSVs ...")
    for table, filename in TABLES:
        source = (RAW / filename).as_posix()
        proc = psql("-c", f"\\copy {table} FROM '{source}' WITH (FORMAT csv, HEADER true)")
        if proc.returncode != 0:
            print(proc.stderr)
            return 1
        print(f"     {table:<22} {scalar(f'SELECT COUNT(*) FROM {table}'):>10} rows")

    print("4/4  Normalising sentinels and running SQL scripts ...")
    proc = psql("-f", str(SQL / "01b_normalise.sql"))
    if proc.returncode != 0:
        print(proc.stderr)
        return 1
    print("     01b_normalise.sql      sentinel 'NULL' -> real NULL")

    for script in ("02_answer_questions.sql", "03_advanced_analysis.sql", "04_reporting_views.sql"):
        proc = psql("-f", str(SQL / script), "-o", str(SQL_OUT / script.replace(".sql", ".txt")))
        if proc.returncode != 0:
            print(f"FAILED {script}\n{proc.stderr}")
            return 1
        print(f"     {script} -> {SQL_OUT / script.replace('.sql', '.txt')}")

    # ------------------------------------------------------------------
    # Validation against the Python control layer
    # ------------------------------------------------------------------
    channel = python_metric(OUT / "scorecard_channel.csv", key="traffic_source")
    device = python_metric(OUT / "scorecard_device.csv", key="device_type")
    product = python_metric(OUT / "scorecard_product.csv", key="product_name")
    funnel = python_metric(OUT / "funnel.csv", key="stage")

    checks: list[tuple[str, str, str, bool]] = []

    def compare(label: str, py_value: str, sql_value: str) -> None:
        try:
            same = abs(float(py_value) - float(sql_value)) <= 0.02
        except ValueError:
            same = py_value.strip() == sql_value.strip()
        checks.append((label, py_value, sql_value, same))

    compare("Total orders", "32313", scalar("SELECT COUNT(*) FROM orders"))
    compare("Gross revenue USD", "1938509.75", scalar("SELECT ROUND(SUM(price_usd),2) FROM orders"))
    compare("Refund USD", "85338.69", scalar("SELECT ROUND(SUM(refund_amount_usd),2) FROM order_item_refunds"))
    compare("Sessions", "472871", scalar("SELECT COUNT(*) FROM website_sessions"))
    compare("Pageviews", "1048575", scalar("SELECT COUNT(*) FROM website_pageviews"))
    compare("Order items", "40025", scalar("SELECT COUNT(*) FROM order_items"))
    compare("AOV USD", "59.99", scalar("SELECT ROUND(AVG(price_usd),2) FROM orders"))
    compare("Conversion %", "6.83",
            scalar("SELECT ROUND(100.0 * (SELECT COUNT(DISTINCT website_session_id) FROM orders)"
                   " / (SELECT COUNT(DISTINCT website_session_id) FROM website_sessions), 2)"))

    for source, row in channel.items():
        sql_sessions = scalar(f"SELECT COUNT(*) FROM website_sessions WHERE COALESCE(utm_source,'direct') = '{source}'")
        sql_revenue = scalar(f"""SELECT COALESCE(ROUND(SUM(o.price_usd),2),0)
                                 FROM website_sessions s
                                 LEFT JOIN orders o USING (website_session_id)
                                 WHERE COALESCE(s.utm_source,'direct') = '{source}'""")
        compare(f"Channel sessions — {source}", row["sessions"], sql_sessions)
        compare(f"Channel revenue — {source}", row["revenue_usd"], sql_revenue)

    for name, row in device.items():
        sql_sessions = scalar(f"SELECT COUNT(*) FROM website_sessions WHERE device_type = '{name}'")
        sql_revenue = scalar(f"""SELECT COALESCE(ROUND(SUM(o.price_usd),2),0)
                                 FROM website_sessions s
                                 LEFT JOIN orders o USING (website_session_id)
                                 WHERE s.device_type = '{name}'""")
        compare(f"Device sessions — {name}", row["sessions"], sql_sessions)
        compare(f"Device revenue — {name}", row["revenue_usd"], sql_revenue)

    for name, row in product.items():
        safe = name.replace("'", "''")
        sql_revenue = scalar(f"""SELECT ROUND(SUM(i.price_usd),2) FROM order_items i
                                 JOIN products p USING (product_id) WHERE p.product_name = '{safe}'""")
        sql_refund = scalar(f"""SELECT COALESCE(ROUND(SUM(r.refund_amount_usd),2),0)
                                FROM order_items i
                                JOIN products p USING (product_id)
                                LEFT JOIN order_item_refunds r USING (order_item_id)
                                WHERE p.product_name = '{safe}'""")
        compare(f"Product revenue — {name}", row["revenue_usd"], sql_revenue)
        compare(f"Product refund — {name}", row["refund_usd"], sql_refund)

    # Funnel stages (stages 2-7 are exact; landing is the tracked universe)
    stage_map = {
        "2. Product listing": "pageview_url = '/products'",
        "3. Product detail": "pageview_url IN ('/the-original-mr-fuzzy','/the-forever-love-bear','/the-birthday-sugar-panda','/the-hudson-river-mini-bear')",
        "4. Cart": "pageview_url = '/cart'",
        "5. Shipping": "pageview_url = '/shipping'",
        "6. Billing": "pageview_url IN ('/billing','/billing-2')",
        "7. Order confirmation": "pageview_url = '/thank-you-for-your-order'",
    }
    for stage, predicate in stage_map.items():
        reached = scalar(f"SELECT COUNT(DISTINCT website_session_id) FROM website_pageviews WHERE {predicate}")
        compare(f"Funnel — {stage}", funnel[stage]["sessions"], reached)

    compare("Monthly rows", "37", scalar("SELECT COUNT(*) FROM vw_monthly_kpis"))
    compare("Refund events", "1731", scalar("SELECT COUNT(*) FROM order_item_refunds"))

    # ------------------------------------------------------------------
    # Write the validation report
    # ------------------------------------------------------------------
    passed = sum(1 for *_, ok in checks if ok)
    lines = [
        "# SQL Validation — PostgreSQL 18.4",
        "",
        f"Database `maven_fuzzy_factory` rebuilt from `data/raw/` on {__import__('datetime').date.today()}.",
        f"All four PostgreSQL scripts executed without error. **{passed}/{len(checks)} checks match "
        "the Python control layer.**",
        "",
        "| Check | Python (control) | PostgreSQL | Match |",
        "|---|---:|---:|:---:|",
    ]
    for label, py_value, sql_value, ok in checks:
        lines.append(f"| {label} | {py_value} | {sql_value} | {'yes' if ok else '**NO**'} |")
    lines += [
        "",
        "Raw query output is stored in `reports/exports/sql_results/`.",
        "",
        "Reproduce with:",
        "",
        "```powershell",
        'python scripts\\04_load_postgres.py',
        "```",
    ]
    (OUT / "sql_validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nValidation: {passed}/{len(checks)} checks match")
    for label, py_value, sql_value, ok in checks:
        if not ok:
            print(f"  MISMATCH {label}: python={py_value} sql={sql_value}")
    print(f"Wrote {OUT / 'sql_validation.md'}")
    return 0 if passed == len(checks) else 2


if __name__ == "__main__":
    sys.exit(main())
