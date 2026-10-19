# Contributing

## Branch ownership

- `main`: shared integration branch; no direct feature development or feature pushes.
- `hadi/ai-evaluation`: Hadi Hleihel; AI system and evaluation work.
- `hamzzah/data-mcp`: Hamzzah Kattan; data, geometry and MCP work.

Both personal branches start at the same initial scaffold commit. Benchmark
annotation, evaluation and reporting are shared responsibilities.

## Before working

Start with `git status --short --branch`. Resolve existing work safely before
switching branches; do not discard another person's changes.

```sh
git fetch origin
git switch <your-branch>
git pull --ff-only
```

To incorporate reviewed changes from `main`, merge `origin/main` into your branch
after fetching. Resolve conflicts and verify the result. If a fast-forward pull
fails, inspect the divergence and coordinate; do not reset, rebase or force-push.

## Verify every change

1. **Before staging:** inspect `git status --short` and `git diff`, including new
   files and ignore rules. Check scope, formatting, accuracy, attribution and any
   relevant tests. Never commit secrets, credentials, downloaded model weights or
   raw copyrighted datasets. Use explicit file paths with `git add`.
2. **Before committing:** inspect `git diff --cached --name-status` and the entire
   `git diff --cached`. Run `git diff --cached --check` and any relevant checks;
   fix failures before creating a meaningful commit. Review untracked files too.
3. **Before pushing:** fetch again, confirm the branch, remote and upstream with
   `git branch -vv` and `git remote -v`, and inspect outgoing commits with
   `git log --oneline @{upstream}..HEAD` and `git diff @{upstream}..HEAD`.
   In PowerShell, quote `'@{upstream}..HEAD'`. For a new branch, compare with
   `origin/main` and use `git push -u origin <your-branch>` only after review.
   Push your own branch normally, then verify its hash on GitHub.

No force-pushing, branch deletion, rebasing published commits or other history
rewriting is permitted. Do not bypass verification, including as an administrator.

## Pull requests and integration

Open a pull request from your personal branch into `main`. Explain the change,
checks and limitations. The other team member must review and approve it before
merging; authors must not approve or merge their own unreviewed work. Address
feedback, rerun affected checks and obtain fresh approval after changes. Resolve
review conversations before merging. Never merge failing or unverified changes.

GitHub protection should require one approving review, dismiss stale approvals,
require resolved conversations, apply to administrators and block force pushes
and deletion. Do not require CI checks until real checks exist. When the GitHub
plan or permissions do not support enforcement, all these rules remain mandatory
team workflow restrictions; documentation alone does not enforce them on GitHub.

The one-time Step 0 scaffold bootstrap is the initial direct commit to `main`.
Feature work begins only after the Step 0 setup has been reviewed.
