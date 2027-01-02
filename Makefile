# Run from the repository root on macOS or Linux. No shell activation needed.
APP_PYTHON ?= python3.14
DBT_PYTHON ?= python3.12
PY := .venv/bin/python
DBT := .venv-dbt/bin/python
export DBT_SEND_ANONYMOUS_USAGE_STATS := false
export STREAMLIT_BROWSER_GATHER_USAGE_STATS := false
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1

BASE ?= origin/main

.PHONY: sources review check-tracked help setup app baseline silver gold snapshot check-snapshot test research verify
help:
	@echo "review  inspect committed changes against origin/main without publishing"
	@echo "setup  install both environments and verify census sources"
	@echo "app    launch Streamlit using the latest verified release or the bundled CSVs"
	@echo "verify rebuild, compare snapshot, run tests and reproduce all research"
	@echo "snapshot  replace the four bundled dashboard files after a successful rebuild"

setup:
	test -x $(PY) || $(APP_PYTHON) -m venv .venv
	test -x $(DBT) || $(DBT_PYTHON) -m venv .venv-dbt
	$(PY) -m pip install -r requirements-pipeline.txt -c constraints-app.txt
	$(DBT) -m pip install -r requirements-dbt.txt -c constraints-dbt.txt
	$(PY) -m pip check
	$(DBT) -m pip check
	$(MAKE) sources

sources:
	$(PY) scripts/fetch_individual.py

app:
	$(PY) -m streamlit run app.py

baseline:
	$(PY) scripts/validate_baseline.py

silver: baseline
	$(PY) scripts/build_silver.py

gold: silver
	$(DBT) scripts/build_gold.py

snapshot: gold
	$(PY) dashboard_gold.py

check-snapshot: gold
	$(PY) -m scripts.check_snapshot

test:
	$(PY) -m unittest discover -s tests -v

research:
	$(PY) -m research.districts
	$(PY) -m research.spatial
	$(PY) -m research.econometrics
	$(PY) -m research.cross_validation

verify: check-snapshot
	$(DBT) scripts/check_gold.py
	$(MAKE) research
	$(MAKE) test

# The three-dot diff shows changes introduced since the common ancestor.
review:
	git status --short --branch
	git log --oneline "$(BASE)..HEAD"
	git diff --shortstat "$(BASE)...HEAD"
	git diff --check "$(BASE)...HEAD"
	git merge-tree --write-tree "$(BASE)" HEAD

check-tracked:
	git diff --exit-code HEAD --
