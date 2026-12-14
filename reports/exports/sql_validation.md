# SQL Validation — PostgreSQL 18.4

Database `maven_fuzzy_factory` rebuilt from `data/raw/` on 2026-12-14.
All four PostgreSQL scripts executed without error. **36/36 checks match the Python control layer.**

| Check | Python (control) | PostgreSQL | Match |
|---|---:|---:|:---:|
| Total orders | 32313 | 32313 | yes |
| Gross revenue USD | 1938509.75 | 1938509.75 | yes |
| Refund USD | 85338.69 | 85338.69 | yes |
| Sessions | 472871 | 472871 | yes |
| Pageviews | 1048575 | 1048575 | yes |
| Order items | 40025 | 40025 | yes |
| AOV USD | 59.99 | 59.99 | yes |
| Conversion % | 6.83 | 6.83 | yes |
| Channel sessions — gsearch | 316035 | 316035 | yes |
| Channel revenue — gsearch | 1276144.89 | 1276144.89 | yes |
| Channel sessions — direct | 83328 | 83328 | yes |
| Channel revenue — direct | 371433.03 | 371433.03 | yes |
| Channel sessions — bsearch | 62823 | 62823 | yes |
| Channel revenue — bsearch | 268672.5 | 268672.50 | yes |
| Channel sessions — socialbook | 10685 | 10685 | yes |
| Channel revenue — socialbook | 22259.33 | 22259.33 | yes |
| Device sessions — desktop | 327027 | 327027 | yes |
| Device revenue — desktop | 1665757.84 | 1665757.84 | yes |
| Device sessions — mobile | 145844 | 145844 | yes |
| Device revenue — mobile | 272751.91 | 272751.91 | yes |
| Product revenue — The Original Mr. Fuzzy | 1211057.74 | 1211057.74 | yes |
| Product refund — The Original Mr. Fuzzy | 61837.63 | 61837.63 | yes |
| Product revenue — The Forever Love Bear | 347702.04 | 347702.04 | yes |
| Product refund — The Forever Love Bear | 7738.71 | 7738.71 | yes |
| Product revenue — The Birthday Sugar Panda | 229260.15 | 229260.15 | yes |
| Product refund — The Birthday Sugar Panda | 13842.99 | 13842.99 | yes |
| Product revenue — The Hudson River Mini bear | 150489.82 | 150489.82 | yes |
| Product refund — The Hudson River Mini bear | 1919.36 | 1919.36 | yes |
| Funnel — 2. Product listing | 230534 | 230534 | yes |
| Funnel — 3. Product detail | 184073 | 184073 | yes |
| Funnel — 4. Cart | 82603 | 82603 | yes |
| Funnel — 5. Shipping | 56124 | 56124 | yes |
| Funnel — 6. Billing | 45313 | 45313 | yes |
| Funnel — 7. Order confirmation | 27972 | 27972 | yes |
| Monthly rows | 37 | 37 | yes |
| Refund events | 1731 | 1731 | yes |

Raw query output is stored in `reports/exports/sql_results/`.

Reproduce with:

```powershell
python scripts\04_load_postgres.py
```
