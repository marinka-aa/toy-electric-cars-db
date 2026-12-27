<p align="right">
  <img alt="English" src="https://img.shields.io/badge/English-111111?style=for-the-badge&logo=googletranslate&logoColor=white">
  <a href="./docs/README.ru.md"><img alt="Русский" src="https://img.shields.io/badge/%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-c2410c?style=for-the-badge&logo=googletranslate&logoColor=white"></a>
</p>

<p align="center">
  <br>
  <img src="./assets/banner.png" alt="Mighty-Mite Motors — PostgreSQL database design" width="100%">
</p>

<p align="center">
  <strong>One production database for a toy electric car manufacturer.</strong>
</p>

<p align="center">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/database-PostgreSQL%2016-4169e1?style=for-the-badge&logo=postgresql&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/tooling-Python%203.11%2B-3776ab?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Mermaid" src="https://img.shields.io/badge/diagrams-Mermaid-8b5cf6?style=for-the-badge&logo=mermaid&logoColor=white">
  <img alt="pytest" src="https://img.shields.io/badge/tests-pytest-2f7a57?style=for-the-badge&logo=pytest&logoColor=white">
  <img alt="Course project" src="https://img.shields.io/badge/project-course%20project-111111?style=for-the-badge">
  <img alt="MIT License" src="https://img.shields.io/badge/license-MIT-16a34a?style=for-the-badge">
</p>

<p align="center">
  <a href="#what-it-is">What it is</a> ·
  <a href="#gallery">Gallery</a> ·
  <a href="#features">Features</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#queries">Queries</a> ·
  <a href="#running-it">Running it</a> ·
  <a href="#context">Context</a>
</p>

> [!NOTE]
> Course project on database design. The data is synthetic and invented; the schema, the DDL and the queries are real and are checked by tests.

<div align="center">
<table align="center">
  <tr>
    <td align="center"><strong>16</strong><br>tables</td>
    <td align="center"><strong>68</strong><br>columns</td>
    <td align="center"><strong>17</strong><br>foreign keys</td>
    <td align="center"><strong>22</strong><br>indexes</td>
    <td align="center"><strong>6</strong><br>analytical queries</td>
  </tr>
</table>
</div>

## What it is

**Mighty-Mite Motors** is a PostgreSQL database design for a manufacturer of toy electric cars. It models the whole production chain — from the model catalogue and the assembly line to the warehouse and partial shipments — as one schema that three people designed together.

Course "Database Design", a team of three.

The design covers the whole path:

- **Catalogue** → `model`, `material`, `model_material` — the production model as a set of child electric cars, each with its own serial number and assembly route.
- **Sales** → `retailer`, `sales_order`, `order_line` — orders split into a header and lines, so one order can hold several models in different quantities.
- **Production** → `assembly_line`, `production_plan`, `prototype` — a plan per model, a route per prototype, and the assembly steps themselves.
- **Warehouse** → `finished_unit`, `material` — a finished child car either sits on the shelf (`in_stock`) or has already been shipped.
- **Shipments** → `shipment`, `shipment_line` — shipments go out in batches, and one order line can travel across several of them.
- **Service and issues** → `product_issue`, `issue_type`, `test` — what breaks, on which serial number, and what the manual says to do.

One source of truth drives the whole thing. `model.json` describes tables, columns, types, keys, `CHECK` constraints and indexes; `schema.sql` and both ER diagrams are generated from it by `tools/generate_schema.py` and `tools/gen_mermaid.py`. Nobody edits DDL by hand: a change made in one place would drift away from the diagrams and the tests, and this way they agree by construction.

## Gallery

<p align="center"><sub>Schema and pipeline</sub></p>

<table>
  <tr>
    <td colspan="2">
      <img src="./assets/pipeline.png" alt="Order to production to warehouse to shipment pipeline" width="100%">
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">The pipeline: sales → production → warehouse → shipment, joined by model_id, order_id and unit_id</td>
  </tr>
  <tr>
    <td>
      <img src="./diagrams/ER_логическая.png" alt="Logical ER diagram" width="100%">
    </td>
    <td>
      <img src="./diagrams/ER_концептуальная.png" alt="Conceptual ER diagram" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">Logical model: 16 tables, keys and relations</td>
    <td align="center">Conceptual model: entities and their relationships</td>
  </tr>
</table>

<p align="center"><sub>Analytical queries</sub></p>

<table>
  <tr>
    <td>
      <img src="./assets/charts/01_остатки_готовой_продукции.png" alt="Finished product stock" width="100%">
    </td>
    <td>
      <img src="./assets/charts/02_остатки_материалов.png" alt="Material stock" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">Query 2: finished product by model</td>
    <td align="center">Query 1: material stock against reorder point</td>
  </tr>
  <tr>
    <td>
      <img src="./assets/charts/03_динамика_частичной_отгрузки.png" alt="Partial shipment dynamics" width="100%">
    </td>
    <td>
      <img src="./assets/charts/04_план_выпуска.png" alt="Production plan" width="100%">
    </td>
  </tr>
  <tr>
    <td align="center">Query 5: partial shipment dynamics</td>
    <td align="center">Query 4: daily production plan</td>
  </tr>
