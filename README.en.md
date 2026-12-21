[Русский](README.md) · [English](README.en.md)

<img src="assets/og-banner.png" alt="Mighty-Mite Motors — database design" width="100%">

# Mighty-Mite Motors — database design

16 tables, 68 columns and 6 analytical queries for a toy electric car manufacturer: from the model catalogue and production plan to partial shipments.

<p align="center">
  <a href="docs/report.pdf"><img src="https://img.shields.io/badge/Report-PDF-e06c30?style=for-the-badge&logo=adobeacrobatreader&logoColor=white" alt="Report PDF"></a>
  <a href="diagrams/ER_концептуальная.png"><img src="https://img.shields.io/badge/ER-conceptual-6366F1?style=for-the-badge" alt="ER conceptual"></a>
  <a href="diagrams/ER_логическая.png"><img src="https://img.shields.io/badge/ER-logical-6366F1?style=for-the-badge" alt="ER logical"></a>
  <a href="https://drive.google.com/file/d/1kTCTrVZfPFZeEL55aa7676PwvHYfzHUK/view"><img src="https://img.shields.io/badge/Video-Google%20Drive-22D3EE?style=for-the-badge&logo=googledrive&logoColor=white" alt="Video"></a>
  <a href="sql/"><img src="https://img.shields.io/badge/SQL-5%20files-34D399?style=for-the-badge" alt="SQL"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/-English-e6edf7?style=flat-square" alt="English">
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL 16">
  <img src="https://img.shields.io/badge/license-MIT-34D399?style=flat-square" alt="MIT license">
  <img src="https://img.shields.io/github/actions/workflow/status/marinka-aa/mighty-mite-db-design/tests.yml?branch=main&style=flat-square&label=tests" alt="CI">
  <img src="https://img.shields.io/badge/tests-43%20passed-34D399?style=flat-square" alt="43 tests">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/github/last-commit/marinka-aa/mighty-mite-db-design?style=flat-square&label=last%20commit" alt="Last commit">
  <img src="https://img.shields.io/github/stars/marinka-aa/mighty-mite-db-design?style=flat-square&logo=github" alt="Stars">
</p>

---

## TL;DR

| Metric | Value |
|---|---|
| Tables | **16** |
| Columns | **68** |
| Foreign keys | **17** |
| CHECK constraints | **10** |
| Indexes | **22** |
| Analytical queries | **6** |

---

## Problem

Sales, production and the warehouse each kept their own records in
isolated systems: orders never reached production, production did not
know stock levels, the warehouse did not know what to ship.

The goal is one database where catalogue, orders, production, stock,
shipments and after-sales service are linked by shared keys and
foreign keys, rather than by copying tables between systems.

## Data

The domain is a toy electric car manufacturer:

- **catalogue** — 6 models (001 Вездеход, 002 Полноприводный
  внедорожник, 003 Санта-Фе, 006 Порше, 008 Двухтонный пикап,
  009 Поезд);
- **materials** — 8 items: ABS plastic, battery, motor, wheels, paint,
  steering wheel, remote control;
- **orders** — retailers, orders, order lines;
- **production** — assembly lines and the production plan;
- **shipments** — batches and shipment lines;
- **service** — buyer registration, issues, issue types.

Five subsystems — 16 tables. Full description in
[`docs/catalog.md`](docs/catalog.md) and [`docs/data-model.md`](docs/data-model.md).

## Method

The schema is in **3NF**: an order is split into a header and lines;
orders are shipped in batches (shipment → shipment line → order line);
the material usage norm lives in the `model_material` junction table;
reference data (models, materials, lines, issue types) is separated from
transactional tables.

The DDL is generated from `model.json` — the single source of truth:

```bash
python tools/generate_schema.py   # schema.sql
python tools/gen_mermaid.py       # diagrams/*.mmd
```

<img src="assets/pipeline.png" alt="Pipeline: order → production → warehouse → shipment" width="100%">

**`ON DELETE` strategies:**

