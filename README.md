<h1 align="center">Change2Task</h1>

<p align="center">
  <strong>From Repository Changes to Executable Coding Agent Tasks and Environments</strong>
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2607.28591"><img alt="arXiv 2607.28591" src="https://img.shields.io/badge/arXiv-2607.28591-b31b1b?logo=arxiv"></a>
  <a href="#dataset"><img alt="900 public task pairs" src="https://img.shields.io/badge/Dataset-900_pairs-0969da"></a>
  <a href="https://github.com/microsoft/RepoLaunch/actions/workflows/ci.yml?query=branch%3Achange2task"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/microsoft/RepoLaunch/ci.yml?branch=change2task&amp;label=CI"></a>
  <a href="./LICENSE"><img alt="Code license MIT" src="https://img.shields.io/badge/Code-MIT-238636"></a>
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#launch-from-git">Launch from Git</a> ·
  <a href="#dataset">Dataset</a> ·
  <a href="#agent-skills">Agent skills</a> ·
  <a href="./docs/getting-started.md#python-api">Python API</a> ·
  <a href="#citation">Citation</a>
</p>

**Change2Task turns merged pull requests into executable tasks for coding agents.**
It recreates a past maintenance problem on a working revision of the same repository,
so many tasks can share one environment. Each accepted task includes a patch to
recreate the problem and a second patch to restore the original behavior.

<p align="center">
  <a href="./docs/method.md"><img src="./assets/change2task-workflow.png" alt="Change2Task workflow from the paper. A historical pull request and a healthy revision feed three reconstruction levels, followed by lifecycle, scope and fidelity checks." width="100%"></a>
</p>

## Quickstart

Try the entire construction and verification loop on a small local Git history.
With [uv](https://docs.astral.sh/uv/), run one command.

```bash
uvx --from git+https://github.com/microsoft/RepoLaunch.git@change2task change2task demo
```

The demo needs no model credentials. It maps a historical fix to a later revision
and runs each check twice in each state. Only the reconstructed task should fail
the target check. Regression checks must pass throughout.

For regular use, install in a Python 3.11+ environment on Linux, macOS or WSL.

```bash
python -m pip install "git+https://github.com/microsoft/RepoLaunch.git@change2task"
```

## Launch from Git

In a trusted project with its dependencies installed, run the following from
the repository root. Replace `HEAD~1` with the commit or merged change to replay.

```bash
change2task launch HEAD~1
```

Change2Task extracts the implementation diff, finds candidate checks in changed
Python test files, and verifies the task in a detached worktree at `HEAD`.
Use `--dry-run` to inspect the plan. You can supply your own checks for any
language with `--target` and `--regression`.

Launch tries **Patch Reversal** and **Code Mapping** locally. Add `--agent` to
allow [Agent Reconstruction](./docs/provider-configuration.md) if both fail.
Each run writes `case.json` and `outcome.json` under `.change2task/`.

[Launch options and examples](./docs/getting-started.md#launch-from-a-commit) ·
[Prepared cases](./docs/task-case-schema.md) ·
[How verification works](./docs/method.md) ·
[Execution safety](./docs/security-and-trusted-inputs.md)

## Dataset

**[Download code and data (.zip)](https://github.com/microsoft/RepoLaunch/archive/refs/heads/change2task.zip)** ·
[Browse the five task families](./data/v1/task_pairs/) ·
[Dataset guide](./docs/dataset.md)

The public dataset pairs **900 historical tasks** with their modern counterparts
across **252 repositories**. It covers bug fixing, feature addition, test
generation, API migration and security repair. Of these pairs, 860 include
patches and 40 retain references under [upstream terms](./data/v1/THIRD_PARTY_NOTICES.md).

Download a verified copy and browse it locally with the CLI.

```bash
change2task download-data
change2task inspect-data --family bug_fix --repo astropy/astropy
```

## Agent skills

Install the skill for your coding assistant. Choose one command.

```bash
change2task install-skill codex
change2task install-skill claude
change2task install-skill cursor
```

> Use Change2Task to turn the previous commit into a coding task. Show me
> the selected files and tests, then run the local checks and report the accepted level.

[Project-level installation](./docs/getting-started.md#agent-skill) ·
[Skill instructions](./.cursor/skills/change2task/SKILL.md)

## Development

```bash
git clone --depth 1 --branch change2task --single-branch https://github.com/microsoft/RepoLaunch.git
cd RepoLaunch
python -m pip install -e ".[dev]"
make validate
```

This branch contains Change2Task. For the environment setup agent, see
[RepoLaunch](https://github.com/microsoft/RepoLaunch/tree/main).
Contributions are welcome through the [contributing guide](./CONTRIBUTING.md).

## Citation

```bibtex
@article{qi2026change2task,
  title   = {Change2Task: From Repository Changes to Executable Coding Agent Tasks and Environments},
  author  = {Haomin Qi and Xingliang Wang and Xuanqi Gao and Baihui Sang and Xin Zhang and Minghua Ma and Pengfei Gao and Yu Kang and Qingwei Lin and Saravan Rajmohan and Dongmei Zhang and Qi Zhang},
  journal = {arXiv preprint arXiv:2607.28591},
  year    = {2026},
  url     = {https://arxiv.org/abs/2607.28591}
}
```

## License

Change2Task-authored code and metadata are released under the
[MIT License](./LICENSE). Third-party task material retains its benchmark and
upstream repository terms. See
[`data/v1/THIRD_PARTY_NOTICES.md`](./data/v1/THIRD_PARTY_NOTICES.md).
