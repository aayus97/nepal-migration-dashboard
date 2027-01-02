# Lesson 13 · From a local commit to a reviewed change

## 1. Follow the history

A commit records a project snapshot and its parent history. A branch is a movable name for a commit. HEAD identifies your current checkout. Your local main and your last fetched view of GitHub's main (origin/main) can point to different commits.

From the repository root, run these commands one at a time.

```sh
git status -sb
git fetch --no-tags origin main
git log --graph --decorate --oneline --all -10
git rev-list --left-right --count origin/main...HEAD
```

The left count belongs only to the base. The right count belongs only to your branch. In [PR #1](https://github.com/aayus97/nepal-migration-dashboard/pull/1), the redesign was merged into main. Its merge commit makes the left count positive even when the source files match. Try `git diff --stat design-refresh origin/main` to test that observation.

## 2. Inspect the proposed change

A pull request (PR) asks maintainers to review how a head branch would change a base branch. The base is the destination. GitHub keeps the discussion and test results alongside the proposed edits.

```sh
make review
git diff origin/main...HEAD -- .github/workflows/verify.yml
git diff --name-status origin/main...HEAD -- data
```

The review target uses your latest fetched base. The two-dot log lists commits reachable only from HEAD relative to the base. The three-dot diff compares the common ancestor with HEAD. Uncommitted edits appear in status and stay out of that comparison. The whitespace check can fail even when the code runs.

The final command inside the target, `git merge-tree --write-tree`, requires Git 2.38 or later. It computes the proposed merge without moving either branch or editing the working tree. A successful run prints the resulting tree ID. Conflicts stop the target. A clean merge only answers whether Git can combine the files.

## 3. Rehearse continuous integration

In a fresh checkout run `make setup` first. In an existing prepared environment run the following.

```sh
make test
make verify
make check-tracked
```

Read the [workflow](../.github/workflows/verify.yml) from top to bottom. An event starts a run. A job gets an Ubuntu runner. Each step runs in order and a nonzero exit code normally stops the job. The first test checks the bundle before any warehouse exists on a fresh runner. Verification rebuilds the warehouse and research. The final diff detects tracked file changes, including staged ones. Use `git status -sb` separately for untracked files.

**Exercise** Predict the result of running `make check-tracked` after editing a tracked README before committing it. Try this in a disposable checkout. Inspect `git diff -- README.md` and undo only your practice edit. A failing check is useful when it identifies the exact change.

## 4. Review before publishing

A push transfers reachable history. Inspect `git log --oneline origin/main..HEAD -- data/raw` before publishing. Removing a file in a later commit or adding it to .gitignore leaves older copies in history. This branch starts from main and uses verified retrieval for the four individual census files. Keep raw downloads local. Check that the path history above is empty for this change.

After deciding what can be shared and confirming write access, publish only the intended branch. In GitHub choose **Pull requests → New pull request**, set the base to **main**, select the published head, and inspect **Files changed**. Use the [review draft](release-review.md) and choose **Create draft pull request**. A draft on a public repository is public.

## 5. Read the checks and iterate

Open **Checks → Rebuild and verify Nepal data**. Find the first failing step and reproduce its command locally. The temporary invalid household should produce a deliberate rejection followed by a PASS. Any unexpected failure needs investigation. Commit a focused fix and update the same head branch. New commits refresh the PR and supersede older PR runs.

A PR run normally tests GitHub's proposed merge. A main push checks the integrated version. Neither step deploys the dashboard. Verify the deployment branch separately before merging. A green check cannot establish that the literacy denominator is correct conceptually. Ask a reviewer to verify that it covers people aged five and older and that absence rates use households.

See [GitHub's pull request events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request).
