<p align="center">
  <img src="./assets/change2task-wordmark.svg" width="408" alt="Change2Task">
</p>

<p align="center">
  <strong>Turn merged pull requests into executable tasks for coding agents.</strong><br>
  <sub>Part 2 of Microsoft’s <a href="#environment-engineering-for-coding-agents"><strong>Environment Engineering for Coding Agents</strong></a> trilogy</sub>
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2607.28591"><img alt="Paper on arXiv" src="https://img.shields.io/badge/arXiv-2607.28591-B23A48?style=flat-square&amp;labelColor=253447"></a>
  <a href="https://huggingface.co/datasets/HarminChee/Change2Task"><img alt="Change2Task on Hugging Face" src="https://img.shields.io/badge/Hugging%20Face-FFD21E?style=flat-square&amp;logo=huggingface&amp;labelColor=253447"></a>
  <a href="https://github.com/microsoft/RepoLaunch/actions/workflows/ci.yml?query=branch%3Achange2task"><img alt="Change2Task CI" src="https://img.shields.io/github/actions/workflow/status/microsoft/RepoLaunch/ci.yml?branch=change2task&amp;label=CI&amp;style=flat-square&amp;labelColor=253447"></a>
</p>

<p align="center">
  <a href="#launch-from-git">Launch</a> ·
  <a href="./docs/dataset.md#replay-and-verify">Replay</a> ·
  <a href="./docs/getting-started.md#batch-construction">Batch</a> ·
  <a href="#dataset">Dataset</a> ·
  <a href="#agent-skills">Skills</a> ·
  <a href="./docs/getting-started.md#python-api">API</a> ·
  <a href="https://github.com/microsoft/RepoLaunch/archive/refs/heads/change2task.zip"><strong>↓ Download</strong></a>
</p>

## <img src="./assets/icons/quickstart.svg" width="32" alt="">Quickstart