</table>

## Features

<table>
  <tr>
    <td width="33%"><strong>Catalogue</strong><br>Production model, child car serial numbers, assembly route, materials and their quantities per model.</td>
    <td width="33%"><strong>Orders</strong><br>Header and lines, retailer, status and order date. Lines carry the model, the quantity and the price.</td>
    <td width="33%"><strong>Production</strong><br>Plan per model per date, prototype routes, assembly lines with their own duration and capacity.</td>
  </tr>
  <tr>
    <td width="33%"><strong>Warehouse</strong><br>Finished units with status <code>in_stock</code> or <code>shipped</code>, material balances and reorder points.</td>
    <td width="33%"><strong>Shipments</strong><br>Shipment header plus lines: one shipment carries several order lines, one order line can ship across several batches.</td>
    <td width="33%"><strong>Service</strong><br>Product issues by serial number, issue types, and the test procedure each type requires.</td>
  </tr>
  <tr>
    <td width="33%"><strong>3NF</strong><br>No repeating groups, no derived attributes, every non-key attribute depends on the whole key.</td>
    <td width="33%"><strong>Explicit referential actions</strong><br>All 17 foreign keys state <code>ON DELETE</code>: CASCADE where a row cannot exist without its parent, RESTRICT for reference data, SET NULL in one place.</td>
    <td width="33%"><strong>Indexes</strong><br>One on every foreign key — PostgreSQL does not create them itself — plus composite and report indexes on top.</td>
  </tr>
</table>

## Architecture

```mermaid
flowchart LR
  M["model.json<br/>source of truth"] --> S["schema.sql"]
  M --> D["diagrams/*.mmd"]
  M --> Q["sql/03_аналитические_запросы.sql"]
  S --> E["examples/*.txt<br/>recorded output"]
  Q --> E
  M --> T["tests"]
  S --> T
  D --> T
```

| Layer | Where it lives |
|-------|----------------|
| Source of truth | `model.json` — tables, columns, keys, checks, indexes |
| DDL | `schema.sql` — generated by `tools/generate_schema.py` |
| Diagrams | `diagrams/*.mmd` → `.png`, generated by `tools/gen_mermaid.py` |
| Analytical SQL | `sql/03_аналитические_запросы.sql` — six queries |
| Recorded output | `examples/*.txt` — real output, committed for comparison |
| Checks | `tests/` — 51 tests over model, DDL, queries, diagrams and README |

The schema applies cleanly to PostgreSQL 16 and the queries were run against it; their actual output is committed next to the SQL, so the numbers in this repository can be checked rather than believed.

## Queries

| # | Question | What it answers |
|---|----------|----------------|
| 1 | Material stock | Which materials are below the reorder point |
| 2 | Finished product stock | How many finished cars of each model are on the shelf |
| 3 | Orders by model | Which models were ordered, in what quantity, to which retailer |
| 4 | Production plan | The daily plan per model, including the full period |
| 5 | Partial shipment dynamics | How the remaining quantity of an order line changed over time |
| 6 | Process analytics | Which step of the process the current order is waiting for |

Query 5 is the interesting one. Order №1 asked for 10 units of model 001; they left in two batches of 4, so the remaining quantity went **6 → 2**. That number comes out of a window function over the shipment history joined to the order lines — the point where a many-to-many relation has to be handled properly.

## Running it

```bash
git clone https://github.com/marinka-aa/mighty-mite-db-design.git
cd mighty-mite-db-design

psql -d postgres -f schema.sql          # apply the DDL to an empty database
python -m pytest -v                     # tests
python tools/generate_schema.py         # rebuild schema.sql from model.json
python tools/gen_mermaid.py             # rebuild the ER diagrams
python tools/check_model.py             # compare model.json with a live database
```

The integration tests need a PostgreSQL server and are skipped when none is reachable; the other tests run against the committed `model.json` and `schema.sql`.

## Context

Course project on database design, done as a team of three: Liya took the database design and the ER diagrams, I did the tables and the data in PostgreSQL, and Sanir did the business process, the analytics and the demo video. The data is invented and the indexes are argued from the queries — they were never measured on production volumes, and the notes say so.

Details: [data model](docs/data-model.md) · [design decisions](docs/design-decisions.md) ·
[subject area](docs/catalog.md) · [explanatory note](docs/report.pdf) ·
[schema](schema.sql) · [diagrams](diagrams/)

MIT © 2026 Marina Aleksandrova