| Strategy | Where | Why |
|---|---|---|
| `CASCADE` | order lines, shipments, usage norms, tests | a child record cannot exist without its parent |
| `RESTRICT` | reference data and facts (order → retailer, model → order line, line → plan) | cannot delete what is referenced |
| `SET NULL` | `finished_unit → shipment_line` | a unit may return to stock |

**Indexes:** every one of the 17 foreign keys plus query fields
(`order_date`, `plan_date`, `(model_id, status)`, `serial_number`).
Details in [`docs/design-decisions.md`](docs/design-decisions.md).

## Results

### Finished goods stock

<img src="assets/charts/01_остатки_готовой_продукции.png" alt="Finished goods stock by model" width="100%">

Query 2: model **006 «Порше»** shows **0** — it has no warehouse
records, yet it stays in the report.

### Raw material stock

<img src="assets/charts/02_остатки_материалов.png" alt="Raw material stock" width="100%">

Query 1: 8 materials, each in its own unit of measure.

### Partial shipment dynamics

<img src="assets/charts/03_динамика_частичной_отгрузки.png" alt="Partial shipment dynamics" width="100%">

Query 5: order #1, line 001 ordered 10, shipped in two batches of 4 —
remaining went **6 → 2**; line 002 was not shipped.

### Production plan

<img src="assets/charts/04_план_выпуска.png" alt="Production plan for the period" width="100%">

Query 4: over 04.03–08.03.2024 model 001 totals 42, max 12 reached on
two dates: 04.03 and 08.03. Model 002 totals 8, max 8 (07.03).

### Six queries

| # | Question | Result |
|---|---|---|
| 1 | Material stock | 8 items, 15–150 units |
| 2 | Finished goods stock | 6 models, 0 to 4 |
| 3 | Orders on 11.03.2024 | 13 Вездеход, 4 внедорожник |
| 4 | Production plan for the period | 001: 42 / 12 / 04.03, 08.03 · 002: 8 / 8 / 07.03 |
| 5 | Partial shipment of order #1 | 4 → 8 of 10, remaining 6 → 2 |
| 6 | Awaiting shipment | 2 lines, 2 units |

Real output of every query is in [`examples/`](examples/), SQL is in
[`sql/03_аналитические_запросы.sql`](sql/03_аналитические_запросы.sql).

---

## ER diagrams

<table>
<tr>
<td width="50%">
<img src="diagrams/ER_концептуальная.png" alt="Conceptual ER diagram">
<p align="center"><b>Conceptual</b> — entities and relationships, no types</p>
</td>
<td width="50%">
<img src="diagrams/ER_логическая.png" alt="Logical ER diagram">
<p align="center"><b>Logical</b> — tables, columns, keys</p>
</td>
</tr>
</table>

Both diagrams are generated from `model.json` (`tools/gen_mermaid.py`)
and embedded in the report.

---

## Limitations and honest caveats

- **Student project.** The domain and data are a coursework case, not a
  working company system.
- **Synthetic data.** Dates (March 2024), orders, stock and
  «Демо магазин МММ» are chosen to satisfy the assignment.
- **No Docker setup.** The schema is applied with a single `schema.sql`;
  the test stand is PostgreSQL 16.
- **Not benchmarked at scale.** Indexes are justified by the queries,
  but execution plans on large tables were not measured.
- **Three rules are checks, not constraints.** "A shipment line belongs
  to the line of its order", "shipped no more than ordered" and "unit
  status agrees with the shipment link" cannot be expressed by FK/CHECK
  and are verified by queries in `sql/04_справочники_и_целостность.sql`.

## How to run

You need PostgreSQL 16 (locally or in Docker).

```bash
# apply the DDL to a clean database
psql -d postgres -f schema.sql

# check the model against the live database
PGHOST=localhost PGUSER=postgres PGPASSWORD=postgres \
  python tools/check_model.py

# tests (unit + PostgreSQL integration)
pip install pytest psycopg2-binary
python -m pytest tests -v

# rebuild artefacts from model.json
python tools/generate_schema.py
python tools/gen_mermaid.py
python tools/render_examples.py
```

Diagnostics and analytics:

```bash
psql -d postgres -f sql/01_диагностика.sql
psql -d postgres -f sql/02_проверка_данных.sql
psql -d postgres -f sql/03_аналитические_запросы.sql
psql -d postgres -f sql/04_справочники_и_целостность.sql
```

