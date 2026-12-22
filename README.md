<p align="center">
  <a name="--repolaunch-agent-"></a>
  <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/repolaunch-wordmark.svg" width="382" alt="RepoLaunch Agent">
</p>

<p align="center">
  <strong>Build a repository, run its tests, and reuse the environment after every edit.</strong><br>
  <sub>Part 1 of Microsoft’s <a href="#environment-engineering-for-coding-agents"><strong>Environment Engineering for Coding Agents</strong></a> trilogy</sub>
</p>

<p align="center">
  <a href="https://arxiv.org/abs/2603.05026"><img alt="RepoLaunch paper on arXiv" src="https://img.shields.io/badge/arXiv-2603.05026-B23A48?style=flat-square&amp;labelColor=253447"></a>
  <a href="https://pypi.org/project/repolaunch/"><img alt="RepoLaunch on PyPI" src="https://img.shields.io/pypi/v/repolaunch?label=PyPI&amp;style=flat-square&amp;color=0969DA&amp;labelColor=253447"></a>
  <a href="https://repolaunch.github.io/"><img alt="Project website" src="https://img.shields.io/badge/Website-167D71?style=flat-square"></a>
  <a href="https://github.com/microsoft/RepoLaunch/blob/main/LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/MIT-536679?style=flat-square"></a>
</p>

<p align="center">
  <a href="#quickstart">Install</a> ·
  <a href="#launch-your-repository">Workflow</a> ·
  <a href="https://github.com/microsoft/RepoLaunch/blob/main/docs/Development.md">Docs</a> ·
  <a href="#citations">Cite</a> ·
  <a href="https://github.com/microsoft/RepoLaunch/archive/refs/heads/main.zip"><strong>↓&nbsp;Download</strong></a>
</p>

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/quickstart.svg" width="32" alt="">Quickstart

Install RepoLaunch with **Python 3.12+**. You’ll also need **Git** and **Docker** to build repositories.

```bash
python -m pip install repolaunch
launch --help
```

