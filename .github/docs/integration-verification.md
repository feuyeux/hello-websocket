# Integration Verification

**Date:** 2026-12-24

This report records how the auto-rebase and dependency automation workflows were
verified in `hello-websocket`.

## Scope

The checks cover the workflow chain:

```text
Dependabot PR -> auto-rebase -> pull_request synchronize -> CI -> auto-merge
```

They verify workflow wiring, security validation, configuration loading, error
handling, and script syntax. They do not exercise live GitHub API calls; those
require a pull request in the hosted repository.

## Local Results

| Script | Result |
|---|---|
| `.github/scripts/test-smart-skip.sh` | 28 passed, 0 failed |
| `.github/scripts/test-security-validation.sh` | 24 passed, 0 failed |
| `.github/scripts/test-error-handling.sh` | 15 passed, 0 failed |
| `.github/scripts/test-workflow-integration.sh` | All integration tests passed |
| `ruby scripts/validate-dependency-automation.rb` | 13 update targets, 12 Dockerfiles |
| `ruby scripts/validate-version-pins.rb` | Dockerfiles, CI workflows, Kotlin wrapper, and AGENTS.md aligned |

Commands:

```bash
ruby scripts/validate-dependency-automation.rb
bash .github/scripts/test-smart-skip.sh
bash .github/scripts/test-security-validation.sh
bash .github/scripts/test-error-handling.sh
bash .github/scripts/test-workflow-integration.sh
```

The same four script suites run in the `Workflow Automation Tests` job of
`.github/workflows/code-quality.yml`.

## Integration Points

### Auto-Rebase -> CI

- `auto-rebase.yml` rebases with `git rebase` and pushes with
  `--force-with-lease`.
- The force push emits `pull_request: synchronize`.
- `build-test.yml` explicitly subscribes to `opened`, `synchronize`, and
  `reopened`; the reusable language workflows run through it.
- `ws-integration-tests.yml` and `code-quality.yml` also listen to pull requests.

### CI -> Auto-Merge

- `auto-merge.yml` runs on `pull_request_target` with `contents: write` and
  `pull-requests: write`.
- Minor and patch Dependabot updates enable `gh pr merge --auto --squash`.
- Major updates are left open with an explanatory comment.
- Required checks from branch protection gate the actual merge.

### Failure Behavior

| Condition | Result |
|---|---|
| Rebase conflict | `rebase-pr.sh` aborts, cleans up, comments, and adds `rebase-conflict` |
| Network failure | Retried with exponential backoff; then reported as a failure comment |
| Permission problem | `security-validation.sh` fails closed in the workflow |
| Unsupported commenter | `/rebase` is rejected unless the commenter has write access |
| PR not eligible | Filtered by label, author, age, CI status, or conflict label |

## Workflow Files Involved

- `.github/workflows/auto-rebase.yml`
- `.github/workflows/auto-merge.yml`
- `.github/workflows/build-test.yml`
- `.github/workflows/ws-*.yml`
- `.github/workflows/code-quality.yml`
- `.github/workflows/ws-integration-tests.yml`
- `.github/workflows/dependency-review.yml`
- `.github/workflows/dependency-health.yml`

## Remaining Hosted Checks

The local suites cannot prove live rebasing, comment permissions, or required
check names. After merging, verify those on a real Dependabot PR with:

1. `/rebase` comment from a maintainer.
2. A push to `main` after opening a dependency PR.
3. A minor update that should auto-merge once required checks succeed.
4. A major update that must remain open for review.
