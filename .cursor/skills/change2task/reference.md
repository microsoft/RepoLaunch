# Change2Task commands

## Run from a checkout

Use Python 3.11+ and Git on Linux, macOS or WSL. With an activated virtual
environment, install the checkout with `python -m pip install -e .`. An
installed command can also be invoked as `python -m change2task`.

To try the tool without a persistent installation, run
`uvx --from git+https://github.com/microsoft/RepoLaunch.git@change2task change2task demo`.

## Git history

The source must be a local commit with a parent. For a merge, the diff is
relative to its first parent. The default modern revision is HEAD. Use
`--modern REF` to select a specific descendant. The default family is
`bug_fix`. Alternatives are `feature_addition`, `test_generation`,
`api_migration` and `security_repair`.

Inspect the candidate first. The commands below illustrate a project that
already has these tests. Substitute actual test IDs from the checkout.

```bash
change2task launch REV --repo ROOT --dry-run \
  --path src/pricing.py --statement 'Honor explicit zero prices.' \
  --target 'python -B -m pytest -q tests/test_price.py::test_zero' \
  --regression 'python -B -m pytest -q tests/test_price.py::test_fallback'
```

A launch uses L1 Patch Reversal then L2 Code Mapping. Add `--agent` to allow
bounded L3 Agent Reconstruction. For an existing case with explicit host
mappings or custom qualification checks, use

```bash
change2task validate-case CASE.json
change2task build-case CASE.json --repository-cache ROOT --no-agent \
  --output .change2task/outcome.json
```

For the input contract, run `change2task case-schema`. Review command arrays,
working directories and environment settings before executing a case.

For a public merged PR use `launch --pr NUMBER --repo ROOT --dry-run`.
Resolve private changes by local SHA. `doctor --repo ROOT` checks Git history.
Test Generation accepts `--evaluation-path` for a new solver test file.

## Batch

```bash
change2task batch --manifest tasks.jsonl --dry-run
change2task batch --manifest tasks.jsonl -o .change2task/batch
```

Relative checkout paths resolve from the manifest. Inspect `summary.json`
and each result line. An invalid item does not stop subsequent tasks.

## Released tasks

```bash
change2task download-data ./change2task-data
change2task inspect-data ./change2task-data --family bug_fix --embedded-only --limit 3
```

Use `change2task demo --example towncrier` or `--example django` for a pinned
upstream example. These commands download dependencies and execute tests.
Use `replay --pair-id ID --repo ROOT -o NEW_DIR` to export a snapshot or
`verify --pair-id ID --repo ROOT --pytest` to run reviewed pytest IDs. Other
runners require trusted target and regression commands.

Use `pair_id` as the key. Reference-only pairs retain provenance and hashes
under their upstream license terms. For embedded pairs respect both apply
directions. The corpus excludes agent outcomes. See the
[dataset guide](https://github.com/microsoft/RepoLaunch/blob/change2task/docs/dataset.md)
for verification and redistribution details.
