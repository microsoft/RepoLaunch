# Download and use the dataset

[← Change2Task](../README.md) · [Dataset card](../datasets/README.md) · [Schema](../datasets/schema.json)

The public v1 corpus contains **900 historical/modern task pairs** across five
task families and 252 repositories. Files use JSON Lines (JSONL): each line is
a complete JSON object. The five task files total approximately **18.73 MB**
uncompressed.

## Choose a download

### Hugging Face

[Preview and filter the pairs](https://huggingface.co/datasets/HarminChee/Change2Task/viewer/default/test) · [Download Parquet](https://huggingface.co/datasets/HarminChee/Change2Task/resolve/main/data/change2task-v1.parquet?download=true) · [Dataset card](https://huggingface.co/datasets/HarminChee/Change2Task)

With the Hugging Face `datasets` package installed, load all 900 pairs in one split.

```python
from datasets import load_dataset

pairs = load_dataset("HarminChee/Change2Task", split="test")
print(pairs[0]["repo"], pairs[0]["task_statement"])
```

The Parquet view adds `repo`, `task_statement` and `artifact_availability` for
filtering. It shows one example per family first. Match records across formats
by `pair_id`. The [original JSONL files](https://huggingface.co/datasets/HarminChee/Change2Task/tree/main/datasets/task_pairs)
preserve the field layout and ordering of the GitHub release.

### Code and dataset together

[**Download the Change2Task branch ZIP**](https://github.com/microsoft/RepoLaunch/archive/refs/heads/change2task.zip)

Unzip it and open `datasets/`. The ZIP contains the code, examples, documentation,
and complete public dataset. It does not require Git or a Python installation
to download. Select the `change2task` branch when using GitHub's **Code → Download
ZIP** menu.

### Dataset only

Run `change2task download-data` after installation. Alternatively, use the same
helper as a standalone script with Python 3.11 or newer.

```bash
curl -fL \
  https://raw.githubusercontent.com/microsoft/RepoLaunch/change2task/src/change2task/dataset.py \
  -o download_change2task.py
python3 download_change2task.py --output ./change2task-data
```

The helper uses Python's standard library. It downloads all five task files
alongside the schema, manifest, dataset card, source and license inventories,
notices, and audit. It verifies SHA-256 checksums before creating the final
output directory and refuses to overwrite an existing directory.

By default, it retrieves the v1 snapshot at commit
`79f93cff90e59b603f4f89fe1882090cce1d1b93`. To select another published snapshot,
pass its full commit SHA with `--revision`. The branch ZIP and individual links
in the [task directory](../datasets/task_pairs/) follow the current branch.

Save an individual family directly, for example

```bash
curl -fL https://raw.githubusercontent.com/microsoft/RepoLaunch/change2task/datasets/task_pairs/bug_fix.jsonl -o bug_fix.jsonl
```

The Python package supplies the construction pipeline. Download the dataset
separately or use the repository ZIP to obtain both.

## Read the data

With the [CLI installed](getting-started.md#install), inspect a directory or
one family file. These commands read metadata without applying patches or
running repository commands.

```bash
change2task inspect-data ./change2task-data --limit 0
change2task inspect-data ./change2task-data --family bug_fix --repo astropy/astropy
change2task inspect-data bug_fix.jsonl --embedded-only --limit 1 --json
```

Inside the repository, use `change2task inspect-data datasets` to read the
bundled data. Without a path, the CLI looks for a local download first,
then the bundled dataset. The total counts all matching pairs,
even when `--limit` restricts the preview. In v1 the second command matches
40 pairs. The third command reads a separately downloaded file and reports
497 pairs with patches, showing one pair's identifiers and both revisions.

To load all five files with Python's standard library, run the following.

```python
import json
from collections import Counter
from pathlib import Path

root = Path("change2task-data")  # Use Path("datasets") inside the repository.
pairs = []
for path in sorted((root / "task_pairs").glob("*.jsonl")):
    with path.open(encoding="utf-8") as stream:
        pairs.extend(json.loads(line) for line in stream if line.strip())

print("Task pairs:", len(pairs))  # 900
print(Counter(pair["family"] for pair in pairs))

embedded = [
    pair for pair in pairs
    if pair["change2task_task"]["artifact_availability"] == "embedded"
]
print("Pairs with embedded task artifacts:", len(embedded))  # 860
```

Each record contains:

| Field | Meaning |
| :--- | :--- |
| `pair_id` | Unique ID for a family-specific historical/modern pair. |
| `family` | One of the five task families. |
| `repository` | Public repository slug and URL. |
| `provenance` | Source benchmark and original case identity. |
| `historical_task` | Original task statement, pinned revision, patches, and checks. |
| `change2task_task` | Modern revision, task statement, challenge/restoration operations, and checks. |
| `content_hashes` | Hashes identifying the challenge and restoration patches. |

Use `pair_id` as the unique key. An upstream case can appear in different
families with different task contracts. The [schema](../datasets/schema.json)
defines all fields.

## Replay and verify

A **replay** checks the patch hash, applies the declared direction, checks
the paths, reverses the change and verifies a clean restoration. It exports
the challenge and task statement without executing checks. **Verification**
adds repeated tests on a fresh, disposable copy.

```bash
change2task demo --example towncrier -o .change2task/towncrier
change2task demo --example django -o .change2task/django
```

The named examples run the upstream tests on the public pairs. Use Python
3.12 and Git in a disposable environment. They fetch the pinned family JSONL
if absent, verify its SHA-256, fetch a pinned source archive, and install
test dependencies with uv or pip in a temporary environment. The first run
needs network access. Use `--repo` with `verify` if GitHub changes the archive
digest. The local repository must contain the recorded modern revision.

* **Towncrier PR 603**, `feature_addition::FEA_twisted__towncrier-603`.
  At `baee97b2f015`, four checks cover section-aware fragment creation and
  sixteen guard other creation behavior.
* **Django 14765**, `bug_fix::RQ2_VERIFIED_001`. At `b34b834378ad`, one
  check covers `ProjectState` and thirty-two guard migration state handling.

The modern sources already contain the selected tests. Each target must
pass, fail and pass again. All controls must pass twice in every state.
Inspect `report.json` for exact selectors, per-test results, exit codes,
patch digest, direction and check origin. This verifies the published
patches. To construct a fresh candidate, use [launch](getting-started.md#launch-a-merged-pr).

```bash
change2task replay --pair-id feature_addition::FEA_twisted__towncrier-603 \
  -o .change2task/task
change2task verify --pair-id feature_addition::FEA_twisted__towncrier-603 \
  -o .change2task/verification
```

Replay exports `task.json` and a snapshot in `repo`. It omits Git history,
the historical solution, standalone patches and validation reports. Repository
tests remain in the snapshot. Review existing tests and task metadata before
sharing a workspace with a solver. Keep any private oracle separate.

For other embedded pairs, supply the dataset (`--data`), a trusted Git checkout
(`--repo`) and its dependencies. Use `--pytest` for distinct, reviewed pytest
node IDs. Each ID runs separately using Python on PATH. If a selector appears
twice or serves as both target and control, the plan stops for review. Other runners require
both `--target` and `--regression`. These options also let you run a named
pair in your own environment. Example with shell variables set to your inputs,

```bash
change2task verify --data ./datasets --pair-id "$PAIR" --repo "$REPO" --pytest --dry-run
change2task verify --data ./datasets --pair-id "$PAIR" --repo "$REPO" --pytest
```

A dry run checks local metadata only. The CLI never automatically runs
`verification_commands` from a record. A missing check, unavailable base,
protected manifest edit or invalid digest blocks verification. Reference-only
records require upstream artifacts. See the [trust guidance](security-and-trusted-inputs.md).

## Use a modern task

Start with `change2task_task.artifact_availability`. **860 records have embedded
task artifacts**. The remaining **40 are reference-only** and retain provenance
and patch hashes; their patch and verifier content is omitted under upstream
redistribution terms. Refer to the [source inventory](../datasets/sources.json)
and [third-party notices](../datasets/THIRD_PARTY_NOTICES.md) for those records.

For an embedded record, prepare the repository at the exact modern `base_commit`
and provision its dependencies. Apply the declared challenge operation to
create the task state. Honor `challenge_apply_mode` and `restoration_apply_mode`:
859 embedded records apply the challenge forward, while one Test Generation
record uses reverse application. The operation direction is part of the record.

Prepare the build environment separately. For the 860 embedded pairs,
choose the verification input by family.

| Task family | Pairs | Verification input |
| :--- | ---: | :--- |
| Bug Fix, Feature Addition, Test Generation | 665 | `target_tests` and `regression_tests` identify the checks. |
| API Migration | 97 | Use `contract.migration_files` and the source and target API names to prepare repository-specific checks. |
| Security Repair | 98 | Review `verification_commands`. Of these pairs, 92 also provide `target_tests`. |

Expand portable paths such as `{REPO_ROOT}` for your environment.
Keep restoration patches, historical solutions, and protected checks outside
the agent-visible input. Provide the task statement and prepared task workspace
to the agent. Review the [execution guidance](security-and-trusted-inputs.md)
before running commands from an external task.

These JSONL records describe released task pairs. The construction CLI takes a
separate [`TaskCase` input](task-case-schema.md) when building a new task from a
historical change.

## Verify a download

The data-only helper verifies every downloaded file automatically. For a
repository ZIP or clone, run from the repository root:

```bash
python3 scripts/validate_public_dataset.py datasets
(cd datasets && shasum -a 256 -c CHECKSUMS.sha256)
```

On Linux, `sha256sum -c CHECKSUMS.sha256` can also be used inside `datasets`.
The [manifest](../datasets/manifest.json) records per-file counts, sizes, and hashes.

## Scope and licensing

This download contains the public 900-pair corpus. The 1,000 tasks from private
industrial repositories discussed in the paper are a separate evaluation
corpus and are not included. The public release contains task definitions;
agent outcomes and evaluation telemetry are not included.

Change2Task-authored packaging and metadata use the repository's MIT license.
Third-party task material retains its upstream terms. Keep the accompanying
notices with redistributed material.
