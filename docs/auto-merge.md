# Auto-merge and malice gate

**Not installed.** The two workflows below are proposals in `docs/ci/proposed/`.
Until they are copied to `.github/workflows/` (see
[Install note](#install-note-workflow-scope)), no PR is scanned by the malice gate
and none merges itself.

Once installed, they are meant to let mechanical PRs squash-merge themselves when
CI and the malice gate are green. This is intentionally narrow. As written,
`auto-merge.yml` has gaps: on a pull request event the job counts its own running
check as pending and skips; GitHub does not start a workflow for a check suite
that GitHub Actions created; and `gh` reports a bot author as `app/<name>`, which
the `ALLOW` regex does not match.

## Allowlist

Only these authors may enable auto-merge:

- `MrMooreUK`
- `dependabot[bot]`
- `github-actions[bot]`

To add another known bot, update:

1. `ALLOWLIST` in `scripts/automerge_eligibility.py`
2. The `ALLOW` regex in `docs/ci/proposed/auto-merge.yml` (and in
   `.github/workflows/auto-merge.yml` once installed)

External contributors never auto-merge.

## Malice gate (fail closed)

Once installed, every PR to `main`, `master` or `dev` runs:

- **Secret scan** (Gitleaks)
- **Bandit** on changed Python files
- **Semgrep** (`p/python` + `p/security-audit`) against the PR baseline
- **Automerge eligibility** — allowlist + diff scan for new egress / subprocess / `eval` / dynamic import, plus a BLE path gate

Any finding blocks a green malice gate.

## What forces manual Dev review

- Author not on the allowlist
- New lines matching dangerous patterns (network egress, subprocess/shell, `eval`/`exec`, dynamic import)
- Substantive changes under `custom_components/fluvalble/core/{discovery,protocol,client}.py` (packet / UUID / FACEBD routing) — still need **Dev + Bob**, not just CI green

In those three files the only added lines that pass are blank lines, comments,
`typing` and `__future__` imports, and a bare `pass`. An annotation or a null
check needs manual review. Removed lines are not checked.

## Workflows

Both are in `docs/ci/proposed/` until installed:

- `malice-gate.yml`: scanners + eligibility
- `auto-merge.yml`: enables `gh pr merge --auto --squash` when checks are green

## Install note (workflow scope)

GitHub refuses API writes under `.github/workflows/` without the `workflow` OAuth scope.
Until that scope is available on the automation token:

```bash
# one-time: re-auth gh with workflow scope
gh auth refresh -h github.com -s repo,workflow

# install the staged workflows onto this branch or main
cp docs/ci/proposed/malice-gate.yml .github/workflows/malice-gate.yml
cp docs/ci/proposed/auto-merge.yml .github/workflows/auto-merge.yml
git add .github/workflows/malice-gate.yml .github/workflows/auto-merge.yml
git commit -m "ci: install malice gate and allowlisted auto-merge"
```

Then mark the Malice gate checks as required on `main` / `dev` branch protection.