## Repository structure

```
mighty-mite-db-design/
├── model.json              ← source of truth for the schema (16 tables)
├── schema.sql              ← DDL: 16 tables, 17 FK, 10 CHECK, 22 indexes
├── DESIGN.md               ← design decisions (the why)
├── DATA_MODEL.md           ← description of all 16 tables
├── README.md / README.en.md
├── .github/workflows/      ← CI: pytest on PostgreSQL 16
├── sql/
│   ├── 01_диагностика.sql
│   ├── 02_проверка_данных.sql
│   ├── 03_аналитические_запросы.sql
│   └── 04_справочники_и_целостность.sql
├── examples/               ← real query output
├── diagrams/               ← ER diagrams (.mmd + .png)
├── docs/
│   ├── report.pdf          ← explanatory note
│   ├── design-decisions.md
│   ├── data-model.md
│   └── catalog.md
├── tests/                  ← pytest: model ↔ DDL ↔ queries ↔ ER
├── tools/                  ← generators from model.json
└── assets/                 ← banner, pipeline, charts
```

## Key decisions

- **Surrogate `bigint` keys** in every table except `model_material`
  with the composite key `(model_id, material_id)`. The catalogue code
  (`model_code`) is `UNIQUE`, not a PK: it is external and may be
  corrected.
- **3NF** with two deliberate exceptions: `finished_unit` keeps a
  shipment-line reference and a status for fast stock queries;
  `material.quantity_on_hand` is a stock snapshot, not a ledger.
- **Partial shipment** via the many-to-many `order_line ↔ shipment_line`
  link: one line ships in several batches, one batch holds several lines.
- **`test` references `prototype`, not the finished unit**: a test may
  happen before sales start.
- **`model_material`** is separated from `material` and `model`: the
  usage norm is an attribute of the relationship, not of either table.
- **`issue_type`** is a reference table, not free text: without it
  issues cannot be summarised.
- **Explicit `ON DELETE`** on all 17 foreign keys: `CASCADE` for child
  rows, `RESTRICT` for reference data and facts, `SET NULL` for a unit
  returning to stock.
- **Indexes on every foreign key** (PostgreSQL does not create them)
  plus the composite `(model_id, status)` for the stock report.

Details in [`docs/design-decisions.md`](docs/design-decisions.md) and
[`docs/data-model.md`](docs/data-model.md).

## Tests

43 tests (`pytest`) check that the artefacts agree:

| File | What it checks |
|---|---|
| `tests/test_schema_matches_model.py` | 16 tables, column count and names, types, PK/UK/CHECK, FK targets, `ON DELETE`, FK indexes |
| `tests/test_queries_reference_model.py` | tables and columns used by `sql/03` exist, no internal schema leaks, SQL in examples matches the file |
| `tests/test_er_diagrams_match_model.py` | `.mmd` is regenerated from `model.json` byte for byte, every table and column is on the diagram |
| `tests/test_ddl_applies.py` | the DDL applies to a live PostgreSQL 16: 16 tables, 17 FK, 68 comments |

Integration tests skip when PostgreSQL is unavailable — everything else
runs in any environment.

## Data provenance and licence

- **Domain** — a coursework case for the "Database Design" course;
  course materials (guides, assignment PDFs) are not included.
- **Data** — synthetic, no personal data.
- **Schema** — renamed to the neutral `mmm_production`; the original
  coursework schema name is not used in this repository.
- **Code and docs** — [MIT](LICENSE), © 2026 Marina Alexandrova.

## About

**This is a student project completed within the "Database Design"
course.** Team of 3:

| Member | Role |
|---|---|
| Лилия Давлетова | Database design, ER diagrams |
| Марина Александрова | Tables and data in PostgreSQL |
| Лукьянов Санир | Business process, analytics, video |

<p align="center">
  <b>Author:</b> Marina Alexandrova · <a href="https://github.com/marinka-aa">github.com/marinka-aa</a><br>
  <sub>December 2026 · student project, not a commercial product</sub>
</p>
