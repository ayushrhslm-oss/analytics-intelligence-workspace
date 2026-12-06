# Analytics intelligence workspace

An independent Aiu Lab demonstration of data ingestion, quality controls, a SQL reporting mart and an interactive operations dashboard. It uses entirely fictional requests and cost units. It is not a recreation of enterprise data, a genuine financial report or measured employer performance.

**Problem:** a useful dashboard depends on validated records and traceable metric definitions. This project makes both the result and its lineage inspectable.

[Open the interactive analytics workspace](https://aiu-lab-engineering-demos.ayu-aiulab.chatgpt.site/analytics) to explore filters, reports and the data quality reconciliation.

## Run and verify

Requires Python 3.12, with standard library only.

```sh
python pipeline.py
python -m unittest discover -s tests -v
```

The deterministic seed creates 360 valid fictional requests and five intentionally broken records. `output/raw_requests.csv` is the raw extract; `output/analytics.json` is the reproducible SQL mart and rejection report. CI verifies the pipeline and compares the regenerated artifacts.

## Architecture

```mermaid
flowchart LR
  A[Seeded raw requests] --> B[Validation and quarantine]
  B -->|Valid rows| C[(SQLite fact table)]
  B -->|Invalid rows| D[Rejection ledger]
  C --> E[SQL monthly service and region mart]
  E --> F[Interactive reporting]
  D --> F
```

## Data contract and definitions

| Metric | Definition |
| --- | --- |
| Total / open / resolved | Counts of accepted rows by opening month, region and service |
| Average resolution | Sum of elapsed calendar days divided by resolved count only |
| Within target | Resolved requests closed within three calendar days; open requests excluded |
| Cost units | Fictional integer cost weights, not money or savings |
| Quality reconciliation | Raw count equals accepted plus rejected; groups reconcile to accepted |

Duplicate IDs, malformed dates, negative cost, status mismatches and invalid dimensions are rejected with reasons. Filters aggregate additive mart fields before deriving ratios, rather than averaging subgroup percentages. Dates use calendar days, not working days. There is no real SLA, currency, personal information or employer outcome.

## Delivery decisions

SQLite and a generated JSON interface keep the demo inspectable. A real data platform would need source contracts, incremental ingestion, lineage, orchestration, access controls, monitoring and independently validated business definitions. The project complements the [operational analytics portfolio case](https://ayushahirahsalem.framer.website/operational-financial-analytics).
