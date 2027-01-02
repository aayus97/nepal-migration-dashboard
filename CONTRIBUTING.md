# Contributing to Beyond Borders

## Before editing

1. From the project root, inspect `git status -sb` and `git branch -vv`. Preserve unrelated edits. Start a topic branch from the agreed base.
2. Run `make setup` in a new checkout. It verifies the individual census files and creates .venv with Python 3.14 and .venv-dbt with 3.12. Use `make setup APP_PYTHON=/path/to/python3.14 DBT_PYTHON=/path/to/python3.12` for nonstandard paths.
3. Run `make test` before a first build to exercise the bundled snapshot. Use `make verify` for the full workflow. Optional interactive notebooks need JupyterLab with a kernel containing the research dependencies.

## Change one thing at a time

- Add a failing example for the problem. Use temporary directories for destructive fixtures. Never edit a real source just to prove a test works.
- For a new table, document the unit, denominator, geography and reference period in [the dictionary](data/README.md). Review source permissions, preserve original bytes and update the source registry deliberately.
- For dbt changes, use the local profiles file in dbt/. Run `make gold` before reviewing outputs. A snapshot mismatch should prompt a review. Use `make snapshot` only for an intended data release, then run `make verify` again.
- For dependencies, edit the relevant requirements file, regenerate its constraints in a clean environment and rerun installation and checks. Constraints record tested versions, not wheel hashes. Streamlit deployment uses requirements.txt alone.

## Review before publication

Use `git diff`, `git add -- path/to/file`, `git diff --cached --stat` and `git diff --cached --check` before committing. Check untracked files with `git status -uall`. Never stage credentials or a local database. A local commit records a recoverable version on your branch. Pushing, opening a pull request and merging are separate actions. Confirm the target branch, source redistribution terms and the deployed app branch before publishing.

## Common failures

| Symptom | First check |
| --- | --- |
| No Makefile or missing .venv/bin/python | Run pwd and return to the repository root. Run make setup if needed. |
| dbt cannot find its project | Use make gold. For manual preview run (cd dbt && ../.venv-dbt/bin/dbt build --profiles-dir .). |
| Gold mismatch | Compare data/gold/current/manifest.json with data/dashboard_gold/manifest.json and review the CSV diffs. |
| Source fingerprint changed | Check line endings, the download and the registry. Avoid accepting a new hash automatically. |
| Research notebook cannot find an export | Run make research from the root and restart the kernel. |
| Intentional test failure during verification | Look for the final negative-test PASS and make’s exit status. Unexpected dbt failures must stop the build. |

See [Lesson 13](docs/13-github.md) for branch comparisons, local review and reading the CI result. Run `git fetch --no-tags origin main` before `make review`.
