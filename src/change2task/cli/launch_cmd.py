"""Launch the existing construction cascade directly from Git history."""

from __future__ import annotations

import asyncio
import shlex
import subprocess
import tempfile
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from change2task.cli.build_case_cmd import configured_builder
from change2task.workflow.history import case_from_commit
from change2task.workflow.models import TaskFamily


def launch(
    revision: Annotated[str, typer.Argument(help="Commit or merge to reconstruct.")] = "HEAD",
    repo: Annotated[
        Path, typer.Option(file_okay=False, exists=True, help="Local Git root.")
    ] = Path("."),
    modern: Annotated[str, typer.Option(help="Healthy revision containing the change.")] = "HEAD",
    family: Annotated[TaskFamily, typer.Option(help="Task family.")] = TaskFamily.BUG_FIX,
    target: Annotated[
        list[str] | None, typer.Option(help="Target command. Repeat for more.")
    ] = None,
    regression: Annotated[
        list[str] | None, typer.Option(help="Regression command. Repeat for more.")
    ] = None,
    path: Annotated[
        list[str] | None, typer.Option(help="Limit the source diff to these implementation files.")
    ] = None,
    statement: Annotated[
        str | None, typer.Option(help="Task description. Defaults to commit subject.")
    ] = None,
    agent: Annotated[
        bool, typer.Option("--agent", help="Allow configured L3 fallback after L1 and L2.")
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Inspect the plan without running checks or writing files."),
    ] = False,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output", "-o", help="New output directory. Defaults to a fresh .change2task run."
        ),
    ] = None,
) -> None:
    """Build and verify a task from a trusted local Git change."""
    try:
        case = case_from_commit(
            repo,
            revision,
            modern=modern,
            family=family,
            targets=target or (),
            regressions=regression or (),
            paths=path or (),
            statement=statement,
        )
        typer.echo(f"{case.family.value}  {case.source_commit[:12]} → {case.modern_commit[:12]}")
        typer.echo(f"Implementation  {', '.join(case.allowed_paths)}")
        for check in [*case.target_checks, *case.regression_checks]:
            typer.echo(f"{check.kind.value.capitalize()}  {shlex.join(check.command)}")
        if dry_run:
            typer.echo("Plan only. No checks or models ran.")
            return
        if output is None:
            parent = Path(".change2task")
            parent.mkdir(exist_ok=True)
            output = Path(tempfile.mkdtemp(prefix=case.case_id + "-", dir=parent))
        else:
            output.mkdir(mode=0o700, parents=True, exist_ok=False)
        typer.echo(f"Run  {output}")
        (output / "case.json").write_text(case.model_dump_json(indent=2) + "\n", encoding="utf-8")
        builder = configured_builder(repo, run_root=output, no_agent=not agent)
        outcome = asyncio.run(builder.build(case))
        (output / "outcome.json").write_text(
            outcome.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
    except ValidationError as exc:
        typer.echo(exc.errors(include_input=False, include_url=False)[0]["msg"], err=True)
        raise typer.Exit(1) from exc
    except (OSError, RuntimeError, ValueError, SyntaxError, subprocess.TimeoutExpired) as exc:
        typer.echo(f"Launch failed: {exc}", err=True)
        raise typer.Exit(1) from exc
    for attempt in outcome.attempts:
        why = f" ({attempt.failure_category.value})" if attempt.failure_category else ""
        typer.echo(f"{attempt.level.value}  {attempt.status.value}{why}")
    if not outcome.accepted:
        typer.echo(f"No verified task. Inspect {output / 'outcome.json'} for details.", err=True)
        raise typer.Exit(2)
    typer.echo(f"Verified task and restoration patches saved in {output / 'outcome.json'}")
