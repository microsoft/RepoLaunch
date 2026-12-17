# Build tasks with Change2Task

[← Change2Task](../README.md) · [Download existing tasks](dataset.md) · [Method](method.md)

## Install

Use Python 3.11 or newer and Git on Linux, macOS, or Windows Subsystem for
Linux (WSL). The construction ledger uses POSIX file locks. The branch
includes examples, scripts, and the public dataset.

```bash
git clone --depth 1 --branch change2task --single-branch \
  https://github.com/microsoft/RepoLaunch.git Change2Task
cd Change2Task
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
change2task --version
change2task doctor
change2task --help
```

For the CLI and Python API alone, install directly from the branch.

```bash
python -m pip install "git+https://github.com/microsoft/RepoLaunch.git@change2task"
```

Check for version 0.3.0 before using the commands below. An installed wheel
also works outside a checkout. The [real examples](dataset.md#replay-and-verify)
download only the required task family and upstream revision. `doctor --repo PATH`
checks Git and reports the checked-out revision and shallow history. Add `--agent`
to require the configured executable. It makes no model or authentication calls.

## Save and replay the demo

Run `change2task demo` for a temporary example. To keep the files, choose a
new directory. The following commands create a three-revision repository and
then replay the same case through the standard builder.

```bash
change2task demo --output .change2task/demo
change2task validate-case .change2task/demo/case.json
change2task build-case .change2task/demo/case.json \
  --repository-cache .change2task/demo/repo \
  --no-agent --output .change2task/replay.json
```

Open `.change2task/demo/case.json` to see the historical patch, commits,
and checks. Compare `.change2task/demo/outcome.json` with the replay.
Both should report `first_successful_level` as `L2`. The task patch restores
the faulty fallback expression while preserving the modern default argument.
The final attempt's `lifecycle` contains both runs of each check in each state.
The demo uses your current Python executable, so replay it in the same environment.

## Launch from a commit

For a reproducible first launch, use the demo repository created above.
These commands read its middle commit and use the final commit as the healthy base.

```bash
change2task launch HEAD~1 --repo .change2task/demo/repo --dry-run
change2task launch HEAD~1 --repo .change2task/demo/repo -o .change2task/verified
```

In your own checkout, run `change2task launch REV`. Use a local commit, branch,
tag or merged PR commit in place of `REV`. A merge uses its first parent as
the pre-change revision. The default source and modern base are both `HEAD`.
Use `--modern REF` for a different descendant. Both commits and the source's
parent must be present locally. For a shallow checkout, fetch the needed history
before launching. Uncommitted edits are excluded.

### Launch a merged PR

The `--pr` option reads merge metadata from the public GitHub API for the local
checkout's `origin`. It requires a merged PR, its merge or squash commit and
the first parent in local history. It uses the PR title unless you pass `--statement`.
A PR dry run makes this metadata request. A local commit works offline.

For example, with a trusted checkout of `twisted/towncrier` and the project
dependencies available, inspect the merge itself.

```bash
change2task launch --repo ./towncrier --pr 603 --family feature_addition \
  --modern e3e73bd037ee214678d7cf7da4e7def40ac69d82 --dry-run
```

Remove `--dry-run` to construct from history. For a src-layout checkout, set
`PYTHONPATH=src` in the test environment. This example uses the merge commit as
the healthy base. The [released pair](dataset.md#replay-and-verify) uses a later
revision and a separately selected regression suite. For a rebased PR with
multiple commits, prepare a case with the full change if the final commit
does not contain the complete diff.

### How launch chooses the inputs

- **Intent.** The commit subject becomes the initial task statement. For a
  generic merge title, supply `--statement` with the behavior the user needs.
  Review the wording before handing it to a solver.
- **Scope.** The diff excludes recognized tests and common document extensions.
  Use a repeated `--path` to include specific changed implementation files.
  For moves, deletions or separate source and modern mappings, use a
  [prepared case](#prepare-a-construction-input).
- **Checks.** In changed Python test files, launch compares named test bodies
  across the parent, the source and the modern base. A new or changed test
  preserved on the modern base is a target candidate. An unchanged test
  in the same set of files is a regression candidate. Every selected target must
  fail in the task state. Use explicit commands to narrow a broad selection.
- **Execution.** Top-level `unittest.TestCase` methods in root modules use
  the CLI interpreter. Other Python selectors use `python -m pytest` from
  the caller's environment. Provision project dependencies for the detached
  worktree. Run in a disposable sandbox without production secrets.

Use `--family` to select `bug_fix` (default), `feature_addition`,
`test_generation`, `api_migration` or `security_repair`.
Launch stops if either group of checks is missing. Supply the missing
commands explicitly. For example, in a project with these Go tests, use

```bash
change2task launch HEAD~1 --repo ./shop --path pricing.go \
  --target 'go test -count=1 -run ^TestZeroPrice$ .' \
  --regression 'go test -count=1 -run ^TestDefaultPrice$ .' \
  --statement 'Respect an explicit price of zero.'
```

Each flag can be repeated and replaces discovery for its group. Commands
are split into arguments and run without a shell. Use focused checks that
return status 1 only for the intended behavioral failure. Reserve other nonzero
codes for execution errors. An explicit
command declares the same check identity for the source and modern task.
Launch runs checks on the modern lifecycle, without rebuilding the historical
environment. Use `build-case` when separate historical check IDs are available.

### Results and model access

`--dry-run` prints the plan without creating a worktree, running checks or
calling a model. A regular launch creates a new directory under `.change2task/`
in the current directory. `--output DIR` selects a new destination. Read
`case.json` for the resolved inputs and `outcome.json` for the attempts,
accepted level, patches and validation results. Exit status 0 means a
successful command, 1 an input or execution error and 2 an exhausted
construction or CLI usage error. A plan does not produce an accepted task.

By default, `launch` uses L1 and L2. To allow up to four L3 attempts,
[configure the provider](provider-configuration.md) and add `--agent`.
The construction provider receives source evidence and selected modern code.
Keep the source, restoration and validation material separate from the
downstream solver. For prepared cases, `build-case` retains its original
default with L3 enabled unless `--no-agent` is set.

## Batch construction

Run from this checkout. The two rows in [batch.jsonl](../examples/batch.jsonl)
use the demo repository at two different points in its history. Use fresh
output names for each run.

```bash
change2task demo -o .change2task/pricing-demo
change2task batch --manifest examples/batch.jsonl --dry-run
change2task batch --manifest examples/batch.jsonl -o .change2task/batch
```

For your own batch, write one trusted JSON object per line. Relative `repo`
paths resolve from the manifest's parent. The default repo is that parent.
Use `revision` or `pr`. Omitting both selects `HEAD`. Optional fields are
`modern`, `family`, `paths`, `evaluation_paths`, `statement`, `targets` and
`regressions`. Each command is one string in an array. For example,

```json
{"repo":"../shop","revision":"HEAD~1","paths":["pricing.py"],"targets":["python -m pytest -q tests/test_price.py::test_zero"],"regressions":["python -m pytest -q tests/test_price.py::test_default"]}
```

Rows run sequentially in separate worktrees. A failed row leaves the rest of
the batch runnable. `results.jsonl` records each line number, outcome and reason.
`summary.json` gives counts. An accepted row links to its own `outcome.json`
through the `output` field. Invalid inputs produce `error`, candidates that
exhaust the gates produce `rejected`. Both give a nonzero exit after the batch.
Dry runs write no results. Review a manifest before executing it. Only the
operator can enable L3 with the batch-wide `--agent` flag.

## Prepare a construction input

Start with [`examples/task_case.synthetic.json`](../examples/task_case.synthetic.json)
and the [`TaskCase` contract](task-case-schema.md). Replace its placeholder
repository, commits, historical patch, modern behavior hosts, allowed paths,
target checks, and regression checks with evidence for your task.

```bash
cp examples/task_case.synthetic.json my-case.json
```

After editing `my-case.json`, validate its structure without executing commands:

```bash
change2task validate-case my-case.json
```

The synthetic example demonstrates the input format. Its placeholder revisions
must be replaced before construction. A public corpus JSONL row describes an
existing task pair and uses a different schema from this construction input.

Generate the complete construction schema with:

```bash
change2task case-schema --output schemas/task-case.schema.json
```

## Construct and verify

Prepare a trusted checkout containing the exact `modern_commit` declared in
your input. Run construction in a disposable environment:

```bash
change2task build-case my-case.json \
  --repository-cache /path/to/repository \
  --output .change2task/outcome.json
```

The builder creates a detached case-specific worktree and removes it after the
run unless `--keep-worktree` is requested. It tries Patch Reversal, Code Mapping,
then Agent Reconstruction. Configure an L3 backend using the
[provider guide](provider-configuration.md). Use `--no-agent` to stop after
the first two levels. Repository checks still run in this mode.

Accepted candidates pass qualification, scope, fidelity, and repeated lifecycle
checks. Target checks must pass, fail, and pass across the healthy, task, and
restored states. Regression checks must pass throughout. See the
[method](method.md) for the acceptance contract and the
[security guide](security-and-trusted-inputs.md) for execution isolation.

## Python API

With the saved demo above, replay the same construction in Python.
To start directly from a Git commit, replace the `TaskCase.model_validate_json`
line with `case = case_from_commit(demo / "repo", "HEAD~1")` after importing
`case_from_commit` from `change2task.workflow.history`.

```python
import asyncio
from pathlib import Path

from change2task.workflow.construction import CaseBuilder
from change2task.workflow.ledger import ConstructionLedger
from change2task.workflow.models import TaskCase

demo = Path(".change2task/demo")
case = TaskCase.model_validate_json((demo / "case.json").read_bytes())
builder = CaseBuilder(
    repository_cache=demo / "repo",
    worktrees_root=Path(".change2task/python/worktrees"),
    ledger=ConstructionLedger(Path(".change2task/python/ledger")),
    max_l3_attempts=0,
)
outcome = asyncio.run(builder.build(case))
print(outcome.accepted, outcome.first_successful_level)  # True L2
```

Implement `ConstructionAgentBackend.run(...)` and pass the backend to
`CaseBuilder` with a positive `max_l3_attempts` budget (up to four) to use
another L3 agent. The backend edits the isolated worktree
or returns an applicable unified diff.

## Agent Skill

Choose one client to install the bundled instructions for your account.

```bash
change2task install-skill codex
change2task install-skill claude
change2task install-skill cursor
```

For a project-local installation, run `change2task install-skill codex --project .`
or select another client. The installer writes `SKILL.md` and `reference.md`
under `.agents/skills/change2task` for Codex, `.claude/skills/change2task` for
Claude Code or `.cursor/skills/change2task` for Cursor. It works offline and
preserves edited files unless `--force` is explicit. Make sure `change2task`
is on the assistant's PATH. Start a new session to pick up the instructions.

To use an assistant without launching a job, ask it to preview a change.

> Use Change2Task to preview HEAD~1 in this repository. Show the source and
> modern revisions, permitted files, target checks and regression checks.
> Stop before executing tests or calling a provider.

A checkout also includes [AGENTS.md](../AGENTS.md) and the
[skill source](../.cursor/skills/change2task/SKILL.md).
The [shell bootstrap](../scripts/install.sh) remains available to install
the CLI and Cursor instructions together from an extracted checkout.

```bash
bash scripts/install.sh --source-root .
```
