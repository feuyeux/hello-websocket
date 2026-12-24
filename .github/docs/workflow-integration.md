# Workflow Integration

This document describes how the automation workflows in `hello-websocket`
connect to each other: Dependabot creates an update, auto-rebase keeps it
current, CI validates it, and auto-merge merges safe updates.

## Workflow Chain

```text
1. Dependabot opens a PR (weekly, grouped minor/patch, target main)
   └─> label: dependencies
   └─> author: dependabot[bot]

2. A push to main, a /rebase comment, the daily schedule, or a manual
   workflow_dispatch triggers .github/workflows/auto-rebase.yml
   └─> filters PRs by label, author, age, CI state and conflict state
   └─> rebases eligible PR branches onto the base branch
   └─> force-pushes with --force-with-lease
   └─> posts start/success/failure comments

3. The force-push emits pull_request: synchronize
   └─> build-test.yml (all 12 languages through ws-*.yml reusable workflows)
   └─> code-quality.yml (linters and auto-rebase script tests)
   └─> ws-integration-tests.yml (Docker smoke + 12 x 12 interop matrix)
   └─> docker-dependency-validation.yml (24 server/client image builds)
   └─> dependency-review.yml (high/critical vulnerability gate)

4. auto-merge.yml reacts to the Dependabot pull_request_target event
   └─> inspects the update type with dependabot/fetch-metadata
   └─> minor/patch: gh pr merge --auto --squash, waiting on branch protection
   └─> major: leaves the PR open and comments that review is required

5. GitHub merges the PR once every required check passes.
```

## CI Topology

| Workflow | Trigger | Purpose |
|---|---|---|
| `build-test.yml` | push/PR to `main`, daily schedule, dispatch | Calls the 10 reusable `ws-*.yml` workflows and enforces a summary job |
| `ws-<language>.yml` | `workflow_call`, matching push/PR paths, dispatch | Builds and tests one implementation (Node.js/TypeScript and Java/Kotlin share a workflow) |
| `code-quality.yml` | push/PR to `main`, dispatch | Runs language linters plus the auto-rebase script tests |
| `version-check.yml` | Dockerfile/workflow/AGENTS changes, daily schedule, dispatch | Verifies runtime pins agree across Dockerfiles, CI workflows, the Kotlin wrapper, and AGENTS.md |
| `ws-integration-tests.yml` | language/docker/test path changes | Builds all 24 images, runs the same-server smoke test and the 12 x 12 interop matrix |
| `docker-build-push.yml` | tag/branch push on Docker or language paths, dispatch, `workflow_call` | Reusable all-image build; pushes only for version tags or when `push_images` is true |
| `docker-dependency-validation.yml` | lock/manifest/Dockerfile path changes | Builds server and client images without pushing |
| `docker-scheduled-build.yml` | weekly schedule, dispatch | Calls `docker-build-push.yml` with `push_images: true` |
| `dependency-review.yml` | pull requests | Fails dependency changes that introduce high/critical vulnerabilities |
| `dependency-health.yml` | weekly schedule, dispatch | OSV scan plus dependency automation coverage validation |
| `auto-rebase.yml` | push to main, `/rebase` comment, daily schedule, dispatch | Rebase eligible dependency PRs |
| `auto-merge.yml` | Dependabot `pull_request_target` events | Enable auto-merge for minor/patch updates |

## Auto-Rebase and Auto-Merge

Auto-rebase is configured by `.github/auto-rebase-config.yml`. The defaults in
this repository:

- Eligible labels: `dependencies`
- Eligible authors: `dependabot[bot]`, `github-actions[bot]`
- Excluded labels: `no-rebase`, `wip`, `do-not-merge`, `hold`
- Minimum interval: 1 hour per PR
- Retries: 3 with exponential backoff from 60 seconds
- Push safety: `--force-with-lease`
- Conflict handling: comment and add the `rebase-conflict` label

Auto-merge uses `pull_request_target` because Dependabot PRs do not receive a
write-scoped `GITHUB_TOKEN` from a plain `pull_request` event. The workflow
never checks out or executes pull-request code; it only reads Dependabot
metadata and calls `gh pr merge --auto`. Required branch-protection checks
remain the merge gate.

Manual controls:

- Comment `/rebase` on an eligible PR to request a single rebase.
- Add `no-rebase` or `hold` to opt a PR out.
- Run `auto-rebase.yml` with `pr_number` via `workflow_dispatch` to rebase one PR.

## Required Repository Settings

These settings live outside version control and must be present for the chain
to finish automatically:

1. Enable Dependency graph, Dependabot alerts, Dependabot security updates, and
   Code scanning (for OSV SARIF uploads).
2. Enable "Allow auto-merge" under Settings > General > Pull Requests.
3. Allow workflows to write with `GITHUB_TOKEN` (or supply a minimal GitHub App
   token if the organization forbids token-based merges).
4. Protect `main` and require the `Build & Test`, `Code Quality Checks`,
   `Dependency Review`, and integration checks.
5. Require branches to be up to date before merging if auto-merge should wait
   for the rebased head to pass CI.

## Validation

Run the local checks before changing automation:

```bash
ruby scripts/validate-dependency-automation.rb
bash .github/scripts/test-smart-skip.sh
bash .github/scripts/test-security-validation.sh
bash .github/scripts/test-error-handling.sh
bash .github/scripts/test-workflow-integration.sh
```

The four script test suites are also executed by the `Workflow Automation Tests`
job in `.github/workflows/code-quality.yml`.
