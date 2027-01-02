# Lesson 2 · Which census file produced our results?

Start with the [baseline lesson](01-baseline.md). It asks whether the numbers agree. Now imagine the NSO publishes a correction under the same filename. How would you reproduce yesterday's map?

A filename tells us where to look. A SHA-256 fingerprint lets us recognize the exact bytes we read. The [ingestion script](../scripts/ingest_table17.py) uses that fingerprint as a folder name under `data/bronze/nso_2021_table17/`. Each folder contains a byte-for-byte CSV copy and a small JSON record called a manifest. This preserved source layer is often called Bronze.

## Try it from the project root

```sh
python3 scripts/ingest_table17.py
python3 scripts/ingest_table17.py
cat data/bronze/nso_2021_table17/*/manifest.json
python3 -m unittest discover -s tests -p 'test_ingestion.py' -v
```

Predict how many folders two runs will create with the same input. Both runs print the same path. The second verifies the stored copy and leaves the original registration time alone. This property is called **idempotency**. Even a change to line endings produces a different fingerprint. The revision test simulates a changed count in a temporary directory.

## Read the dates

- `reference_year` describes when the census measured households.
- `acquired_at_utc` is null because the original download time is unknown. The URL identifies the project’s documented NSO portal.
- `registered_at_utc` records when this local snapshot was first saved.

Registration checks file structure. It cannot establish accuracy or authenticity. Run `python3 scripts/validate_baseline.py` to check the counts. Compare its raw CSV fingerprint with the manifest before attributing that result to a version.

The generated Bronze folders stay local and are ignored by Git. Keep a backup of any historical snapshots you need before moving machines. The committed raw CSV can recreate its snapshot, with a new registration time. The dashboard consumes verified Gold exports as described in lesson 6.
