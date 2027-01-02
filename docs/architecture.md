# From source files to a checked release

```mermaid
flowchart TD
    A[NSO household and individual CSVs] --> B[Bronze snapshots and manifests]
    B --> C[Silver DuckDB]
    R[Processed reference CSV] --> C
    C --> D[dbt staging and geography]
    D --> E[District absence mart]
    E --> F[Province mart]
    E --> G[District context mart]
    C --> G
    E --> H[Gold validation]
    F --> H
    G --> H
    H --> I[Local release and manifest]
    I --> J[Shared loader]
    I -->|Explicit snapshot refresh| K[Bundled release]
    K -->|Fresh checkout| J
    J --> L[Streamlit]
    J --> M[Research reports]
    W[World Bank annual CSV] --> L
```

## What each step guarantees

1. [Baseline](../scripts/validate_baseline.py) checks the existing district CSV against raw Table 17, including all five counts, and checks the World Bank year series. A passing baseline establishes internal consistency. It does not validate the latest online values.
2. [Bronze](../scripts/ingest_table17.py) and [individual registration](../scripts/census_context.py) preserve exact source bytes under their fingerprints. This happens during the Silver build.
3. [Silver](../scripts/build_silver.py) checks district identifiers, people and household counts and rates before replacing its dedicated DuckDB file. Multi-row age and literacy inputs stay at their stated grain until dbt aggregates them.
4. [Gold](../scripts/build_gold.py) attaches Silver read-only, runs five models and 19 data tests in a temporary warehouse and checks the processed district reference. Only a successful release can replace the local current link. A failure can leave an older release available. Read the command status.
5. [Snapshot parity](../scripts/check_snapshot.py) compares the manifest and three CSVs in data/dashboard_gold with a fresh local build. An intentional update requires a separate make snapshot. Review the resulting Git diff before committing.
6. [Streamlit](../dashboard_gold.py) loads one verified release per rerun. If the local pointer is absent it reads the bundled release. A damaged local release triggers an error. Remittances remain separate.
7. [Research](../research/) reads the same Gold input. The four analysis commands generate local HTML reports, tables and provenance records. The notebooks use these files. Generate all four together after changing the source or methodology.

## What belongs in Git

Track source code, tests, documentation, dependency constraints, census inputs, reference CSVs and the four bundled deployment files. Preserve original source bytes. Local environments, Bronze versions, databases, dbt targets, logs, temporary quality reports and generated research reports stay local. Archive any historically important generated release separately before replacing it.

## Research audit boundaries

District code is the join key for this census only. The map package and ordered geometry fingerprint are pinned. Tests verify adjacency, geographic alignment, centering equivalence, likelihood curvature, SAR feedback, withheld-area coverage and conditional spatial predictions. Model checking does not establish causation. HC3 keeps an independence assumption, spatial weights are a choice, and neighboring outcomes help prediction. Validation refits with a common intercept because an unobserved province cannot supply its fixed effect. See lessons 8–11 for the assumptions before interpreting coefficients or presenting prediction errors.
