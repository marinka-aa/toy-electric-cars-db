<!-- Mighty-Mite Motors: 16-table PostgreSQL database design with DDL, ER diagrams, queries and tests -->
# Mighty-Mite Motors — database design

16 tables, 68 columns and 6 analytical queries for a toy electric car manufacturer: from the model catalogue to partial shipments.

<p align="left">
  <img src="assets/og-banner.png" alt="Mighty-Mite Motors — database design" width="100%">
</p>

<p align="left">
  <a href="docs/report.pdf"><img src="https://img.shields.io/badge/Report-PDF-C2410C?style=flat-square" alt="Report PDF"></a>
  <a href="diagrams/"><img src="https://img.shields.io/badge/ER%20diagrams-1D4E89?style=flat-square" alt="ER diagrams"></a>
  <a href="https://drive.google.com/file/d/1kTCTrVZfPFZeEL55aa7676PwvHYfzHUK/view"><img src="https://img.shields.io/badge/Video-Google%20Drive-2F7A57?style=flat-square" alt="Video"></a>
  <a href="sql/"><img src="https://img.shields.io/badge/SQL-5%20files-17140F?style=flat-square" alt="SQL"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/MIT-6B6153?style=flat-square" alt="MIT"></a>
  <a href=".github/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/marinka-aa/mighty-mite-db-design/tests.yml?branch=main&style=flat-square&label=tests" alt="CI"></a>
</p>

**Contents:** [What I built](#what-i-built) · [The main thing](#the-main-thing) · [How it works](#how-it-works) · [What I found](#what-i-found) · [How to run](#how-to-run) · [FAQ](#faq) · [About](#about)

---

## What I built

- Designed a 3NF schema: catalogue, orders, production, stock, shipments, service — 16 tables.
- Described the model in `model.json`; `schema.sql` and ER diagrams are generated from it.
- Wrote 6 analytical queries and captured their real output in `examples/`.
- Wrote 51 tests: model ↔ DDL ↔ queries ↔ ER diagrams ↔ README.
- Produced the report (`docs/report.pdf`) and a demo video.

| What | Count |
|---|---|
| Tables | **16** |
| Columns | **68** |
| Foreign keys | **17** |
| CHECK constraints | **10** |
| Indexes | **22** |

## The main thing

<p align="left">
  <img src="assets/pipeline.png" alt="Pipeline: order → production → warehouse → shipment" width="100%">
</p>

An order travels from sales through production and the warehouse to shipment. While systems are isolated, it gets lost at the "production → warehouse" seam — exactly where one database is needed. The schema brings all five subsystems into one and links them by shared keys `model_id`, `order_id`, `unit_id`.

<table>
<tr>
<td width="50%"><img src="assets/charts/03_динамика_частичной_отгрузки.png" alt="Partial shipment dynamics"><br><sub>Query 5: order #1 — two batches of 4, remaining on line 001 went 6 → 2.</sub></td>
<td width="50%"><img src="diagrams/ER_логическая.png" alt="Logical ER diagram"><br><sub>Logical model: 16 tables, keys and relationships.</sub></td>
</tr>
</table>

## How it works

`model.json` is the source of truth: tables, columns, types, keys, `CHECK` constraints and indexes. `schema.sql` and both ER diagrams are built from it by scripts. I never edit the DDL: a change in one place drifts from diagrams and tests, while generated artefacts match by construction.

An order splits into a header and lines, and shipments go in batches — one line can ship in several batches. The many-to-many "order line ↔ shipment" link through `shipment_line` is where textbook normalisation trips: one batch holds several lines, one line ships in several batches. That link also makes the running total in query 5 possible.

`ON DELETE` is explicit on all 17 foreign keys. `CASCADE` where a row cannot exist without its parent (order lines, shipment lines, usage norms). `RESTRICT` for reference data and facts: a model that orders point to cannot be deleted. `SET NULL` appears once, on `finished_unit → shipment_line`: a unit may return to stock.

Every foreign key has an index, because PostgreSQL does not create one automatically — without it every `JOIN` is a sequential scan. On top of that: a composite `(model_id, status)` for the stock report and indexes on query fields (`order_date`, `plan_date`).

## What I found

- Model **006 «Порше»** has no warehouse records — stock **0**, yet it stays in the report: `LEFT JOIN` + `COUNT(u.unit_id)`.
- For model **001** the daily plan maximum **12** is reached on two dates — 04.03 and 08.03: sum by line within a day, then take the maximum.
- Order #1: line 001 ordered 10, shipped in two batches of 4 — remaining went **6 → 2**; line 002 not shipped.
- On 11.03.2024, 13 «Вездеход» and 4 off-roaders were ordered — a per-model aggregate without the buyer.
- For the demo order, **2 lines and 2 units** await shipment — the analytical query's answer.

## How to run

```bash
psql -d postgres -f schema.sql          # apply the DDL to a clean database
python -m pytest -v                     # tests (integration skip without PostgreSQL)
python tools/check_model.py             # compare model.json with the live database
python tools/generate_schema.py         # rebuild schema.sql from model.json
```

## FAQ

**Why is there a `tools/` folder if the schema is already in `schema.sql`?** `schema.sql` is a derived artefact built by `generate_schema.py` from `model.json`. Without `tools/` the schema would need editing by hand in three places — DDL, diagrams and tests.

**How do I check that the ER diagrams match the schema?** `pytest tests/test_er_diagrams_match_model.py` regenerates `.mmd` from `model.json` and compares bytes with committed files.

**Can the tests run without PostgreSQL?** Yes: 47 tests work on the text of `schema.sql` and `model.json`; the integration ones (`test_ddl_applies.py`) skip when the server is unavailable.

**Why does the composite key `model_material` have no surrogate?** The pair `(model_id, material_id)` is the relationship itself: two rows with the same pair are an error, not two facts. The composite key also indexes `model_id`.

**What was the hardest part?** Agreeing on what a "shipment" is: a batch of the order or a line per model. Splitting `shipment` and `shipment_line` fixed the remaining-stock arithmetic.

## About

A student project for the "Database Design" course. Three of us worked on it: Liliya did the database design and ER diagrams, I did the tables and data in PostgreSQL, and Sanir did the business process, analytics and the video. The data is synthetic, and the indexes were not benchmarked at scale. Details: [design decisions](docs/design-decisions.md) · [data model](docs/data-model.md) · [domain](docs/catalog.md) · [report](docs/report.pdf) · [schema](schema.sql) · [ER diagrams](diagrams/)

License: [MIT](LICENSE) · © 2026 Marina Alexandrova