Use the [launch tutorial](https://github.com/microsoft/RepoLaunch/blob/main/docs/Development.md#run-repolaunch) to configure your API keys and run the [examples](https://github.com/microsoft/RepoLaunch/tree/main/data/examples). See completed runs in the [trajectory archive](https://github.com/SWE-bench-Live/RepoLaunch-trajectory-archive).

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/trilogy.svg" width="32" alt="">Environment Engineering for Coding Agents

Environment engineering pairs a runnable project with a real developer request and a way to verify the result.

<p align="center">
  <a href="#launch-your-repository"><img width="32%" src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/trilogy/repolaunch.svg" alt="Part 1 · RepoLaunch · You are here. Install dependencies, build the project, and run its tests."></a>
  <a href="https://github.com/microsoft/RepoLaunch/tree/change2task"><img width="32%" src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/trilogy/change2task.svg" alt="Part 2 · Change2Task. Turn merged pull requests into executable tasks with patches."></a>
  <a href="https://github.com/HarminChee/SWE-SessionSift/tree/main#environment-engineering-for-coding-agents"><img width="32%" src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/trilogy/swe-sessionsift.svg" alt="Part 3 · SWE-SessionSift. Build tasks from real sessions and study agent performance."></a>
</p>

**RepoLaunch** builds the project and records how to rerun its tests. **Change2Task** reuses that environment across merged pull requests. One patch sets up each task on a newer revision and another restores the solution.

**SWE-SessionSift** extracts tasks directly from developer sessions, including code changes, reviews, and diagnoses. [SiftBench](https://github.com/HarminChee/SWE-SessionSift/tree/main#siftbench) compares completion rates when agents get the same information up front or over several turns.

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/launch.svg" width="32" alt="">Launch your Repository

RepoLaunch is the **first** agentic SWE tool for repository build and test management across programming languages and operating systems. Given a repository and a commit, it can produce:

- **A Docker image** with the project and its dependencies, plus the layer information needed to reconstruct the Dockerfile.
- **Rebuild commands** to run inside the container after modifying the code.
- **Test commands and a parser** that maps each test to its result. The agent can also find commands to run individual tests.

![RepoLaunch Workflow](https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/1.png)

**Languages** &nbsp; C, C++, C#, Python, Java, JavaScript and TypeScript (Node.js), Go, Rust<br>
**Platforms** &nbsp; Linux, Android, Windows

[Setup guide](https://github.com/microsoft/RepoLaunch/blob/main/docs/Development.md) · [Windows containers](https://github.com/microsoft/RepoLaunch/blob/main/docs/Development-Windows.md) · [Reuse across commits](https://github.com/microsoft/RepoLaunch/blob/main/docs/Development.md#reuse-repolaunch-results-for-different-commits-of-the-same-repo)

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/updates.svg" width="32" alt="">Notifications

**[25/Sep/2026]** Congratulations! RepoLaunch is accepted as a poster paper by **NeurIPS 2026 Main Conference**!

<details>
<summary>Earlier updates</summary>

**[20/Aug/2026]** Proposed the memory-aware solution to reuse existing successful results of RepoLaunch to build&test the different commits of the same repo. See [Development.md](https://github.com/microsoft/RepoLaunch/blob/main/docs/Development.md#reuse-repolaunch-results-for-different-commits-of-the-same-repo). This solution is especially useful to create multiple task instances from different issues of the same repo. Experiments on building executable envs for 856 GitHub issues from 93 repos show >= 98% success, with 82% savings on LM API cost and 78% savings on Docker image storage space.

**[28/Mar/2026]**

RepoLaunch now uses LiteLLM to:
  - ensure compatibility with all mainstream LLM providers
  - enable local LLM deployment for agentic training (RFT, RL) based on launch results

RepoLaunch now still uses traditional Thought-Action format for agent actions, because
  - We find that many smaller open-source LMs cannot handle tool call field well.
  - Thought Action in pure text content field ensures best compatibility and feasibility for smaller open-source LMs.

**[01/Mar/2026]** Thanks [GLM-5 Foundation Model](https://arxiv.org/pdf/2602.15763) for using RepoLaunch to create executable environment for agentic RL!

</details>

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/contributing.svg" width="32" alt="">Contributing

### Contributing to RepoLaunch Source Codes

Please refer to [CONTRIBUTING.md::Contributing to RepoLaunch Source Codes](https://github.com/microsoft/RepoLaunch/blob/main/CONTRIBUTING.md#contributing-to-repolaunch-source-codes).

### Use RepoLaunch to Create New Software Engineering Benchmarks

So far the major contribution of RepoLaunch is to build execution environment for [SWE-bench-Live](https://github.com/microsoft/SWE-bench-Live), where the creation of SWE-tasks is based purely on scraping GitHub issues and PRs. Now SWE-bench-Live datasets have been used for benchmarking of LLMs and coding agents, and agentic training (SFT/RL) of code LMs.

We encourage new research projects to design new kinds of SWE-tasks for LLM benchmarking and training, with task creation automated by RepoLaunch.

![RepoLaunch automated SWE dataset creation](https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/2.png)

### Improve Agentic Repository Build and Management Task based on RepoLaunch

Please refer to [CONTRIBUTING.md::Future Directions to Study](https://github.com/microsoft/RepoLaunch/blob/main/CONTRIBUTING.md#future-directions-to-study).

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/citation.svg" width="32" alt="">Citations

```bibtex
@article{li2026repolaunch,
  title={RepoLaunch: Automating Build and Management of Code Repositories across Languages and Platforms},
  author={Kenan Li and Rongzhi Li and Linghao Zhang and Qirui Jin and Liao Zhu and Xiaosong Huang and Geng Zhang and Yikai Zhang and Shilin He and Chengxing Xie and Xin Zhang and Zijian Jin and Bowen Li and Chaoyun Zhang and Yu Kang and Yufan Huang and Elsie Nallipogu and Saravan Rajmohan and Qingwei Lin and Dongmei Zhang},
  journal={arXiv preprint arXiv:2603.05026},
  year={2026}
}
```

## <img src="https://raw.githubusercontent.com/microsoft/RepoLaunch/main/docs/assets/icons/license.svg" width="32" alt="">Trademarks

This project may contain trademarks or logos for projects, products, or services. Authorized use of Microsoft
trademarks or logos is subject to and must follow
[Microsoft's Trademark & Brand Guidelines](https://www.microsoft.com/legal/intellectualproperty/trademarks/usage/general).
Use of Microsoft trademarks or logos in modified versions of this project must not cause confusion or imply Microsoft sponsorship.
Any use of third-party trademarks or logos are subject to those third-party's policies.

---

<p align="center">
  <a href="#quickstart">↑ Quickstart</a> &nbsp; · &nbsp; <a href="https://github.com/microsoft/RepoLaunch/blob/main/LICENSE">MIT License</a> &nbsp; · &nbsp; <a href="https://repolaunch.github.io/">Website</a>
</p>
