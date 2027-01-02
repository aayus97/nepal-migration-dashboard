# Rebuild and verify Nepal’s district dashboard from the 2021 census

Proposed base **main**. The redesign already landed in [PR #1](https://github.com/aayus97/nepal-migration-dashboard/pull/1). This change adds a reproducible data pipeline, dashboard snapshot, district research and automated verification.

## What reviewers should check

1. Follow household Table 17 through DuckDB and dbt. The national rate uses 1,555,961 households reporting an absentee abroad out of 6,660,841 households.
2. Verify the 77 district joins, age-five-and-older literacy denominator and province rollups.
3. Check that Streamlit starts from the bundled release before a warehouse exists. Review the Gold comparison and rejection test before approving data changes.
4. Read the spatial results as district-level associations. Geographic validation measures prediction in held-out areas and cannot establish individual causes.

## Local evidence

On macOS, 35 Python tests passed before and after the rebuild. Five dbt models and 19 data tests passed. The four bundled files matched release `d127ab2f50e4`. An extra household triggered rejection and the previous release survived. All four research scripts completed and tracked files stayed unchanged.

## Outstanding review

- Review the source registry and verified download step. The four individual raw files are excluded from the branch history.
- Check the Ubuntu workflow on the latest proposed merge. Recheck the results above if the proposed code changes.
- Confirm the deployed branch and preview Streamlit before merging. Keep the previous deployed revision available for rollback.
