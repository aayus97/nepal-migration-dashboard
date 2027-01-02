# Lesson 12 · Can another person reproduce the dashboard?

A working folder can hide missing dependencies, old output files and unpublished code. The useful test is whether another checkout can reach the same result from versioned inputs.

## 1. Understand the three local states

Your working tree contains your edits. The index is the set of changes selected for the next commit. HEAD is the current commit. From the repository root, try these read-only commands.

```sh
git status -sb
git diff --stat
git diff --cached --stat
git log --oneline --decorate -6
git diff --stat design-refresh...HEAD
```

Why can the first diff be empty after a large project change? It compares the working tree with the index. The last command compares branch history since the common ancestor. Untracked files appear in status and need explicit staging.

## 2. Decide what another checkout needs

The raw census files are inputs. A generated local DuckDB warehouse can be rebuilt. The dashboard snapshot is generated too, but a fresh deployment depends on it. This is why the snapshot belongs in version control alongside a test proving its provenance.

```sh
git ls-files data/dashboard_gold
git check-ignore -v data/gold/current research/results/index.html
make -n gold
```

The last command shows the recipe without running it. Make follows prerequisite targets, so gold runs baseline and silver first. The Makefile names both Python executables explicitly. This avoids a system dbt installation taking precedence.

## 3. Reproduce, then challenge the result

```sh
make test
make verify
git status -sb
```

The first command tests functions and the dashboard. The second also regenerates the release, checks four deployment files, deliberately breaks one temporary record, reproduces the research and reruns tests. The final status should show no new tracked edits. Run `.venv/bin/python -m unittest discover -s tests -p 'test_snapshot.py' -v` to see the snapshot mismatch test in isolation.

## 4. How continuous integration helps

[The workflow](../.github/workflows/verify.yml) runs the same commands on a clean runner for pull requests, selected pushes and manual runs. It has read-only repository permissions. It neither uploads census data nor deploys the dashboard. A successful local test and a successful hosted check are two distinct pieces of evidence.

## 5. Practice a small change

Pick one definition in the data dictionary and clarify it. Inspect the diff. Stage only that file with `git add -- data/README.md`, then inspect `git diff --cached`. You can unstage with `git restore --staged -- data/README.md` while keeping the edit. Commit only when the staged change describes a coherent improvement. See [the contribution guide](../CONTRIBUTING.md) for release steps.