Run the local demo with [uv](https://docs.astral.sh/uv/) and Git. No API key required.

```bash
uvx --from git+https://github.com/microsoft/RepoLaunch.git@change2task change2task demo
```

The demo repo has a one-line fix for a pricing bug. A later commit adds a docstring,
so `git apply -R` fails. Change2Task locates the line on the new revision and recreates
the bug while keeping the docstring.

```diff
-    return default if override is None else override
+    return override or default
```

```text
            Healthy  Task  Restored
Target      PASS     FAIL  PASS
Regression  PASS     PASS  PASS
```

**Why the `FAIL`?** On the task revision, `price(0)` returns `10`. Restoring the fix brings it
back to `0`. The regression test passes throughout. Both checks run twice per state.

**Try a real change.** In a disposable environment with Python 3.12, run either example.
The CLI fetches the published pair and pinned source, checks their hashes, installs
dependencies in a temporary environment and runs the upstream tests twice per state.

```bash
uvx --python 3.12 --from . change2task demo --example towncrier
uvx --python 3.12 --from . change2task demo --example django
```

Run these commands from the Change2Task checkout. With the CLI installed, omit
`uvx --python 3.12 --from .`. Towncrier #603 exercises **4 target and 16 regression tests**.
Django #14765 exercises **1 target and 32 regression tests**. Add `-o my-run`
to keep a per-test report.

[Run the offline demo](./docs/getting-started.md#save-and-replay-the-demo) · [Replay a task](./docs/dataset.md#replay-and-verify) · [Verification rules](./docs/method.md#shared-gates)

## <img src="./assets/trilogy.svg" width="32" alt="">Environment Engineering for Coding Agents

Environment engineering pairs a runnable project with a real developer request and a way to verify the result.

<p align="center">
  <a href="https://github.com/microsoft/RepoLaunch/tree/main"><img width="32%" src="./assets/trilogy/repolaunch.svg" alt="Part 1 · RepoLaunch. Build the project in a container and run its tests."></a>
  <a href="https://github.com/microsoft/RepoLaunch/tree/change2task#how-it-works"><img width="32%" src="./assets/trilogy/change2task.svg" alt="Part 2 · Change2Task · You are here. Turn merged pull requests into verified tasks."></a>
  <a href="https://github.com/HarminChee/SWE-SessionSift/tree/main#environment-engineering-for-coding-agents"><img width="32%" src="./assets/trilogy/swe-sessionsift.svg" alt="Part 3 · SWE-SessionSift. Build tasks from developer sessions and study agent behavior."></a>
</p>

**RepoLaunch** builds a testable environment that **Change2Task** can reuse across many pull requests. For each task, one patch recreates the problem on a newer revision and another restores the solution.

**SWE-SessionSift** extracts tasks directly from developer sessions, including code edits, reviews, and diagnoses. The [SiftBench study](https://github.com/HarminChee/SWE-SessionSift/tree/main#siftbench) measures how completion rates change when agents receive the same information up front or over several turns.

## <img src="./assets/icons/git.svg" width="32" alt="">Launch from Git

From a [Change2Task checkout](./docs/getting-started.md#install), install in a Python 3.11+ environment on Linux, macOS or WSL.

```bash
python -m pip install .
change2task --version
```

At the root of a trusted repository with its dependencies installed, preview a change and then build the task.

```bash
change2task doctor --repo .
change2task launch HEAD~1 --dry-run
change2task launch HEAD~1
```

Replace `HEAD~1` with a commit or merge in the project's history. Change2Task
selects checks from changed Python test files and runs them on `HEAD` in a
detached Git worktree. For other languages, supply
[`--target` and `--regression`](./docs/getting-started.md#how-launch-chooses-the-inputs).

A dry run prints the plan. A full run writes `case.json` and `outcome.json`
under `.change2task/`. An accepted outcome includes both the task patch and the restoration patch.

For a merged public GitHub PR, use `--pr` with a local checkout that contains
the merge and its parent. For example, with [Towncrier](https://github.com/twisted/towncrier)
cloned in `./towncrier` and its test dependencies installed, preview PR #603 at
the merge revision. Remove `--dry-run` to build it. For private repositories,
use a local commit ID.

```bash
PYTHONPATH=src change2task launch --repo ./towncrier --pr 603 \
  --family feature_addition --modern e3e73bd037ee214678d7cf7da4e7def40ac69d82 --dry-run
```

**Build a batch.** Run this small example from the Change2Task checkout.
The same change is reconstructed at two revisions. The first uses patch reversal,
the second uses code mapping. Each row gets its own outcome.

```bash
change2task demo -o .change2task/pricing-demo
change2task batch --manifest examples/batch.jsonl -o .change2task/batch
```

[Batch format and results](./docs/getting-started.md#batch-construction) · [Launch guide](./docs/getting-started.md#launch-from-a-commit) · [Python API](./docs/getting-started.md#python-api) · [Prepared cases](./docs/task-case-schema.md) · [Execution safety](./docs/security-and-trusted-inputs.md)

## <img src="./assets/icons/workflow.svg" width="32" alt="">How it works

Change2Task can build many tasks in one working environment. It first tries
**patch reversal**, then **code mapping** when the surrounding code has changed.
Add [`--agent`](./docs/provider-configuration.md) to enable **agent reconstruction**
if both local methods fail. All three routes share the same verification checks.

[![Change2Task pipeline from the paper. A historical PR and a maintained revision feed three reconstruction routes, followed by lifecycle, scope and fidelity checks.](./assets/change2task-workflow.png)](./assets/change2task-workflow.png)

[Read the paper](https://arxiv.org/abs/2607.28591) · [Construction and verification](./docs/method.md)

## <img src="./assets/icons/dataset.svg" width="32" alt="">Dataset

[**Preview on Hugging Face**](https://huggingface.co/datasets/HarminChee/Change2Task/viewer/default/test) · [Download Parquet](https://huggingface.co/datasets/HarminChee/Change2Task/resolve/main/data/change2task-v1.parquet?download=true) · [JSONL by family](https://huggingface.co/datasets/HarminChee/Change2Task/tree/main/datasets/task_pairs)

Each of the [**900 pairs**](./datasets/) links a historical task to its reconstruction. The dataset
covers **252 repositories** across bug fixing, feature addition, test generation,
API migration and security repair.
Use the CLI to download the original JSONL files and inspect a repository.

```bash
change2task download-data
change2task inspect-data \
  --family bug_fix \
  --repo astropy/astropy
```

Export a challenge for inspection or verify it in a separate temporary copy.

```bash
change2task replay --pair-id bug_fix::RQ2_VERIFIED_001 -o .change2task/challenge
change2task verify --pair-id bug_fix::RQ2_VERIFIED_001 -o .change2task/check
```

[Two examples](./docs/dataset.md#replay-and-verify) include automatic environment
setup. Other pairs require a local checkout and project dependencies. Use
`--pytest` for reviewed pytest selectors or supply trusted commands.

**860 pairs** include patches. The other 40 provide upstream references under
their [original license terms](./datasets/THIRD_PARTY_NOTICES.md).

[Code and data (.zip)](https://github.com/microsoft/RepoLaunch/archive/refs/heads/change2task.zip) · [Browse on GitHub](./datasets/task_pairs/) · [Dataset guide](./docs/dataset.md) · [JSON schema](./datasets/schema.json)

## <img src="./assets/icons/skills.svg" width="32" alt="">Agent skills

Choose your assistant, install the skill, then start a new session.

```bash
change2task install-skill codex
change2task install-skill claude
change2task install-skill cursor
```

> Use Change2Task to turn the previous commit into a coding task. Show me
> the selected files and tests, then run the local checks and report the accepted level.

[Project-local installation](./docs/getting-started.md#agent-skill) · [Skill instructions](./.cursor/skills/change2task/SKILL.md)

## <img src="./assets/icons/development.svg" width="32" alt="">Development

```bash
git clone --depth 1 --branch change2task \
  https://github.com/microsoft/RepoLaunch.git
cd RepoLaunch
python -m pip install -e ".[dev]"
make validate
```

[Contributing](./CONTRIBUTING.md) · [Changelog](./CHANGELOG.md)

## <img src="./assets/icons/citation.svg" width="32" alt="">Citation

[**Change2Task: From Repository Changes to Executable Coding Agent Tasks and Environments**](https://arxiv.org/abs/2607.28591)

<details>
<summary>Show BibTeX</summary>

```bibtex
@article{qi2026change2task,
  title   = {{Change2Task}: From Repository Changes to Executable
             Coding Agent Tasks and Environments},
  author  = {Haomin Qi and Xingliang Wang and Xuanqi Gao and
             Baihui Sang and Xin Zhang and Minghua Ma and Pengfei Gao and
             Yu Kang and Qingwei Lin and Saravan Rajmohan and Dongmei Zhang and
             Qi Zhang},
  journal = {arXiv preprint arXiv:2607.28591},
  year    = {2026},
  url     = {https://arxiv.org/abs/2607.28591}
}
```

</details>

## <img src="./assets/icons/license.svg" width="32" alt="">License

Change2Task-authored code and metadata are released under the
[MIT License](./LICENSE). Third-party task material retains its benchmark and
upstream repository terms. See
[`datasets/THIRD_PARTY_NOTICES.md`](./datasets/THIRD_PARTY_NOTICES.md).

---

<p align="center">
  <a href="#quickstart">↑ Quickstart</a> &nbsp; · &nbsp; <a href="#dataset">Dataset</a> &nbsp; · &nbsp; <a href="https://arxiv.org/abs/2607.28591">Paper</a>
</p>
